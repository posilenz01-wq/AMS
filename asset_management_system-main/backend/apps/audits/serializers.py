from rest_framework import serializers
from django.utils import timezone
from apps.audits.models import (
    AuditRequest, DetailedAuditConfig, SpecificAssetAuditConfig,
    AuditAsset, AuditAssetStatus, AuditStatusHistory
)
from apps.assets.warranties.models import AssetWarranty
from apps.assets.warranties.serializers import AssetWarrantySerializer
from apps.users.serializers import UserDropDownSerializer
from apps.core.utils.mixins import ReadOnlySerializerMixin
from apps.custom_forms.mixins import CustomFieldDataSerializerMixin
from apps.audits.services import AssetFilterService
from apps.assets.models import Asset
from apps.core.enums import PermissionAction, PermissionEntityType
from apps.core.company_context import get_current_company_id
from django.db import connection

class AuditRequestSerializer(CustomFieldDataSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the AuditRequest model.
    """
    created_by_name = serializers.SerializerMethodField()
    assigned_auditor_id = serializers.SerializerMethodField()
    assigned_auditor_name = serializers.SerializerMethodField()
    re_verifier_name = serializers.SerializerMethodField()
    total_assets = serializers.SerializerMethodField()
    verified_assets = serializers.SerializerMethodField()
    pending_assets = serializers.SerializerMethodField()
    extra_assets = serializers.SerializerMethodField()
    detailed_config = serializers.SerializerMethodField()
    categories = serializers.SerializerMethodField()
    locations = serializers.SerializerMethodField()
    departments = serializers.SerializerMethodField()
    statuses = serializers.SerializerMethodField()
    conditions = serializers.SerializerMethodField()

    class Meta:
        model = AuditRequest
        fields = [
            'id', 'name', 'audit_type', 'audit_scope', 'start_date', 'end_date',
            'status', 'visible_fields', 'created_by', 'created_by_name',
            'created_at', 'updated_at', 'assigned_auditor', 'assigned_auditor_name',
            'assigned_auditor_id', 're_verifier', 're_verifier_name', 'company',
            'total_assets', 'verified_assets', 'pending_assets', 'extra_assets',
            'detailed_config', 'custom_fields',
            'categories', 'locations', 'departments', 'statuses', 'conditions',
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at']

    def validate_assigned_auditor(self, value):
        if not value:
            return value

        # value is already a resolved User instance (PrimaryKeyRelatedField),
        # so check has_app_access directly on it rather than re-querying.
        from apps.core.validators import validate_user_has_app_access
        validate_user_has_app_access(value, label="auditors")
        return value

    def validate_re_verifier(self, value):
        if not value:
            return value

        from apps.core.validators import validate_user_has_app_access
        validate_user_has_app_access(value, label="re-verifiers")
        return value

    def get_created_by_name(self, obj):
        if obj.created_by:
            return f"{obj.created_by.first_name} {obj.created_by.last_name}".strip() or obj.created_by.username
        return None

    def get_assigned_auditor_id(self, obj):
        if obj.assigned_auditor:
            return obj.assigned_auditor.auth0_user_id
        return None

    def get_assigned_auditor_name(self, obj):
        if obj.assigned_auditor:
            return f"{obj.assigned_auditor.first_name} {obj.assigned_auditor.last_name}".strip() or obj.assigned_auditor.username
        return None

    def get_re_verifier_name(self, obj):
        if obj.re_verifier:
            return f"{obj.re_verifier.first_name} {obj.re_verifier.last_name}".strip() or obj.re_verifier.username
        return None

    def get_total_assets(self, obj):
        if hasattr(obj, 'total_assets_count'):
            return obj.total_assets_count
        return obj.audit_assets.count() # if base queryset is not annotated, this will hit the database for each audit request, but if it is annotated, it will use the annotated value

    def get_verified_assets(self, obj):
        if hasattr(obj, 'verified_assets_count'):
            return obj.verified_assets_count
        return obj.audit_assets.exclude(status=AuditAssetStatus.NO_ACTION).count()

    def get_pending_assets(self, obj):
        if hasattr(obj, 'pending_assets_count'):
            return obj.pending_assets_count
        return obj.audit_assets.filter(status=AuditAssetStatus.NO_ACTION).count()

    def get_extra_assets(self, obj):
        if hasattr(obj, 'extra_assets_count'):
            return obj.extra_assets_count
        return obj.audit_assets.filter(status=AuditAssetStatus.EXTRA).count()

    def get_detailed_config(self, obj):
        """
        Get detailed audit configuration if audit_scope is 'detailed'.
        """
        if obj.audit_scope == 'detailed':
            try:
                # Try to get the detailed config, handling both prefetched and non-prefetched cases
                if hasattr(obj, 'detailed_config'):
                    config = obj.detailed_config
                else:
                    # Fallback to database query if not prefetched
                    config = DetailedAuditConfig.objects.filter(audit_request=obj).first()
                
                if config:
                    return {
                        'id': str(config.id),
                        'audit_request': str(config.audit_request.id),
                        'categories': self._get_reference_names('categories.AssetCategory', config.categories),
                        'locations': self._get_reference_names('master.Location', config.locations),
                        'departments': self._get_reference_names('company.Department', config.departments),
                        'statuses': self._get_reference_names('master.AssetStatus', config.statuses),
                        'conditions': self._get_reference_names('master.AssetCondition', config.conditions)
                    }
            except Exception as e:
                # Log the exception for debugging
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error getting detailed config for audit {obj.id}: {e}")
                return None
        return None

    def _get_detailed_config(self, obj):
        # Resolve the linked DetailedAuditConfig once per instance, mirroring get_detailed_config.
        if obj.audit_scope != 'detailed':
            return None
        if hasattr(obj, 'detailed_config'):
            try:
                return obj.detailed_config
            except DetailedAuditConfig.DoesNotExist:
                return None
        return DetailedAuditConfig.objects.filter(audit_request=obj).first()

    def _get_config_ids(self, obj, field):
        config = self._get_detailed_config(obj)
        if not config:
            return []
        return [str(i) for i in (getattr(config, field, None) or [])]

    def get_categories(self, obj):
        return self._get_config_ids(obj, 'categories')

    def get_locations(self, obj):
        return self._get_config_ids(obj, 'locations')

    def get_departments(self, obj):
        return self._get_config_ids(obj, 'departments')

    def get_statuses(self, obj):
        return self._get_config_ids(obj, 'statuses')

    def get_conditions(self, obj):
        return self._get_config_ids(obj, 'conditions')

    def _get_reference_names(self, model_path, ids):
        """
        Helper method to get names for reference IDs, preserving the order of ids.
        """
        if not ids:
            return []

        try:
            from django.apps import apps
            app_label, model_name = model_path.split('.')
            model_class = apps.get_model(app_label, model_name)

            name_by_id = dict(
                model_class.objects.filter(id__in=ids).values_list('id', 'name')
            )
            # Preserve the order of the input ids; cast keys to str for comparison
            # because JSONField may store ids as strings while model pks may be UUIDs.
            ordered = []
            for raw_id in ids:
                name = name_by_id.get(raw_id)
                if name is None:
                    # Try string/uuid coercion
                    for k, v in name_by_id.items():
                        if str(k) == str(raw_id):
                            name = v
                            break
                if name is not None:
                    ordered.append(name)
            return ordered
        except Exception:
            return []

    def create(self, validated_data):
        """
        Create a new audit request with the current user as created_by.
        """
        user = self.context['request'].user
        validated_data['created_by'] = user
        return super().create(validated_data)

class AuditRequestListSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the AuditRequest model used in lists.
    """
    audited_by = UserDropDownSerializer(source='assigned_auditor', read_only=True)

    class Meta:
        model = AuditRequest
        fields = [
            'id', 'name', 'audit_type', 'audit_scope', 'start_date', 'end_date',
            'status', 'audited_by'
        ]

class AuditRequestMobileSerializer(CustomFieldDataSerializerMixin, ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Mobile-friendly serializer for the AuditRequest model.
    """
    created_by_name = serializers.SerializerMethodField()
    assigned_auditor_name = serializers.SerializerMethodField()
    re_verifier_name = serializers.SerializerMethodField()
    specific_config_id = serializers.SerializerMethodField()
    detailed_config_id = serializers.SerializerMethodField()
    total_assets = serializers.SerializerMethodField()
    verified_assets = serializers.SerializerMethodField()
    pending_assets = serializers.SerializerMethodField()
    extra_assets = serializers.SerializerMethodField()

    class Meta:
        model = AuditRequest
        fields = [
            'id', 'name', 'audit_type', 'audit_scope', 'start_date', 'end_date', 'status',
            'created_by', 'created_by_name', 'assigned_auditor', 'assigned_auditor_name',
            're_verifier', 're_verifier_name', 'specific_config_id', 'detailed_config_id',
            'total_assets', 'verified_assets', 'pending_assets', 'extra_assets'
        ]

    def get_created_by_name(self, obj):
        if obj.created_by:
            return f"{obj.created_by.first_name} {obj.created_by.last_name}".strip() or obj.created_by.username
        return None

    def get_assigned_auditor_name(self, obj):
        if obj.assigned_auditor:
            return f"{obj.assigned_auditor.first_name} {obj.assigned_auditor.last_name}".strip() or obj.assigned_auditor.username
        return None

    def get_re_verifier_name(self, obj):
        if obj.re_verifier:
            return f"{obj.re_verifier.first_name} {obj.re_verifier.last_name}".strip() or obj.re_verifier.username
        return None

    def get_specific_config_id(self, obj):
        if hasattr(obj, 'specific_config'):
            return str(obj.specific_config.id)
        return None

    def get_detailed_config_id(self, obj):
        if hasattr(obj, 'detailed_config'):
            return str(obj.detailed_config.id)
        return None

    def get_total_assets(self, obj):
        if hasattr(obj, 'total_assets_count'):
            return obj.total_assets_count
        return obj.audit_assets.count()

    def get_verified_assets(self, obj):
        if hasattr(obj, 'verified_assets_count'):
            return obj.verified_assets_count
        return obj.audit_assets.exclude(status=AuditAssetStatus.NO_ACTION).count()

    def get_pending_assets(self, obj):
        if hasattr(obj, 'pending_assets_count'):
            return obj.pending_assets_count
        return obj.audit_assets.filter(status=AuditAssetStatus.NO_ACTION).count()

    def get_extra_assets(self, obj):
        if hasattr(obj, 'extra_assets_count'):
            return obj.extra_assets_count
        return obj.audit_assets.filter(status=AuditAssetStatus.EXTRA).count()

class DetailedAuditConfigSerializer(serializers.ModelSerializer):
    """
    Serializer for the DetailedAuditConfig model.
    """
    class Meta:
        model = DetailedAuditConfig
        fields = [
            'id', 'audit_request', 'categories', 'locations',
            'departments', 'statuses', 'conditions'
        ]
        
    def validate_audit_request(self, value):
        """
        Validate that the audit request has a detailed audit scope.
        """
        if value.audit_scope != 'detailed':
            raise serializers.ValidationError(
                "Detailed audit configuration can only be created for audit requests with 'detailed' scope."
            )
        return value
        
    def create(self, validated_data):
        """
        Create a new detailed audit configuration and apply filters to create audit assets.
        """
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"Creating detailed audit config: {validated_data}")
        
        # Create the detailed audit configuration
        detailed_config = super().create(validated_data)
        
        # Apply filters and create audit assets
        count = AssetFilterService.create_audit_assets(detailed_config.audit_request)
        logger.info(f"Created {count} audit assets for audit request {detailed_config.audit_request.id}")
        
        # If no assets were created, include all assets for the company
        if count == 0:
            company = detailed_config.audit_request.created_by.company
            logger.info(f"No assets matched the filters, including all assets for company {company.id}")
            
            # Create audit assets for all assets in the company
            assets = Asset.objects.filter(company=company)
            new_count = 0
            for asset in assets:
                # Check if an AuditAsset record already exists for this asset and audit
                if not AuditAsset.objects.filter(audit_request=detailed_config.audit_request, asset=asset).exists():
                    AuditAsset.objects.create(
                        audit_request=detailed_config.audit_request,
                        asset=asset,
                        status=AuditAssetStatus.NO_ACTION
                    )
                    new_count += 1
            
            logger.info(f"Created {new_count} audit assets for all assets in company {company.id}")
        
        return detailed_config
        
    def update(self, instance, validated_data):
        """
        Update the detailed audit configuration and apply filters to create audit assets.
        """
        # Update the detailed audit configuration
        instance = super().update(instance, validated_data)
        
        # Remove existing audit assets for this audit request that aren't extra assets
        AuditAsset.objects.filter(
            audit_request=instance.audit_request,
            is_extra_asset=False
        ).delete()
        
        # Apply filters and create new audit assets
        AssetFilterService.create_audit_assets(instance.audit_request)
        
        return instance


class AuditAssetSerializer(serializers.ModelSerializer):
    """
    Serializer for the AuditAsset model.
    """
    asset_tag = serializers.SerializerMethodField()
    rfid_epc_id = serializers.SerializerMethodField()
    asset_name = serializers.SerializerMethodField()
    verified_by_name = serializers.SerializerMethodField()
    reverified_by_name = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    asset_category = serializers.SerializerMethodField()
    asset_department = serializers.SerializerMethodField()
    verification_status = serializers.SerializerMethodField()
    asset_condition = serializers.SerializerMethodField()
    serial_number = serializers.SerializerMethodField()
    manufacturer = serializers.SerializerMethodField()
    model = serializers.SerializerMethodField()
    purchase_date = serializers.SerializerMethodField()
    cost = serializers.SerializerMethodField()
    warranty_expiration = serializers.SerializerMethodField()
    assigned_to = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()
    asset_status = serializers.SerializerMethodField()
    scanned_location_detail = serializers.SerializerMethodField()
    is_transferable = serializers.SerializerMethodField()

    class Meta:
        model = AuditAsset
        fields = [
            'id', 'audit_request', 'asset', 'asset_tag', 'rfid_epc_id', 'asset_name', 'status', 'status_display',
            'verified_by', 'verified_by_name', 'verified_at', 'remarks', 'is_extra_asset',
            'reverified_by', 'reverified_by_name', 'reverified_at', 'reverification_remarks',
            'asset_category', 'asset_department', 'verification_status',
            'asset_condition', 'serial_number', 'manufacturer', 'model', 'purchase_date',
            'cost', 'warranty_expiration', 'assigned_to', 'location', 'asset_status',
            'scanned_latitude', 'scanned_longitude', 'scanned_location', 'scanned_location_detail',
            'is_transferable',
            'scanned_tag', 'scan_type',
        ]
        read_only_fields = ['verified_at', 'reverified_at']

    def get_asset_tag(self, obj):
        if obj.asset:
            return str(obj.asset.asset_tag)
        return None

    def get_rfid_epc_id(self, obj):
        if obj.asset:
            return str(obj.asset.rfid_epc_id)
        return None

    def get_asset_name(self, obj):
        if obj.asset:
            return str(obj.asset.asset_name)
        return None
        
    def get_asset_category(self, obj):
        if obj.asset and obj.asset.asset_category:
            return obj.asset.asset_category.name
        return None   
    
    def get_asset_department(self, obj):
        if obj.asset and obj.asset.department:
            return obj.asset.department.name
        return None

    def get_asset_condition(self, obj):
        if obj.asset and obj.asset.asset_condition:
            return obj.asset.asset_condition.name
        return None

    def get_serial_number(self, obj):
        if obj.asset:
            return obj.asset.serial_number
        return None

    def get_manufacturer(self, obj):
        if obj.asset and obj.asset.manufacturer:
            return obj.asset.manufacturer.name
        return None

    def get_model(self, obj):
        if obj.asset and obj.asset.model:
            return obj.asset.model.name
        return None
    
    def get_location(self, obj):
        if obj.asset and obj.asset.location:
            return {
                "id": str(obj.asset.location.id),
                "name": obj.asset.location.name,
                "location_hierarchy": obj.asset.location.location_hierarchy if obj.asset.location.location_hierarchy else None
            }
        return None

    def get_asset_status(self, obj):
        if obj.asset and hasattr(obj.asset, 'asset_status') and obj.asset.asset_status:
            return obj.asset.asset_status.name
        return None

    def get_purchase_date(self, obj):
        if obj.asset:
            return obj.asset.purchase_date
        return None

    def get_cost(self, obj):
        if obj.asset:
            return obj.asset.purchase_value
        return None

    def get_warranty_expiration(self, obj):
        if obj.asset:
            warranty = AssetWarranty.objects.filter(asset=obj.asset).order_by("-created_at")
            warranty_data = AssetWarrantySerializer(warranty, many=True).data
            return warranty_data[0].get('warranty_to') if warranty_data else None
        return None

    def get_assigned_to(self, obj):
        if obj.asset and obj.asset.assigned_to:
            return f"{obj.asset.assigned_to.first_name} {obj.asset.assigned_to.last_name}".strip() or obj.asset.assigned_to.username
        return None

    def get_scanned_location_detail(self, obj):
        if obj.scanned_location:
            return {
                "id": str(obj.scanned_location.id),
                "name": obj.scanned_location.name,
                "location_hierarchy": obj.scanned_location.location_hierarchy,
            }
        return None

    def get_verified_by_name(self, obj):
        if obj.verified_by:
            return f"{obj.verified_by.first_name} {obj.verified_by.last_name}".strip() or obj.verified_by.username
        return None
        
    def get_reverified_by_name(self, obj):
        if obj.reverified_by:
            return f"{obj.reverified_by.first_name} {obj.reverified_by.last_name}".strip() or obj.reverified_by.username
        return None
            
    def get_verification_status(self, obj):
        # Map backend status values to frontend verification_status values
        status_mapping = {
            'no_action': 'pending',
            'present': 'present',
            'not_present': 'not_present',
            'invalid': 'invalid',
            'extra': 'extra'
        }
        return status_mapping.get(obj.status, 'pending')
        
    def get_status_display(self, obj):
        status_mapping = {
            'no_action': 'Pending',
            'present': 'Present',
            'not_present': 'Not Present',
            'invalid': 'Invalid',
            'extra': 'Extra'
        }
        return status_mapping.get(obj.status, obj.status)

    def get_is_transferable(self, obj):
        """
        Determine if an audit asset is transferable.

        An audit asset is transferable when:
        1. Status is 'extra' and it has a scanned location (indicating location mismatch), which allows for transfer to correct location or return to inventory.
        2. Asset has a scanned location (indicating location mismatch)
        3. User has RBAC permission for asset transfer

        Returns:
            bool: True if asset is transferable, False otherwise
        """
        # Check if status is 'extra' and scanned_location exists
        if obj.status != AuditAssetStatus.EXTRA or not obj.scanned_location:
            return False

        # Check if user has ASSET_TRANSFER permission with 'edit' action
        try:
            request = self.context.get('request')
            if not request or not request.user:
                return False

            # Get current company ID from context
            company_id = get_current_company_id()
            if not company_id:
                return False

            # Build entity IDs dict from context (set by AuditAssetViewSet.list)
            # Falls back to the asset's own IDs for retrieve/other actions
            asset_entity_ids = self.context.get('asset_entity_ids')
            if asset_entity_ids is None and obj.asset:
                asset_entity_ids = {
                    'category_ids': [obj.asset.asset_category_id] if obj.asset.asset_category_id else [],
                    'location_ids': [obj.asset.location_id] if obj.asset.location_id else [],
                    'department_ids': [obj.asset.department_id] if obj.asset.department_id else [],
                    'status_ids': [obj.asset.asset_status_id] if obj.asset.asset_status_id else [],
                }

            category_ids = (asset_entity_ids or {}).get('category_ids', [])
            if obj.asset.asset_category_id not in category_ids:
                return False

            location_ids = (asset_entity_ids or {}).get('location_ids', [])
            if obj.asset.location_id not in location_ids:
                return False

            department_ids = (asset_entity_ids or {}).get('department_ids', [])
            if obj.asset.department_id not in department_ids:
                return False

            status_ids = (asset_entity_ids or {}).get('status_ids', [])
            if obj.asset.asset_status_id not in status_ids:
                return False

            # Check if user has permission to edit (transfer) assets
            # ASSET_TRANSFER permission should allow initiating transfer requests
            if not request.user.has_permission(
                company_id,
                PermissionAction.EDIT.value,
                PermissionEntityType.ASSET_TRANSFER.value
            ):
                return False


            return True
        except Exception:
            # If any error occurs during permission check, default to False
            return False

    def update(self, instance, validated_data):
        """
        Update the audit asset and set verified_by and verified_at if status is changed.
        """
        if 'status' in validated_data and validated_data['status'] != instance.status:
            user = self.context['request'].user
            validated_data['verified_by'] = user
            validated_data['verified_at'] = timezone.now()
        return super().update(instance, validated_data)

class AuditAssetMobileSerializer(ReadOnlySerializerMixin, AuditAssetSerializer):
    asset_category = serializers.SerializerMethodField()

    class Meta(AuditAssetSerializer.Meta):
        fields = [
            "id", "asset_tag", "asset", "asset_name", "asset_category", "status", "status_display",
            "assigned_to", "verified_by", "verified_by_name", "verified_at", "verification_status",
            "reverified_by", "reverified_by_name", "reverified_at", "reverification_remarks",
            "scanned_tag", "scan_type", "scanned_location_detail",
            "is_transferable"
        ]

    def get_asset_category(self, obj):
        asset = getattr(obj, "asset", None)
        if not asset:
            return None
        asset_category = getattr(asset, "asset_category", None)
        if not asset_category:
            return None
        return getattr(asset_category, "name", None)

class SpecificAssetAuditConfigSerializer(serializers.ModelSerializer):
    """
    Serializer for the SpecificAssetAuditConfig model.
    """
    assets_count = serializers.SerializerMethodField()

    class Meta:
        model = SpecificAssetAuditConfig
        fields = ['id', 'audit_request', 'assets_count', 'assets']

    def get_assets_count(self, obj):
        return obj.assets.count()
        
    def validate_audit_request(self, value):
        """
        Validate that the audit request has a specific asset audit scope.
        """
        if value.audit_scope != 'specific':
            raise serializers.ValidationError(
                "Specific asset audit configuration can only be created for audit requests with 'specific' scope."
            )
        return value
        
    def create(self, validated_data):
        """
        Create a new specific asset audit configuration and associate assets with it.
        If no assets are specified, include all assets for the company.
        """
        import logging
        logger = logging.getLogger(__name__)
        
        assets_data = validated_data.pop('assets', [])
        logger.info(f"Creating specific asset audit config with assets: {assets_data}")
        
        # Create the specific asset audit configuration
        specific_config = super().create(validated_data)
        
        # Get the company from the audit request
        company = specific_config.audit_request.created_by.company
        logger.info(f"Filtering assets by company: {company}")
        
        # If no assets are specified, include all assets for the company
        if not assets_data:
            logger.info("No assets specified, including all assets for the company")
            
            # Get all assets for the company
            asset_count = Asset.objects.filter(company=company).count()
            logger.info(f"Total assets for company {company}: {asset_count}")
            
            if asset_count == 0:
                logger.warning(f"No assets found for company {company}!")
                # Log the SQL query that would be executed
                query = str(Asset.objects.filter(company=company).query)
                logger.info(f"Asset query: {query}")
                
                # Check if there are any assets at all
                total_assets = Asset.objects.count()
                logger.info(f"Total assets across all companies: {total_assets}")
                
                # Check if there are any tables in the database
                with connection.cursor() as cursor:
                    cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
                    tables = cursor.fetchall()
                    logger.info(f"Tables in database: {tables}")
            
            # Get all assets for the company
            all_assets = Asset.objects.filter(company=company)
            
            # Create AuditAsset records for all assets
            asset_count = 0
            for asset in all_assets:
                AuditAsset.objects.create(
                    audit_request=specific_config.audit_request,
                    specific_config=specific_config,
                    asset=asset,
                    status=AuditAssetStatus.NO_ACTION
                )
                asset_count += 1
            
            logger.info(f"Added {asset_count} assets to audit {specific_config.audit_request.id}")
        else:
            logger.info(f"Adding {len(assets_data)} specific assets")
            # Associate specified assets with the audit request
            for asset_id in assets_data:
                try:
                    asset = Asset.objects.get(id=asset_id)
                    # Create an AuditAsset record for this asset and audit request
                    AuditAsset.objects.create(
                        audit_request=specific_config.audit_request,
                        specific_config=specific_config,
                        asset=asset,
                        status=AuditAssetStatus.NO_ACTION
                    )
                except Asset.DoesNotExist:
                    logger.error(f"Asset with ID {asset_id} does not exist")
        
        # Double-check how many assets were actually created
        actual_count = AuditAsset.objects.filter(audit_request=specific_config.audit_request).count()
        logger.info(f"Actual audit assets created: {actual_count}")
        
        return specific_config
        
    def update(self, instance, validated_data):
        """
        Update the specific asset audit configuration and its associated assets.
        If no assets are specified, include all assets.
        """
        import logging
        logger = logging.getLogger(__name__)
        
        assets_data = validated_data.pop('assets', None)
        logger.info(f"Updating specific asset audit config with assets: {assets_data}")
        
        # Update the specific asset audit configuration
        instance = super().update(instance, validated_data)
        
        # If assets were provided or explicitly set to empty, update the associated assets
        if assets_data is not None:
            logger.info("Updating assets for audit")
            # Remove existing audit assets for this specific config
            deleted_count = AuditAsset.objects.filter(specific_config=instance).delete()[0]
            logger.info(f"Deleted {deleted_count} existing audit assets")
            
            # If assets_data is empty, include all assets for the company
            if not assets_data:
                logger.info("No assets specified in update, including all assets for the company")
                
                # Get the company from the audit request
                company = instance.audit_request.created_by.company
                logger.info(f"Filtering assets by company: {company}")
                
                # Get all assets for the company
                all_assets = Asset.objects.filter(company=company)
                asset_count = all_assets.count()
                logger.info(f"Found {asset_count} total assets for company {company} to add")
                
                # Create AuditAsset records for all assets
                created_count = 0
                for asset in all_assets:
                    AuditAsset.objects.create(
                        audit_request=instance.audit_request,
                        specific_config=instance,
                        asset=asset,
                        status=AuditAssetStatus.NO_ACTION
                    )
                    created_count += 1
                
                logger.info(f"Added {created_count} assets to audit {instance.audit_request.id}")
            else:
                logger.info(f"Adding {len(assets_data)} specific assets in update")
                # Associate specified assets with the audit request
                for asset_id in assets_data:
                    try:
                        asset = Asset.objects.get(id=asset_id)
                        # Create an AuditAsset record for this asset and audit request
                        AuditAsset.objects.create(
                            audit_request=instance.audit_request,
                            specific_config=instance,
                            asset=asset,
                            status=AuditAssetStatus.NO_ACTION
                        )
                    except Asset.DoesNotExist:
                        logger.error(f"Asset with ID {asset_id} does not exist")
            
            # Double-check how many assets were actually created
            actual_count = AuditAsset.objects.filter(audit_request=instance.audit_request).count()
            logger.info(f"Actual audit assets after update: {actual_count}")
        
        return instance


class AuditStatusHistorySerializer(serializers.ModelSerializer):
    """
    Serializer for the AuditStatusHistory model.
    """
    changed_by_name = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    audit_request_name = serializers.SerializerMethodField()

    class Meta:
        model = AuditStatusHistory
        fields = [
            'id', 'audit_request', 'audit_request_name', 'status', 'status_display',
            'changed_by', 'changed_by_name', 'changed_at', 'comments'
        ]
        read_only_fields = ['changed_at']

    def get_changed_by_name(self, obj):
        if obj.changed_by:
            return f"{obj.changed_by.first_name} {obj.changed_by.last_name}".strip() or obj.changed_by.username
        return None
        
    def get_status_display(self, obj):
        return obj.get_status_display()
        
    def get_audit_request_name(self, obj):
        return obj.audit_request.name

    def create(self, validated_data):
        """
        Create a new audit status history entry with the current user as changed_by.
        """
        user = self.context['request'].user
        validated_data['changed_by'] = user
        return super().create(validated_data)
    

class AuditAssetReportSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """"
    # Convert to list of dictionaries
        for audit_asset in queryset:
            # Determine the outcome
            if audit_asset.is_extra_asset:
                outcome_value = "Extra Asset"
            else:
                outcome_value = dict(AuditAssetStatus.choices).get(audit_asset.status, "No Action")
            
            # Determine the audited by and audited date
            audited_by_value = None
            audited_date_value = None
            
            if audit_asset.reverified_by and audit_asset.reverified_at:
                audited_by_value = audit_asset.reverified_by.email
                audited_date_value = audit_asset.reverified_at.isoformat() if audit_asset.reverified_at else None
            elif audit_asset.verified_by and audit_asset.verified_at:
                audited_by_value = audit_asset.verified_by.email
                audited_date_value = audit_asset.verified_at.isoformat() if audit_asset.verified_at else None
            
            data.append({
                'audit_id': str(audit_asset.audit_request.id),
                'audit_name': audit_asset.audit_request.name,
                'audit_type': dict(audit_asset.audit_request._meta.get_field('audit_type').choices).get(
                    audit_asset.audit_request.audit_type, audit_asset.audit_request.audit_type
                ),
                'audited_by': audited_by_value,
                'audited_date': audited_date_value,
                'asset_code': audit_asset.asset.asset_tag,
                'asset_name': audit_asset.asset.asset_name,
                'category': audit_asset.asset.asset_category.name if audit_asset.asset.asset_category else None,
                'location': audit_asset.asset.location.name if audit_asset.asset.location else None,
                'outcome': outcome_value,
                'remarks': audit_asset.remarks if not audit_asset.reverification_remarks else audit_asset.reverification_remarks
            })
        
        logger.info(f"Found {len(data)} audit assets for report")

    Serializer for Audit Asset Report entries.

    This serializer transforms AuditAsset model instances into audit report format
    with calculated outcome status and auditor information.
    """
    sno = serializers.SerializerMethodField()
    audit_id = serializers.SerializerMethodField()
    audit_name = serializers.SerializerMethodField()
    audit_type = serializers.SerializerMethodField()
    audited_by = serializers.SerializerMethodField()
    audited_date = serializers.SerializerMethodField()
    asset_code = serializers.SerializerMethodField()
    asset_name = serializers.SerializerMethodField()
    category = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()
    outcome = serializers.SerializerMethodField()
    remarks = serializers.SerializerMethodField()

    class Meta:
        model = AuditAsset
        fields = [
            'sno',
            'audit_id',
            'audit_name',
            'audit_type',
            'audited_by',
            'audited_date',
            'asset_code',
            'asset_name',
            'category',
            'location',
            'outcome',
            'remarks',
        ]

    def get_sno(self, obj):

        return obj.sno

    def get_audit_id(self, obj):
        return str(obj.audit_request.id)
    
    def get_audit_name(self, obj):
        return obj.audit_request.name
    
    def get_audit_type(self, obj):
        return dict(obj.audit_request._meta.get_field('audit_type').choices).get(
            obj.audit_request.audit_type, obj.audit_request.audit_type
        )
    
    def get_audited_by(self, obj):
        if obj.reverified_by:
            return obj.reverified_by.email
        elif obj.verified_by:
            return obj.verified_by.email
        return None
    
    def get_audited_date(self, obj):
        if obj.reverified_at:
            return obj.reverified_at.isoformat()
        elif obj.verified_at:
            return obj.verified_at.isoformat()
        return None
    
    def get_asset_code(self, obj):
        if obj.asset:
            return obj.asset.asset_tag
        return None
    
    def get_asset_name(self, obj):
        if obj.asset:
            return obj.asset.asset_name
        return None
    
    def get_category(self, obj):
        if obj.asset and obj.asset.asset_category:
            return obj.asset.asset_category.name
        return None
    
    def get_location(self, obj):
        if obj.asset and obj.asset.location:
            return obj.asset.location.name
        return None
    
    def get_outcome(self, obj):
        if obj.is_extra_asset:
            return "Extra Asset"
        return dict(AuditAssetStatus.choices).get(obj.status, "No Action")
    
    def get_remarks(self, obj):
        if obj.reverification_remarks:
            return obj.reverification_remarks
        return obj.remarks or ""
    

class AuditRequestReportSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):

    """
    Docstring for AuditRequestReportSerializer
    # Convert to list of dictionaries
    for audit_request in queryset:
        data.append({
            'audit_id': str(audit_request.id),
            'audit_name': audit_request.name,
            'audit_type': dict(audit_request._meta.get_field('audit_type').choices).get(
                audit_request.audit_type, audit_request.audit_type
            ),
            'audit_user': audit_request.assigned_auditor.email if audit_request.assigned_auditor else None,
            'reverifier': audit_request.re_verifier.email if audit_request.re_verifier else None,
            'outcome': dict(audit_request._meta.get_field('status').choices).get(
                audit_request.status, audit_request.status
            ),
            'start_date': audit_request.start_date.isoformat() if audit_request.start_date else None,
            'end_date': audit_request.end_date.isoformat() if audit_request.end_date else None,
            'created_by': audit_request.created_by.email if audit_request.created_by else None,
            'created_at': audit_request.created_at.isoformat() if audit_request.created_at else None,
        })
    
    """
    sno = serializers.SerializerMethodField()
    audit_id = serializers.SerializerMethodField()
    audit_name = serializers.SerializerMethodField()
    audit_type = serializers.SerializerMethodField()
    audit_user = serializers.SerializerMethodField()
    reverifier = serializers.SerializerMethodField()
    outcome = serializers.SerializerMethodField()
    start_date = serializers.SerializerMethodField()
    end_date = serializers.SerializerMethodField()
    created_by = serializers.CharField(source="created_by.get_full_name", read_only=True)
    created_at = serializers.SerializerMethodField()

    class Meta:
        model = AuditRequest
        fields = [
            'sno',
            'audit_id',
            'audit_name',
            'audit_type',
            'audit_user',
            'reverifier',
            'outcome',
            'start_date',
            'end_date',
            'created_by',
            'created_at'
        ]

    def get_sno(self, obj):
        return obj.sno

    def get_audit_id(self, obj):
        return str(obj.id)
    
    def get_audit_name(self, obj):
        return obj.name
    
    def get_audit_type(self, obj):
        return dict(obj._meta.get_field('audit_type').choices).get(
            obj.audit_type, obj.audit_type
        )
    
    def get_audit_user(self, obj):
        if obj.assigned_auditor:
            return obj.assigned_auditor.email
        return None
    
    def get_reverifier(self, obj):
        if obj.re_verifier:
            return obj.re_verifier.email
        return None
    
    def get_outcome(self, obj):
        return dict(obj._meta.get_field('status').choices).get(
            obj.status, obj.status
        )

    def get_start_date(self, obj):
        if obj.start_date:
            return obj.start_date.isoformat()
        return None
    
    def get_end_date(self, obj):

        if obj.end_date:
            return obj.end_date.isoformat()
        return None
    
    def get_created_by(self, obj):
        if obj.created_by:
            return obj.created_by.email
        return None
    
    def get_created_at(self, obj):
        if obj.created_at:
            return obj.created_at.isoformat()
        return None


