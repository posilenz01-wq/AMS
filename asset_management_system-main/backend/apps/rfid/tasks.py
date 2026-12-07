"""
Celery tasks for RFID transaction processing.
"""

import logging
from datetime import datetime, timedelta

from celery import shared_task, group
from django.conf import settings
from django.utils import timezone
from django.db import transaction
from django.core.cache import cache

from apps.company.models import Company
from .models import RFIDTransaction, ReaderType

logger = logging.getLogger(__name__)


# =====================================================
# PER-TENANT TASK (RUNS IN PARALLEL)
# =====================================================
@shared_task(
    name="rfid.cleanup_warehouse_transactions_for_tenant",
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def cleanup_warehouse_rfid_transactions_for_tenant(self, client_org_id, cutoff_iso):
    """
    Deletes RFIDTransaction rows sourced from WAREHOUSE-type readers that are
    older than `cutoff_iso`, for a single tenant. Entry/exit reader transactions
    are left untouched since they aren't matched by the reader_type filter.
    """
    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database

    cutoff = datetime.fromisoformat(cutoff_iso)
    client_org = ClientOrganization.objects.get(id=client_org_id)
    setup_tenant_database(client_org)

    batch_size = getattr(settings, "RFID_WAREHOUSE_CLEANUP_BATCH_SIZE", 5000)
    deleted_total = 0

    with tenant_context(client_org.id):
        while True:
            batch_ids = list(
                RFIDTransaction.objects.filter(
                    reader__reader_type=ReaderType.WAREHOUSE,
                    scanned_at__lt=cutoff,
                )
                .order_by("scanned_at")
                .values_list("id", flat=True)[:batch_size]
            )
            if not batch_ids:
                break

            deleted_count, _ = RFIDTransaction.objects.filter(id__in=batch_ids).delete()
            deleted_total += deleted_count

            logger.info(
                f"Tenant {client_org.name} ({client_org.id}): deleted {deleted_count} "
                f"warehouse RFIDTransaction rows older than {cutoff.isoformat()}",
                extra={
                    "task": "cleanup_warehouse_rfid_transactions_for_tenant",
                    "tenant_id": str(client_org.id),
                    "tenant_name": client_org.name,
                    "deleted_count": deleted_count,
                    "cutoff": cutoff.isoformat(),
                },
            )

    logger.info(
        f"Tenant {client_org.name} ({client_org.id}): warehouse RFIDTransaction "
        f"cleanup finished, deleted_total={deleted_total}",
        extra={
            "task": "cleanup_warehouse_rfid_transactions_for_tenant",
            "tenant_id": str(client_org.id),
            "tenant_name": client_org.name,
            "deleted_total": deleted_total,
        },
    )

    return {"tenant_id": str(client_org.id), "deleted_total": deleted_total}


# =====================================================
# PARENT TASK (DISPATCHES PARALLEL TENANT JOBS)
# =====================================================
@shared_task(name="rfid.cleanup_warehouse_transactions_daily")
def cleanup_warehouse_rfid_transactions_daily():
    """
    Scheduled task (run daily via celery beat) that purges old RFIDTransaction
    rows coming from WAREHOUSE-type readers, dispatched as a parallel celery
    group across all active tenants so one tenant's data volume never delays
    another's cleanup.
    """
    from apps.multi_tenancy.models import ClientOrganization

    retention_days = getattr(settings, "RFID_WAREHOUSE_TRANSACTION_RETENTION_DAYS", 7)
    cutoff = timezone.now() - timedelta(days=retention_days)

    tenant_ids = list(
        ClientOrganization.objects.filter(is_active=True).values_list("id", flat=True)
    )

    tenant_jobs = group(
        cleanup_warehouse_rfid_transactions_for_tenant.s(tenant_id, cutoff.isoformat())
        for tenant_id in tenant_ids
    )
    async_result = tenant_jobs.apply_async()

    logger.info(
        f"Dispatched warehouse RFIDTransaction cleanup for {len(tenant_ids)} tenants "
        f"(group_id={async_result.id}, cutoff={cutoff.isoformat()}, "
        f"retention_days={retention_days})",
        extra={
            "task": "cleanup_warehouse_rfid_transactions_daily",
            "tenant_count": len(tenant_ids),
            "group_id": async_result.id,
            "cutoff": cutoff.isoformat(),
            "retention_days": retention_days,
        },
    )

    return {
        "tenants_dispatched": len(tenant_ids),
        "group_id": async_result.id,
        "cutoff": cutoff.isoformat(),
    }


# =====================================================
# PER-TENANT TASK (RUNS IN PARALLEL)
# =====================================================
@shared_task(
    name="rfid.process_warehouse_scans_for_tenant",
    bind=True,
    soft_time_limit=210,
    time_limit=240,
)
def process_warehouse_scans_for_tenant(self, client_org_id):
    """
    Reads WAREHOUSE-reader RFIDTransaction rows for a single tenant and syncs
    Asset.last_scanned_at/last_scanned_location from them.

    Update threshold: per spec (v0.3, "Fixed Readers for Warehouse"), a
    WAREHOUSE reader is doing continuous static verification of a stationary
    tag, so the Asset row is only touched once per Reader.threshold_time
    window (seconds, user-configured per reader - see apps/rfid/models.py)
    unless the resolved location actually changed - not on every 5-minute
    tick. This is a per-reader parameter, not a single value shared tenant-
    wide, and it applies only here: Entry/Exit scans (GateScanMatchingService)
    have no equivalent suppression, since every check-in/check-out there is
    itself a meaningful state transition.

    Deliberately not autoretry_for: this task holds a per-tenant lock for its
    whole run, so a Celery-level retry would immediately collide with its own
    still-held lock and just skip until the lock's TTL expires. Each batch is
    claimed (last_processed_at stamped) before the slower matching/write work
    runs, so a mid-run failure only drops that one batch's signal - the next
    unprocessed batch (this run or the next tick) picks up from there without
    needing a retry.

    Bounded runtime: readers stream continuously, so "loop until nothing is
    left unprocessed" can never be trusted to terminate on its own - if scans
    keep arriving faster than a batch can be claimed and written, last_
    processed_at IS NULL never runs out and the while loop below would run
    forever. RFID_WAREHOUSE_SCAN_MAX_RUNTIME_SECONDS caps how long this task
    keeps draining backlog before it deliberately stops and defers the rest
    to the next tick (the per-tenant lock guarantees that pickup is safe, not
    a double-process). soft_time_limit/time_limit are a hard Celery-enforced
    backstop below the 5-minute beat cadence, in case that cooperative check
    is ever bypassed (e.g. a single slow query) - without this, a stuck run
    would otherwise inherit the global 900s/1200s defaults (settings/base.py)
    and could sit there long enough to block a worker's graceful shutdown
    during a deploy.
    """
    import time
    from celery.exceptions import SoftTimeLimitExceeded
    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.assets.models import Asset

    client_org = ClientOrganization.objects.get(id=client_org_id)
    setup_tenant_database(client_org)

    lock_key = f"rfid:warehouse-scan-lock:{client_org.id}"
    lock_ttl = getattr(settings, "RFID_WAREHOUSE_SCAN_LOCK_TTL_SECONDS", 270)
    if not cache.add(lock_key, 1, timeout=lock_ttl):
        logger.info(
            f"Tenant {client_org.name} ({client_org.id}): previous warehouse scan "
            f"run still in flight, skipping this tick",
            extra={
                "task": "process_warehouse_scans_for_tenant",
                "tenant_id": str(client_org.id),
                "tenant_name": client_org.name,
            },
        )
        return {"tenant_id": str(client_org.id), "skipped": True}

    batch_size = getattr(settings, "RFID_WAREHOUSE_SCAN_BATCH_SIZE", 2000)
    max_runtime_seconds = getattr(settings, "RFID_WAREHOUSE_SCAN_MAX_RUNTIME_SECONDS", 180)
    loop_started_at = time.monotonic()
    scanned_total = 0
    updated_total = 0
    backlog_remaining = False

    try:
        with tenant_context(client_org.id):
            while True:
                if time.monotonic() - loop_started_at >= max_runtime_seconds:
                    backlog_remaining = True
                    logger.warning(
                        f"Tenant {client_org.name} ({client_org.id}): warehouse scan "
                        f"sync hit its {max_runtime_seconds}s runtime budget with backlog "
                        f"still remaining - deferring the rest to the next tick",
                        extra={
                            "task": "process_warehouse_scans_for_tenant",
                            "tenant_id": str(client_org.id),
                            "tenant_name": client_org.name,
                            "scanned_total": scanned_total,
                        },
                    )
                    break

                now = timezone.now()
                claim_ids = list(
                    RFIDTransaction.objects.filter(
                        reader__reader_type=ReaderType.WAREHOUSE,
                        last_processed_at__isnull=True,
                    )
                    .order_by("scanned_at")
                    .values_list("id", flat=True)[:batch_size]
                )
                if not claim_ids:
                    break

                # Claim before slower work so a failure below never leaves a
                # batch double-processed - only, at worst, unprocessed.
                RFIDTransaction.objects.filter(id__in=claim_ids).update(last_processed_at=now)
                scanned_total += len(claim_ids)

                # One reader can produce many rows per asset within a single
                # 5-minute window - collapse to the latest row per EPC at the
                # DB level (Postgres DISTINCT ON) instead of grouping
                # thousands of raw rows in Python.
                latest_rows = (
                    RFIDTransaction.objects.filter(id__in=claim_ids)
                    .exclude(epc_id__isnull=True)
                    .exclude(epc_id="")
                    .order_by("epc_id", "-scanned_at")
                    .distinct("epc_id")
                    .values(
                        "epc_id",
                        "scanned_at",
                        # NOTE: Reader.location_mapping is deprecated - it was
                        # carved out for floor-plan integration only, Reader
                        # Master never exposes it for editing (see the comment
                        # on ReaderSerializer, apps/rfid/serializers.py:27-29),
                        # so it's effectively always null for warehouse
                        # readers in practice. Use the reader's ordinary
                        # Location Master relation instead.
                        "reader__location_id",
                        # Per-reader threshold (Reader.threshold_time, seconds,
                        # user-configured) instead of one global window shared
                        # by every warehouse reader on the tenant - see the
                        # spec note in the docstring above.
                        "reader__threshold_time",
                    )
                )
                latest_by_epc = {row["epc_id"]: row for row in latest_rows}
                if not latest_by_epc:
                    continue

                assets = Asset.objects.filter(rfid_epc_id__in=latest_by_epc.keys()).only(
                    "id", "rfid_epc_id", "last_scanned_at", "last_scanned_location_id"
                )

                to_update = []
                for asset in assets:
                    row = latest_by_epc[asset.rfid_epc_id]
                    resolved_location_id = row["reader__location_id"]
                    if resolved_location_id is None:
                        continue
                    scanned_at = row["scanned_at"]

                    location_changed = resolved_location_id != asset.last_scanned_location_id
                    threshold_elapsed = (
                        asset.last_scanned_at is None
                        or (scanned_at - asset.last_scanned_at) >= timedelta(seconds=row["reader__threshold_time"])
                    )
                    if not (threshold_elapsed or location_changed):
                        continue

                    asset.last_scanned_at = scanned_at
                    asset.last_scanned_location_id = resolved_location_id
                    asset.updated_at = now
                    to_update.append(asset)

                if to_update:
                    # bulk_update() skips pre_save/post_save signals, so this
                    # never creates an assets_asset_changehistory row - the
                    # same trade-off apps/bulk_uploads/tasks.py already relies
                    # on for bulk Asset writes. No history at all for this
                    # pipeline, by design, regardless of whether the location
                    # changed or it's just the timestamp refreshing. auto_now
                    # on updated_at doesn't fire via bulk_update() either,
                    # hence stamping it above.
                    Asset.objects.bulk_update(
                        to_update,
                        fields=["last_scanned_at", "last_scanned_location", "updated_at"],
                        batch_size=batch_size,
                    )
                    updated_total += len(to_update)

                logger.info(
                    f"Tenant {client_org.name} ({client_org.id}): processed batch of "
                    f"{len(claim_ids)} warehouse transactions, {len(latest_by_epc)} distinct "
                    f"EPCs, {len(to_update)} assets updated",
                    extra={
                        "task": "process_warehouse_scans_for_tenant",
                        "tenant_id": str(client_org.id),
                        "tenant_name": client_org.name,
                        "batch_claimed": len(claim_ids),
                        "distinct_epcs": len(latest_by_epc),
                        "assets_updated": len(to_update),
                    },
                )
    except SoftTimeLimitExceeded:
        # The cooperative max_runtime_seconds check above should always win
        # first - this only fires if a single query/operation ran long
        # enough to blow through the whole budget in one uninterrupted step.
        # Re-raised (rather than swallowed) so it surfaces as a failed task -
        # a real signal that this tenant's backlog is growing faster than
        # one run can drain, worth alerting on rather than hiding.
        backlog_remaining = True
        logger.warning(
            f"Tenant {client_org.name} ({client_org.id}): warehouse scan sync hit its "
            f"Celery soft time limit before the internal runtime budget could stop it "
            f"cleanly",
            extra={
                "task": "process_warehouse_scans_for_tenant",
                "tenant_id": str(client_org.id),
                "tenant_name": client_org.name,
                "scanned_total": scanned_total,
            },
        )
        raise
    finally:
        cache.delete(lock_key)

    logger.info(
        f"Tenant {client_org.name} ({client_org.id}): warehouse scan sync finished, "
        f"scanned_total={scanned_total}, updated_total={updated_total}, "
        f"backlog_remaining={backlog_remaining}",
        extra={
            "task": "process_warehouse_scans_for_tenant",
            "tenant_id": str(client_org.id),
            "tenant_name": client_org.name,
            "scanned_total": scanned_total,
            "updated_total": updated_total,
            "backlog_remaining": backlog_remaining,
        },
    )

    return {
        "tenant_id": str(client_org.id),
        "scanned_total": scanned_total,
        "updated_total": updated_total,
        "backlog_remaining": backlog_remaining,
    }


# =====================================================
# PARENT TASK (DISPATCHES PARALLEL TENANT JOBS)
# =====================================================
@shared_task(name="rfid.process_warehouse_scans")
def process_warehouse_scans():
    """
    Scheduled task (run every 5 minutes via celery beat) that syncs
    Asset.last_scanned_at/last_scanned_location from WAREHOUSE-reader RFID
    scans, dispatched as a parallel celery group across all active tenants so
    one tenant's scan volume never delays another's.
    """
    from apps.multi_tenancy.models import ClientOrganization

    tenant_ids = list(
        ClientOrganization.objects.filter(is_active=True).values_list("id", flat=True)
    )

    tenant_jobs = group(
        process_warehouse_scans_for_tenant.s(tenant_id) for tenant_id in tenant_ids
    )
    async_result = tenant_jobs.apply_async()

    logger.info(
        f"Dispatched warehouse scan sync for {len(tenant_ids)} tenants "
        f"(group_id={async_result.id})",
        extra={
            "task": "process_warehouse_scans",
            "tenant_count": len(tenant_ids),
            "group_id": async_result.id,
        },
    )

    return {
        "tenants_dispatched": len(tenant_ids),
        "group_id": async_result.id,
    }


# =====================================================
# LOW-LATENCY TASK (FIRED IMMEDIATELY AT INGESTION, NOT ON A SCHEDULE)
# =====================================================
@shared_task(
    name="rfid.match_gate_scans_immediate",
    bind=True,
    soft_time_limit=20,
    time_limit=30,
)
def match_gate_scans_immediate(self, rfid_transaction_ids, client_org_id):
    """
    Matches a specific, already-known list of Entry/Exit RFIDTransaction ids
    against open transfer/activity requests, right now - dispatched directly
    from apps/rfid/middleware/async_worker.py the moment those rows are
    written, instead of waiting for process_gate_scans_for_tenant's next beat
    tick. This is the primary path for gate-scan latency; the sweep below
    exists to catch anything this dispatch drops (broker hiccup, worker
    crash between dispatch and execution, etc.), not the other way around.

    No per-tenant lock here, unlike the sweep - this only ever touches the
    specific ids it was handed, so there's nothing a lock would protect
    against two of these firing concurrently for the same tenant. What it
    does race against is the sweep below, which has no coordination with
    this task at all and claims from the same pool (any unprocessed
    Entry/Exit row) - see the select_for_update(skip_locked=True) below for
    why a plain "SELECT unclaimed ids, then UPDATE by id" (the pattern
    process_warehouse_scans_for_tenant safely uses, but only because nothing
    else ever claims WAREHOUSE rows concurrently with it) is NOT safe here:
    two claimers could both SELECT the same id before either UPDATEs it.
    """
    from django.db import transaction
    from apps.multi_tenancy.tenant_context import get_current_tenant_db_alias, tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.rfid.services import GateMatchOutcome, GateScanMatchingService

    client_org = ClientOrganization.objects.get(id=client_org_id)
    setup_tenant_database(client_org)

    outcome_counts = {outcome.value: 0 for outcome in GateMatchOutcome}
    with tenant_context(client_org.id):
        now = timezone.now()
        # select_for_update(skip_locked=True) makes the claim itself atomic:
        # a row already locked by a concurrent claimer (the sweep, or another
        # overlapping immediate dispatch) is silently excluded from this
        # query's results rather than raced over - so claim_ids here can
        # never overlap with what any other concurrent claimer walks away
        # with. The UPDATE happens inside the same transaction, before the
        # lock is released, so no window exists for a third claimer either.
        with transaction.atomic(using=get_current_tenant_db_alias()):
            claim_ids = [
                row.id for row in RFIDTransaction.objects.select_for_update(skip_locked=True).filter(
                    id__in=rfid_transaction_ids, last_processed_at__isnull=True
                )
            ]
            if claim_ids:
                RFIDTransaction.objects.filter(id__in=claim_ids).update(last_processed_at=now)

        if not claim_ids:
            return {"tenant_id": str(client_org.id), "claimed": 0, "outcome_counts": outcome_counts}

        rows = list(
            RFIDTransaction.objects.filter(id__in=claim_ids)
            .select_related("reader", "reader__location")
            .order_by("scanned_at")
        )
        outcome_counts = GateScanMatchingService.match_batch(rows)

    logger.info(
        f"Tenant {client_org.name} ({client_org.id}): immediate gate scan match, "
        f"claimed={len(claim_ids)}, outcomes={outcome_counts}",
        extra={
            "task": "match_gate_scans_immediate",
            "tenant_id": str(client_org.id),
            "tenant_name": client_org.name,
            "claimed": len(claim_ids),
            "outcome_counts": outcome_counts,
        },
    )
    return {"tenant_id": str(client_org.id), "claimed": len(claim_ids), "outcome_counts": outcome_counts}


# =====================================================
# PER-TENANT TASK (RUNS IN PARALLEL) - SAFETY NET, NOT THE PRIMARY PATH
# =====================================================
@shared_task(
    name="rfid.process_gate_scans_for_tenant",
    bind=True,
    soft_time_limit=210,
    time_limit=240,
)
def process_gate_scans_for_tenant(self, client_org_id):
    """
    Reads ENTRY/EXIT-reader RFIDTransaction rows for a single tenant and
    matches each one against open transfer/activity requests via
    GateScanMatchingService.

    This is a safety net, not the primary path - match_gate_scans_immediate
    above is dispatched straight from ingestion for low latency, and under
    normal operation claims everything before this sweep ever runs. This
    only finds work when that immediate dispatch was lost (a broker hiccup
    swallowed in async_worker.py, a worker crash between dispatch and
    execution, etc.) or silently never happened for some other reason -
    without this, a lost dispatch would leave that scan unmatched forever.

    Same claim-before-work, per-tenant-lock, bounded-runtime-loop shape as
    process_warehouse_scans_for_tenant above - see that task's docstring for
    why each of those exists. The one deliberate difference: rows are NOT
    collapsed to "latest per EPC". Gate events are discrete and order-
    sensitive (an EXIT then an ENTRY for the same EPC within one claimed
    batch must both apply, in scanned_at order, or the EXIT leg is silently
    dropped and CHECKED_OUT never happens) - the warehouse task's continuous-
    presence pings have no such ordering requirement, which is why it can
    take a shortcut this task can't.

    A second deliberate difference: the claim step uses
    select_for_update(skip_locked=True) rather than process_warehouse_scans_
    for_tenant's plain "SELECT unclaimed ids, then UPDATE by id". The
    warehouse task's lock alone is enough to make that pattern safe, because
    nothing else ever claims WAREHOUSE rows concurrently with it. This task's
    lock only serializes it against itself - it does nothing to stop this
    sweep from racing match_gate_scans_immediate, which has no lock and
    claims from the same pool. See that task's docstring for what a plain
    SELECT-then-UPDATE claim would let slip through.
    """
    import time
    from celery.exceptions import SoftTimeLimitExceeded
    from django.db import transaction
    from apps.multi_tenancy.tenant_context import get_current_tenant_db_alias, tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.rfid.services import GateMatchOutcome, GateScanMatchingService

    client_org = ClientOrganization.objects.get(id=client_org_id)
    setup_tenant_database(client_org)

    lock_key = f"rfid:gate-scan-lock:{client_org.id}"
    lock_ttl = getattr(settings, "RFID_GATE_SCAN_LOCK_TTL_SECONDS", 270)
    if not cache.add(lock_key, 1, timeout=lock_ttl):
        logger.info(
            f"Tenant {client_org.name} ({client_org.id}): previous gate scan "
            f"match run still in flight, skipping this tick",
            extra={
                "task": "process_gate_scans_for_tenant",
                "tenant_id": str(client_org.id),
                "tenant_name": client_org.name,
            },
        )
        return {"tenant_id": str(client_org.id), "skipped": True}

    batch_size = getattr(settings, "RFID_GATE_SCAN_BATCH_SIZE", 200)
    max_runtime_seconds = getattr(settings, "RFID_GATE_SCAN_MAX_RUNTIME_SECONDS", 180)
    loop_started_at = time.monotonic()
    outcome_counts = {outcome.value: 0 for outcome in GateMatchOutcome}
    scanned_total = 0
    backlog_remaining = False

    try:
        with tenant_context(client_org.id):
            while True:
                if time.monotonic() - loop_started_at >= max_runtime_seconds:
                    backlog_remaining = True
                    logger.warning(
                        f"Tenant {client_org.name} ({client_org.id}): gate scan "
                        f"matching hit its {max_runtime_seconds}s runtime budget with "
                        f"backlog still remaining - deferring the rest to the next tick",
                        extra={
                            "task": "process_gate_scans_for_tenant",
                            "tenant_id": str(client_org.id),
                            "tenant_name": client_org.name,
                            "scanned_total": scanned_total,
                        },
                    )
                    break

                now = timezone.now()
                # select_for_update(skip_locked=True): see the docstring above
                # - a plain SELECT-then-UPDATE-by-id here would race
                # match_gate_scans_immediate over the same rows. A row that
                # task has already locked is silently excluded from this
                # query rather than claimed twice.
                with transaction.atomic(using=get_current_tenant_db_alias()):
                    claim_ids = [
                        row.id for row in RFIDTransaction.objects.select_for_update(skip_locked=True).filter(
                            reader__reader_type__in=[ReaderType.ENTRY, ReaderType.EXIT],
                            last_processed_at__isnull=True,
                        ).order_by("scanned_at")[:batch_size]
                    ]
                    if not claim_ids:
                        break
                    RFIDTransaction.objects.filter(id__in=claim_ids).update(last_processed_at=now)

                scanned_total += len(claim_ids)

                claimed_rows = list(
                    RFIDTransaction.objects.filter(id__in=claim_ids)
                    .select_related("reader", "reader__location")
                    .order_by("scanned_at")
                )
                batch_outcomes = GateScanMatchingService.match_batch(claimed_rows)
                for key, count in batch_outcomes.items():
                    outcome_counts[key] += count

                logger.info(
                    f"Tenant {client_org.name} ({client_org.id}): processed batch of "
                    f"{len(claim_ids)} gate transactions, outcomes={outcome_counts}",
                    extra={
                        "task": "process_gate_scans_for_tenant",
                        "tenant_id": str(client_org.id),
                        "tenant_name": client_org.name,
                        "batch_claimed": len(claim_ids),
                        "outcome_counts": outcome_counts,
                    },
                )
    except SoftTimeLimitExceeded:
        # Same reasoning as process_warehouse_scans_for_tenant: the
        # cooperative max_runtime_seconds check above should always win
        # first - re-raised rather than swallowed so a stuck run surfaces as
        # a failed task worth alerting on.
        backlog_remaining = True
        logger.warning(
            f"Tenant {client_org.name} ({client_org.id}): gate scan matching hit its "
            f"Celery soft time limit before the internal runtime budget could stop it "
            f"cleanly",
            extra={
                "task": "process_gate_scans_for_tenant",
                "tenant_id": str(client_org.id),
                "tenant_name": client_org.name,
                "scanned_total": scanned_total,
            },
        )
        raise
    finally:
        cache.delete(lock_key)

    logger.info(
        f"Tenant {client_org.name} ({client_org.id}): gate scan matching finished, "
        f"scanned_total={scanned_total}, outcomes={outcome_counts}, "
        f"backlog_remaining={backlog_remaining}",
        extra={
            "task": "process_gate_scans_for_tenant",
            "tenant_id": str(client_org.id),
            "tenant_name": client_org.name,
            "scanned_total": scanned_total,
            "outcome_counts": outcome_counts,
            "backlog_remaining": backlog_remaining,
        },
    )

    return {
        "tenant_id": str(client_org.id),
        "scanned_total": scanned_total,
        "outcome_counts": outcome_counts,
        "backlog_remaining": backlog_remaining,
    }


# =====================================================
# PARENT TASK (DISPATCHES PARALLEL TENANT JOBS)
# =====================================================
@shared_task(name="rfid.process_gate_scans")
def process_gate_scans():
    """
    Scheduled task (run every minute via celery beat) that matches ENTRY/EXIT
    RFID gate scans against open transfer/activity requests, dispatched as a
    parallel celery group across all active tenants so one tenant's scan
    volume never delays another's.
    """
    from apps.multi_tenancy.models import ClientOrganization

    tenant_ids = list(
        ClientOrganization.objects.filter(is_active=True).values_list("id", flat=True)
    )

    tenant_jobs = group(
        process_gate_scans_for_tenant.s(tenant_id) for tenant_id in tenant_ids
    )
    async_result = tenant_jobs.apply_async()

    logger.info(
        f"Dispatched gate scan matching for {len(tenant_ids)} tenants "
        f"(group_id={async_result.id})",
        extra={
            "task": "process_gate_scans",
            "tenant_count": len(tenant_ids),
            "group_id": async_result.id,
        },
    )

    return {
        "tenants_dispatched": len(tenant_ids),
        "group_id": async_result.id,
    }