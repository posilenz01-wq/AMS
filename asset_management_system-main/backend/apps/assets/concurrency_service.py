"""
Single source of truth for "does this asset/vehicle already have an open
transfer, disposal, or activity" - the business rule that an asset can have
at most one open transaction of any kind at a time.

Used both by creation-time checks (Transfer creation, Schedule creation) and
by execution-time guards (Transfer/Disposal approve_entity, Activity start()),
replacing what used to be five independent, drifting reimplementations of
the same "is this asset open" concept.

Cross-app model imports are function-local throughout, matching the existing
convention in apps.core.filters and TransferValidationService, to avoid
circular imports between apps.assets.transfers, apps.assets.disposals, and
apps.schedule.
"""


class AssetConcurrencyService:
    """
    Service for checking whether assets/vehicles are tied up in an open
    transfer, disposal, or activity.
    """

    @staticmethod
    def open_transfer_asset_ids(asset_ids, exclude_transfer_id=None):
        """
        Return the subset of asset_ids already part of an open transfer request.
        """
        from apps.assets.transfers.models import AssetTransferRequestDetail, TransferStatus

        qs = AssetTransferRequestDetail.objects.filter(
            asset_id__in=asset_ids,
            transfer_request__status__in=TransferStatus.open_statuses()
        )
        if exclude_transfer_id:
            qs = qs.exclude(transfer_request_id=exclude_transfer_id)

        return set(qs.values_list('asset_id', flat=True))

    @staticmethod
    def open_disposal_asset_ids(asset_ids, exclude_disposal_id=None):
        """
        Return the subset of asset_ids that have an open (non-terminal) disposal request.
        """
        from apps.assets.disposals.models import AssetDisposalRequestDetail, DisposalStatus

        qs = AssetDisposalRequestDetail.objects.filter(
            asset_id__in=asset_ids,
            asset_disposal_request__status__in=DisposalStatus.open_statuses()
        )
        if exclude_disposal_id:
            qs = qs.exclude(asset_disposal_request_id=exclude_disposal_id)

        return set(qs.values_list('asset_id', flat=True))

    @staticmethod
    def open_activity_asset_ids(asset_ids, exclude_activity_id=None, statuses=None, movement_only=False):
        """
        Return the subset of asset_ids tied to an activity in `statuses`.

        Defaults to ActivityStatus.executing_statuses() (IN_PROGRESS/PAUSED) -
        a PENDING activity has been generated/scheduled but nobody has
        started work on it, so by default it does not count as occupying
        the asset. Pass statuses explicitly to opt into a different
        definition (e.g. Transfer creation's existing PENDING+IN_PROGRESS
        movement-schedule check).
        """
        from apps.schedule.models import Activity, ActivityStatus

        qs = Activity.objects.filter(
            asset_id__in=asset_ids,
            status__in=statuses or ActivityStatus.executing_statuses(),
        )
        if movement_only:
            qs = qs.filter(is_one_off=False, movement_tracking_required=True)
        if exclude_activity_id:
            qs = qs.exclude(pk=exclude_activity_id)

        return set(qs.values_list('asset_id', flat=True))

    @staticmethod
    def vehicle_has_open_transfer(vehicle_id, exclude_transfer_id=None):
        """
        Check whether a vehicle is already associated with an open transfer request.
        """
        from apps.assets.transfers.models import AssetTransferRequest, TransferStatus, TrackingType

        qs = AssetTransferRequest.objects.filter(
            vehicle_id=vehicle_id,
            status__in=TransferStatus.open_statuses(),
            movement_tracking_enabled=True,
            tracking_type=TrackingType.VEHICLE
        )
        if exclude_transfer_id:
            qs = qs.exclude(id=exclude_transfer_id)

        return qs.exists()

    @staticmethod
    def vehicle_has_movement_activity(vehicle_id):
        """
        Check whether a vehicle is tied to an active, movement-tracked schedule activity.
        """
        from apps.schedule.models import Activity, ActivityStatus

        return Activity.objects.filter(
            vehicle_id=vehicle_id,
            status__in=[ActivityStatus.PENDING, ActivityStatus.IN_PROGRESS],
            is_one_off=False,
            movement_tracking_required=True
        ).exists()

    @staticmethod
    def engaged_vehicle_ids():
        """
        Return the IDs of every vehicle currently tied up in an open transfer
        request or an open, movement-tracked schedule activity. Used to exclude
        engaged vehicles from selection dropdowns up front, rather than letting
        the user pick one and find out only at submission time.
        """
        from apps.assets.transfers.models import AssetTransferRequest, TransferStatus, TrackingType
        from apps.schedule.models import Activity, ActivityStatus

        open_transfer_vehicle_ids = AssetTransferRequest.objects.filter(
            status__in=TransferStatus.open_statuses(),
            movement_tracking_enabled=True,
            tracking_type=TrackingType.VEHICLE,
            vehicle__isnull=False,
        ).values_list('vehicle_id', flat=True)

        engaged_activity_vehicle_ids = Activity.objects.filter(
            status__in=[ActivityStatus.PENDING, ActivityStatus.IN_PROGRESS],
            is_one_off=False,
            movement_tracking_required=True,
            vehicle__isnull=False,
        ).values_list('vehicle_id', flat=True)

        return set(open_transfer_vehicle_ids) | set(engaged_activity_vehicle_ids)
