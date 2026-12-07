from rest_framework import serializers
from apps.users.models import User
from apps.assets.models import Asset
from apps.master.models import Location
from apps.company.models import Department
from apps.users.serializers import UserDropDownSerializer
from apps.assets.serializers import AssetSerializer, AssetBasicInfoSerializer, AssetListSerializer
from apps.master.serializers import LocationSerializer, LocationWebDropdownSerializer
from apps.company.serializers import DepartmentSerializer, DepartmentWebDropdownSerializer
from apps.assets.transfers.models import (
    AssetTransferHistory,
    AssetTransferRequest,
    TransferReason,
    TransferStatus,
    TrackingType,
    AssetTransferRequestDetail
)
from apps.assets.transfers.services.transfer_validation_service import TransferValidationService
from apps.permits.serializers import PermitSerializer, PermitMobileSerializer

# Remove circular import
from apps.rfid.serializers import VehicleWebDropdownSerializer
from apps.rfid.models import Vehicle
from apps.workflows.api.serializers.workflow_transaction_serializers import WorkflowTransactionDetailSerializer, WorkflowTransactionBasicInfoSerializer
from apps.core.storage.mixins import GenericDocumentSerializerMixin
from apps.custom_forms.mixins import CustomFieldDataSerializerMixin
import logging
from apps.core.utils.mixins import ReadOnlySerializerMixin

logger = logging.getLogger(__name__)

class ATRDBasicInfoSerializer(serializers.ModelSerializer):
    asset_detail = AssetBasicInfoSerializer(source="asset", read_only=True)
    from_location_detail = LocationWebDropdownSerializer(source="from_location", read_only=True)
    current_custodian_detail = UserDropDownSerializer(source="current_custodian", read_only=True)
    current_department_detail = DepartmentWebDropdownSerializer(source="current_department", read_only=True)

    class Meta:
        model = AssetTransferRequestDetail
        fields = [
            "id",
            "transfer_request",
            "asset",
            "asset_detail",
            "from_location",
            "from_location_detail",
            "current_custodian",
            "current_custodian_detail",
            "current_department",
            "current_department_detail"
        ]

class AssetTransferRequestDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for the AssetTransferRequestDetail model.
    """
    asset_detail = AssetListSerializer(source="asset", read_only=True)
    from_location_detail = LocationWebDropdownSerializer(source="from_location", read_only=True)
    current_custodian_detail = UserDropDownSerializer(source="current_custodian", read_only=True)
    current_department_detail = DepartmentWebDropdownSerializer(source="current_department", read_only=True)

    class Meta:
        model = AssetTransferRequestDetail
        fields = [
            "id",
            "transfer_request",
            "asset",
            "asset_detail",
            "from_location",
            "from_location_detail",
            "current_custodian",
            "current_custodian_detail",
            "current_department",
            "current_department_detail"
        ]

    # def validate_from_location(self, value):
    #     """
    #     Validate the from_location field.
    #     """

    #     initial_data = self.initial_data

    #     # Get from_location if not provided
    #     if not value:

    #         asset_ids = initial_data.get("assets", [])
    #         if asset_ids:
    #             first_asset = Asset.objects.filter(id__in=asset_ids).select_related("location").first()
    #             if first_asset and first_asset.location:
    #                 value = first_asset.location

    #         if not value:
    #             raise serializers.ValidationError("From location is required.")

    #         return value

    #     if not Location.objects.filter(id=value.id).exists():
    #         raise serializers.ValidationError(f"From location with ID {value.id} does not exist.")

    #     return value

    # def validate_current_custodian(self, value):
    #     """
    #     Validate the current_custodian field.
    #     """
    #     if not value:
    #         raise serializers.ValidationError("Current custodian is required.")

    #     if not User.objects.filter(id=value.id).exists():
    #         raise serializers.ValidationError(f"Current custodian with ID {value.id} does not exist.")

    #     return value

    # def validate_current_department(self, value):
    #     """
    #     Validate the current_department field.
    #     """
    #     if not value:
    #         raise serializers.ValidationError("Current department is required.")

    #     if not Department.objects.filter(id=value.id).exists():
    #         raise serializers.ValidationError(f"Current department with ID {value.id} does not exist.")

    #     return value

class AssetTransferRequestSerializer(CustomFieldDataSerializerMixin, GenericDocumentSerializerMixin, serializers.ModelSerializer):  # Base Serializer
    """
    Serializer for the AssetTransferRequest model.
    """

    details = AssetTransferRequestDetailSerializer(many=True, read_only=True)
    asset_ids = serializers.ListField(child=serializers.UUIDField(), write_only=True)
    to_location_detail = LocationWebDropdownSerializer(source="to_location", read_only=True)
    target_custodian_detail = UserDropDownSerializer(source="target_custodian", read_only=True)
    target_department_detail = DepartmentWebDropdownSerializer(source="target_department", read_only=True)
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    workflow_instance_detail = WorkflowTransactionDetailSerializer(source="workflow_instance", read_only=True)
    permit_detail = PermitSerializer(source="permit", read_only=True)
    
    reason_display = serializers.CharField(source="get_reason_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    transfer_cost = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, allow_null=True)
    
    # Vehicle tracking fields
    movement_tracking_enabled = serializers.BooleanField(required=False, default=False)
    tracking_type = serializers.ChoiceField(
        choices=TrackingType.choices,
        required=False,
        allow_null=True
    )

    # Use a custom method to get vehicle details instead of direct serializer reference
    vehicle_detail = VehicleWebDropdownSerializer(source="vehicle", read_only=True)

    class Meta:
        model = AssetTransferRequest
        fields = [
            "id",
            "details",
            'asset_ids',
            "reason",
            "reason_display",
            "to_location",
            "to_location_detail",
            "target_custodian",
            "target_custodian_detail",
            "target_department",
            "target_department_detail",
            "transfer_cost",
            "status",
            "status_display",
            "workflow_instance",
            "workflow_instance_detail",
            "comments",
            "created_at",
            "created_by",
            "created_by_detail",
            "completed_at",
            "movement_tracking_enabled",
            "tracking_type",
            "vehicle",
            "vehicle_detail",
            "document_ids",    # from GenericDocumentSerializerMixin
            "documents_detail",  # from GenericDocumentSerializerMixin
            "permit_detail",
        ]
        read_only_fields = ["id", "created_at", "created_by", "completed_at", "details"]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # No need to set queryset here as it's now set directly in the field definition

    def create(self, validated_data):
        """
        Create and return a new AssetTransferRequest instance, given the validated data.
        """
        # Add debug logging
        logger.info(f"Creating transfer request with validated_data: {validated_data}")

        # Get the current user from the context
        request = self.context.get('request')
        user = self.context.get('user') or (request.user if request else None)
        asset_ids = validated_data.pop('asset_ids', [])
        vehicle = validated_data.pop('vehicle', None)
        
        # Log vehicle UUID
        logger.info(f"Vehicle UUID from validated_data: {vehicle}, Type: {type(vehicle)}")

        # handle the documents
        document_ids = validated_data.pop("document_ids", None)

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user
            
        # Handle movement tracking fields
        movement_tracking_enabled = validated_data.get('movement_tracking_enabled', False)
        if not movement_tracking_enabled:
            # If movement tracking is not enabled, set related fields to None
            validated_data['tracking_type'] = None
            # Don't include vehicle in validated_data if tracking is disabled
            vehicle = None

        # Create asset transfer request instance
        transfer_request = AssetTransferRequest.objects.create(**validated_data)
        
        # Set the vehicle field if provided and tracking is enabled
        if vehicle and movement_tracking_enabled and validated_data.get('tracking_type') == TrackingType.VEHICLE:
            # Set the vehicle on the transfer request
            transfer_request.vehicle = vehicle
            transfer_request.save(update_fields=['vehicle'])
            logger.info(f"Set vehicle on transfer request: {transfer_request.id}")
        
        # Add assets to the transfer request
        assets = Asset.objects.filter(id__in=asset_ids)

        for asset in assets:

            AssetTransferRequestDetail.objects.create(
                transfer_request=transfer_request,
                asset=asset,
                from_location=asset.location,
                current_department=asset.department,
                current_custodian=asset.assigned_to
            )

        self._handle_documents(transfer_request, document_ids)

        return transfer_request

    def update(self, instance, validated_data):
        # Add debug logging
        logger.info(f"Updating transfer request with validated_data: {validated_data}")

        allowed_fields = [
            'comments', 'reason', 'to_location', 'target_department', 'target_custodian',
            'transfer_cost', 'documents', 'movement_tracking_enabled', 'tracking_type',
            'vehicle'
        ]

        for field, value in validated_data.items():
            if field not in allowed_fields:
                raise serializers.ValidationError({field: f"Field '{field}' cannot be changed."})

        # handle the documents
        documents = validated_data.pop("documents", [])
        vehicle = validated_data.pop('vehicle', None)
        
        # Log vehicle UUID
        logger.info(f"Vehicle UUID from validated_data: {vehicle}, Type: {type(vehicle)}")

        # Handle movement tracking fields
        movement_tracking_enabled = validated_data.get('movement_tracking_enabled', instance.movement_tracking_enabled)
        if not movement_tracking_enabled:
            # If movement tracking is not enabled, set related fields to None
            validated_data['tracking_type'] = None
            instance.vehicle = None
        elif movement_tracking_enabled and validated_data.get('tracking_type') != TrackingType.VEHICLE:
            # If tracking type is not vehicle, set vehicle to None
            instance.vehicle = None
        elif vehicle and movement_tracking_enabled and validated_data.get('tracking_type') == TrackingType.VEHICLE:
            # If tracking type is vehicle and vehicle is provided, set the vehicle
            # Set the vehicle on the transfer request
            instance.vehicle = vehicle
            logger.info(f"Set vehicle on transfer request: {instance.id}")
            
        document_ids = validated_data.pop("document_ids", None)
        self._handle_documents(instance, document_ids)

        for field, value in validated_data.items():
            setattr(instance, field, value)

        instance.save()
            
        return instance

    def validate_asset_ids(self, value):
        """
        Validate the asset_ids field.
        """
        if not value:
            raise serializers.ValidationError("At least one asset must be selected for transfer.")

        # Bulk (multi-asset) transfer requests are blocked - one asset per
        # transfer request, enforced here so it applies regardless of caller
        # (web, mobile, or a direct API request all go through this same
        # validated field).
        if len(value) > 1:
            raise serializers.ValidationError("Bulk asset transfer is not supported. Please submit one asset per transfer request.")

        # raise the error if one of the asset is in disposed status. `is_disposed=True`
        disposed_assets = Asset.objects.filter(id__in=value, is_disposed=True).values_list("id", flat=True)
        if disposed_assets:
            raise serializers.ValidationError(f"The following assets are disposed and cannot be transferred: {list(disposed_assets)}")

        # Check that all assets exist
        existing_assets = Asset.objects.filter(id__in=value).values_list("id", flat=True)
        missing_assets = set(value) - set(existing_assets)
        if missing_assets:
            raise serializers.ValidationError(f"The following assets do not exist: {list(missing_assets)}")

        # Optional: check for the duplicates in the payload
        if len(value) != len(set(value)):
            raise serializers.ValidationError("Duplicate assets found in transfer details.")        

        return value

    def validate_to_location(self, value):
        """
        Validate the to_location field.
        """
        if not value:
            raise serializers.ValidationError("To location is required.")

        if not Location.objects.filter(id=value.id).exists():
            raise serializers.ValidationError(f"To location with ID {value.id} does not exist.")

        return value

    def validate_reason(self, value):
        """
        Validate the reason field.
        """
        if not value:
            raise serializers.ValidationError("Reason is required.")

        # Additional validation logic can be added to check with model.Choices.
        if value not in TransferReason.values:
            raise serializers.ValidationError(f"Invalid reason: {value}. Must be one of {TransferReason.values}.")

        return value

    def validate_status(self, value):
        """
        Validate the status field.
        """
        if not value:
            return TransferStatus.DRAFT

        # Additional validation logic can be added to check with model.Choices.
        if value not in TransferStatus.values:
            raise serializers.ValidationError(f"Invalid status: {value}. Must be one of {TransferStatus.values}.")

        return value

    def validate_transfer_cost(self, value):
        """
        Validate the transfer_cost field.
        """
        if value is None:
            return value

        if isinstance(value, str):
            value = value.replace(",", "").strip()
            value = float(value)

        if value < 0:
            raise serializers.ValidationError("Transfer cost must be a positive number.")

        return value

    def validate_comments(self, value):
        """
        Validate the comments field.
        """
        if value and not isinstance(value, str):
            raise serializers.ValidationError("Comments must be a string.")

        if value and len(value) > 500:
            raise serializers.ValidationError("Comments must be less than 500 characters long.")

        return value
    
    def validate(self, attrs):
        # Add debug logging
        logger.info(f"Validating data: {attrs}")

        # Case:2 Assets must be from the given location, department, and user
        # cross check the given ids of assets with the current location, department, and user

        if not self.instance:
            assets = Asset.objects.filter(id__in=attrs['asset_ids'])
        else:
            assets = [item.asset for item in AssetTransferRequestDetail.objects.filter(transfer_request=self.instance.id).all()]

        # Case:1 User can not transfer asset/s to the matching combination of same location, dept, user
        for asset in assets:
            if not asset.location:
                raise serializers.ValidationError("Can't Transfer Assets without `from_location` Details")

            if asset.location == attrs['to_location'] \
                and asset.department == attrs['target_department'] \
                and asset.assigned_to == attrs['target_custodian']:
                raise serializers.ValidationError(f"You cannot transfer asset {asset} to the same location, department, and user.")

        # Target user must be from the specified department. # confirm the requirement with the team
        # if attrs['target_custodian'].department != attrs['target_department']:
        #     raise serializers.ValidationError("Target custodian must be from the specified department.")

        # Asset Transfer Creation - Validations (only enforced when creating a new request):
        # 1. Asset must not have an open disposal request.
        # 2. Asset must not already be part of an open transfer request.
        # 3. Asset must not be tied to an open, movement-tracked schedule activity.
        if not self.instance:
            asset_ids = attrs['asset_ids']
            open_disposal_ids = TransferValidationService.assets_with_open_disposal(asset_ids)
            open_transfer_ids = TransferValidationService.assets_with_open_transfer(asset_ids)
            movement_schedule_ids = TransferValidationService.assets_with_movement_schedule(asset_ids)

            blocking_errors = []
            for asset in assets:
                # str(asset) is "{asset_name} ({asset_tag})" - identifies which
                # asset each message is about without needing a nested structure.
                if asset.id in open_disposal_ids:
                    blocking_errors.append(f"Asset {asset} has an open disposal request.")
                if asset.id in open_transfer_ids:
                    blocking_errors.append(f"Asset {asset} is already part of an open transfer request.")
                if asset.id in movement_schedule_ids:
                    blocking_errors.append(f"Asset {asset} is part of a scheduled activity involving movement.")

            if blocking_errors:
                raise serializers.ValidationError({"asset_ids": blocking_errors})

        # Validate vehicle tracking fields
        movement_tracking_enabled = attrs.get('movement_tracking_enabled', False)
        if movement_tracking_enabled:
            tracking_type = attrs.get('tracking_type')
            if not tracking_type:
                raise serializers.ValidationError({"tracking_type": "Tracking type is required when movement tracking is enabled."})
            
            # Check if vehicle is required and provided
            if tracking_type == TrackingType.VEHICLE:
                # Use get() with a default of None to safely handle missing 'vehicle' key
                vehicle = attrs.get('vehicle')
                logger.info(f"Validating vehicle UUID: {vehicle}")

                if not vehicle:
                    raise serializers.ValidationError({"vehicle": "Vehicle is required for vehicle tracking"})

                # Asset Transfer Creation - Validations:
                # 4. Chosen vehicle must not be tied up in another open transfer request or activity.
                if not self.instance:
                    vehicle_errors = []
                    # str(vehicle) is "{name} ({registration_number})" - identifies
                    # the vehicle without needing a nested structure.
                    if TransferValidationService.vehicle_has_open_transfer(vehicle.id):
                        vehicle_errors.append(f"Vehicle {vehicle} is already associated with another open transfer request.")
                    if TransferValidationService.vehicle_has_movement_activity(vehicle.id):
                        vehicle_errors.append(f"Vehicle {vehicle} is associated with an open activity.")

                    if vehicle_errors:
                        raise serializers.ValidationError({"vehicle": vehicle_errors})

            # Asset tracking: every asset on the transfer must carry an RFID
            # tag, since Asset Tracking is driven entirely by RFID scans - an
            # asset with no rfid_epc_id can never be matched by
            # GateScanMatchingService, so it can never check in/out.
            elif tracking_type == TrackingType.ASSET:
                assets_without_rfid = [
                    f"{asset.asset_name} ({asset.asset_tag})" for asset in assets if not asset.rfid_epc_id
                ]
                if assets_without_rfid:
                    raise serializers.ValidationError({
                        "tracking_type": [
                            f"The following assets do not have an RFID tag (EPC ID) assigned and cannot be "
                            f"tracked via Asset Tracking: {', '.join(assets_without_rfid)}"
                        ]
                    })

        return attrs


class AssetTransferRequestBaseSerializer(CustomFieldDataSerializerMixin, ReadOnlySerializerMixin, serializers.ModelSerializer):

    """
    Serializer for the AssetTransferRequest model.
    """

    to_location_detail = serializers.SerializerMethodField(read_only=True)
    target_custodian_detail = UserDropDownSerializer(source="target_custodian", read_only=True)
    target_department_detail = DepartmentWebDropdownSerializer(source="target_department", read_only=True)
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    workflow_instance_detail = WorkflowTransactionBasicInfoSerializer(source="workflow_instance", read_only=True)
    
    reason_display = serializers.CharField(source="get_reason_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    transfer_cost = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, allow_null=True)
    
    # Vehicle tracking fields
    movement_tracking_enabled = serializers.BooleanField(required=False, default=False)
    tracking_type = serializers.ChoiceField(
        choices=TrackingType.choices,
        required=False,
        allow_null=True
    )
    
    # Use a custom method to get vehicle details instead of direct serializer reference
    vehicle_detail = VehicleWebDropdownSerializer(source="vehicle", read_only=True)

    class Meta:
        model = AssetTransferRequest
        fields = [
            "id",
            "reason",
            "reason_display",
            "to_location",
            "to_location_detail",
            "target_custodian",
            "target_custodian_detail",
            "target_department",
            "target_department_detail",
            "transfer_cost",
            "status",
            "status_display",
            "workflow_instance",
            "workflow_instance_detail",
            "comments",
            "created_at",
            "created_by",
            "created_by_detail",
            "completed_at",
            "movement_tracking_enabled",
            "tracking_type",
            "vehicle",
            "vehicle_detail",
        ]
        read_only_fields = fields

    def get_to_location_detail(self, obj):
        if obj.to_location:
            return {
                'name' : obj.to_location.name,
                'id' : obj.to_location.id,
                'location_hierarchy': obj.to_location.location_hierarchy,
                'location_type': obj.to_location.location_type
            }
        return None


class AssetTransferRequestListSerializer(AssetTransferRequestBaseSerializer):
    details = ATRDBasicInfoSerializer(many=True, read_only=True)

    class Meta(AssetTransferRequestBaseSerializer.Meta):
        fields = AssetTransferRequestBaseSerializer.Meta.fields + ["details"]


class AssetTransferListSerializer(serializers.ModelSerializer):
    """
    This is a new Listing Serializer. This will show from asset lineitem perspective.
    """
    asset_detail = AssetListSerializer(source="asset", read_only=True)
    
    from_location_detail = serializers.SerializerMethodField(read_only=True)
    current_custodian_detail = UserDropDownSerializer(source="current_custodian", read_only=True)
    current_department_detail = DepartmentWebDropdownSerializer(source="current_department", read_only=True)

    transfer_request_detail = AssetTransferRequestBaseSerializer(source="transfer_request", read_only=True)

    class Meta:
        model = AssetTransferRequestDetail
        fields = [
            "id",
            "transfer_request",
            "asset",
            "asset_detail",
            "from_location",
            "from_location_detail",
            "current_custodian",
            "current_custodian_detail",
            "current_department",
            "current_department_detail",
            "transfer_request_detail"
        ]

    def get_from_location_detail(self, obj):
        if obj.from_location:
            return {
                'name' : obj.from_location.name,
                'id' : obj.from_location.id,
                'location_hierarchy': obj.from_location.location_hierarchy,
                'location_type': obj.from_location.location_type
            }
        return None

class AssetTransferRequestMobileListSerializer(AssetTransferRequestSerializer):

    permit_detail = PermitMobileSerializer(source="permit", read_only=True)

    class Meta(AssetTransferRequestSerializer.Meta):
        fields = [
            "id",
            "reason",
            "reason_display",
            "to_location",
            "to_location_detail",
            "target_custodian",
            "target_custodian_detail",
            "target_department",
            "target_department_detail",
            "transfer_cost",
            "status",
            "status_display",
            "permit_detail",
            "created_at",
            "created_by",
            "created_by_detail",
            "completed_at",
        ]


class AssetTransferHistorySerializer(serializers.ModelSerializer):
    """
    Serializer for the AssetTransferHistory model.
    """
    asset_detail = AssetBasicInfoSerializer(source="asset", read_only=True)
    from_location_detail = LocationSerializer(source="from_location", read_only=True)
    to_location_detail = LocationSerializer(source="to_location", read_only=True)
    assigned_to_detail = UserDropDownSerializer(source="assigned_to", read_only=True)
    department_detail = DepartmentSerializer(source="department", read_only=True)
    created_by_detail = UserDropDownSerializer(source="created_by", read_only=True)
    workflow_instance_detail = WorkflowTransactionDetailSerializer(source="workflow_instance", read_only=True)
    reason_display = serializers.CharField(source="get_reason_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = AssetTransferHistory
        fields = [
            "id",
            "asset",
            "asset_detail",
            "transfer_date",
            "from_location",
            "from_location_detail",
            "to_location",
            "to_location_detail",
            "back_to_store",
            "assigned_to",
            "assigned_to_detail",
            "department",
            "department_detail",
            "transfer_cost",
            "reason",
            "reason_display",
            "status",
            "status_display",
            "workflow_instance",
            "workflow_instance_detail",
            "comments",
            "created_at",
            "created_by",
            "created_by_detail",
        ]
        read_only_fields = ["id", "created_at", "created_by"]

    def create(self, validated_data):
        """
        Create and return a new AssetTransferHistory instance, given the validated data.
        """
        # Get the current user from the context
        user = self.context["request"].user
        documents = validated_data.pop('documents', [])

        # Only set created_by if user is authenticated
        if user and user.is_authenticated:
            validated_data["created_by"] = user

        # Create asset transfer history instance
        transfer_history = AssetTransferHistory.objects.create(**validated_data)
        
        # Add documents to the transfer history
        if documents:
            transfer_history.documents.set(documents)

        return transfer_history


class AssetTransferDataReportSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for Asset Transfer Data Report.
    Maps AssetTransferRequestDetail to the required report column structure.
    """
    sno = serializers.SerializerMethodField()
    asset_tag = serializers.CharField(source='asset.asset_tag', read_only=True)
    asset_name = serializers.CharField(source='asset.asset_name', read_only=True)
    asset_category = serializers.SerializerMethodField()
    requestor = serializers.SerializerMethodField()
    request_date = serializers.DateTimeField(source='transfer_request.created_at', format='%Y-%m-%d', read_only=True)
    source_location = serializers.SerializerMethodField()
    source_custodian = serializers.SerializerMethodField()
    source_department = serializers.SerializerMethodField()
    destination_department = serializers.SerializerMethodField()
    destination_location = serializers.SerializerMethodField()
    destination_custodian = serializers.SerializerMethodField()
    status_during_transfer = serializers.SerializerMethodField()
    comments = serializers.CharField(source='transfer_request.comments', read_only=True)

    class Meta:
        model = AssetTransferRequestDetail
        fields = [
            'sno',
            'asset_tag',
            'asset_name',
            'asset_category',
            'requestor',
            'request_date',
            'source_location',
            'source_custodian',
            'source_department',
            'destination_location',
            'destination_custodian',
            'destination_department',
            'status_during_transfer',
            'comments'
        ]

    def get_sno(self, obj):
        """
        Generate sequential serial number for the report.
        """
        # Get the index from context if available, otherwise use the object id
        return obj.sno

    def get_asset_category(self, obj):
        """
        Get asset category name, handling null values.
        """
        if obj.asset and obj.asset.asset_category:
            return obj.asset.asset_category.name
        return None

    def get_requestor(self, obj):
        """
        Get requestor username, handling null values.
        """
        if obj.transfer_request and obj.transfer_request.created_by:
            return obj.transfer_request.created_by.username
        return None

    def get_source_location(self, obj):
        """
        Get source location name, handling null values.
        """
        if obj.from_location:
            return obj.from_location.name
        return None

    def get_source_custodian(self, obj):
        """
        Get source custodian username, handling null values.
        """
        if obj.current_custodian:
            return obj.current_custodian.username
        return None

    def get_source_department(self, obj):
        """
        Get source department name, handling null values.
        """
        if obj.current_department:
            return obj.current_department.name
        return None

    def get_destination_department(self, obj):
        """
        Get destination department name, handling null values.
        """
        if obj.transfer_request and obj.transfer_request.target_department:
            return obj.transfer_request.target_department.name
        return None

    def get_destination_location(self, obj):
        """
        Get destination location name, handling null values.
        """
        if obj.transfer_request and obj.transfer_request.to_location:
            return obj.transfer_request.to_location.name
        return None

    def get_destination_custodian(self, obj):
        """
        Get destination custodian username, handling null values.
        """
        if obj.transfer_request and obj.transfer_request.target_custodian:
            return obj.transfer_request.target_custodian.username
        return None

    def get_status_during_transfer(self, obj):
        """
        Get asset status name, handling null values.
        """
        if obj.asset and obj.asset.asset_status:
            return obj.asset.asset_status.name
        return None

