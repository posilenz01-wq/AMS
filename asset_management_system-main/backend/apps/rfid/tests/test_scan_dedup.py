"""
Tests for the RFID scan ingestion dedup window.

RFID readers re-scan a tag many times per second while it sits in the
antenna field. `apps.rfid.middleware.async_worker._is_duplicate` (backed by
Django's cache, Redis in this project) suppresses redundant re-reads of the
same (tenant, reader, payload) triple, before a scan is ever buffered for the
batched RFIDTransaction write. The window itself is per-reader - each
reader's own user-configured `debounce_time` (see `_get_dedup_window`) - not
one global constant. This covers only that debounce layer - not gate-scan
matching, which is exercised separately in test_gate_scan_matching_service.py.
"""
import time
import uuid
from unittest.mock import MagicMock, patch

import msgpack

from django.core.cache import cache
from django.test import TestCase, override_settings

from apps.rfid.middleware import async_worker
from apps.rfid.middleware.async_worker import _is_duplicate, _on_message


class ScanDedupTest(TestCase):
    """Unit-level coverage of the dedup window check itself, given a resolved window."""

    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_repeated_scan_of_same_tag_is_suppressed_until_timeout(self):
        """
        Reader A -> Card a[new entry] -> Card a[skipped, redis lookup] ->
        Card a[skipped until timeout]
        """
        self.assertFalse(_is_duplicate("tenant-1", "reader-a", "card-a", window=1))
        self.assertTrue(_is_duplicate("tenant-1", "reader-a", "card-a", window=1))
        self.assertTrue(_is_duplicate("tenant-1", "reader-a", "card-a", window=1))
        time.sleep(1.1)
        self.assertFalse(_is_duplicate("tenant-1", "reader-a", "card-a", window=1))

    def test_different_tag_on_same_reader_is_never_suppressed(self):
        """
        Reader A -> Card a[new entry] -> Card b[new entry] -> Card a[...]

        Card b's scan doesn't borrow or reset Card a's dedup key - the key is
        scoped per tag, not per reader. Card a's own window, untouched by
        Card b, still governs its own next read: a repeat still inside that
        same window is a duplicate of itself, same rule as scenario 1.
        """
        self.assertFalse(_is_duplicate("tenant-1", "reader-a", "card-a", window=5))
        self.assertFalse(_is_duplicate("tenant-1", "reader-a", "card-b", window=5))
        self.assertTrue(_is_duplicate("tenant-1", "reader-a", "card-a", window=5))

    def test_same_tag_is_new_again_after_window_elapses(self):
        """Reader A -> Card a[new entry] -> timeout 5s -> Card a[new entry]."""
        self.assertFalse(_is_duplicate("tenant-1", "reader-a", "card-a", window=1))
        time.sleep(1.1)
        self.assertFalse(_is_duplicate("tenant-1", "reader-a", "card-a", window=1))

    def test_dedup_key_is_scoped_per_tenant_and_reader(self):
        """The same tag payload on a different tenant or reader is unrelated state."""
        self.assertFalse(_is_duplicate("tenant-1", "reader-a", "card-a", window=5))
        self.assertFalse(_is_duplicate("tenant-2", "reader-a", "card-a", window=5))
        self.assertFalse(_is_duplicate("tenant-1", "reader-b", "card-a", window=5))


class DedupWindowResolutionTest(TestCase):
    """
    Coverage for _get_dedup_window: the dedup window is a per-reader
    parameter (Reader.debounce_time, user-configured via the Reader API/UI),
    not a single global value, with RFID_SCAN_DEDUP_WINDOW_SECONDS only as a
    fallback when the tenant or reader can't be resolved.
    """

    @patch("apps.rfid.middleware.async_worker.tenant_context")
    @patch("apps.rfid.middleware.async_worker.setup_tenant_database")
    @patch("apps.rfid.middleware.async_worker._get_reader")
    @patch("apps.rfid.middleware.async_worker._get_client_org")
    def test_uses_the_readers_own_debounce_time(
        self, mock_get_client_org, mock_get_reader, mock_setup_db, mock_tenant_context
    ):
        mock_get_client_org.return_value = MagicMock(id="tenant-1")
        mock_get_reader.return_value = MagicMock(debounce_time=9)

        window = async_worker._get_dedup_window("tenant-1", "reader-a")

        self.assertEqual(window, 9)

    @patch("apps.rfid.middleware.async_worker._get_client_org")
    def test_falls_back_to_global_setting_for_unknown_tenant(self, mock_get_client_org):
        mock_get_client_org.return_value = None

        with override_settings(RFID_SCAN_DEDUP_WINDOW_SECONDS=7):
            window = async_worker._get_dedup_window("ghost-tenant", "reader-a")

        self.assertEqual(window, 7)

    @patch("apps.rfid.middleware.async_worker.tenant_context")
    @patch("apps.rfid.middleware.async_worker.setup_tenant_database")
    @patch("apps.rfid.middleware.async_worker._get_reader")
    @patch("apps.rfid.middleware.async_worker._get_client_org")
    def test_falls_back_to_global_setting_for_unknown_reader(
        self, mock_get_client_org, mock_get_reader, mock_setup_db, mock_tenant_context
    ):
        mock_get_client_org.return_value = MagicMock(id="tenant-1")
        mock_get_reader.return_value = None

        with override_settings(RFID_SCAN_DEDUP_WINDOW_SECONDS=7):
            window = async_worker._get_dedup_window("tenant-1", "ghost-reader")

        self.assertEqual(window, 7)

    @patch("apps.rfid.middleware.async_worker.tenant_context")
    @patch("apps.rfid.middleware.async_worker.setup_tenant_database")
    @patch("apps.rfid.middleware.async_worker._get_reader")
    @patch("apps.rfid.middleware.async_worker._get_client_org")
    def test_different_readers_get_independent_windows(
        self, mock_get_client_org, mock_get_reader, mock_setup_db, mock_tenant_context
    ):
        mock_get_client_org.return_value = MagicMock(id="tenant-1")
        mock_get_reader.side_effect = lambda tenant_id, reader_id: MagicMock(
            debounce_time={"reader-a": 2, "reader-b": 10}[reader_id]
        )

        self.assertEqual(async_worker._get_dedup_window("tenant-1", "reader-a"), 2)
        self.assertEqual(async_worker._get_dedup_window("tenant-1", "reader-b"), 10)


class ScanIngestionDedupIntegrationTest(TestCase):
    """
    Exercises the real ingestion entry point (_on_message) to confirm a
    duplicate scan is acked and dropped before it ever reaches the
    per-tenant batch buffer feeding the bulk RFIDTransaction write, while a
    non-duplicate is buffered (and only acked later, once its batch is
    flushed - not here).

    tenant_id is a random UUID that doesn't match any real
    ClientOrganization, so _get_dedup_window() falls back to
    RFID_SCAN_DEDUP_WINDOW_SECONDS - this is exercising the ingestion/dedup
    wiring, not per-reader window resolution (see DedupWindowResolutionTest
    for that).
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

    @override_settings(RFID_SCAN_DEDUP_WINDOW_SECONDS=5)
    def test_duplicate_scan_is_acked_and_never_buffered(self):
        channel = MagicMock()
        body = self._message("reader-a", "card-a")

        _on_message(channel, MagicMock(delivery_tag=1, routing_key="rfid_scans"), MagicMock(), body)
        channel.basic_ack.assert_not_called()
        self.assertEqual(len(async_worker._batches.get(self.tenant_id, [])), 1)

        channel.reset_mock()
        _on_message(channel, MagicMock(delivery_tag=2, routing_key="rfid_scans"), MagicMock(), body)

        channel.basic_ack.assert_called_once_with(delivery_tag=2)
        # Still just the one buffered scan - the duplicate was dropped, not queued.
        self.assertEqual(len(async_worker._batches.get(self.tenant_id, [])), 1)

    @override_settings(RFID_SCAN_DEDUP_WINDOW_SECONDS=5)
    def test_different_tags_are_both_buffered(self):
        channel = MagicMock()
        _on_message(
            channel, MagicMock(delivery_tag=1, routing_key="q"), MagicMock(),
            self._message("reader-a", "card-a"),
        )
        _on_message(
            channel, MagicMock(delivery_tag=2, routing_key="q"), MagicMock(),
            self._message("reader-a", "card-b"),
        )

        channel.basic_ack.assert_not_called()
        self.assertEqual(len(async_worker._batches[self.tenant_id]), 2)
