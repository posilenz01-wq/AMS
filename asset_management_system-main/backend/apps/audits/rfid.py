"""
RFID Integration Service for Audit Management.

This module provides services for integrating with RFID technology for physical audits.
"""

from django.utils import timezone
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction
from apps.audits.models import AuditRequest, AuditAsset, AuditAssetStatus, AuditStatusHistory, AuditStatus, AuditScanType
from apps.audits.services import AuditStatusService


class RFIDScanService:
    """
    Service to handle RFID scanning and verification during physical audits.
    """
    
    @classmethod
    @transaction.atomic
    def process_scan_data(cls, audit_request_id, scanned_rfid_tags, user):
        """
        Process RFID scan data to verify assets.
        
        Args:
            audit_request_id: The ID of the AuditRequest
            scanned_rfid_tags: A list of RFID tag IDs that were scanned
            user: The user performing the scan
            
        Returns:
            dict: A dictionary containing the results of the scan
        """
        try:
            audit_request = AuditRequest.objects.get(id=audit_request_id)
        except AuditRequest.DoesNotExist:
            return {
                "success": False,
                "error": f"Audit request with ID {audit_request_id} not found."
            }
            
        # Check if the audit is in a state where scanning is allowed
        if audit_request.status not in [AuditStatus.PENDING, AuditStatus.IN_PROGRESS]:
            return {
                "success": False,
                "error": f"Audit is in {audit_request.status} state. Scanning is only allowed for PENDING or IN_PROGRESS audits."
            }
            
        # Get all assets for this audit
        audit_assets = AuditAsset.objects.filter(audit_request=audit_request)
        
        # Create a mapping of RFID tags to audit assets
        from apps.assets.models import Asset  # Import here to avoid circular imports
        asset_rfid_map = {}
        for audit_asset in audit_assets:
            try:
                rfid_tag = audit_asset.asset.rfid_epc_id  # Assuming the Asset model has an rfid_epc_id field
                if rfid_tag:
                    asset_rfid_map[rfid_tag] = audit_asset
            except Exception:
                # Handle case where asset might not have an RFID tag
                continue
                
        # Track results
        present_assets = []
        not_present_assets = []
        extra_assets = []
        
        # Mark assets as present if they were scanned
        for audit_asset in audit_assets:
            try:
                rfid_tag = audit_asset.asset.rfid_epc_id
                if rfid_tag and rfid_tag in scanned_rfid_tags:
                    audit_asset.status = AuditAssetStatus.PRESENT
                    audit_asset.verified_by = user
                    audit_asset.verified_at = timezone.now()
                    audit_asset.scan_type = AuditScanType.RFID
                    audit_asset.save()
                    present_assets.append(audit_asset)

                    # Remove from scanned list to identify extra assets
                    scanned_rfid_tags.remove(rfid_tag)
                else:
                    # Only mark as not present if it hasn't been verified yet
                    if audit_asset.status == AuditAssetStatus.NO_ACTION:
                        audit_asset.status = AuditAssetStatus.NOT_PRESENT
                        audit_asset.verified_by = user
                        audit_asset.verified_at = timezone.now()
                        audit_asset.scan_type = AuditScanType.RFID
                        audit_asset.save()
                        not_present_assets.append(audit_asset)
            except Exception as e:
                # Skip assets that might not have RFID tags or other issues
                continue
                
        # Handle extra assets (RFID tags that were scanned but not in the audit)
        for rfid_tag in scanned_rfid_tags:
            try:
                # Try to find the asset with this RFID tag
                asset = Asset.objects.filter(rfid_tag=rfid_tag).first()
                if asset:
                    # Check if this asset is already part of the audit
                    if not AuditAsset.objects.filter(audit_request=audit_request, asset=asset).exists():
                        # Create a new AuditAsset for this extra asset
                        audit_asset = AuditAsset.objects.create(
                            audit_request=audit_request,
                            asset=asset,
                            status=AuditAssetStatus.PRESENT,
                            verified_by=user,
                            verified_at=timezone.now(),
                            is_extra_asset=True,
                            scan_type=AuditScanType.RFID,
                            remarks="Added via RFID scan"
                        )
                        extra_assets.append(audit_asset)
            except Exception as e:
                # Skip RFID tags that don't match any assets
                continue
                
        # Update audit request status
        AuditStatusService.update_status_based_on_verification(audit_request, user)
        
        # Return results
        return {
            "success": True,
            "audit_request": audit_request.name,
            "present_count": len(present_assets),
            "not_present_count": len(not_present_assets),
            "extra_count": len(extra_assets),
            "total_assets": audit_assets.count(),
            "verified_assets": audit_assets.exclude(status=AuditAssetStatus.NO_ACTION).count()
        }