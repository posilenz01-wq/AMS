"""
Location validation utilities for destroy operations.
"""
from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import ValidationError


def validate_location(location):
    """
    Validate location before deletion by checking all references.
    Raises ValidationError if location cannot be deleted.
    """
    # Check for child locations
    if location.get_descendants().exists():
        raise ValidationError(_('Cannot delete location that has child locations'))

    # Check for Asset references
    from apps.assets.models import Asset
    if Asset.objects.filter(location=location).exists():
        raise ValidationError(_('Cannot delete location that has assets assigned to it'))

    # Check for SupplierLocation references
    from apps.suppliers.models import SupplierLocation
    if SupplierLocation.objects.filter(location=location).exists():
        raise ValidationError(_('Cannot delete location that is referenced by supplier locations'))

    # Check for AssetTransferRequest references
    from apps.assets.transfers.models import AssetTransferRequest
    if AssetTransferRequest.objects.filter(to_location=location).exists():
        raise ValidationError(_('Cannot delete location that is referenced by asset transfer requests'))

    # Check for AssetTransferRequestDetail references
    from apps.assets.transfers.models import AssetTransferRequestDetail
    if AssetTransferRequestDetail.objects.filter(from_location=location).exists():
        raise ValidationError(_('Cannot delete location that is referenced by asset transfer request details'))

    # Check for AssetTransferHistory references
    from apps.assets.transfers.models import AssetTransferHistory
    if (AssetTransferHistory.objects.filter(from_location=location).exists() or
        AssetTransferHistory.objects.filter(to_location=location).exists()):
        raise ValidationError(_('Cannot delete location that is referenced by asset transfer history'))

    # Check for Schedule references
    from apps.schedule.models import Activity, Schedule, UserGroupMember
    if Schedule.objects.filter(location=location).exists():
        raise ValidationError(_('Cannot delete location that is referenced by schedules'))

    # Check for Activity references
    if Activity.objects.filter(location=location).exists():
        raise ValidationError(_('Cannot delete location that is referenced by activities'))

    # Check for UserGroupMember in Schedule references (location referenced user)
    if UserGroupMember.objects.filter(user__location=location).exists():
        raise ValidationError(_('Cannot delete location that is referenced by user group members'))

    # Check for WorkflowCondition references
    from apps.workflows.models import WorkflowCondition
    if WorkflowCondition.is_referenced(location.id, field_name_icontains='location'):
        raise ValidationError(_('Cannot delete location that is referenced by workflow conditions'))

    # Check for AuditAsset references (location referenced asset) only for pending, in_progress and pending_reverifier audits
    from apps.audits.models import AuditAsset, AuditStatus
    if AuditAsset.objects.filter(
        asset__location=location,
        audit_request__status__in=[
            AuditStatus.PENDING,
            AuditStatus.IN_PROGRESS,
            AuditStatus.PENDING_REVERIFIER
        ]
    ).exists():
        raise ValidationError(_('Cannot delete location that has assets referenced in pending, in-progress or pending-reverifier audits'))

    # Check if location is referenced in DetailedAuditConfig locations JSON field
    from apps.audits.models import DetailedAuditConfig
    if DetailedAuditConfig.objects.filter(locations__contains=[str(location.id)]).exists():
        raise ValidationError(_('Cannot delete location that is referenced in audit configurations'))
