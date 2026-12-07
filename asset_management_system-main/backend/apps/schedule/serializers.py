"""
Serializers for the schedule app.
"""
from rest_framework import serializers
from django.utils.translation import gettext_lazy as _

from apps.core.storage.mixins import GenericDocumentSerializerMixin
from apps.core.utils.mixins import ReadOnlySerializerMixin
from apps.users.serializers import UserWebDropdownSerializer
from apps.schedule.models import ScheduleStatus, TrackingType

from apps.schedule.models import (
    Schedule,
    Activity, ActivityCost, ActivityChecklist, ActivityStatusHistory
)
# Safe as a top-level import - apps.rfid.models has no import of apps.schedule at all,
# so there's no cycle (unlike apps.schedule.models, which references "rfid.Vehicle" as a
# lazy string FK specifically to avoid a hard model-to-model import).
from apps.rfid.models import Vehicle
from apps.master.models import ActivityType
from apps.master.serializers import LocationSerializer
from apps.assets.serializers import AssetSerializer
from apps.permits.serializers import PermitSerializer

from apps.master.serializers import (
    UserGroupSerializer, CostTemplateSerializer, ChecklistTemplateSerializer,
)




class ScheduleCreateSerializer(GenericDocumentSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for creating a Schedule.
    """
    tracking_type = serializers.ChoiceField(
        choices=TrackingType.choices,
        required=False,
        allow_null=True,
        allow_blank=True
    )
    
    class Meta:
        model = Schedule
        fields = (
            'name', 'description', 'activity_type', 'asset',
            'start_date', 'frequency', 'end_date',
            'user_group', 'execution_before', 'reminder_before',
            'cost_template', 'checklist_template',
            'movement_tracking_required', 'tracking_type',
            'status',
            'document_ids',     # from GenericDocumentSerializerMixin
            'documents_detail'  # from GenericDocumentSerializerMixin
        )
        extra_kwargs = {
            'asset': {'required': False, 'allow_null': True},
            'user_group': {'required': False, 'allow_null': True},
            'cost_template': {'required': False, 'allow_null': True},
            'checklist_template': {'required': False, 'allow_null': True},
        }
    
    def to_internal_value(self, data):
        """
        Convert the string 'null' to actual None value for tracking_type and handle form data.
        """
        data = data.copy()
        
        # Handle tracking_type - convert string 'null' to None
        if 'tracking_type' in data and data['tracking_type'] is None:
            data['tracking_type'] = None
        
        # Handle other nullable fields that might come as empty strings from form data
        nullable_fields = ['user_group', 'cost_template', 'checklist_template', 'asset']
        for field in nullable_fields:
            if field in data and data[field] == '':
                data[field] = None
        
        return super().to_internal_value(data)
        
    def validate(self, data):
        """
        Validate that all required fields are provided.
        """
        required_fields = ['name', 'activity_type']
        for field in required_fields:
            if field not in data or not data[field]:
                raise serializers.ValidationError({field: _("This field is required.")})
        
        # Validate movement tracking settings
        if data.get('movement_tracking_required'):
            if not data.get('tracking_type'):
                raise serializers.ValidationError({
                    'tracking_type': _("Tracking type is required when movement tracking is enabled")
                })
            
            # If asset tracking, validate asset
            if data.get('tracking_type') == TrackingType.ASSET:
                if not data.get('asset'):
                    raise serializers.ValidationError({
                        'asset': _("Asset is required for asset tracking")
                    })
                
                # Validate asset is not in open transfer requests
                from apps.rfid.services import RFIDMovementValidationService
                is_valid, error_message = RFIDMovementValidationService.validate_assets_for_movement_tracking([data.get('asset')])
                if not is_valid:
                    raise serializers.ValidationError({
                        'asset': error_message
                    })
        else:
            # If movement tracking is not required, ensure tracking_type is None
            data['tracking_type'] = None
        
        # Ensure status is set appropriately
        if 'status' not in data:
            data['status'] = ScheduleStatus.ACTIVE
        
        return data
    
    def create(self, validated_data):
        """
        Create a schedule with attachments if provided.
        """
        document_ids = validated_data.pop('document_ids', [])
        
        schedule = super().create(validated_data)

        self._handle_documents(schedule, document_ids)
            
        return schedule


class ActivityTypeSerializer(serializers.ModelSerializer):
    """
    Serializer for ActivityType model.
    """
    class Meta:
        model = ActivityType
        fields = ('id', 'name', 'description', 'payment_required', 'checklist_required', 'file_upload_required')
        ref_name = 'ScheduleActivityType'


class ScheduleDetailSerializer(GenericDocumentSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for Schedule detail view.
    """
    activity_type = ActivityTypeSerializer(read_only=True)
    asset = AssetSerializer(read_only=True)
    location = LocationSerializer(read_only=True)
    user_group = UserGroupSerializer(read_only=True)
    cost_template = CostTemplateSerializer(read_only=True)
    checklist_template = ChecklistTemplateSerializer(read_only=True)

    created_by_name = serializers.SerializerMethodField()
    updated_by_name = serializers.SerializerMethodField()
    tracking_type_display = serializers.CharField(source='get_tracking_type_display', read_only=True)

    class Meta:
        model = Schedule
        fields = [
            'id', 'name', 'description', 'activity_type',
            'asset', 'location',
            'start_date', 'frequency', 'end_date',
            'user_group', 'execution_before', 'reminder_before',
            'cost_template', 'checklist_template',
            'movement_tracking_required', 'tracking_type', 'tracking_type_display',
            'document_ids',     # from GenericDocumentSerializerMixin
            'documents_detail', # from GenericDocumentSerializerMixin
            'status',
            'created_at', 'created_by', 'created_by_name',
            'updated_at', 'updated_by', 'updated_by_name'
        ]
        read_only_fields = (
            'id', 'location',
            'movement_tracking_required', 'tracking_type',
            'created_at', 'updated_at', 'created_by', 'updated_by'
        )
    
    def get_created_by_name(self, obj):
        """
        Get the name of the user who created the schedule.
        """
        if obj.created_by:
            return obj.created_by.get_full_name() or obj.created_by.username
        return None
        
    def get_updated_by_name(self, obj):
        """
        Get the name of the user who last updated the schedule.
        """
        if obj.updated_by:
            return obj.updated_by.get_full_name() or obj.updated_by.username
        return None


class ScheduleListSerializer(GenericDocumentSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for Schedule list view.
    """
    activity_type_name = serializers.CharField(source='activity_type.name', read_only=True)
    asset_name = serializers.CharField(source='asset.asset_name', read_only=True)
    asset_tag = serializers.CharField(source='asset.asset_tag', read_only=True)
    location_name = serializers.CharField(source='location.name', read_only=True)
    location_detail = serializers.SerializerMethodField()
    user_group_name = serializers.CharField(source='user_group.name', read_only=True, allow_null=True)
    activity_type_detail = serializers.SerializerMethodField()
    asset_detail = serializers.SerializerMethodField()
    user_group_detail = serializers.SerializerMethodField()
    cost_template_detail = serializers.SerializerMethodField()
    checklist_template_detail = serializers.SerializerMethodField()
    created_by_detail = serializers.SerializerMethodField()
    updated_by_detail = serializers.SerializerMethodField()
    tracking_type_display = serializers.CharField(source='get_tracking_type_display', read_only=True)

    class Meta:
        model = Schedule
        fields = (
            'id', 'name', 'description', 'activity_type_name',
            'asset_name', 'asset_tag', 'location_name', 'location_detail', 'user_group_name',
            'start_date', 'frequency', 'end_date',
            'status', 'created_at', 'updated_at',
            'movement_tracking_required', 'tracking_type', 'tracking_type_display',
            'document_ids',     # from GenericDocumentSerializerMixin
            'documents_detail', # from GenericDocumentSerializerMixin
            'activity_type_detail', 'asset_detail', 'user_group_detail',
            'cost_template_detail', 'checklist_template_detail',
            'created_by_detail', 'updated_by_detail',
        )
        read_only_fields = fields

    def get_location_detail(self, obj):
        if obj.location:
            return {
                "id": str(obj.location.id),
                "name": obj.location.name,
                "location_type": obj.location.location_type,
                "location_hierarchy": obj.location.location_hierarchy,
            }
        return None

    def get_activity_type_detail(self, obj):
        if obj.activity_type:
            return {"id": str(obj.activity_type.id), "name": obj.activity_type.name}
        return None

    def get_asset_detail(self, obj):
        if obj.asset:
            return {
                "id": str(obj.asset.id),
                "asset_name": obj.asset.asset_name,
                "asset_tag": obj.asset.asset_tag,
            }
        return None

    def get_user_group_detail(self, obj):
        if obj.user_group:
            return {"id": str(obj.user_group.id), "name": obj.user_group.name}
        return None

    def get_cost_template_detail(self, obj):
        if obj.cost_template:
            return {"id": str(obj.cost_template.id), "name": obj.cost_template.name}
        return None

    def get_checklist_template_detail(self, obj):
        if obj.checklist_template:
            return {"id": str(obj.checklist_template.id), "name": obj.checklist_template.name}
        return None

    def get_created_by_detail(self, obj):
        if obj.created_by:
            return {
                "id": str(obj.created_by.id),
                "name": obj.created_by.get_full_name() or obj.created_by.username,
            }
        return None

    def get_updated_by_detail(self, obj):
        if obj.updated_by:
            return {
                "id": str(obj.updated_by.id),
                "name": obj.updated_by.get_full_name() or obj.updated_by.username,
            }
        return None


class ScheduleUpdateSerializer(GenericDocumentSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for updating a Schedule.
    """
    tracking_type = serializers.ChoiceField(
        choices=TrackingType.choices,
        required=False,
        allow_null=True,
        allow_blank=True
    )
    
    class Meta:
        model = Schedule
        fields = (
            'name', 'description', 'activity_type', 'asset',
            'start_date', 'frequency', 'end_date',
            'user_group', 'execution_before', 'reminder_before',
            'cost_template', 'checklist_template', 'status',
            'movement_tracking_required', 'tracking_type',
            'document_ids',     # from GenericDocumentSerializerMixin
            'documents_detail'  # from GenericDocumentSerializerMixin
        )
        extra_kwargs = {
            'asset': {'required': False, 'allow_null': True},
            'user_group': {'required': False, 'allow_null': True},
            'cost_template': {'required': False, 'allow_null': True},
            'checklist_template': {'required': False, 'allow_null': True},
        }
    
    def to_internal_value(self, data):
        """
        Convert the string 'null' to actual None value for tracking_type and handle form data.
        """
        data = data.copy()
        
        # Handle tracking_type - convert string 'null' to None
        if 'tracking_type' in data and data['tracking_type'] is None:
            data['tracking_type'] = None
        
        # Handle other nullable fields that might come as empty strings from form data
        nullable_fields = ['user_group', 'cost_template', 'checklist_template', 'asset']
        for field in nullable_fields:
            if field in data and data[field] == '':
                data[field] = None
        
        return super().to_internal_value(data)
    
    def validate(self, data):
        """
        Validate that all required fields are provided.
        """
        # For partial updates (PATCH), compute effective movement_tracking_required
        # by combining current instance values with incoming data
        if self.instance:
            # This is an update operation - use existing value if not provided in data
            effective_movement_tracking = data.get('movement_tracking_required', self.instance.movement_tracking_required)
        else:
            # This is a create operation - use provided value or default to False
            effective_movement_tracking = data.get('movement_tracking_required', False)
        
        # Validate movement tracking settings
        if effective_movement_tracking:
            # Get effective tracking_type (from data or existing instance)
            effective_tracking_type = data.get('tracking_type',
                                             self.instance.tracking_type if self.instance else None)
            
            if not effective_tracking_type:
                raise serializers.ValidationError({
                    'tracking_type': _("Tracking type is required when movement tracking is enabled")
                })
            
            # If asset tracking, validate asset
            if effective_tracking_type == TrackingType.ASSET:
                # Get effective asset (from data or existing instance)
                effective_asset = data.get('asset', self.instance.asset if self.instance else None)
                if not effective_asset:
                    raise serializers.ValidationError({
                        'asset': _("Asset is required for asset tracking")
                    })
                
                # Validate asset is not in open transfer requests
                from apps.rfid.services import RFIDMovementValidationService
                is_valid, error_message = RFIDMovementValidationService.validate_assets_for_movement_tracking([effective_asset])
                if not is_valid:
                    raise serializers.ValidationError({
                        'asset': error_message
                    })
        else:
            # Only clear tracking_type if movement_tracking_required is explicitly being set to False
            # Don't clear it for PATCH requests that don't include movement_tracking_required
            if 'movement_tracking_required' in data and not data['movement_tracking_required']:
                data['tracking_type'] = None
        
        # Ensure status is properly handled for updates
        # If status is not provided in update, keep existing value
        pass
        
        return data
    
    def update(self, instance, validated_data):
        """
        Update a schedule with attachments if provided.
        """
        document_ids = validated_data.pop('document_ids', [])
        schedule = super().update(instance, validated_data)
        
        self._handle_documents(schedule, document_ids)
            
        return schedule


class ScheduleMobileDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for Schedule list view.
    """
    
    class Meta:
        model = Schedule
        fields = (
            'id', 'name'
        )

class ScheduleWebDropdownSerializer(serializers.ModelSerializer):
    """
    Serializer for Schedule list view.
    """
    
    class Meta:
        model = Schedule
        fields = (
            'id', 'name'
        )
        

class ActivityCostSerializer(serializers.ModelSerializer):
    """
    Serializer for ActivityCost model.
    """
    updated_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ActivityCost
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'updated_by')
    
    def get_updated_by_name(self, obj):
        """
        Get the name of the user who last updated the cost entry.
        """
        if obj.updated_by:
            return obj.updated_by.get_full_name() or obj.updated_by.username
        return None


class ActivityChecklistSerializer(serializers.ModelSerializer):
    """
    Serializer for ActivityChecklist model.
    """
    completed_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ActivityChecklist
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'completed_by')
    
    def get_completed_by_name(self, obj):
        """
        Get the name of the user who completed the checklist item.
        """
        if obj.completed_by:
            return obj.completed_by.get_full_name() or obj.completed_by.username
        return None

class AssetActivityListSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Serializer for listing Activities related to an Asset.
    """
    activity_type = serializers.SerializerMethodField()
    activity_date = serializers.DateField(source='due_date', read_only=True)
    user_group = serializers.SerializerMethodField()
    executed_by = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = (
            'id', 'activity_type', 'activity_date', 'user_group', 'executed_by'
        )
        read_only_fields = fields

    def get_activity_type(self, obj):
        if obj.activity_type:
            return obj.activity_type.name
        return None

    def get_user_group(self, obj):
        if obj.user_group:
            return {
                'id': str(obj.user_group.id),
                'name': obj.user_group.name
            }
        return None

    def get_executed_by(self, obj):
        if obj.assigned_user:
            return {
                'id': str(obj.assigned_user.id),
                'name': obj.assigned_user.get_full_name() or obj.assigned_user.username,
                'email': obj.assigned_user.email
            }
        return None

class ActivityListSerializer(serializers.ModelSerializer):
    """
    Serializer for Activity list view.
    """
    activity_type_detail = serializers.SerializerMethodField()
    asset_detail = serializers.SerializerMethodField()
    asset_tag = serializers.CharField(source='asset.asset_tag', read_only=True, allow_null=True)
    location_name = serializers.CharField(source='location.name', read_only=True, allow_null=True)
    location_detail = serializers.SerializerMethodField()
    user_group_detail = serializers.SerializerMethodField()
    schedule_detail = serializers.SerializerMethodField()
    assigned_user_detail = serializers.SerializerMethodField()
    is_one_off = serializers.BooleanField(read_only=True)

    class Meta:
        model = Activity

        fields = (
            'id', 'task_id', 'schedule', 'schedule_detail', 'activity_type_detail',
            'asset_detail', 'asset_tag', 'location_name', 'location_detail',
            'user_group_detail', 'assigned_user_detail',
            'generation_date', 'due_date', 'status',
            'created_at', 'is_one_off'
        )
        read_only_fields = fields

    def get_activity_type_detail(self, obj):
        if obj.activity_type:
            return {
                "id": str(obj.activity_type.id),
                "name": obj.activity_type.name
            }
        return None

    def get_asset_detail(self, obj):
        if obj.asset:
            return {
                "id": str(obj.asset.id),
                "asset_name": obj.asset.asset_name,
                "asset_tag": obj.asset.asset_tag,
            }
        return None

    def get_user_group_detail(self, obj):
        if obj.user_group:
            return {
                "id": str(obj.user_group.id),
                "name": obj.user_group.name
            }
        return None

    def get_assigned_user_detail(self, obj):
        if obj.assigned_user:
            return {
                "id": str(obj.assigned_user.id),
                "name": obj.assigned_user.get_full_name() or obj.assigned_user.username
            }
        return None

    def get_schedule_detail(self, obj):
        if obj.schedule:
            return {
                "id": str(obj.schedule.id),
                "name": obj.schedule.name
            }
        return None

    def get_location_detail(self, obj):
        if obj.location:
            return {
                "id": str(obj.location.id),
                "name": obj.location.name,
                "location_type": obj.location.location_type,
                "location_hierarchy": obj.location.location_hierarchy,
            }
        return None
    
class ActivityStatusHistorySerializer(serializers.ModelSerializer):
    """
    Serializer for ActivityStatusHistory model.
    """
    changed_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ActivityStatusHistory
        fields = ('id', 'status', 'changed_at', 'changed_by', 'changed_by_name', 'comments')
        read_only_fields = fields
    
    def get_changed_by_name(self, obj):
        """
        Get the name of the user who changed the status.
        """
        if obj.changed_by:
            return obj.changed_by.get_full_name() or obj.changed_by.username
        return None


class ActivityDetailSerializer(GenericDocumentSerializerMixin, serializers.ModelSerializer):
    """
    Serializer for Activity detail view.
    """
    activity_type = ActivityTypeSerializer(read_only=True)
    asset = AssetSerializer(read_only=True)
    location = LocationSerializer(read_only=True)
    user_group = UserGroupSerializer(read_only=True)
    assigned_user_name = serializers.SerializerMethodField()
    assigned_user_detail = UserWebDropdownSerializer(source='assigned_user', read_only=True)
    costs = ActivityCostSerializer(many=True, read_only=True)
    checklist_items = ActivityChecklistSerializer(many=True, read_only=True)
    status_history = ActivityStatusHistorySerializer(many=True, read_only=True)
    active_duration = serializers.SerializerMethodField()
    schedule_detail = ScheduleDetailSerializer(source='schedule', read_only=True)
    cost_template_detail = CostTemplateSerializer(source='cost_template', read_only=True)
    checklist_template_detail = ChecklistTemplateSerializer(source='checklist_template', read_only=True)
    schedule_name = serializers.SerializerMethodField()
    cost_template_name = serializers.CharField(source='cost_template.name', read_only=True, allow_null=True)
    checklist_template_name = serializers.CharField(source='checklist_template.name', read_only=True, allow_null=True)
    is_one_off = serializers.BooleanField(read_only=True)
    original_asset_owner_detail = serializers.SerializerMethodField()
    permit_detail = PermitSerializer(source="permit", read_only=True)

    # Use a serializer method field to avoid circular imports
    vehicle_detail = serializers.SerializerMethodField()
    tracking_type_display = serializers.CharField(source='get_tracking_type_display', read_only=True)


    def get_vehicle_detail(self, obj):
        """
        Get the vehicle details if a vehicle is assigned.
        """
        if obj.vehicle:
            # Return basic vehicle information
            return {
                'id': str(obj.vehicle.id),
                'name': obj.vehicle.name,
                'registration_number': obj.vehicle.registration_number,
                'rfid_tag': getattr(obj.vehicle, 'epc_id', 'Not assigned')
            }
        return None
    
    class Meta:
        model = Activity
        fields = [
            'id', 'task_id', 'schedule', 'schedule_name', 'is_one_off',
            'activity_type', 'asset', 'location',
            'user_group', 'assigned_user_name', 'assigned_user_detail',
            'original_asset_owner', 'original_asset_owner_detail',
            'cost_template', 'cost_template_name', 'cost_template_detail',
            'checklist_template', 'checklist_template_name', 'checklist_template_detail',
            'generation_date', 'start_date', 'due_date', 'completion_date',
            'status', 'status_history',
            'costs', 'checklist_items',
            'document_ids',     # from GenericDocumentSerializerMixin
            'documents_detail', # from GenericDocumentSerializerMixin
            'comments',
            'time_taken',
            'active_duration',
            'movement_tracking_required', 'tracking_type', 'tracking_type_display',
            'vehicle_detail', 'vehicle',
            'schedule_detail',
            'permit_detail',
            'created_at', 'updated_at'
        ]
        # `vehicle` is read-only here on purpose: it must only be changed
        # through the dedicated update_vehicle action (ActivityViewSet.
        # update_vehicle / update_activity_vehicle), which enforces that
        # only the user who started the activity may reassign it - the
        # generic activity update endpoint must not offer a second, less
        # restrictive path to the same change.
        read_only_fields = (
            'id', 'task_id', 'schedule', 'activity_type', 'asset', 'location',
            'user_group', 'cost_template', 'checklist_template',
            'movement_tracking_required', 'tracking_type', 'vehicle',
            'generation_date', 'created_at', 'updated_at', 'status_history',
            'active_duration', 'original_asset_owner', 'original_asset_owner_detail'
        )

    def get_original_asset_owner_detail(self, obj):
        if obj.original_asset_owner:
            return {
                'id': str(obj.original_asset_owner.id),
                'name': obj.original_asset_owner.get_full_name() or obj.original_asset_owner.username,
            }
        return None

    def get_assigned_user_name(self, obj):
        """
        Get the name of the assigned user.
        """
        if obj.assigned_user:
            return obj.assigned_user.get_full_name() or obj.assigned_user.username
        return None
        
    def get_schedule_name(self, obj):
        """
        Get the schedule name or 'One-Off Activity' for one-off activities.
        """
        if obj.is_one_off:
            return "One-Off Activity"
        elif obj.schedule:
            return obj.schedule.name
        return ""
        
    def get_active_duration(self, obj):
        """
        Calculate the active duration of an activity in seconds, excluding paused time.
        """
        if not obj.start_date:
            return 0
            
        # Make sure we're using timezone-aware datetimes consistently
        from django.utils import timezone
        now = timezone.now()
            
        # If activity is currently paused, calculate duration up to pause time
        if obj.status == 'PAUSED' and obj.pause_date:
            active_duration = (obj.pause_date - obj.start_date).total_seconds()
            return max(0, int(active_duration - obj.total_paused_duration))
            
        # If activity is started or completed, calculate duration up to now or completion time
        end_time = obj.completion_date if obj.status == 'COMPLETED' else now
        active_duration = (end_time - obj.start_date).total_seconds()
        return max(0, int(active_duration - obj.total_paused_duration))


class ActivityGenerateSerializer(serializers.Serializer):
    """
    Serializer for generating an activity from a schedule.
    """
    schedule_id = serializers.UUIDField(required=True)


class ActivityOneOffSerializer(serializers.Serializer):
    """
    Serializer for creating one-off activities.
    """
    name = serializers.CharField(
        max_length=150,
        required=True,
        help_text=_("Name of the activity (max 150 characters to ensure task_id doesn't exceed database limits)")
    )
    asset_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=True,
        help_text=_("List of asset IDs for which to create activities")
    )
    activity_type_id = serializers.UUIDField(
        required=True,
        help_text=_("Activity type ID")
    )
    user_group_id = serializers.UUIDField(
        required=True,
        help_text=_("User group ID")
    )
    start_date = serializers.DateField(
        required=True,
        help_text=_("Start date for the activity")
    )
    execution_before = serializers.IntegerField(
        required=True,
        help_text=_("Days before due date to start execution")
    )
    cost_template_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text=_("Cost template ID (optional)")
    )
    checklist_template_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text=_("Checklist template ID (optional)")
    )
    movement_tracking_required = serializers.BooleanField(
        default=False,
        help_text=_("Indicates if asset movements should be tracked for this activity")
    )
    tracking_type = serializers.ChoiceField(
        choices=TrackingType.choices,
        required=False,
        allow_null=True,
        help_text=_("Type of tracking to use when movement tracking is enabled")
    )
    # Required when tracking_type is VEHICLE - enforced in validate() below,
    # since it's conditional on another field.
    vehicle_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text=_("Vehicle ID, required when tracking_type is 'vehicle'")
    )
    
    def validate_name(self, value):
        """
        Validate that the activity name is unique.
        """
        if Activity.objects.filter(
            schedule__isnull=True,
            is_one_off=True,
            schedule__name=value
        ).exists():
            raise serializers.ValidationError(_("An activity with this name already exists"))
        return value
    
    def validate_start_date(self, value):
        """
        Validate that the start date is not in the past.
        """
        from django.utils import timezone
        today = timezone.now().date()
        if value < today:
            raise serializers.ValidationError(_("Start date cannot be in the past"))
        return value
    
    def validate(self, data):
        """
        Validate that all referenced entities exist.
        """
        from apps.master.models import ActivityType
        from apps.assets.models import Asset
        from apps.schedule.models import UserGroup, CostTemplate, ChecklistTemplate
        
        # Validate activity type
        try:
            activity_type = ActivityType.objects.get(id=data['activity_type_id'])
        except ActivityType.DoesNotExist:
            raise serializers.ValidationError({"activity_type_id": _("Activity type does not exist")})
        
        # Validate assets
        asset_ids = data['asset_ids']
        if not asset_ids:
            raise serializers.ValidationError({"asset_ids": _("At least one asset must be selected")})
        
        assets = Asset.objects.filter(id__in=asset_ids)
        if len(assets) != len(asset_ids):
            raise serializers.ValidationError({"asset_ids": _("One or more assets do not exist")})
        
        # Validate user group
        try:
            user_group = UserGroup.objects.get(id=data['user_group_id'])
        except UserGroup.DoesNotExist:
            raise serializers.ValidationError({"user_group_id": _("User group does not exist")})
        
        # Validate cost template if provided
        if data.get('cost_template_id'):
            try:
                cost_template = CostTemplate.objects.get(id=data['cost_template_id'])
            except CostTemplate.DoesNotExist:
                raise serializers.ValidationError({"cost_template_id": _("Cost template does not exist")})
        
        # Validate checklist template if provided
        if data.get('checklist_template_id'):
            try:
                checklist_template = ChecklistTemplate.objects.get(id=data['checklist_template_id'])
            except ChecklistTemplate.DoesNotExist:
                raise serializers.ValidationError({"checklist_template_id": _("Checklist template does not exist")})
        
        # Validate movement tracking settings
        if data.get('movement_tracking_required'):
            if not data.get('tracking_type'):
                raise serializers.ValidationError({
                    'tracking_type': _("Tracking type is required when movement tracking is enabled")
                })
            
            # One-off activities have no later generation step during which a
            # vehicle could be assigned instead, so it must be chosen now.
            if data.get('tracking_type') == TrackingType.VEHICLE:
                if not data.get('vehicle_id'):
                    raise serializers.ValidationError({
                        'vehicle_id': _("Vehicle is required for vehicle tracking")
                    })
                try:
                    from apps.rfid.models import Vehicle
                    vehicle = Vehicle.objects.get(id=data.get('vehicle_id'))

                    from apps.rfid.services import RFIDMovementValidationService
                    is_valid, error_message = RFIDMovementValidationService.validate_vehicle_for_movement_tracking(vehicle)
                    if not is_valid:
                        raise serializers.ValidationError({
                            'vehicle_id': error_message
                        })
                except Vehicle.DoesNotExist:
                    raise serializers.ValidationError({
                        'vehicle_id': _("Vehicle not found")
                    })
            
            # If asset tracking, validate assets
            elif data.get('tracking_type') == TrackingType.ASSET:
                if not data.get('asset_ids') or len(data.get('asset_ids')) == 0:
                    raise serializers.ValidationError({
                        'asset_ids': _("At least one asset is required for asset tracking")
                    })
                
                # Validate assets are not in open transfer requests
                try:
                    from apps.rfid.services import RFIDMovementValidationService
                    is_valid, error_message = RFIDMovementValidationService.validate_assets_for_movement_tracking(assets)
                    if not is_valid:
                        raise serializers.ValidationError({
                            'asset_ids': error_message
                        })
                except Exception as e:
                    raise serializers.ValidationError({
                        'asset_ids': str(e)
                    })
        
        return data


# TODO(movement-history-cleanup): ActivityMovementHistorySerializer was removed along with the
# ActivityMovementHistory model it served (see apps/schedule/models.py).


class ActivityCostReportSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):

    """
    Serializer for Activity Cost Report entries.
    """
    sno = serializers.SerializerMethodField(read_only=True)
    schedule_id = serializers.SerializerMethodField()
    schedule_name = serializers.SerializerMethodField()
    activity_id = serializers.UUIDField(source='id', read_only=True)
    activity_type = serializers.SerializerMethodField()
    asset_id = serializers.SerializerMethodField()
    asset_name = serializers.SerializerMethodField()
    date_of_completion = serializers.DateTimeField(source='completion_date', format='%Y-%m-%d', read_only=True)
    total_cost = serializers.FloatField(read_only=True)

    class Meta:
        model = Activity
        fields = (
            'sno',
            'schedule_id', 
            'schedule_name', 
            'activity_id',
            'activity_type', 
            'asset_id', 
            'asset_name',
            'date_of_completion', 
            'total_cost'
        )

    def get_sno(self, obj):
        """
        Get the serial number from the annotated field.
        """
        return obj.sno

    def get_schedule_id(self, obj):
        """
        Get the schedule ID or "N/A" for one-off activities.
        """
        if obj.schedule:
            return str(obj.schedule.id)
        return "N/A"    
    
    def get_schedule_name(self, obj):
        """
        Get the schedule name or 'One-Off Activity' for one-off activities.
        """
        if obj.is_one_off:
            return "One-Off Activity"
        elif obj.schedule:
            return obj.schedule.name
        return "N/A"
    
    def get_activity_type(self, obj):
        """
        Get the activity type name or "N/A" if not available.
        """
        if obj.activity_type:
            return obj.activity_type.name
        return "N/A"
    
    def get_asset_id(self, obj):
        """
        Get the asset ID or "N/A" if not available.
        """
        if obj.asset:
            return str(obj.asset.id)
        return "N/A"
    
    def get_asset_name(self, obj):
        """
        Get the asset name or "N/A" if not available.
        """
        if obj.asset:
            return obj.asset.asset_name
        return "N/A"
    
    def get_total_cost(self, obj):
        """
        Get the total cost for the activity.
        """
        return float(obj.total_cost) if obj.total_cost else 0.0
    


class ActivitySLAReportSerializer(ReadOnlySerializerMixin, serializers.ModelSerializer):
    """
    Docstring for ActivitySLAReportSerializer
    
    for activity in queryset:
                is_compliant = False
                if (
                    activity.status == 'completed'
                    and activity.completion_date
                    and activity.due_date
                ):
                    is_compliant = activity.completion_date.date() <= activity.due_date

                schedule_id_value = str(activity.schedule.id) if activity.schedule else "N/A"
                schedule_name_value = (
                    activity.schedule.name
                    if activity.schedule
                    else "One-Off Activity" if activity.is_one_off else "N/A"
                )

                data.append({
                    "schedule_id": schedule_id_value,
                    "schedule_name": schedule_name_value,
                    "activity_id": str(activity.id),
                    "asset_id": str(activity.asset.id) if activity.asset else "N/A",
                    "asset_name": activity.asset.asset_name if activity.asset else "N/A",
                    "activity_type": activity.activity_type.name if activity.activity_type else "N/A",
                    "due_date": activity.due_date.strftime('%Y-%m-%d') if activity.due_date else "N/A",
                    "executed_on": activity.completion_date.strftime('%Y-%m-%d') if activity.completion_date else "N/A",
                    "sla_compliance": "Yes" if is_compliant else "No",
                })
    
    Serializer for Activity SLA Report entries.
    
    This serializer transforms Activity model instances into SLA compliance report format
    with calculated compliance status based on completion vs due dates.
    """
    sno = serializers.SerializerMethodField(read_only=True)
    schedule_id = serializers.SerializerMethodField()
    schedule_name = serializers.SerializerMethodField()
    activity_id = serializers.UUIDField(source='id', read_only=True)
    asset_id = serializers.SerializerMethodField()
    asset_name = serializers.SerializerMethodField()
    activity_type = serializers.SerializerMethodField()
    due_date = serializers.SerializerMethodField()
    executed_on = serializers.SerializerMethodField()
    sla_compliance = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = (
            'sno',
            'schedule_id',
            'schedule_name', 
            'activity_id',
            'asset_id',
            'asset_name',
            'activity_type',
            'due_date',
            'executed_on',
            'sla_compliance'
        )

    def get_sno(self, obj):
        """
        Get the serial number from the annotated field.
        """
        return obj.sno

    def get_schedule_id(self, obj):
        """
        Get the schedule ID or "N/A" for one-off activities.
        """
        if obj.schedule:
            return str(obj.schedule.id)
        return "N/A"

    def get_schedule_name(self, obj):
        """
        Get the schedule name or 'One-Off Activity' for one-off activities.
        """
        if obj.schedule:
            return obj.schedule.name
        elif obj.is_one_off:
            return "One-Off Activity"
        return "N/A"

    def get_asset_id(self, obj):
        """
        Get the asset ID or "N/A" if not available.
        """
        if obj.asset:
            return str(obj.asset.id)
        return "N/A"

    def get_asset_name(self, obj):
        """
        Get the asset name or "N/A" if not available.
        """
        if obj.asset:
            return obj.asset.asset_name
        return "N/A"

    def get_activity_type(self, obj):
        """
        Get the activity type name or "N/A" if not available.
        """
        if obj.activity_type:
            return obj.activity_type.name
        return "N/A"

    def get_due_date(self, obj):
        """
        Get the due date formatted as YYYY-MM-DD or "N/A" if not available.
        """
        if obj.due_date:
            return obj.due_date.strftime('%Y-%m-%d')
        return "N/A"

    def get_executed_on(self, obj):
        """
        Get the completion date formatted as YYYY-MM-DD or "N/A" if not completed.
        """
        if obj.completion_date:
            return obj.completion_date.strftime('%Y-%m-%d')
        return "N/A"

    def get_sla_compliance(self, obj):
        """
        Calculate SLA compliance based on completion vs due date.
        Returns "Yes" if compliant, "No" if not compliant.
        """
        is_compliant = False
        if (
            obj.status == 'COMPLETED'
            and obj.completion_date
            and obj.due_date
        ):
            # Compare completion date with due date
            is_compliant = obj.completion_date.date() <= obj.due_date

        return "Yes" if is_compliant else "No"