"""
Matches Entry/Exit RFID gate scans against open Asset Transfer / Activity
requests, in BATCHES rather than one RFIDTransaction row at a time,
recording MovementSession rows and advancing transfer status as needed.

Replaces the original one-row-at-a-time implementation, which cost 4-11 SQL
queries PER ROW (entity resolution, open-request lookup, a locked re-fetch,
the write itself) - at a several-hundred-row claimed batch that's thousands
of queries, the dominant cost in the whole gate-scan pipeline. This version
does the same matching logic, but with a small, FIXED number of set-based
queries per batch (~13-15) regardless of how many rows are in it: entity
resolution, transfer/activity lookups, and MovementSession writes are all
done with bulk `id__in=(...)` queries, and the matching decision itself
happens in Python against in-memory dicts built from those bulk fetches.

See apps/rfid/tasks.py's process_gate_scans_for_tenant / match_gate_scans_
immediate for the callers that claim RFIDTransaction rows and hand a whole
batch to match_batch() at once.
"""
import logging
from collections import defaultdict
from enum import Enum

from django.contrib.contenttypes.models import ContentType
from django.db.models import Count

from apps.assets.models import Asset
from apps.assets.transfers.models import AssetTransferRequest, AssetTransferRequestDetail, TransferStatus
from apps.assets.transfers.models import TrackingType as TransferTrackingType
from apps.master.services import LocationService
from apps.rfid.models import MovementSession, MovementStatus, MovementTracking, ReaderType, Vehicle
from apps.schedule.models import Activity, ActivityStatus
from apps.schedule.models import TrackingType as ScheduleTrackingType

logger = logging.getLogger(__name__)


class GateMatchOutcome(str, Enum):
    """
    What match_batch() decided for one scan. MATCHED is the only outcome
    that advances a transfer's status; the other three all mean "not
    authorized" but differ in whether/how a MovementSession audit row gets
    written - see _unmatched_session()'s docstring and match_batch()'s
    NO_ENTITY handling for the difference.
    """

    MATCHED = "matched"
    NO_ENTITY = "no_entity"
    NO_OPEN_REQUEST = "no_open_request"
    LOCATION_MISMATCH = "location_mismatch"


class GateScanMatchingService:
    """
    Matches a whole claimed batch of Entry/Exit RFIDTransaction rows at
    once. Callers must stamp last_processed_at on every row in the batch
    BEFORE calling match_batch() (claim-before-work) - this service only
    decides what each scan matched and writes the results, it never claims
    work itself.
    """

    @staticmethod
    def match_batch(rfid_transactions):
        """
        Entry point: matches a whole batch at once - resolves every scan's
        EPC, looks up open transfer/activity claims, decides matched vs
        unmatched per scan, writes all the resulting MovementSession rows,
        and persists any transfer status changes. See the module docstring
        for why this is batched rather than done one row at a time.

        rfid_transactions: an iterable of already-claimed RFIDTransaction
        rows, with `reader` and `reader.location` already select_related -
        the caller already fetches them that way as part of its own claim
        step, so this never re-fetches them.

        Returns {GateMatchOutcome.value: count} totals across the batch.
        """
        outcome_counts = {outcome.value: 0 for outcome in GateMatchOutcome}

        resolved, no_entity_count = GateScanMatchingService._resolve_batch(rfid_transactions)
        outcome_counts[GateMatchOutcome.NO_ENTITY.value] += no_entity_count
        if not resolved:
            return outcome_counts

        asset_ids = {entity.id for _, entity, is_vehicle in resolved if not is_vehicle}
        vehicle_ids = {entity.id for _, entity, is_vehicle in resolved if is_vehicle}

        asset_transfer_claims, vehicle_transfer_claims = GateScanMatchingService._bulk_find_transfer_claims(
            asset_ids, vehicle_ids
        )
        unclaimed_asset_ids = asset_ids - asset_transfer_claims.keys()
        unclaimed_vehicle_ids = vehicle_ids - vehicle_transfer_claims.keys()
        asset_activity_claims, vehicle_activity_claims = GateScanMatchingService._bulk_find_activity_claims(
            unclaimed_asset_ids, unclaimed_vehicle_ids
        )
        activity_awaiting_checkin = GateScanMatchingService._bulk_find_activity_awaiting_checkin(
            asset_activity_claims, vehicle_activity_claims
        )

        vehicle_transfer_details = GateScanMatchingService._bulk_fetch_vehicle_transfer_details(
            {c.id for c in vehicle_transfer_claims.values()}
        )

        coverage = GateScanMatchingService._prepare_asset_coverage_tracking(asset_transfer_claims)

        transfer_status = {}
        for c in asset_transfer_claims.values():
            transfer_status[c.transfer_request_id] = c.transfer_request.status
        for c in vehicle_transfer_claims.values():
            transfer_status[c.id] = c.status
        original_status = dict(transfer_status)

        content_type_transfer = ContentType.objects.get_for_model(AssetTransferRequest)
        content_type_activity = ContentType.objects.get_for_model(Activity)

        movement_sessions = []
        asset_direction_claimed = set()  # (transfer_id, asset_id, reader_type) already authorized this batch
        # (kind, *args) descriptors - dispatched only after MovementSession
        # rows are actually persisted below, so a notification is never sent
        # for a scan that ends up not being registered (e.g. bulk_create fails).
        pending_notifications = []

        for txn, entity, is_vehicle in resolved:
            reader = txn.reader
            reader_type = reader.reader_type
            if reader_type == ReaderType.EXIT:
                expected_status, next_status = TransferStatus.APPROVED, TransferStatus.CHECKED_OUT
                movement_status = MovementStatus.CHECKOUT
            elif reader_type == ReaderType.ENTRY:
                expected_status, next_status = TransferStatus.CHECKED_OUT, TransferStatus.CHECKED_IN
                movement_status = MovementStatus.CHECKIN
            else:
                # The claiming task only ever claims ENTRY/EXIT reader rows - defensive only.
                outcome_counts[GateMatchOutcome.NO_OPEN_REQUEST.value] += 1
                continue

            if is_vehicle:
                outcome = GateScanMatchingService._match_vehicle(
                    txn, reader, reader_type, entity, expected_status, next_status,
                    vehicle_transfer_claims, vehicle_transfer_details, vehicle_activity_claims,
                    transfer_status, activity_awaiting_checkin, content_type_transfer, content_type_activity,
                    movement_sessions, pending_notifications, movement_status,
                )
            else:
                outcome = GateScanMatchingService._match_asset(
                    txn, reader, reader_type, entity, expected_status, next_status,
                    asset_transfer_claims, asset_activity_claims, transfer_status, coverage,
                    activity_awaiting_checkin, asset_direction_claimed, content_type_transfer,
                    content_type_activity, movement_sessions, pending_notifications, movement_status,
                )
            outcome_counts[outcome.value] += 1

        if movement_sessions:
            MovementSession.objects.bulk_create(movement_sessions, batch_size=500)

        GateScanMatchingService._persist_status_changes(original_status, transfer_status)

        GateScanMatchingService._complete_checked_in_transfers(original_status, transfer_status)

        GateScanMatchingService._dispatch_notifications(pending_notifications)

        return outcome_counts

    # ------------------------------------------------------------------
    # Batch resolution
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_batch(rfid_transactions):
        """
        Filters out rows with no reader/EPC, resolves every remaining EPC to
        its Asset or Vehicle in bulk, and sorts the result into scan order.

        Returns (resolved, no_entity_count). resolved is a list of
        (transaction, entity, is_vehicle) tuples, ordered by scanned_at -
        order matters, since a redundant/sequential pair of scans for the
        same entity+direction within this batch must be resolved in the
        order they actually happened, not dict/query iteration order.
        """
        # Materialized exactly once - rfid_transactions may be a queryset,
        # and iterating it more than once here would risk a second query
        # (or, worse, silently returning stale/re-evaluated results) instead
        # of operating on one fixed snapshot of the batch.
        all_transactions = list(rfid_transactions)

        no_entity_count = 0
        processable = []
        for t in all_transactions:
            # Rows written before the worker started stripping payloads can
            # still carry a trailing "\r"/whitespace - normalize here too so
            # re-processing them (or any future writer's) matches the Asset.
            if t.epc_id:
                t.epc_id = t.epc_id.strip()
            if t.reader is None or not t.epc_id:
                no_entity_count += 1
                logger.warning(
                    "Gate scan %s dropped without a MovementSession: %s",
                    t.id, "no reader linked" if t.reader is None else "empty EPC",
                )
            else:
                processable.append(t)

        processable.sort(key=lambda t: (t.scanned_at is None, t.scanned_at))

        epc_ids = {t.epc_id for t in processable}
        asset_epc_map, vehicle_epc_map = GateScanMatchingService._bulk_resolve_entities(epc_ids)

        resolved = []
        for t in processable:
            if t.epc_id in asset_epc_map:
                resolved.append((t, asset_epc_map[t.epc_id], False))
            elif t.epc_id in vehicle_epc_map:
                resolved.append((t, vehicle_epc_map[t.epc_id], True))
            else:
                no_entity_count += 1
                logger.info("Gate scan %s: EPC %r matches no Asset or Vehicle", t.id, t.epc_id)
        return resolved, no_entity_count

    @staticmethod
    def _bulk_resolve_entities(epc_ids):
        """
        Resolves a set of EPCs to their owning Asset/Vehicle in two bulk
        queries (Asset checked first, Vehicle only for what's left over),
        instead of one query per EPC.

        Asset.rfid_epc_id is unique, so an Asset match is unambiguous.
        Vehicle.epc_id has no unique constraint (a known, pre-existing,
        separately-tracked gap) - first-seen wins on a tie, same arbitrary
        tie-break the single-row implementation's .first() had.
        """
        asset_epc_map = {}
        if epc_ids:
            for a in Asset.objects.filter(rfid_epc_id__in=epc_ids).select_related("company", "assigned_to"):
                asset_epc_map[a.rfid_epc_id] = a

        remaining = epc_ids - asset_epc_map.keys()
        vehicle_epc_map = {}
        if remaining:
            for v in Vehicle.objects.filter(epc_id__in=remaining).select_related("company"):
                vehicle_epc_map.setdefault(v.epc_id, v)

        return asset_epc_map, vehicle_epc_map

    # ------------------------------------------------------------------
    # Bulk open-request lookup
    # ------------------------------------------------------------------

    @staticmethod
    def _bulk_find_transfer_claims(asset_ids, vehicle_ids):
        """
        Looks up every open AssetTransferRequest claiming any of these
        assets/vehicles, in two bulk queries, keyed by asset_id/vehicle_id
        for O(1) lookup per scan in the matching loop.

        Filters on TransferStatus.scan_actionable_statuses() (both APPROVED
        and CHECKED_OUT together) - NOT split by reader direction. Direction
        only decides expected_status/next_status later, in the per-
        transaction matching step. Splitting this query by direction would
        change precedence semantics: an asset on a CHECKED_OUT transfer
        scanned by an EXIT reader still has an open transfer (it's just the
        wrong direction, a LOCATION_MISMATCH/stale outcome) - it must NOT
        fall through to Activity-matching as if no transfer existed at all.
        """
        asset_claim_by_id = {}
        if asset_ids:
            details = AssetTransferRequestDetail.objects.filter(
                asset_id__in=asset_ids,
                transfer_request__status__in=TransferStatus.scan_actionable_statuses(),
                transfer_request__movement_tracking_enabled=True,
                transfer_request__tracking_type=TransferTrackingType.ASSET,
            ).select_related(
                "transfer_request", "transfer_request__to_location", "transfer_request__company", "from_location"
            )
            for d in details:
                asset_claim_by_id.setdefault(d.asset_id, d)

        vehicle_claim_by_id = {}
        if vehicle_ids:
            transfers = AssetTransferRequest.objects.filter(
                vehicle_id__in=vehicle_ids,
                status__in=TransferStatus.scan_actionable_statuses(),
                movement_tracking_enabled=True,
                tracking_type=TransferTrackingType.VEHICLE,
            ).select_related("to_location", "company", "created_by", "target_custodian")
            for c in transfers:
                vehicle_claim_by_id.setdefault(c.vehicle_id, c)

        return asset_claim_by_id, vehicle_claim_by_id

    @staticmethod
    def _bulk_find_activity_claims(asset_ids, vehicle_ids):
        """
        Looks up every open Activity claiming any of these assets/vehicles,
        in two bulk queries, same keyed-by-id shape as
        _bulk_find_transfer_claims. Only called with entities that had NO
        transfer claim - Transfer takes precedence over Activity, same as
        the single-row implementation.
        """
        asset_claim_by_id = {}
        if asset_ids:
            activities = Activity.objects.filter(
                asset_id__in=asset_ids,
                status__in=ActivityStatus.scan_actionable_statuses(),
                movement_tracking_required=True,
                tracking_type=ScheduleTrackingType.ASSET,
            ).select_related("asset", "location")
            for a in activities:
                asset_claim_by_id.setdefault(a.asset_id, a)

        vehicle_claim_by_id = {}
        if vehicle_ids:
            activities = Activity.objects.filter(
                vehicle_id__in=vehicle_ids,
                status__in=ActivityStatus.scan_actionable_statuses(),
                movement_tracking_required=True,
                tracking_type=ScheduleTrackingType.VEHICLE,
            ).select_related("asset", "vehicle", "location", "assigned_user")
            for a in activities:
                vehicle_claim_by_id.setdefault(a.vehicle_id, a)

        return asset_claim_by_id, vehicle_claim_by_id

    @staticmethod
    def _bulk_find_activity_awaiting_checkin(asset_activity_claims, vehicle_activity_claims):
        """
        Per the RFID enhancement spec's "Check-in without matching check-out"
        rule, an Activity's check-in scan may only match if its most recent
        authorized movement was a check-out - otherwise the check-in must be
        treated as unregistered, exactly like a scan against no open claim at
        all (see the activity branches of _match_vehicle/_match_asset).

        Seeds that "a check-out is currently outstanding" state from
        MovementSession history, so it also holds across separate batches -
        the main matching loop then mutates the returned dict in place as
        check-outs/check-ins get matched within the CURRENT batch, the same
        pattern transfer_status uses for transfers. Keyed by activity id
        since an Activity is tied to exactly one asset or vehicle for
        movement-tracking purposes, never both.

        Returns {activity_id: True} for activities whose last authorized
        movement was a check-out (i.e. a check-in may now match); activities
        with no history, or whose last movement was a check-in, are absent/
        False.
        """
        activity_ids = {a.id for a in asset_activity_claims.values()} | {a.id for a in vehicle_activity_claims.values()}
        awaiting_checkin = {}
        if not activity_ids:
            return awaiting_checkin

        content_type_activity = ContentType.objects.get_for_model(Activity)
        rows = MovementSession.objects.filter(
            entity_type=content_type_activity,
            entity_id__in=activity_ids,
            is_authorized=True,
            movement_status__in=[
                MovementStatus.CHECKOUT, MovementStatus.CHECKIN,
                MovementStatus.FORCE_CHECKOUT, MovementStatus.FORCE_CHECKIN,
            ],
        ).order_by("scanned_at").values_list("entity_id", "movement_status")

        for activity_id, movement_status in rows:
            awaiting_checkin[activity_id] = movement_status in (MovementStatus.CHECKOUT, MovementStatus.FORCE_CHECKOUT)

        return awaiting_checkin

    @staticmethod
    def _bulk_fetch_vehicle_transfer_details(transfer_ids):
        """One batched query for every detail row on every candidate vehicle
        transfer in this batch - needed both for the "do all source
        locations agree" check and to build one MovementSession per
        carried asset. Deliberately a plain manager query, not
        transfer.details.all(): AssetTransferRequestDetail.objects is a
        CompanyManager, whose .all() is overridden as
        self.get_queryset().filter(), and .filter() always clones
        (discarding _result_cache) - so accessing that relation more than
        once would re-query every time regardless of prefetching."""
        details_by_transfer_id = defaultdict(list)
        if transfer_ids:
            details = AssetTransferRequestDetail.objects.filter(
                transfer_request_id__in=transfer_ids
            ).select_related("asset", "from_location")
            for d in details:
                details_by_transfer_id[d.transfer_request_id].append(d)
        return details_by_transfer_id

    # ------------------------------------------------------------------
    # Asset-tracked multi-asset coverage tracking
    # ------------------------------------------------------------------

    @staticmethod
    def _prepare_asset_coverage_tracking(asset_transfer_claims):
        """
        Asset-tracked transfers only flip status once EVERY asset on the
        transfer has an authorized scan in that direction (the multi-asset
        "full coverage" rule) - unlike vehicle transfers, where one scan
        always covers the whole transfer immediately. Seeds the running
        count with scan history from BEFORE this batch (so coverage
        completed across several batches/ticks is still detected), then the
        main matching loop adds to it as each new match happens - if
        coverage completes mid-batch, the transfer's in-memory status
        advances immediately, so a later transaction in the SAME batch
        (even a different-direction one) sees the correct up-to-date status.

        Returns an object with .total_by_transfer_id and .scanned (a
        (transfer_id, reader_type) -> {asset_id, ...} defaultdict).
        """
        touched_transfer_ids = {c.transfer_request_id for c in asset_transfer_claims.values()}

        total_by_transfer_id = {}
        scanned = defaultdict(set)
        if touched_transfer_ids:
            total_by_transfer_id = dict(
                AssetTransferRequestDetail.objects.filter(transfer_request_id__in=touched_transfer_ids)
                .values("transfer_request_id")
                .annotate(n=Count("id"))
                .values_list("transfer_request_id", "n")
            )
            content_type_transfer = ContentType.objects.get_for_model(AssetTransferRequest)
            rows = MovementSession.objects.filter(
                entity_type=content_type_transfer,
                entity_id__in=touched_transfer_ids,
                is_authorized=True,
                movement_type=MovementTracking.ASSET,
            ).values_list("entity_id", "reader__reader_type", "asset_id").distinct()
            for transfer_id, reader_type, asset_id in rows:
                scanned[(transfer_id, reader_type)].add(asset_id)

        return _AssetCoverageTracking(total_by_transfer_id, scanned)

    # ------------------------------------------------------------------
    # Per-transaction matching
    # ------------------------------------------------------------------

    @staticmethod
    def _match_vehicle(
        txn, reader, reader_type, vehicle, expected_status, next_status,
        vehicle_transfer_claims, vehicle_transfer_details, vehicle_activity_claims,
        transfer_status, activity_awaiting_checkin, content_type_transfer, content_type_activity,
        movement_sessions, pending_notifications, movement_status,
    ):
        """
        Decides the outcome for ONE vehicle scan against the bulk-fetched
        claim dicts, appends the resulting MovementSession row(s) to
        movement_sessions, and returns the outcome. Checks transfer claim
        first (advancing transfer_status in-memory to next_status
        immediately on a match - a vehicle scan is one physical event that
        always covers the whole transfer, so there's no coverage check like
        the asset branch has), then falls back to an activity claim (gated
        by activity_awaiting_checkin - see _bulk_find_activity_awaiting_checkin),
        then "no open request" if neither exists. No DB writes happen here -
        match_batch does the actual bulk_create()/status update afterward.
        """
        claim = vehicle_transfer_claims.get(vehicle.id)
        if claim is not None:
            if transfer_status.get(claim.id) != expected_status:
                movement_sessions.append(GateScanMatchingService._unmatched_session(
                    txn, reader, vehicle, is_vehicle=True, entity_type=content_type_transfer, entity_id=claim.id,
                    company=claim.company, pending_notifications=pending_notifications, movement_status=movement_status,
                ))
                return GateMatchOutcome.LOCATION_MISMATCH

            details = vehicle_transfer_details.get(claim.id, [])
            if not GateScanMatchingService._vehicle_location_matches(claim, details, reader, reader_type):
                movement_sessions.append(GateScanMatchingService._unmatched_session(
                    txn, reader, vehicle, is_vehicle=True, entity_type=content_type_transfer, entity_id=claim.id,
                    company=claim.company, pending_notifications=pending_notifications, movement_status=movement_status,
                ))
                return GateMatchOutcome.LOCATION_MISMATCH

            if details:
                for d in details:
                    movement_sessions.append(MovementSession(
                        entity_type=content_type_transfer, entity_id=claim.id, asset=d.asset, vehicle=vehicle,
                        movement_type=MovementTracking.VEHICLE, movement_status=movement_status, reader=reader, transaction=txn,
                        scanned_at=txn.scanned_at, is_authorized=True, company=claim.company,
                    ))
            else:
                movement_sessions.append(MovementSession(
                    entity_type=content_type_transfer, entity_id=claim.id, asset=None, vehicle=vehicle,
                    movement_type=MovementTracking.VEHICLE, movement_status=movement_status, reader=reader, transaction=txn,
                    scanned_at=txn.scanned_at, is_authorized=True, company=claim.company,
                ))
            # A vehicle scan is one physical event covering the whole
            # transfer - advance immediately (in-memory; persisted at the
            # end of the batch), no coverage check needed.
            transfer_status[claim.id] = next_status
            pending_notifications.append(("vehicle_movement", reader_type, claim, vehicle))
            return GateMatchOutcome.MATCHED

        activity = vehicle_activity_claims.get(vehicle.id)
        if activity is not None:
            if movement_status == MovementStatus.CHECKIN and not activity_awaiting_checkin.get(activity.id, False):
                # No authorized check-out recorded yet for this activity (per
                # the RFID enhancement spec's "Check-in without matching
                # check-out" rule) - unregistered, same as no open claim.
                movement_sessions.append(GateScanMatchingService._unmatched_session(
                    txn, reader, vehicle, is_vehicle=True, entity_type=None, entity_id=None, company=vehicle.company,
                    pending_notifications=pending_notifications, movement_status=movement_status,
                ))
                return GateMatchOutcome.NO_OPEN_REQUEST

            # Unlike a transfer's from_location/to_location pair, an activity's
            # check-out and check-in are both expected at the same location -
            # there is no separate return location (per the RFID enhancement
            # spec: the asset leaves and comes back to Activity.location).
            if LocationService.locations_match(expected_location=activity.location, detected_location=reader.location):
                movement_sessions.append(MovementSession(
                    entity_type=content_type_activity, entity_id=activity.id, asset=activity.asset, vehicle=vehicle,
                    movement_type=MovementTracking.VEHICLE, movement_status=movement_status, reader=reader, transaction=txn,
                    scanned_at=txn.scanned_at, is_authorized=True, company=vehicle.company,
                ))
                activity_awaiting_checkin[activity.id] = movement_status == MovementStatus.CHECKOUT
                pending_notifications.append(("vehicle_movement", reader_type, activity, vehicle))
                return GateMatchOutcome.MATCHED
            movement_sessions.append(GateScanMatchingService._unmatched_session(
                txn, reader, vehicle, is_vehicle=True, entity_type=content_type_activity, entity_id=activity.id,
                company=vehicle.company, pending_notifications=pending_notifications, movement_status=movement_status,
            ))
            return GateMatchOutcome.LOCATION_MISMATCH

        movement_sessions.append(GateScanMatchingService._unmatched_session(
            txn, reader, vehicle, is_vehicle=True, entity_type=None, entity_id=None, company=vehicle.company,
            pending_notifications=pending_notifications, movement_status=movement_status,
        ))
        return GateMatchOutcome.NO_OPEN_REQUEST

    @staticmethod
    def _match_asset(
        txn, reader, reader_type, asset, expected_status, next_status,
        asset_transfer_claims, asset_activity_claims, transfer_status, coverage,
        activity_awaiting_checkin, asset_direction_claimed, content_type_transfer, content_type_activity,
        movement_sessions, pending_notifications, movement_status,
    ):
        """
        Decides the outcome for ONE asset scan, the asset-branch counterpart
        to _match_vehicle. Checks transfer claim first (guarding against a
        duplicate same-asset-same-direction scan within this batch via
        asset_direction_claimed, then updating the coverage tracker and only
        advancing transfer_status once EVERY asset on the transfer has been
        scanned in that direction), then falls back to an activity claim
        (gated by activity_awaiting_checkin - see
        _bulk_find_activity_awaiting_checkin), then "no open request" if
        neither exists. No DB writes happen here - match_batch does the
        actual bulk_create()/status update afterward.
        """
        claim = asset_transfer_claims.get(asset.id)
        if claim is not None:
            transfer_id = claim.transfer_request_id
            dedup_key = (transfer_id, asset.id, reader_type)
            if transfer_status.get(transfer_id) != expected_status or dedup_key in asset_direction_claimed:
                movement_sessions.append(GateScanMatchingService._unmatched_session(
                    txn, reader, asset, is_vehicle=False, entity_type=content_type_transfer, entity_id=transfer_id,
                    company=claim.transfer_request.company, pending_notifications=pending_notifications, movement_status=movement_status,
                ))
                return GateMatchOutcome.LOCATION_MISMATCH

            expected_location = claim.from_location if reader_type == ReaderType.EXIT else claim.transfer_request.to_location
            if not LocationService.locations_match(expected_location=expected_location, detected_location=reader.location):
                movement_sessions.append(GateScanMatchingService._unmatched_session(
                    txn, reader, asset, is_vehicle=False, entity_type=content_type_transfer, entity_id=transfer_id,
                    company=claim.transfer_request.company, pending_notifications=pending_notifications, movement_status=movement_status,
                ))
                return GateMatchOutcome.LOCATION_MISMATCH

            movement_sessions.append(MovementSession(
                entity_type=content_type_transfer, entity_id=transfer_id, asset=asset, vehicle=None,
                movement_type=MovementTracking.ASSET, movement_status=movement_status, reader=reader, transaction=txn,
                scanned_at=txn.scanned_at, is_authorized=True,
                company=claim.transfer_request.company or asset.company,
            ))
            asset_direction_claimed.add(dedup_key)

            scanned_set = coverage.scanned[(transfer_id, reader_type)]
            scanned_set.add(asset.id)
            total = coverage.total_by_transfer_id.get(transfer_id, 0)
            if total and len(scanned_set) >= total and transfer_status.get(transfer_id) == expected_status:
                transfer_status[transfer_id] = next_status
            return GateMatchOutcome.MATCHED

        activity = asset_activity_claims.get(asset.id)
        if activity is not None:
            if movement_status == MovementStatus.CHECKIN and not activity_awaiting_checkin.get(activity.id, False):
                # No authorized check-out recorded yet for this activity (per
                # the RFID enhancement spec's "Check-in without matching
                # check-out" rule) - unregistered, same as no open claim.
                movement_sessions.append(GateScanMatchingService._unmatched_session(
                    txn, reader, asset, is_vehicle=False, entity_type=None, entity_id=None, company=asset.company,
                    pending_notifications=pending_notifications, movement_status=movement_status,
                ))
                return GateMatchOutcome.NO_OPEN_REQUEST

            # Same reasoning as the vehicle-activity branch above: check-out
            # and check-in are both expected at Activity.location, not a
            # separate return location.
            if LocationService.locations_match(expected_location=activity.location, detected_location=reader.location):
                movement_sessions.append(MovementSession(
                    entity_type=content_type_activity, entity_id=activity.id, asset=asset, vehicle=None,
                    movement_type=MovementTracking.ASSET, movement_status=movement_status, reader=reader, transaction=txn,
                    scanned_at=txn.scanned_at, is_authorized=True, company=asset.company,
                ))
                activity_awaiting_checkin[activity.id] = movement_status == MovementStatus.CHECKOUT
                return GateMatchOutcome.MATCHED
            movement_sessions.append(GateScanMatchingService._unmatched_session(
                txn, reader, asset, is_vehicle=False, entity_type=content_type_activity, entity_id=activity.id,
                company=asset.company, pending_notifications=pending_notifications, movement_status=movement_status,
            ))
            return GateMatchOutcome.LOCATION_MISMATCH

        movement_sessions.append(GateScanMatchingService._unmatched_session(
            txn, reader, asset, is_vehicle=False, entity_type=None, entity_id=None, company=asset.company,
            pending_notifications=pending_notifications, movement_status=movement_status,
        ))
        return GateMatchOutcome.NO_OPEN_REQUEST

    @staticmethod
    def _vehicle_location_matches(claim, details, reader, reader_type):
        """
        Direction-aware location check for a vehicle-transfer claim: ENTRY
        checks the reader against the transfer's single to_location; EXIT
        checks it against every carried asset's from_location (see below).
        """
        if reader_type == ReaderType.ENTRY:
            return LocationService.locations_match(
                expected_location=claim.to_location, detected_location=reader.location
            )
        # EXIT: every asset on the transfer must be leaving from the same
        # place the reader is at - there's no single "the" source location
        # on the transfer itself, so all detail rows have to agree.
        from_locations = [d.from_location for d in details]
        return bool(from_locations) and all(
            LocationService.locations_match(expected_location=loc, detected_location=reader.location)
            for loc in from_locations
        )

    @staticmethod
    def _unmatched_session(txn, reader, entity, is_vehicle, entity_type, entity_id, company, pending_notifications, movement_status):
        """
        Audit trail for a scan that resolved to a real Asset/Vehicle but
        didn't result in a match - either nothing open was eligible, or it
        was open but at the wrong gate/status for the expected direction.
        Recorded as is_authorized=False so it's queryable without being
        mistaken for an authorized movement.

        An unmatched Asset scan is also an unauthorized movement of that
        asset - queue a notification to its assigned user. Vehicles have no
        assigned-user concept, so there's nothing to notify there.
        """
        if not is_vehicle:
            pending_notifications.append(("unauthorized_asset_movement", entity, reader, txn))
        return MovementSession(
            entity_type=entity_type,
            entity_id=entity_id,
            asset=None if is_vehicle else entity,
            vehicle=entity if is_vehicle else None,
            movement_type=MovementTracking.VEHICLE if is_vehicle else MovementTracking.ASSET,
            movement_status=movement_status,
            reader=reader,
            transaction=txn,
            scanned_at=txn.scanned_at,
            is_authorized=False,
            company=company,
        )

    # ------------------------------------------------------------------
    # Status persistence
    # ------------------------------------------------------------------

    @staticmethod
    def _persist_status_changes(original_status, final_status):
        """
        Persists every transfer whose in-memory status actually changed
        during this batch, grouped by (original, new) status pair so a
        multi-hop in-batch transition (e.g. a vehicle scanned out then back
        in within the same claimed batch) collapses into a single update
        straight from its pre-batch status to its final one - correct
        because the intermediate state was never persisted or visible to
        any other process in the first place.

        Each group's update is conditioned on status=original in the WHERE
        clause itself, not just checked earlier in a separate read - this
        is what makes it safe against a different batch/task run racing on
        the same transfer: whichever UPDATE actually runs first wins, the
        other's WHERE clause simply no longer matches and affects 0 rows.
        No row lock required.
        """
        groups = defaultdict(list)
        for transfer_id, new_status in final_status.items():
            orig = original_status[transfer_id]
            if new_status != orig:
                groups[(orig, new_status)].append(transfer_id)

        for (orig, new_status), transfer_ids in groups.items():
            updated = AssetTransferRequest.objects.filter(id__in=transfer_ids, status=orig).update(status=new_status)
            # Sessions are already written by now, so a status that fails to
            # advance leaves the transfer stuck (the next scan is then
            # rejected as unauthorized) - surface it instead of staying silent.
            if updated != len(transfer_ids):
                logger.warning(
                    "Transfer status %s -> %s: expected to update %d transfer(s) %s, updated %d",
                    orig, new_status, len(transfer_ids), transfer_ids, updated,
                )
            else:
                logger.info("Transfer(s) %s advanced %s -> %s", transfer_ids, orig, new_status)

    @staticmethod
    def _complete_checked_in_transfers(original_status, final_status):
        """
        A transfer that just reached CHECKED_IN in this batch is done -
        check-in is the last real-world event a movement-tracked transfer
        ever gets from the RFID pipeline, so it should complete the same way
        a no-movement-tracking transfer completes immediately on approval
        (asset location/custodian/department update, AssetTransferHistory
        audit rows, status -> COMPLETED). See AssetTransferService.

        Re-fetches each candidate fresh rather than trusting final_status
        directly, since _persist_status_changes's WHERE-conditioned update
        may have lost a race against another batch/task run and left the
        row's real status unchanged - AssetTransferService's own status
        guard then just skips it harmlessly (logged, not raised further)
        instead of double-completing or completing prematurely.
        """
        newly_checked_in_ids = [
            transfer_id for transfer_id, new_status in final_status.items()
            if new_status == TransferStatus.CHECKED_IN and original_status[transfer_id] != TransferStatus.CHECKED_IN
        ]
        if not newly_checked_in_ids:
            return

        from apps.assets.transfers.services.asset_transfer_service import AssetTransferService

        for transfer in AssetTransferRequest.objects.filter(id__in=newly_checked_in_ids).select_related("created_by"):
            AssetTransferService.complete_transfer(transfer)

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------

    @staticmethod
    def _dispatch_notifications(pending_notifications):
        """
        Fires every notification queued during matching, AFTER the batch's
        MovementSession rows and status changes are safely persisted above -
        a scan that never actually gets registered (e.g. bulk_create raises)
        must never notify anyone. One notification's failure is logged and
        must not stop the rest of the batch from notifying, since it has no
        bearing on whether the underlying scan was correctly recorded.
        """
        for kind, *args in pending_notifications:
            try:
                if kind == "unauthorized_asset_movement":
                    GateScanMatchingService._notify_unauthorized_asset_movement(*args)
                else:
                    GateScanMatchingService._notify_vehicle_movement(*args)
            except Exception:
                logger.exception("Failed to send RFID movement notification (%s)", kind)

    @staticmethod
    def _notify_unauthorized_asset_movement(asset, reader, txn):
        """Notifies the asset's assigned user that it was scanned outside of any open, matching transfer/activity."""
        if asset.assigned_to is None:
            return

        from apps.notifications.models import NotificationType
        from apps.notifications.services import NotificationService

        user = asset.assigned_to
        context_data = {
            "user": {
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
            },
            "asset": {
                "id": str(asset.id),
                "asset_name": asset.asset_name,
            },
            "reader": {
                "name": reader.name,
                "location": reader.location.name if reader.location else None,
                "reader_type": reader.reader_type,
            },
            "scanned_at": txn.scanned_at.isoformat() if txn.scanned_at else None,
        }
        NotificationService.create_notification(
            user=user,
            notification_type=NotificationType.UNAUTHORIZED_ASSET_MOVEMENT,
            context_data=context_data,
        )

    @staticmethod
    def _notify_vehicle_movement(reader_type, entity_object, vehicle):
        """
        Notifies whoever is accountable for a matched vehicle checkout/
        checkin. Checkout only concerns whoever initiated the movement;
        checkin also concerns whoever the vehicle is being handed to. An
        Activity has no separate initiator/target-user field, so the user
        assigned to (who starts) the activity stands in for both.
        """
        from apps.notifications.models import NotificationType
        from apps.notifications.services import NotificationService

        if isinstance(entity_object, AssetTransferRequest):
            initiator, target_user = entity_object.created_by, entity_object.target_custodian
        else:
            initiator, target_user = entity_object.assigned_user, None

        is_checkout = reader_type == ReaderType.EXIT
        recipients = {initiator} if is_checkout else {initiator, target_user}
        recipients.discard(None)
        if not recipients:
            return

        notification_type = (
            NotificationType.VEHICLE_MOVEMENT_CHECKOUT if is_checkout
            else NotificationType.VEHICLE_MOVEMENT_CHECKIN
        )
        vehicle_context = {"id": str(vehicle.id), "name": vehicle.name}
        for user in recipients:
            NotificationService.create_notification(
                user=user,
                notification_type=notification_type,
                context_data={
                    "user": {
                        "username": user.username,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "email": user.email,
                    },
                    "vehicle": vehicle_context,
                },
            )


class _AssetCoverageTracking:
    """Plain data holder returned by _prepare_asset_coverage_tracking() and
    mutated in place by _match_asset() as the batch's matching loop runs."""

    __slots__ = ("total_by_transfer_id", "scanned")

    def __init__(self, total_by_transfer_id, scanned):
        self.total_by_transfer_id = total_by_transfer_id
        self.scanned = scanned
