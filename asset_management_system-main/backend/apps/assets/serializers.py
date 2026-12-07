"""
Serializers for the assets app.
"""

import re
from datetime import date
from apps.audits.models import AuditRequest
from apps.schedule.models import Activity
from apps.assets.warranties.models import AssetWarranty
from apps.assets.warranties.serializers import AssetWarrantySerializer, AssetWarrantyListSerializer
from apps.assets.purchase_info.serializers import AssetPurchaseInfoSerializer
from apps.assets.financial_info.serializers import AssetFinancialInfoSerializer
from rest_framework import serializers
from apps.assets.models import (
    Asset,
    SystemIntegration,
)

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.users.serializers import UserDropDownSerializer
from apps.core.utils.mixins import ReadOnlySerializerMixin
from apps.core.storage.mixins import GalleryDocumentSerializerMixin
from apps.documents.serializers import DocumentMobileSerializer
from apps.core.utils.mixins import BulkCreateModeMixin
from apps.assets.depreciations.services.calculation_service import (
    calculate_net_book_value
)
from apps.custom_forms.mixins import CustomFieldDataSerializerMixin


class AssetBasicInfoSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the Asset model.
    """

    class Meta:
        model = Asset
        fields = "__all__"


class AssetSerializer(BulkCreateModeMixin, CustomFieldDataSerializerMixin, GalleryDocumentSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for the Asset model.
    """

    asset_category_detail = serializers.SerializerMethodField()
    asset_status_detail = serializers.SerializerMethodField()
    asset_condition_detail = serializers.SerializerMethodField()
    parent_asset_detail = serializers.SerializerMethodField()
    manufacturer_detail = serializers.SerializerMethodField()
    model_detail = serializers.SerializerMethodField()
    location_detail = serializers.SerializerMethodField()
    last_scanned_location_detail = serializers.SerializerMethodField()
    department_detail = serializers.SerializerMethodField()
    assigned_to_detail = UserDropDownSerializer(source="assigned_to", read_only=True)
    warranties_detail = serializers.SerializerMethodField()
    purchase_info_detail = serializers.SerializerMethodField()
    financial_info_detail = serializers.SerializerMethodField()

    total_expense = serializers.SerializerMethodField()

    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    updated_by_detail = UserDropDownSerializer(source="updated_by", read_only=True)

    class Meta:
        model = Asset
        fields = [
            "id",
            "asset_tag",
            "asset_name",
            "company",
            "description",
            "asset_category",
            "asset_category_detail",
            "asset_status",
            "asset_status_detail",
            "asset_condition",
            "asset_condition_detail",
            "parent_asset",
            "parent_asset_detail",
            "manufacturer",
            "manufacturer_detail",
            "model",
            "model_detail",
            "serial_number",
            "purchase_value",
            "current_value",
            "purchase_date",
            "location",
            "location_detail",
            "last_scanned_location",
            "last_scanned_location_detail",
            "last_scanned_at",
            "department",
            "department_detail",
            "assigned_to",
            "assigned_to_detail",
            "assigned_to_email",
            "warranties_detail",
            "purchase_info_detail",
            "financial_info_detail",
            "total_expense",
            "rfid_epc_id",
            "is_disposed",
            "created_at",
            "updated_at",
            "created_by",
            "created_by_detail",
            "updated_by",
            "updated_by_detail",
            "image_ids",        # from GalleryDocumentSerializerMixin
            "images_detail",    # from GalleryDocumentSerializerMixin
            "document_ids",     # from GalleryDocumentSerializerMixin
            "documents_detail"  # from GalleryDocumentSerializerMixin
        ]
        read_only_fields = [
            "id", "created_at", "updated_at", "total_expense",
            "last_scanned_location", "last_scanned_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Setup for bulk create mode if needed
        if self.context.get("bulk_mode", False):
            self.setup_bulk_mode()

    def get_asset_category_detail(self, obj):
        if obj.asset_category:
            return {"id": str(obj.asset_category.id), "name": obj.asset_category.name}
        return None

    def get_asset_status_detail(self, obj):
        if obj.asset_status:
            return {"id": str(obj.asset_status.id), "name": obj.asset_status.name}
        return None

    def get_asset_condition_detail(self, obj):
        if obj.asset_condition:
            return {"id": str(obj.asset_condition.id), "name": obj.asset_condition.name}
        return None

    def get_parent_asset_detail(self, obj):
        if obj.parent_asset:
            return {
                "id": str(obj.parent_asset.id),
                "asset_tag": obj.parent_asset.asset_tag,
                "asset_name": obj.parent_asset.asset_name,
            }
        return None

    def get_manufacturer_detail(self, obj):
        if obj.manufacturer:
            return {"id": str(obj.manufacturer.id), "name": obj.manufacturer.name}
        return None

    def get_model_detail(self, obj):
        if obj.model:
            return {"id": str(obj.model.id), "name": obj.model.name}
        return None
        

    def get_location_detail(self, obj):
        if obj.location:
            return {
                "id": str(obj.location.id), 
                "name": obj.location.name,
                "location_type": obj.location.location_type if obj.location.location_type else None,
                "location_hierarchy": obj.location.location_hierarchy if obj.location.location_hierarchy else None
                }
        return None

    def get_last_scanned_location_detail(self, obj):
        if obj.last_scanned_location:
            return {
                "id": str(obj.last_scanned_location.id),
                "name": obj.last_scanned_location.name,
                "location_type": obj.last_scanned_location.location_type if obj.last_scanned_location.location_type else None,
                "location_hierarchy": obj.last_scanned_location.location_hierarchy if obj.last_scanned_location.location_hierarchy else None
                }
        return None

    def get_department_detail(self, obj):
        if obj.department:
            return {"id": str(obj.department.id), "name": obj.department.name}
        return None

    
    def get_warranties_detail(self, obj):
        warranty = obj.warranties.order_by("-created_at").first()
        if not warranty:
            return None
        return AssetWarrantySerializer(warranty).data

    def get_purchase_info_detail(self, obj):
        if hasattr(obj, 'purchase_info'):
            return AssetPurchaseInfoSerializer(obj.purchase_info).data
        return None

    def get_financial_info_detail(self, obj):
        if hasattr(obj, 'financial_info'):
            return AssetFinancialInfoSerializer(obj.financial_info).data
        return None

    def get_total_expense(self, obj):
        """
        Get the total expense for this asset.
        """
        return obj.calculate_total_expense()

    def validate_rfid_epc_id(self, value):
        """
        Validate the RFID EPC-ID using the custom validator.
        """
        if value == '' or value is None:
            return None
        return value

    def validate_serial_number(self, value):
        """
        Validate serial number contains only alphanumeric characters and - / . _ * .
        """
        if value and not re.match(r'^[a-zA-Z0-9\-/._*]+$', value):
            raise serializers.ValidationError({
                'serial_number': _('Serial number can only contain letters, numbers, and - / . _ * characters.')
            })
        return value

    def validate_asset_tag(self, value):
        """
        Validate asset tag contains only alphanumeric characters.
        """
        if value == '':
            raise serializers.ValidationError(_('Asset Tag cannot be empty.'))
        
        if value and not re.match(r'^[a-zA-Z0-9_-]+$', value):
            raise serializers.ValidationError(
                _('Asset Tag must contain only alphanumeric characters.')
            )
        return value

    def validate_asset_name(self, value):
        """
        Validate asset name is mandatory.
        """
        if not value:
            raise serializers.ValidationError(_('Asset name is required.'))
        return value

    def validate_asset_category(self, value):
        """
        Validate asset category is mandatory.
        """
        if not value:
            raise serializers.ValidationError(_('Asset category is required.'))
        return value

    def validate_asset_status(self, value):
        """
        Validate asset status is mandatory.
        """
        if not value:
            raise serializers.ValidationError(_('Asset status is required.'))
        return value

    def validate_location(self, value):
        """
        Validate location is mandatory.
        """
        if not value:
            raise serializers.ValidationError(_('Location is required.'))
        return value

    def validate_department(self, value):
        """
        Validate department is mandatory and cannot be explicitly cleared.
        """
        if value is None:
            raise serializers.ValidationError(_('Department is required.'))
        return value

    def validate_purchase_value(self, value):
        """
        Validate purchase value is a positive number.
        """
        if value is not None:
            value = float(value)
        return value

    def validate_current_value(self, value):
        """
        Validate current value is a positive number.
        """
        if value is not None:
            value = float(value)
        return value

    def create(self, validated_data):
        """
        Create and return a new Asset instance, given the validated data.
        """
        # Get the current user from the context
        request = self.context.get("request")
        user = self.context.get("user") or (request.user if request else None)

        # Extract documents and images data if present to handle separately
        """
        documents_data = validated_data.pop('documents', None)
        images_data = validated_data.pop('images', None)
        """

        # Handle images and documents
        image_ids = validated_data.pop("image_ids", None)
        document_ids = validated_data.pop("document_ids", None)

        # Validate rfid_epc_id uniqueness
        rfid_epc_id = validated_data.get('rfid_epc_id')
        if rfid_epc_id and Asset.objects.filter(rfid_epc_id=rfid_epc_id).exists():
            raise serializers.ValidationError({
                'rfid_epc_id': _('This RFID EPC-ID is already in use.')
            })

        # Validate asset_tag + serial_number uniqueness
        asset_tag = validated_data.get('asset_tag')
        if asset_tag:
            if Asset.objects.filter(asset_tag=asset_tag).exists():
                raise serializers.ValidationError({
                    'asset_tag': _('The combination of Asset Tag and Serial Number must be unique.')
                })
        
        # Only set created_by and updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            validated_data["updated_by"] = user

        # Create asset instance
        asset = Asset.objects.create(**validated_data)

        self._handle_gallery_documents(asset, image_ids, document_ids)

        return asset

    def update(self, instance, validated_data):
        """
        Update and return an existing Asset instance, given the validated data.
        """
        # Get the current user from the context
        request = self.context.get("request")
        user = self.context.get("user") or (request.user if request else None)

        # Extract documents and images data if present to handle separately
        documents_data = validated_data.pop('documents', None)
        images_data = validated_data.pop('images', None)

        # Handle images and documents
        image_ids = validated_data.pop("image_ids", None)
        document_ids = validated_data.pop("document_ids", None)

        # Validate rfid_epc_id uniqueness
        rfid_epc_id = validated_data.get('rfid_epc_id')
        if rfid_epc_id and Asset.objects.filter(rfid_epc_id=rfid_epc_id).exclude(id=instance.id).exists():
            raise serializers.ValidationError({
                'rfid_epc_id': _('This RFID EPC-ID is already in use.')
            })

        # Validate asset_tag uniqueness
        asset_tag = validated_data.get('asset_tag', instance.asset_tag)
        if asset_tag:
            if Asset.objects.filter(asset_tag=asset_tag).exclude(id=instance.id).exists():
                raise serializers.ValidationError({
                    'asset_tag': _('This Asset Tag already exists.')
                })
        
        # Only set updated_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["updated_by"] = user

        # Update instance
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        self._handle_gallery_documents(instance, image_ids, document_ids)

        return instance


class AssetListSerializer(ReadOnlySerializerMixin, AssetSerializer):

    warranties_detail = serializers.SerializerMethodField()

    class Meta(AssetSerializer.Meta):
        fields = [
            "id",
            "asset_tag",
            "rfid_epc_id",
            "asset_name",
            "company",
            "description",
            "asset_category",
            "asset_category_detail",
            "asset_status",
            "asset_status_detail",
            "asset_condition",
            "asset_condition_detail",
            "parent_asset",
            "parent_asset_detail",
            "manufacturer",
            "manufacturer_detail",
            "model",
            "model_detail",
            "serial_number",
            "purchase_value",
            "current_value",
            "purchase_date",
            "location",
            "location_detail",
            "department",
            "department_detail",
            "assigned_to",
            "assigned_to_detail",
            "warranties_detail",
            "purchase_info_detail",
            "financial_info_detail",
            "total_expense",
            "rfid_epc_id",
            "is_disposed",
            "created_at",
            "updated_at",
            "created_by",
            "created_by_detail",
            "updated_by",
            "updated_by_detail",
        ]

    def get_warranties_detail(self, obj):
        warranties = getattr(obj, 'prefetched_warranties', None)
        if warranties is None:
            warranties = list(obj.warranties.all())
        if not warranties:
            return None
        # Return the first (most recent) warranty as a single object
        warranty = warranties[0] if warranties else None
        if not warranty:
            return None
        return AssetWarrantyListSerializer(warranty).data



class AssetMobileDetailSerializer(AssetSerializer):
    warranty_detail = serializers.SerializerMethodField()
    purchase_info = serializers.SerializerMethodField()
    financial_info = serializers.SerializerMethodField()

    class Meta(AssetSerializer.Meta):
        fields = [
            "id",
            "asset_tag",
            "asset_name",
            "company",
            "description",
            "asset_category",
            "asset_category_detail",
            "asset_status",
            "asset_status_detail",
            "asset_condition",
            "asset_condition_detail",
            "parent_asset",
            "parent_asset_detail",
            "manufacturer",
            "manufacturer_detail",
            "model",
            "model_detail",
            "serial_number",
            "purchase_value",
            "current_value",
            "purchase_date",
            "location",
            "location_detail",
            "department",
            "department_detail",
            "assigned_to",
            "assigned_to_detail",
            "warranty_detail",
            "purchase_info",
            "financial_info",
            "total_expense",
            "rfid_epc_id",
            "is_disposed",
            "created_at",
            "updated_at",
            "image_ids",        # from GalleryDocumentSerializerMixin
            "images_detail",    # from GalleryDocumentSerializerMixin
            "document_ids",     # from GalleryDocumentSerializerMixin
            "documents_detail"  # from GalleryDocumentSerializerMixin
        ]

    def get_warranty_detail(self, obj):
        warranty = AssetWarranty.objects.filter(asset=obj).order_by("-created_at").first()
        if not warranty:
            return None
        return AssetWarrantySerializer(warranty).data

    def get_purchase_info(self, obj):
        if hasattr(obj, 'purchase_info'):
            return AssetPurchaseInfoSerializer(obj.purchase_info).data
        return None

    def get_financial_info(self, obj):
        if hasattr(obj, 'financial_info'):
            return AssetFinancialInfoSerializer(obj.financial_info).data
        return None


class AssetMobileListSerializer(AssetSerializer):
    asset_category = serializers.CharField(source='asset_category.name', default=None)
    asset_status = serializers.CharField(source='asset_status.name', default=None)
    assigned_to = serializers.CharField(source='assigned_to.email', default=None)
    parent_asset = serializers.CharField(source='parent_asset.asset_name', default=None)
    location_name = serializers.CharField(source='location.name', default=None)
    department_name = serializers.CharField(source='department.name', default=None)

    class Meta(AssetSerializer.Meta):
        fields = [
            "id",
            "asset_tag",
            "asset_name",
            "asset_category",
            "asset_status",
            "assigned_to",
            "parent_asset",
            "location",
            "location_name",
            "department",
            "department_name",
        ]


class AssetMobileDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile dropdown: returns only id and name.
    """
    name = serializers.CharField(source='asset_name', read_only=True)

    class Meta:
        model = Asset
        fields = ["id", "name"]

class AssetMobileListDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for mobile list dropdown: returns limited detail.
    """
    class Meta:
        model = Asset
        fields = ["id", "asset_tag", "asset_name","serial_number"]

class AssetWebDropdownSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Lightweight serializer for web dropdown: returns only id and name.
    """

    name = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = ["id", "asset_tag", "asset_name", "name"]

    def get_name(self, obj):
        """
        Return asset tag for the dropdown.
        """
        return obj.asset_tag if obj.asset_tag else ""


class SystemIntegrationSerializer(serializers.ModelSerializer):
    """
    Serializer for the SystemIntegration model.
    """

    class Meta:
        model = SystemIntegration
        fields = [
            "id",
            "asset",
            "system_name",
            "asset_id_in_system",
            "created_at",
            "created_by",
        ]
        read_only_fields = ["id", "created_at", "created_by"]

    def create(self, validated_data):
        """
        Create and return a new SystemIntegration instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user

        # Create system integration instance
        system_integration = SystemIntegration.objects.create(**validated_data)

        return system_integration


class AssetLiveDataReportSerializer(serializers.ModelSerializer):
    """
    Serializer for Asset Live Data Report.
    Maps Asset to the required report column structure.
    """
    #sno = serializers.SerializerMethodField()
    sno = serializers.IntegerField(read_only=True)
    #asset_tag = serializers.CharField(source='asset.asset_tag', read_only=True)
    asset_tag = serializers.CharField(read_only=True)
    asset_name = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    asset_category = serializers.SerializerMethodField()
    asset_department = serializers.SerializerMethodField()
    asset_location = serializers.SerializerMethodField()
    parent_asset_id = serializers.SerializerMethodField()
    parent_asset_name = serializers.SerializerMethodField()
    asset_status = serializers.SerializerMethodField()
    manufacturer = serializers.SerializerMethodField()
    model = serializers.SerializerMethodField()
    custodian = serializers.SerializerMethodField()
    creation_date = serializers.DateTimeField(source='created_at', read_only=True, format='%Y-%m-%d')
    created_by = serializers.CharField(source="created_by.get_full_name", read_only=True)

    class Meta:
        model = Asset
        fields = [
            'sno',
            'asset_tag',
            'asset_name',
            'description',
            'asset_category',
            'asset_department',
            'asset_location',
            'parent_asset_id',
            'parent_asset_name',
            'asset_status',
            'manufacturer',
            'model',
            'custodian',
            'creation_date',
            'created_by'
        ]
        
    '''
    def get_sno(self, obj):
        """
        Generate sequential serial number for the report.
        """
        return obj.sno
    '''

    def get_asset_category(self, obj):
        """
        Get asset category name, handling null values.
        """
        if obj.asset_category:
            return obj.asset_category.name
        return None

    def get_asset_department(self, obj):
        """
        Get asset department name, handling null values.
        """
        if obj.department:
            return obj.department.name
        return None
        
    def get_asset_location(self, obj):
        return obj.location.name if obj.location else None
    
    def get_parent_asset_id(self, obj):
        """
        Get the parent asset ID if it exists.
        """
        if obj.parent_asset:
            return str(obj.parent_asset.id)
        return None
    
    def get_parent_asset_name(self, obj):
        if obj.parent_asset:
            return obj.parent_asset.asset_name
        return None

    def get_asset_status(self, obj):
        """
        Get asset status name, handling null values.
        """
        if obj.asset_status:
            return obj.asset_status.name
        return None

    def get_manufacturer(self, obj):
        """
        Get manufacturer name, handling null values.
        """
        if obj.manufacturer:
            return obj.manufacturer.name
        return None

    def get_model(self, obj):
        """
        Get model name, handling null values.
        """
        if obj.model:
            return obj.model.name
        return None
    
    def get_custodian(self, obj):
        if obj.assigned_to:
            return f"{obj.assigned_to.first_name} {obj.assigned_to.last_name}".strip()
        return None
    

class AssetTaggingDataReportSerializer(serializers.ModelSerializer):
    """
    Serializer for Asset Tagging Data Report.
    Maps Asset to the required report column structure.
    """
    sno = serializers.SerializerMethodField()
    asset_tag = serializers.CharField(source='asset.asset_tag', read_only=True)
    asset_name = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    asset_category = serializers.CharField(source='asset_category.name', read_only=True)
    asset_location = serializers.SerializerMethodField()
    rfid_epc_id = serializers.CharField(read_only=True)
    creation_date = serializers.DateTimeField(source='created_at', read_only=True, format='%Y-%m-%d')
    created_by = serializers.CharField(source="created_by.get_full_name", read_only=True)

    class Meta:
        model = Asset
        fields = [
            'sno',
            'asset_tag',
            'asset_name',
            'description',
            'asset_category',
            'asset_location',
            'rfid_epc_id',
            'creation_date',
            'created_by'
        ]
        

    def get_sno(self, obj):
        """
        Generate sequential serial number for the report.
        """
        return obj.sno
        
    def get_asset_location(self, obj):
        return obj.location.name if obj.location else ""
    

class AssetValuationDataReportSerializer(serializers.ModelSerializer):
    sno = serializers.SerializerMethodField()
    asset_category = serializers.CharField(source="asset_category.name", read_only=True)
    asset_location = serializers.CharField(source="location.name", read_only=True)
    asset_valuation = serializers.SerializerMethodField()
    creation_date = serializers.DateTimeField(source='created_at', read_only=True, format='%Y-%m-%d')
    created_by = serializers.CharField(source="created_by.get_full_name", read_only=True)

    class Meta:
        model = Asset
        fields = [
            "sno",
            "asset_tag",
            "asset_name",
            "description",
            "asset_category",
            "asset_location",
            "asset_valuation",
            "creation_date",
            "created_by",
        ]

    def get_sno(self, obj):
        """
        Generate sequential serial number for the report.
        """
        # Get the index from context if available, otherwise use the object id
        return obj.sno
    
    
    def get_asset_valuation(self, obj):

        # Pre-calculate NBV once
        as_of_date = date.today()
        try:        # try/catch for safety of depreciation date not found.
            value = round(
                float(
                    calculate_net_book_value(
                        asset_id=obj.id,
                        as_of_date=as_of_date
                    ).get("netBookValue") or 0
                ),
                2,
            )
        except Exception as error:
            value = 0.0
        return value
        
    

class AssetUtilizationDataReportSerializer(serializers.ModelSerializer):
    """
    Serializer for Asset Utilization Data Report.
    """
    sno = serializers.SerializerMethodField()
    asset_tag = serializers.CharField(source='asset.asset_tag', read_only=True)
    asset_name = serializers.CharField(read_only=True)
    asset_description = serializers.CharField(source='description', read_only=True)
    asset_category = serializers.SerializerMethodField()
    asset_department = serializers.SerializerMethodField()
    asset_location = serializers.SerializerMethodField()
    creation_date = serializers.DateTimeField(source='created_at', read_only=True, format='%Y-%m-%d')
    utilization_percentage = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = [
            'sno',
            'asset_tag',
            'asset_name',
            'asset_description',
            'asset_category',
            'asset_department',
            'asset_location',
            'creation_date',
            'utilization_percentage',
        ]

    def get_sno(self, obj):
        return obj.sno

    def get_asset_category(self, obj):
        """
        Get asset category name, handling null values.
        """
        if obj.asset_category:
            return obj.asset_category.name
        return None

    def get_asset_department(self, obj):
        """
        Get asset department name, handling null values.
        """
        if obj.department:
            return obj.department.name
        return None
    
    def get_asset_location(self, obj):
        return obj.location.name if obj.location else None

    def get_utilization_percentage(self, obj):
        """
        Calculate asset utilization percentage based on asset status history.
        """
        today = timezone.now().date()
        creation_date = obj.created_at.date()

        total_days = (today - creation_date).days + 1
        if total_days <= 0:
            return 0

        utilized_days = 0
        history_records = obj.history.select_related('asset_status').all().order_by('history_date')

        last_status = None
        last_status_date = None

        for record in history_records:
            record_date = record.history_date.date()

            if record_date < creation_date:
                continue

            if last_status and last_status_date:
                days_in_status = (record_date - last_status_date).days
                if last_status.include_in_utilization:
                    utilized_days += days_in_status

            last_status = record.asset_status
            last_status_date = record_date

        if last_status and last_status_date:
            days_in_last_status = (today - last_status_date).days + 1
            if last_status.include_in_utilization:
                utilized_days += days_in_last_status

        return round((utilized_days / total_days) * 100, 2)
    

class AssetGalleryDocumentSerializer(GalleryDocumentSerializerMixin, serializers.ModelSerializer):

    images_detail = serializers.SerializerMethodField(read_only=True)
    documents_detail = serializers.SerializerMethodField(read_only=True)
    warranty_detail = serializers.SerializerMethodField(read_only=True)
    class Meta:
        model = Asset
        fields = [
            "id",
            "asset_tag",
            "asset_name",
            "image_ids",        # from GalleryDocumentSerializerMixin
            "images_detail",    # from GalleryDocumentSerializerMixin
            "document_ids",     # from GalleryDocumentSerializerMixin
            "documents_detail",  # from GalleryDocumentSerializerMixin
            "warranty_detail",
        ]
    

class AssetGalleryDocumentMobileSerializer(GalleryDocumentSerializerMixin, serializers.ModelSerializer):

    images_detail = serializers.SerializerMethodField(read_only=True)
    documents_detail = serializers.SerializerMethodField(read_only=True)
    warranty_detail = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Asset
        fields = [
            "id",
            "asset_tag",
            "asset_name",
            "image_ids",        # from GalleryDocumentSerializerMixin
            "images_detail",    # from GalleryDocumentSerializerMixin
            "document_ids",     # from GalleryDocumentSerializerMixin
            "documents_detail", # from GalleryDocumentSerializerMixin
            "warranty_detail",
        ]

    def get_images_detail(self, obj):
        if hasattr(obj, "supports_documents") and obj.supports_documents():
            images = obj.get_images()
            return DocumentMobileSerializer(images, many=True).data
        return []

    def get_documents_detail(self, obj):
        if hasattr(obj, "supports_documents") and obj.supports_documents():
            docs = obj.get_non_image_documents()
            return DocumentMobileSerializer(docs, many=True).data
        return []

    def get_warranty_detail(self, obj):
        warranty = obj.warranties.first()
        if warranty and hasattr(warranty, "supports_documents") and warranty.supports_documents():
            return DocumentMobileSerializer(warranty.get_all_documents(), many=True).data
        return []
