"""
Validators for the assets app.
"""
import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def validate_epc_id(value):
    """
    Validate that the EPC-ID follows the correct format.
    
    EPC-ID format should be a hexadecimal string with a specific pattern:
    - Starts with a valid header (e.g., '30')
    - Followed by a valid EPC manager number
    - Followed by an object class and serial number
    - Total length should be between 16 and 24 characters
    
    Example valid EPC-ID: '3014257BF7194E4000001A85'
    """
    if not value:
        return
        
    # Check if the value is a valid hexadecimal string
    if not re.match(r'^[0-9A-Fa-f]+$', value):
        raise ValidationError(
            _('EPC-ID must be a hexadecimal string (0-9, A-F).')
        )
    
    # Check the length
    if len(value) < 16 or len(value) > 24:
        raise ValidationError(
            _('EPC-ID must be between 16 and 24 characters long.')
        )
    
    # Check if it starts with a valid header (this is a simplified check)
    valid_headers = ['30', '31', '32', '33', '34', '35', '36', '37', '38', '39', 'E2']
    if not any(value.upper().startswith(header) for header in valid_headers):
        raise ValidationError(
            _('EPC-ID must start with a valid header (30-39 or E2).')
        )

def validate_asset(asset):
    """
    Validate asset before deletion by checking all references.
    Raises ValidationError if asset cannot be deleted.
    """
    # Check for child assets
    from apps.assets.models import Asset
    if Asset.objects.filter(parent_asset=asset).exists():
        raise ValidationError(_('Cannot delete asset that has child assets'))

    # Check for AssetTransferRequestDetail references only for transfers still in flight;
    # completed, rejected and cancelled transfers are history and must not block deletion
    from apps.assets.transfers.models import AssetTransferHistory, AssetTransferRequestDetail, TransferStatus
    if AssetTransferRequestDetail.objects.filter(
        asset=asset,
        transfer_request__status__in=TransferStatus.open_statuses()
    ).exists():
        raise ValidationError(_('Cannot delete asset that is referenced by asset transfer request details'))

    # Check for AssetTransferHistory references (same rule: only open transfers block deletion)
    if AssetTransferHistory.objects.filter(
        asset=asset,
        status__in=TransferStatus.open_statuses()
    ).exists():
        raise ValidationError(_('Cannot delete asset that is referenced by asset transfer history'))

    # Check for open (draft, pending or approved) AssetDisposalRequest references
    from apps.assets.concurrency_service import AssetConcurrencyService
    if AssetConcurrencyService.open_disposal_asset_ids([asset.id]):
        raise ValidationError(_('Cannot delete asset that has a pending disposal request'))

    # Check for Schedule references
    from apps.schedule.models import Activity, Schedule
    if Schedule.objects.filter(asset=asset).exists():
        raise ValidationError(_('Cannot delete asset that is referenced by schedules'))

    # Check for Activity references
    if Activity.objects.filter(asset=asset).exists():
        raise ValidationError(_('Cannot delete asset that is referenced by activities'))

    # Check for WorkflowCondition references
    from apps.workflows.models import WorkflowCondition
    if WorkflowCondition.is_referenced(asset.id, field_name_icontains='asset'):
        raise ValidationError(_('Cannot delete asset that is referenced by workflow conditions'))

    # Check for AuditAsset references (asset referenced asset) only for pending, in_progress and pending_reverifier audits
    from apps.audits.models import AuditAsset, AuditStatus
    if AuditAsset.objects.filter(
        asset=asset,
        audit_request__status__in=[
            AuditStatus.PENDING,
            AuditStatus.IN_PROGRESS,
            AuditStatus.PENDING_REVERIFIER
        ]
    ).exists():
        raise ValidationError(_('Cannot delete asset that has assets referenced in pending, in-progress or pending-reverifier audits'))
