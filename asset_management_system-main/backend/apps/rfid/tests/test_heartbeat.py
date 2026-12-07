"""
Tests for reader heartbeat handling in the RFID scan consumer.

Readers publish a literal "LIVE" payload periodically, on the same
topic/queue as real tag scans, purely to signal they're online.
`apps.rfid.middleware.async_worker` must divert that payload straight to
Reader.last_seen instead of ever writing it into RFIDTransaction or feeding
it through the scan-dedup/batch machinery covered in test_scan_dedup.py.
"""
import uuid
from datetime import datetime, timezone as dt_timezone
from unittest.mock import MagicMock, patch

import msgpack
from django.core.cache import cache
from django.test import TestCase

from apps.rfid.middleware import async_worker
from apps.rfid.middleware.async_worker import HEARTBEAT_PAYLOAD, _handle_heartbeat, _on_message


class HandleHeartbeatTest(TestCase):
    """Unit-level coverage of _handle_heartbeat given a resolved tenant."""

    @patch("apps.rfid.middleware.async_worker.tenant_context")
    @patch("apps.rfid.middleware.async_worker.setup_tenant_database")
    @patch("apps.rfid.middleware.async_worker.Reader")
    @patch("apps.rfid.middleware.async_worker._get_client_org")
    def test_updates_last_seen_with_scanned_at(
        self, mock_get_client_org, mock_reader_model, mock_setup_db, mock_tenant_context
    ):
        mock_get_client_org.return_value = MagicMock(id="tenant-1")
        mock_reader_model.objects.filter.return_value.update.return_value = 1
        scanned_at = datetime(2026, 8, 14, tzinfo=dt_timezone.utc)

        _handle_heartbeat("tenant-1", "reader-a", scanned_at)

        mock_reader_model.objects.filter.assert_called_once_with(id="reader-a")
        mock_reader_model.objects.filter.return_value.update.assert_called_once_with(
            last_seen=scanned_at
        )

    @patch("apps.rfid.middleware.async_worker.timezone")
    @patch("apps.rfid.middleware.async_worker.tenant_context")
    @patch("apps.rfid.middleware.async_worker.setup_tenant_database")
    @patch("apps.rfid.middleware.async_worker.Reader")
    @patch("apps.rfid.middleware.async_worker._get_client_org")
    def test_falls_back_to_now_when_scanned_at_missing(
        self, mock_get_client_org, mock_reader_model, mock_setup_db, mock_tenant_context, mock_timezone
    ):
        mock_get_client_org.return_value = MagicMock(id="tenant-1")
        mock_reader_model.objects.filter.return_value.update.return_value = 1
        mock_timezone.now.return_value = "now-sentinel"

        _handle_heartbeat("tenant-1", "reader-a", None)

        mock_reader_model.objects.filter.return_value.update.assert_called_once_with(
            last_seen="now-sentinel"
        )

    @patch("apps.rfid.middleware.async_worker.Reader")
    @patch("apps.rfid.middleware.async_worker._get_client_org")
    def test_unknown_tenant_is_dropped_without_error(self, mock_get_client_org, mock_reader_model):
        mock_get_client_org.return_value = None

        _handle_heartbeat("ghost-tenant", "reader-a", None)

        mock_reader_model.objects.filter.assert_not_called()

    @patch("apps.rfid.middleware.async_worker.tenant_context")
    @patch("apps.rfid.middleware.async_worker.setup_tenant_database")
    @patch("apps.rfid.middleware.async_worker.Reader")
    @patch("apps.rfid.middleware.async_worker._get_client_org")
    def test_unknown_reader_does_not_raise(
        self, mock_get_client_org, mock_reader_model, mock_setup_db, mock_tenant_context
    ):
        mock_get_client_org.return_value = MagicMock(id="tenant-1")
        mock_reader_model.objects.filter.return_value.update.return_value = 0

        _handle_heartbeat("tenant-1", "ghost-reader", None)  # should not raise


class HeartbeatIngestionTest(TestCase):
    """
    Exercises the real ingestion entry point (_on_message) to confirm a
    heartbeat payload is acked immediately, never touches the scan-dedup
    cache, and is never buffered for an RFIDTransaction write.
    """

    def setUp(self):
        cache.clear()
        async_worker._batches.clear()
        async_worker._flush_timers.clear()
        self.tenant_id = str(uuid.uuid4())

    def tearDown(self):
        cache.clear()
        async_worker._batches.clear()
        async_worker._flush_timers.clear()

    def _message(self, reader_id, payload):
        return msgpack.packb({
            "t": self.tenant_id,
            "r": reader_id,
            "p": payload,
        }, use_bin_type=True)

    @patch("apps.rfid.middleware.async_worker._handle_heartbeat")
    def test_heartbeat_payload_is_diverted_and_acked(self, mock_handle_heartbeat):
        channel = MagicMock()
        body = self._message("reader-a", HEARTBEAT_PAYLOAD)

        _on_message(channel, MagicMock(delivery_tag=1, routing_key="q"), MagicMock(), body)

        mock_handle_heartbeat.assert_called_once_with(self.tenant_id, "reader-a", None)
        channel.basic_ack.assert_called_once_with(delivery_tag=1)
        # Never entered the scan batch/dedup path.
        self.assertEqual(async_worker._batches.get(self.tenant_id, []), [])

    @patch("apps.rfid.middleware.async_worker._handle_heartbeat", side_effect=Exception("boom"))
    def test_heartbeat_handling_failure_still_acks(self, mock_handle_heartbeat):
        """A failed heartbeat update isn't retried - the reader sends another shortly anyway."""
        channel = MagicMock()
        body = self._message("reader-a", HEARTBEAT_PAYLOAD)

        _on_message(channel, MagicMock(delivery_tag=1, routing_key="q"), MagicMock(), body)

        channel.basic_ack.assert_called_once_with(delivery_tag=1)
        channel.basic_nack.assert_not_called()

    def test_non_heartbeat_payload_is_unaffected(self):
        channel = MagicMock()
        body = self._message("reader-a", "card-a")

        _on_message(channel, MagicMock(delivery_tag=1, routing_key="q"), MagicMock(), body)

        channel.basic_ack.assert_not_called()
        self.assertEqual(len(async_worker._batches.get(self.tenant_id, [])), 1)
