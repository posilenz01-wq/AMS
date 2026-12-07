"""
RFID scan consumer: RabbitMQ -> Django.

Consumes the raw tag scans that rfid-middleware/ (a separate service) publishes
to one dedicated RabbitMQ queue per tenant (`rfid_scans.{tenant_id}`), and
writes them into RFIDTransaction after a per-tenant/reader/payload
deduplication check. The dedup window is each reader's own configured
Reader.debounce_time (a user-set parameter, seconds), not one global value -
see "Dedup window" below. Scans are buffered per tenant and written with
bulk_create() instead of one INSERT per scan - see "Batching" below.

This lives inside Django itself rather than as a standalone process (unlike
rfid-middleware/'s old async worker, which had to round-trip through an HTTP
API) so it can use the ORM, the shared cache, and the existing tenant-routing
machinery directly. Entry point: `python manage.py consume_rfid_scans` (see
apps/rfid/management/commands/consume_rfid_scans.py).

Scope note: this does the raw write into RFIDTransaction, then - for Entry/Exit
readers only - dispatches an immediate, best-effort Celery task
(rfid.match_gate_scans_immediate) to match the new scan(s) against open
transfer/activity requests (apps.rfid.services.GateScanMatchingService)
without waiting for the next beat tick. WAREHOUSE-reader rows are left alone
here; those are still synced on their own 5-minute cadence
(process_warehouse_scans_for_tenant, apps/rfid/tasks.py).

Heartbeats: readers also periodically publish a literal "LIVE" payload on the
same topic/queue as real scans, just to signal they're online. `_on_message`
diverts that payload straight to `_handle_heartbeat` - which updates
Reader.last_seen and returns - before it ever reaches dedup or batching, so a
heartbeat never becomes an RFIDTransaction.

Batching:
    Scans are buffered per tenant (different tenants need different DB
    contexts, so batches can never mix tenants) and flushed via
    RFIDTransaction.objects.bulk_create() whichever comes first:
      - the batch reaches RFID_SCAN_BATCH_SIZE, or
      - RFID_SCAN_BATCH_FLUSH_INTERVAL_SECONDS elapses since the batch's
        first scan (bounds worst-case write latency even for a tenant
        that's scanning too slowly to ever fill a batch on size alone).
    The interval timer is scheduled via pika's BlockingConnection.call_later,
    which is serviced by the same single thread already running
    connection.process_data_events() (run(), below) - no extra threading
    needed, and no risk of touching the (not thread-safe) channel/connection
    from two threads. Each tenant gets its own channel (also run(), below) so
    a batch's bulk ack (basic_ack(..., multiple=True), _flush_batch) can never
    sweep up another tenant's still-unpersisted scans - delivery tags are
    scoped per channel, not per connection.

Acknowledgement and retries:
    A scan is only acked once it has actually been persisted (or, for a
    batch, once the whole batch has been persisted via bulk_create()) - never
    before, and never on a write failure. This keeps redelivery meaningful:
    RabbitMQ only ever redelivers a scan that this module knows was NOT
    written, so retrying it can't produce a duplicate row through this path.

    That guarantee has to work together with dedup (_is_duplicate(), below):
      - A scan's dedup key is set the moment it's first received - before
        it's buffered or written, not after - so two concurrent deliveries
        of the same scan can't both slip past the check and get buffered.
      - If the batch containing it then fails to write
        (_bulk_write_transactions raises) or the scan fails to even get
        buffered (_buffer_scan raises), it was never persisted, so it must
        not be acked - but it also must not be silently re-dropped as a
        "duplicate" the instant RabbitMQ redelivers it, since the dedup key
        from its first attempt is still live. So on either failure this
        module: (1) deletes that scan's dedup key via _clear_dedup_key(),
        then (2) nacks it with requeue=True. The order matters - nacking
        first would let the redelivery race the delete and lose.
      - Malformed messages (bad JSON, missing fields) and batches for an
        unknown tenant are different: no retry can fix either one, so those
        are acked (dropped) rather than requeued.

    Known limitations:
      - No backoff or retry limit: a batch that keeps failing (e.g. the DB
        is down) gets nacked, redelivered, and retried again almost
        immediately, in a tight loop, until it starts succeeding or someone
        intervenes. See the TODO(retry/DLQ) markers below for where a real
        backoff/DLQ policy would plug in.
      - Connection loss (missed heartbeat, network blip, broker restart)
        raises out of channel.start_consuming(); run() catches that, discards
        whatever was still buffered (clearing those scans' dedup keys first -
        see _discard_pending_batches()), waits
        RFID_WORKER_RECONNECT_DELAY_SECONDS, and reconnects. This never loses
        scans: they were never acked, so RabbitMQ redelivers them once this
        worker resubscribes; clearing the dedup keys first is what stops that
        redelivery from being mistaken for a duplicate of a scan that was, in
        this worker's view, never actually written.
      - The dedup key set on first receipt (window is the reader's own
        debounce_time - see "Dedup window" below) is also what stops a
        *successfully written but unacked* batch from being double-written
        if it's redelivered after a crash between the DB commit and the ack
        (e.g. the worker is killed in that window). If recovery takes longer
        than that window, the key will have expired and the redelivered
        scan will look new - a duplicate row is possible in that specific
        case. Closing that gap would need DB-level dedup (e.g. a unique
        constraint on tenant/reader/payload/window), not a cache TTL.

Dedup window:
    Each reader has its own user-configured `debounce_time` (seconds,
    `apps.rfid.models.Reader.debounce_time`, editable via the Reader API/UI)
    instead of one fixed window shared by every reader - a reader that's
    scanned more or less densely can be tuned independently. _get_dedup_window()
    resolves it per message (via the same in-process ClientOrganization/Reader
    caches _bulk_write_transactions uses, so this doesn't add a DB hit per
    scan beyond what those caches already amortize) and falls back to
    RFID_SCAN_DEDUP_WINDOW_SECONDS when the tenant or reader can't be
    resolved (unknown tenant, or a reader row that doesn't exist yet).
"""

import logging
import time
from datetime import datetime
from typing import Dict, List, NamedTuple, Optional, Tuple

import msgpack
import pika
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.service import setup_tenant_database
from apps.multi_tenancy.tenant_context import tenant_context
from apps.rfid.models import Reader, ReaderType, RFIDTransaction

logger = logging.getLogger(__name__)

EXCHANGE = "rfid_scans"

# Readers send this literal UTF-8 payload periodically, on the same topic/queue
# as real tag scans, purely to signal that they're still online. It carries no
# tag, so it's diverted straight to Reader.last_seen (see _handle_heartbeat)
# instead of ever becoming an RFIDTransaction.
HEARTBEAT_PAYLOAD = "LIVE"
EXCHANGE_TYPE = "topic"


class _BufferedScan(NamedTuple):
    delivery_tag: int
    reader_id: str
    payload: str
    payload_encoding: str
    scanned_at: Optional[datetime]


# Per-tenant scan buffers awaiting a bulk_create(), and the pending
# call_later timer (if any) that will flush a tenant's buffer once
# RFID_SCAN_BATCH_FLUSH_INTERVAL_SECONDS elapses. In-process only, same as
# the lookup caches below - fine for a single consumer process.
_batches: Dict[str, List[_BufferedScan]] = {}
_flush_timers: Dict[str, object] = {}

# Process-local caches for ClientOrganization/Reader lookups. The same
# tenant_id/reader_id repeats across nearly every message a running reader
# sends, so without this every single scan would re-query the admin DB
# (ClientOrganization) and the tenant DB (Reader) just to resolve the same
# two rows it already resolved for the last message. In-process only (not
# Django's shared cache) since this consumer runs as a single process today -
# revisit if it's ever split across multiple worker processes (see the
# horizontal-scaling TODO in run()). A miss on Reader is cached too (as
# None), so a reader created moments after its first scan arrives won't get
# linked until the TTL expires - acceptable given readers are provisioned
# well before they start scanning.
_client_org_cache: Dict[str, Tuple[ClientOrganization, float]] = {}
_reader_cache: Dict[Tuple[str, str], Tuple[Optional[Reader], float]] = {}


def _get_client_org(tenant_id: str) -> Optional[ClientOrganization]:
    cached = _client_org_cache.get(tenant_id)
    if cached is not None and cached[1] > time.monotonic():
        return cached[0]

    try:
        client_org = ClientOrganization.objects.select_related(
            'connection_configuration',
            'infra_provider'
        ).get(id=tenant_id)
    except ClientOrganization.DoesNotExist:
        return None

    expires_at = time.monotonic() + settings.RFID_WORKER_LOOKUP_CACHE_TTL_SECONDS
    _client_org_cache[tenant_id] = (client_org, expires_at)
    return client_org


def _get_reader(tenant_id: str, reader_id: str) -> Optional[Reader]:
    """
    reader_id here is the reader's device_id (Reader.device_id), not
    Reader.pk - the MQTT topic (ams/t/{tenant_id}/r/{device_id}) carries
    device_id, not the reader's primary key. See RFIDTagScanEvent's
    docstring in rfid-middleware.
    """
    cache_key = (tenant_id, reader_id)
    cached = _reader_cache.get(cache_key)
    if cached is not None and cached[1] > time.monotonic():
        return cached[0]

    reader = Reader.objects.filter(device_id=reader_id).first()
    expires_at = time.monotonic() + settings.RFID_WORKER_LOOKUP_CACHE_TTL_SECONDS
    _reader_cache[cache_key] = (reader, expires_at)
    return reader


def _dedup_key(tenant_id: str, reader_id: str, payload: str) -> str:
    return f"rfid:scan-dedup:{tenant_id}:{reader_id}:{payload}"


def _get_dedup_window(tenant_id: str, reader_id: str) -> int:
    """
    Resolve the dedup window (seconds) for a scan: the reader's own
    user-configured Reader.debounce_time, not one fixed value shared by
    every reader. Falls back to RFID_SCAN_DEDUP_WINDOW_SECONDS when the
    tenant or reader can't be resolved (unknown tenant, or a reader row that
    doesn't exist yet) - same fallback settings.RFID_SCAN_DEDUP_WINDOW_SECONDS
    used to be the only window before this became per-reader.

    Checks the reader cache directly before paying for setup_tenant_database()
    - that call is a real Postgres round-trip (connection health check), so on
    the hot per-message path it must only run on a cache miss, not on every
    single message the way calling _get_reader() alone would imply.
    """
    client_org = _get_client_org(tenant_id)
    if client_org is None:
        return settings.RFID_SCAN_DEDUP_WINDOW_SECONDS

    cache_key = (tenant_id, reader_id)
    cached = _reader_cache.get(cache_key)
    if cached is not None and cached[1] > time.monotonic():
        reader = cached[0]
    else:
        setup_tenant_database(client_org)
        with tenant_context(client_org.id):
            reader = _get_reader(tenant_id, reader_id)

    if reader is None:
        return settings.RFID_SCAN_DEDUP_WINDOW_SECONDS
    return reader.debounce_time


def _is_duplicate(tenant_id: str, reader_id: str, payload: str, window: int) -> bool:
    """
    Per-tenant/reader/payload dedup check backed by Django's cache (Redis in
    this project). `window` is that reader's own debounce_time, resolved by
    the caller via _get_dedup_window() - so each reader can be tuned
    independently instead of sharing one global window. `cache.add` is
    atomic (check-and-set), so concurrent consumers can't both treat the
    same scan as new.
    """
    key = _dedup_key(tenant_id, reader_id, payload)
    return not cache.add(key, 1, timeout=window)


def _clear_dedup_key(tenant_id: str, reader_id: str, payload: str) -> None:
    """
    Undo the dedup key _is_duplicate() set when a scan was first received,
    for a scan that turned out NOT to be persisted (buffering or bulk-write
    failure). Without this, redelivering the scan for a retry would just hit
    the still-live dedup key and get dropped again as a "duplicate" -
    without ever having been written once. See the module docstring
    ("Acknowledgement and retries") for the full picture.
    """
    try:
        cache.delete(_dedup_key(tenant_id, reader_id, payload))
    except Exception:
        logger.exception(f"Error clearing dedup key for tenant {tenant_id}, reader {reader_id}")


def _parse_scanned_at(value):
    """Parse the ingestion timestamp attached by rfid-middleware, if present."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        logger.warning(f"Unparseable scanned_at {value!r}; leaving it unset")
        return None


def _buffer_scan(channel, tenant_id: str, scan: _BufferedScan) -> None:
    """
    Add a scan to its tenant's pending batch, flushing immediately if the
    batch just reached RFID_SCAN_BATCH_SIZE, or scheduling a flush timer if
    this is the first scan in an otherwise-empty batch.
    """
    batch = _batches.setdefault(tenant_id, [])
    batch.append(scan)

    if len(batch) == 1:
        interval = settings.RFID_SCAN_BATCH_FLUSH_INTERVAL_SECONDS
        _flush_timers[tenant_id] = channel.connection.call_later(
            interval, lambda: _flush_batch(channel, tenant_id)
        )

    if len(batch) >= settings.RFID_SCAN_BATCH_SIZE:
        _flush_batch(channel, tenant_id)


def _flush_batch(channel, tenant_id: str) -> None:
    """
    Bulk-write a tenant's pending batch (if any) and, only once that write
    has actually succeeded, ack every scan in it. Called either by the
    batch-size check above or by the flush timer it schedules - whichever
    fires first for a given batch.

    On a failed write, the batch is requeued instead: each scan's dedup key
    is cleared (it must not look like a duplicate of itself once RabbitMQ
    redelivers it) and then nacked with requeue=True. See the module
    docstring ("Acknowledgement and retries") for why both steps, in that
    order, are required. This still leaves a TODO(retry/DLQ): there's no
    backoff or retry limit, so a persistently failing batch is redelivered
    and retried in a tight loop rather than backing off or landing in a DLQ.
    """
    batch = _batches.pop(tenant_id, None)

    timer = _flush_timers.pop(tenant_id, None)
    if timer is not None:
        try:
            channel.connection.remove_timeout(timer)
        except Exception:
            pass  # already fired, or the connection is going away - harmless

    if not batch:
        return

    try:
        _bulk_write_transactions(tenant_id, batch)
    except Exception:
        logger.exception(
            f"Error bulk-writing {len(batch)} scan(s) for tenant {tenant_id}; requeueing"
        )
        for scan in batch:
            _clear_dedup_key(tenant_id, scan.reader_id, scan.payload)
        for scan in batch:
            channel.basic_nack(delivery_tag=scan.delivery_tag, requeue=True)
        return

    # One bulk ack instead of one call per scan. Safe specifically because
    # each tenant has its own channel (see run()): every delivery tag that
    # channel has ever seen belongs to this tenant, and _buffer_scan appends
    # to batch in the order _on_message receives them - which is strictly
    # increasing tag order for a single-threaded consumer on one channel - so
    # the last entry always carries the batch's highest tag, and multiple=True
    # only ever acks exactly the scans in this batch, nothing beyond it.
    channel.basic_ack(delivery_tag=batch[-1].delivery_tag, multiple=True)


def _discard_pending_batches() -> None:
    """
    Drop every tenant's buffered-but-unflushed scans, e.g. after the
    connection died and there's no live channel left to ack/nack them
    through.

    Each scan's dedup key is cleared first, same as the write-failure path in
    _flush_batch: these scans were never acked, so RabbitMQ will redeliver
    them once this worker reconnects and resubscribes, and that redelivery
    must not be mistaken for a duplicate of a scan that, from this worker's
    perspective, was never actually written. Pending flush timers are not
    explicitly cancelled - they belong to the dying connection's ioloop and
    go away with it.
    """
    for tenant_id, batch in _batches.items():
        for scan in batch:
            _clear_dedup_key(tenant_id, scan.reader_id, scan.payload)
    _batches.clear()
    _flush_timers.clear()


def _bulk_write_transactions(tenant_id: str, batch: List[_BufferedScan]) -> None:
    """
    Write a tenant's whole batch into RFIDTransaction in one bulk_create(),
    inside the batch's tenant database.
    """
    client_org = _get_client_org(tenant_id)
    if client_org is None:
        # Deliberately not raised as an error: an unknown tenant_id isn't a
        # transient failure a retry could fix (run() only subscribes queues
        # for tenants that existed at startup), so this returns normally and
        # _flush_batch acks/drops the batch instead of requeueing it forever.
        logger.error(f"Unknown tenant {tenant_id}; dropping {len(batch)} scan(s)")
        return

    setup_tenant_database(client_org)

    with tenant_context(client_org.id):
        missing_readers = set()
        transactions = []
        for scan in batch:
            reader = _get_reader(tenant_id, scan.reader_id)
            if reader is None:
                missing_readers.add(scan.reader_id)

            # TODO(scanned_at precision): RFIDTransaction.scanned_at currently
            # has auto_now_add=True, so Django silently overwrites whatever we
            # pass here with "now" (i.e. processing time, not the actual MQTT
            # scan time carried in the message) - bulk_create() runs the same
            # auto_now_add logic as save(), so this applies here too. Passing
            # it through anyway so this already does the right thing once
            # that field is changed to a plain DateTimeField in a follow-up
            # migration.
            # Only the 'hex' fallback needs normalizing: that's rfid-middleware's
            # own bytes.hex() encoding of a non-UTF-8 payload, which is always
            # lowercase regardless of what the reader actually sent - an artifact
            # of our encoding choice, not the reader's. A normal 'utf-8' payload
            # (plain text, or a reader-sent ASCII hex string) is left exactly as
            # received; readers that already send uppercase hex (the common case)
            # keep matching Asset.rfid_epc_id/Vehicle.epc_id without any change.
            epc_id = scan.payload.upper() if scan.payload_encoding == "hex" else scan.payload
            transactions.append(RFIDTransaction(
                epc_id=epc_id,
                reader=reader,
                scanned_at=scan.scanned_at,
            ))

        if missing_readers:
            logger.warning(
                f"Reader(s) {sorted(missing_readers)} not found for tenant {tenant_id}; "
                f"storing {len(missing_readers)} transaction(s) without a reader link"
            )

        RFIDTransaction.objects.bulk_create(transactions)

    logger.info(f"Bulk-wrote {len(transactions)} scan(s) for tenant {tenant_id}")

    # Low-latency path: nudge Entry/Exit scans straight into matching instead
    # of waiting for the next process_gate_scans_for_tenant beat tick.
    # txn.reader is already the resolved Reader instance from _get_reader's
    # cache (bulk_create doesn't re-fetch/replace it), so this needs no extra
    # query to know each row's reader_type.
    gate_scan_ids = [
        str(txn.id) for txn in transactions
        if txn.reader is not None and txn.reader.reader_type in (ReaderType.ENTRY, ReaderType.EXIT)
    ]
    if gate_scan_ids:
        try:
            from apps.rfid.tasks import match_gate_scans_immediate
            match_gate_scans_immediate.apply_async(args=[gate_scan_ids, str(client_org.id)])
        except Exception:
            # Deliberately swallowed, not re-raised: the write above already
            # succeeded and this batch is about to be acked on that basis
            # (see "Acknowledgement and retries" above) - letting a broker
            # hiccup here propagate would make _flush_batch treat an already-
            # persisted batch as failed and requeue it, duplicate-writing
            # rows that don't need rewriting. Worst case if this dispatch is
            # lost: these rows just sit until the next
            # process_gate_scans_for_tenant sweep instead of matching
            # immediately - that sweep is what makes this safe to swallow.
            logger.exception(
                f"Error dispatching immediate gate-scan match for tenant {tenant_id} "
                f"({len(gate_scan_ids)} scan(s)); will be picked up by the periodic sweep instead"
            )

    # NOTE(payload_encoding): rfid-middleware tags each scan with a
    # payload_encoding ('utf-8' or 'hex') to survive non-UTF-8 reader
    # payloads. It's used above to uppercase only the 'hex' fallback case
    # (see the comment at the epc_id assignment), but the tag itself still
    # isn't persisted as its own column on RFIDTransaction - there's no
    # record after the fact of which encoding produced a given row's epc_id.


def _handle_heartbeat(tenant_id: str, reader_id: str, scanned_at: Optional[datetime]) -> None:
    """
    Record a reader heartbeat by updating Reader.last_seen directly (a plain
    UPDATE, no fetch) instead of writing an RFIDTransaction - a heartbeat
    carries no tag, so there's nothing to match/process downstream.

    Uses scanned_at (the ingestion time rfid-middleware attached) when present
    so last_seen reflects when the reader actually sent the heartbeat rather
    than when this consumer got around to processing it.
    """
    client_org = _get_client_org(tenant_id)
    if client_org is None:
        logger.warning(f"Unknown tenant {tenant_id}; dropping heartbeat for reader {reader_id}")
        return

    setup_tenant_database(client_org)
    with tenant_context(client_org.id):
        updated = Reader.objects.filter(device_id=reader_id).update(
            last_seen=scanned_at or timezone.now()
        )

    if not updated:
        logger.warning(f"Reader {reader_id} not found for tenant {tenant_id}; heartbeat dropped")


def _on_message(channel, method, properties, body: bytes) -> None:
    try:
        message = msgpack.unpackb(body, raw=False)
        # Single-letter keys (t/r/p/pe/st) match rfid-middleware's
        # app.py::handle_rfid_event, which packs the same short mapping to
        # keep the wire payload minimal - both sides must agree on this.
        tenant_id = message["t"]
        reader_id = message["r"]
        payload = message["p"]
        payload_encoding = message.get("pe", "utf-8")
        scanned_at = _parse_scanned_at(message.get("st"))
        # Some readers terminate every payload with "\r" / "\r\n" (or pad it
        # with spaces). Left in, that never equals Asset.rfid_epc_id, so the
        # scan silently resolves to no entity and is dropped without a
        # MovementSession row. Stripped before the heartbeat check and the
        # dedup key so "LIVE\r" and "TAG\r" behave exactly like "LIVE" and "TAG".
        payload = payload.strip()
    except Exception:
        logger.exception(f"Error parsing scan message from queue {method.routing_key}")
        # Malformed message (bad JSON, missing field, ...): not transient, so
        # drop it rather than requeue something that will just fail again.
        channel.basic_ack(delivery_tag=method.delivery_tag)
        return

    if payload == HEARTBEAT_PAYLOAD:
        # Bypasses dedup/batching entirely: those exist to protect the
        # RFIDTransaction write path, which a heartbeat never enters. A failed
        # update isn't retried - the reader sends another heartbeat shortly
        # anyway - so this is acked either way.
        try:
            _handle_heartbeat(tenant_id, reader_id, scanned_at)
        except Exception:
            logger.exception(f"Error handling heartbeat for tenant {tenant_id}, reader {reader_id}")
        channel.basic_ack(delivery_tag=method.delivery_tag)
        return

    window = _get_dedup_window(tenant_id, reader_id)
    if _is_duplicate(tenant_id, reader_id, payload, window):
        logger.info(f"Duplicate scan for tenant {tenant_id}, reader {reader_id}; skipping")
        channel.basic_ack(delivery_tag=method.delivery_tag)
        return

    try:
        # Buffered for a batched bulk_create() - acked once its batch is
        # flushed (see _flush_batch), not here.
        _buffer_scan(channel, tenant_id, _BufferedScan(
            delivery_tag=method.delivery_tag,
            reader_id=reader_id,
            payload=payload,
            payload_encoding=payload_encoding,
            scanned_at=scanned_at,
        ))
    except Exception:
        logger.exception(f"Error buffering scan for tenant {tenant_id}, reader {reader_id}; requeueing")
        # Not persisted yet (buffering happens before any DB write), so this
        # must not be acked - and its dedup key (already set above) must be
        # cleared before requeueing, or the redelivery will just look like a
        # duplicate of itself and get dropped without ever being written.
        _clear_dedup_key(tenant_id, reader_id, payload)
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)


def _connect() -> pika.BlockingConnection:
    credentials = pika.PlainCredentials(settings.RABBITMQ_USERNAME, settings.RABBITMQ_PASSWORD)
    parameters = pika.ConnectionParameters(
        host=settings.RABBITMQ_HOST,
        port=settings.RABBITMQ_PORT,
        virtual_host=settings.RABBITMQ_VHOST,
        credentials=credentials,
        heartbeat=60,
        blocked_connection_timeout=300,
    )
    return pika.BlockingConnection(parameters)


def run() -> None:
    """
    Entry point for the RFID scan consumer. Declares/binds one queue per
    active tenant and consumes from all of them on a single connection,
    reconnecting automatically (see _discard_pending_batches() and the
    "Known limitations" note above) if that connection drops.

    TODO(dynamic tenants): tenants provisioned after this process starts
    won't get a consumer until the worker is restarted - there's no live
    re-scan of ClientOrganization yet. Acceptable for now given how
    infrequently tenants are provisioned; revisit alongside horizontal
    worker scaling.
    """
    tenant_ids = list(ClientOrganization.objects.filter(is_active=True).values_list("id", flat=True))
    if not tenant_ids:
        logger.warning("No active tenants found; consumer has nothing to consume yet")

    reconnect_delay = settings.RFID_WORKER_RECONNECT_DELAY_SECONDS

    while True:
        connection = _connect()

        # One channel PER TENANT, not one shared channel - AMQP delivery tags
        # are scoped per channel, so a shared channel would make _flush_batch's
        # bulk ack (basic_ack(..., multiple=True)) unsafe: "ack everything up
        # to this tag" on a channel carrying several tenants' interleaved tags
        # could sweep up another tenant's still-unpersisted messages along with
        # it. With one channel per tenant, every tag that channel has ever seen
        # belongs to that tenant alone, so bulk-acking up to a batch's highest
        # tag only ever acks that batch. All channels still share one
        # underlying connection - process_data_events() below services every
        # channel's consumer callback, not just one, so this is still a single
        # event loop, not N of them.
        channels = {}
        for tenant_id in tenant_ids:
            channel = connection.channel()
            channel.exchange_declare(exchange=EXCHANGE, exchange_type=EXCHANGE_TYPE, durable=True)
            queue_name = f"rfid_scans.{tenant_id}"
            channel.queue_declare(queue=queue_name, durable=True)
            channel.queue_bind(exchange=EXCHANGE, queue=queue_name, routing_key=queue_name)
            channel.basic_consume(queue=queue_name, on_message_callback=_on_message)
            channels[tenant_id] = channel
            logger.info(f"Consuming from {queue_name}")

        logger.info(f"RFID scan consumer started, watching {len(tenant_ids)} tenant queue(s)")
        try:
            while True:
                connection.process_data_events(time_limit=None)
        except KeyboardInterrupt:
            for tenant_channel in channels.values():
                tenant_channel.stop_consuming()
            # Flush whatever's still buffered rather than leaving it unacked
            # (and the scans it holds un-persisted) until the next restart.
            try:
                for tenant_id in list(_batches.keys()):
                    _flush_batch(channels[tenant_id], tenant_id)
            except Exception:
                logger.exception("Error flushing pending batches during shutdown")
            connection.close()
            return
        except pika.exceptions.AMQPConnectionError as exc:
            # Covers a missed heartbeat (AMQPHeartbeatTimeout/StreamLostError)
            # as well as a broker-initiated close - both leave this process
            # with a dead connection/channel, so there's nothing left to
            # ack/nack pending scans through. Discard (not flush - the
            # channel is dead) and let RabbitMQ redeliver them once this
            # worker resubscribes on the next loop iteration.
            logger.warning(f"RabbitMQ connection lost ({exc}); reconnecting in {reconnect_delay}s")
            _discard_pending_batches()
            try:
                connection.close()
            except Exception:
                pass  # already closed/broken - nothing more to do
            time.sleep(reconnect_delay)
