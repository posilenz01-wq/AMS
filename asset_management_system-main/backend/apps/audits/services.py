from django.utils import timezone
from django.db.models import Q

from apps.audits.models import (
    AuditRequest, AuditStatus, AuditStatusHistory, 
    AuditAsset, AuditAssetStatus, DetailedAuditConfig
)


class AuditStatusService:
    """
    Service to manage audit status transitions based on business rules.
    """
    
    @classmethod
    def update_status_based_on_verification(cls, audit_request, user):
        """
        Update audit status based on the verification status of assets.
        
        Args:
            audit_request: The AuditRequest instance to update
            user: The user performing the action
        
        Returns:
            bool: True if the status was updated, False otherwise
        """
        # Get all assets for this audit request
        assets = AuditAsset.objects.filter(audit_request=audit_request)
        total_assets = assets.count()
        
        if total_assets == 0:
            return False
            
        # Count verified assets (assets with a status other than NO_ACTION)
        verified_assets = assets.exclude(status=AuditAssetStatus.NO_ACTION).count()
        
        # If no assets are verified, do nothing
        if verified_assets == 0:
            return False
            
        # If all assets are verified and a re-verifier is assigned, set status to PENDING_REVERIFIER
        if verified_assets == total_assets and audit_request.re_verifier:
            if audit_request.status != AuditStatus.PENDING_REVERIFIER:
                audit_request.status = AuditStatus.PENDING_REVERIFIER
                audit_request.save()
                
                # Create a status history entry
                AuditStatusHistory.objects.create(
                    audit_request=audit_request,
                    status=AuditStatus.PENDING_REVERIFIER,
                    changed_by=user,
                    comments="All assets verified, pending re-verification."
                )
                return True
                
        # If all assets are verified and no re-verifier is assigned, set status to COMPLETED
        elif verified_assets == total_assets and not audit_request.re_verifier:
            if audit_request.status != AuditStatus.COMPLETED:
                audit_request.status = AuditStatus.COMPLETED
                audit_request.save()
                
                # Create a status history entry
                AuditStatusHistory.objects.create(
                    audit_request=audit_request,
                    status=AuditStatus.COMPLETED,
                    changed_by=user,
                    comments="All assets verified, audit completed."
                )
                return True
                
        # If some assets are verified but not all, set status to IN_PROGRESS
        elif audit_request.status == AuditStatus.PENDING:
            audit_request.status = AuditStatus.IN_PROGRESS
            audit_request.save()
            
            # Create a status history entry
            AuditStatusHistory.objects.create(
                audit_request=audit_request,
                status=AuditStatus.IN_PROGRESS,
                changed_by=user,
                comments="Audit in progress."
            )
            return True
            
        return False
    
    @classmethod
    def check_for_expired_audits(cls, user=None):
        """
        Check for and handle expired audits.
        
        Args:
            user: The user to attribute the status change to (optional)
        
        Returns:
            int: The number of audits that were marked as expired
        """
        today = timezone.now().date()
        
        # Find audits that have passed their end date and are not completed or expired
        expired_audits = AuditRequest.objects.filter(
            end_date__lt=today,
            status__in=[
                AuditStatus.PENDING, 
                AuditStatus.IN_PROGRESS, 
                AuditStatus.PENDING_REVERIFIER
            ]
        )
        
        count = 0
        for audit in expired_audits:
            audit.status = AuditStatus.EXPIRED
            audit.save()
            
            # Create a status history entry
            AuditStatusHistory.objects.create(
                audit_request=audit,
                status=AuditStatus.EXPIRED,
                changed_by=user,
                comments="Audit expired as it passed the end date."
            )
            count += 1
            
        return count
    
    @classmethod
    def reset_audit_status(cls, audit_request, user, comments=""):
        """
        Reset an audit to PENDING status and reset all asset statuses.
        
        Args:
            audit_request: The AuditRequest instance to reset
            user: The user performing the action
            comments: Optional comments about why the audit was reset
        
        Returns:
            bool: True if the audit was reset, False otherwise
        """
        if audit_request.status in [AuditStatus.COMPLETED, AuditStatus.EXPIRED]:
            return False
            
        # Reset all asset statuses
        AuditAsset.objects.filter(audit_request=audit_request).update(
            status=AuditAssetStatus.NO_ACTION,
            verified_by=None,
            verified_at=None,
            remarks="",
            reverified_by=None,
            reverified_at=None,
            reverification_remarks=""
        )
        
        # Reset audit status
        audit_request.status = AuditStatus.PENDING
        audit_request.save()
        
        # Create a status history entry
        AuditStatusHistory.objects.create(
            audit_request=audit_request,
            status=AuditStatus.PENDING,
            changed_by=user,
            comments=comments or "Audit reset to pending status."
        )
        
        return True
    
    @classmethod
    def approve_audit(cls, audit_request, user, comments=""):
        """
        Approve an audit after reverification.
        
        Args:
            audit_request: The AuditRequest instance to approve
            user: The user performing the action
            comments: Optional comments about the approval
        
        Returns:
            bool: True if the audit was approved, False otherwise
        """
        # Check if the audit is in the correct state
        if audit_request.status != AuditStatus.PENDING_REVERIFIER:
            return False
            
        # Check if the user is the assigned re-verifier
        if user != audit_request.re_verifier:
            return False
            
        # Update audit status
        audit_request.status = AuditStatus.COMPLETED
        audit_request.save()
        
        # Create a status history entry
        AuditStatusHistory.objects.create(
            audit_request=audit_request,
            status=AuditStatus.COMPLETED,
            changed_by=user,
            comments=comments or "Audit approved after reverification."
        )
        
        return True
    
    @classmethod
    def decline_audit(cls, audit_request, user, revised_end_date, comments=""):
        """
        Decline an audit after reverification and reset asset statuses.
        
        Args:
            audit_request: The AuditRequest instance to decline
            user: The user performing the action
            revised_end_date: The new end date for the audit
            comments: Optional comments about why the audit was declined
        
        Returns:
            bool: True if the audit was declined, False otherwise
        """
        # Check if the audit is in the correct state
        if audit_request.status != AuditStatus.PENDING_REVERIFIER:
            return False
            
        # Check if the user is the assigned re-verifier
        if user != audit_request.re_verifier:
            return False
            
        # Reset all asset statuses
        AuditAsset.objects.filter(audit_request=audit_request).update(
            status=AuditAssetStatus.NO_ACTION,
            verified_by=None,
            verified_at=None,
            remarks="",
            reverified_by=None,
            reverified_at=None,
            reverification_remarks=""
        )
        
        # Update audit status and end date
        audit_request.status = AuditStatus.PENDING
        audit_request.end_date = revised_end_date
        audit_request.save()
        
        # Create a status history entry
        AuditStatusHistory.objects.create(
            audit_request=audit_request,
            status=AuditStatus.PENDING,
            changed_by=user,
            comments=comments or "Audit declined after reverification and reset to pending status."
        )
        
        return True


class AssetFilterService:
    """
    Service to filter assets based on detailed audit configuration.
    """
    
    @classmethod
    def apply_filters(cls, detailed_config):
        """
        Apply filters to find asset IDs that match the detailed audit configuration.
        
        Args:
            detailed_config: The DetailedAuditConfig instance
        
        Returns:
            list: A list of asset IDs that match the configuration
        """
        from apps.assets.models import Asset  # Import here to avoid circular imports
        
        # Start with all assets
        queryset = Asset.objects.all()
        
        # Apply category filters
        if detailed_config.categories:
            queryset = queryset.filter(asset_category_id__in=detailed_config.categories)
        
        # Apply location filters
        if detailed_config.locations:
            queryset = queryset.filter(location_id__in=detailed_config.locations)
        
        # Apply department filters
        if detailed_config.departments:
            queryset = queryset.filter(department_id__in=detailed_config.departments)
        
        # Apply status filters - handle string values like "active", "inactive"
        if detailed_config.statuses:
            # Check if the statuses are UUIDs or string values
            if all(cls._is_uuid(status) for status in detailed_config.statuses):
                # If they are UUIDs, filter by asset_status_id
                queryset = queryset.filter(asset_status_id__in=detailed_config.statuses)
            else:
                # If they are string values, filter by asset_status__name
                # Create a Q object for case-insensitive matching of each status
                status_q = Q()
                for status in detailed_config.statuses:
                    status_q |= Q(asset_status__name__iexact=status)
                queryset = queryset.filter(status_q)
        
        # Apply condition filters - handle string values like "new", "good", "fair"
        if detailed_config.conditions:
            # Check if the conditions are UUIDs or string values
            if all(cls._is_uuid(condition) for condition in detailed_config.conditions):
                # If they are UUIDs, filter by asset_condition_id
                queryset = queryset.filter(asset_condition_id__in=detailed_config.conditions)
            else:
                # If they are string values, filter by asset_condition__name
                # Create a Q object for case-insensitive matching of each condition
                condition_q = Q()
                for condition in detailed_config.conditions:
                    condition_q |= Q(asset_condition__name__iexact=condition)
                queryset = queryset.filter(condition_q)
        
        return list(queryset.values_list('id', flat=True))
        
    @staticmethod
    def _is_uuid(value):
        """
        Check if a value is a valid UUID.
        
        Args:
            value: The value to check
            
        Returns:
            bool: True if the value is a valid UUID, False otherwise
        """
        import uuid
        try:
            uuid.UUID(str(value))
            return True
        except (ValueError, AttributeError):
            return False
    
    @classmethod
    def create_audit_assets(cls, audit_request):
        """
        Create AuditAsset records for all assets that match the detailed audit configuration.
        
        Args:
            audit_request: The AuditRequest instance
        
        Returns:
            int: The number of AuditAsset records created
        """
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"Creating audit assets for audit request {audit_request.id}")
        
        # Check if this is a detailed audit
        if audit_request.audit_scope != 'detailed':
            logger.info(f"Audit request {audit_request.id} is not a detailed audit, skipping")
            return 0
            
        try:
            detailed_config = DetailedAuditConfig.objects.get(audit_request=audit_request)
            logger.info(f"Found detailed config for audit request {audit_request.id}")
            logger.info(f"Detailed config: categories={detailed_config.categories}, locations={detailed_config.locations}, departments={detailed_config.departments}, statuses={detailed_config.statuses}, conditions={detailed_config.conditions}")
        except DetailedAuditConfig.DoesNotExist:
            logger.warning(f"No detailed config found for audit request {audit_request.id}")
            return 0
            
        # Get matching asset IDs
        matching_asset_ids = cls.apply_filters(detailed_config)
        asset_count = len(matching_asset_ids)
        logger.info(f"Found {asset_count} matching assets for audit request {audit_request.id}")
        
        # Delete audit assets that don't match the filters, excluding extra assets
        deleted_count = AuditAsset.objects.filter(
            audit_request=audit_request,
            is_extra_asset=False
        ).exclude(
            asset_id__in=matching_asset_ids
        ).delete()[0]
        logger.info(f"Deleted {deleted_count} non-matching audit assets for audit request {audit_request.id}")

        # Create AuditAsset records using batch
        existing_asset_ids = set(AuditAsset.objects.filter(
            audit_request=audit_request
        ).values_list('asset_id', flat=True))

        BATCH_SIZE = 5000
        batch = []
        count = 0

        for asset_id in matching_asset_ids:
            if asset_id in existing_asset_ids:
                continue

            batch.append(
                AuditAsset(
                    audit_request=audit_request,
                    asset_id=asset_id,
                    status=AuditAssetStatus.NO_ACTION
                )
            )

            if len(batch) >= BATCH_SIZE:
                AuditAsset.objects.bulk_create(batch)
                count += len(batch)
                batch.clear()

        # insert remaining
        if batch:
            AuditAsset.objects.bulk_create(batch)
            count += len(batch)

        logger.info(f"Created {count} audit asset records for audit request {audit_request.id}")
        return count


class AuditAssetService:

    @staticmethod
    def adjust_extra_asset_status_inconsistency():
        from apps.audits.models import AuditAsset, AuditAssetStatus
        updated = AuditAsset.objects.filter(
            is_extra_asset=True
        ).exclude(
            status=AuditAssetStatus.EXTRA
        ).update(status=AuditAssetStatus.EXTRA)
        return updated