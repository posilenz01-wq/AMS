"""
Services for schedule management.
"""
from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import ValidationError

from apps.master.models import ActivityType
from apps.assets.models import Asset


class ScheduleValidationService:
    """
    Service for validating schedule data.
    """
    
    @staticmethod
    def validate_required_fields(schedule_data):
        """
        Validate that all required fields are provided.
        
        Args:
            schedule_data (dict): The schedule data to validate.
            
        Raises:
            ValidationError: If any required field is missing.
        """
        required_fields = ['name', 'description', 'activity_type_id', 'asset_id']
        
        for field in required_fields:
            if field not in schedule_data or not schedule_data[field]:
                raise ValidationError({field: _("Field '{}' is required").format(field)})
    
    @staticmethod
    def validate_references(schedule_data):
        """
        Validate that referenced entities exist.
        
        Args:
            schedule_data (dict): The schedule data to validate.
            
        Raises:
            ValidationError: If any referenced entity does not exist.
        """
        # Validate activity type exists
        activity_type_id = schedule_data.get('activity_type_id')
        if activity_type_id:
            try:
                ActivityType.objects.get(id=activity_type_id)
            except ActivityType.DoesNotExist:
                raise ValidationError({"activity_type_id": _("Referenced activity type does not exist")})
        
        # Validate asset exists
        asset_id = schedule_data.get('asset_id')
        if asset_id:
            try:
                Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                raise ValidationError({"asset_id": _("Referenced asset does not exist")})


class ScheduleService:
    """
    Service for schedule operations.
    """
    
    @staticmethod
    def create_schedule(schedule_data, current_user):
        """
        Create a new schedule.
        
        Args:
            schedule_data (dict): The schedule data.
            current_user (User): The current user.
            
        Returns:
            Schedule: The created schedule.
        """
        from apps.schedule.models import Schedule
        
        # Validate required fields
        ScheduleValidationService.validate_required_fields(schedule_data)
        
        # Validate references
        ScheduleValidationService.validate_references(schedule_data)
        
        # Get location from asset
        asset = Asset.objects.get(id=schedule_data['asset_id'])
        location_id = asset.location.id if asset.location else None
        
        # Create schedule
        schedule = Schedule.objects.create(
            name=schedule_data['name'],
            description=schedule_data['description'],
            activity_type_id=schedule_data['activity_type_id'],
            asset_id=schedule_data['asset_id'],
            location_id=location_id,
            status='INACTIVE',
            created_by=current_user,
            updated_by=current_user
        )
        
        return schedule
    
    @staticmethod
    def get_schedule_by_id(schedule_id):
        """
        Get a schedule by ID.
        
        Args:
            schedule_id (UUID): The schedule ID.
            
        Returns:
            Schedule: The schedule.
            
        Raises:
            Schedule.DoesNotExist: If the schedule does not exist.
        """
        from apps.schedule.models import Schedule
        
        return Schedule.objects.select_related(
            'activity_type', 'asset', 'location', 'user_group',
            'cost_template', 'checklist_template', 'created_by', 'updated_by'
        ).get(id=schedule_id)