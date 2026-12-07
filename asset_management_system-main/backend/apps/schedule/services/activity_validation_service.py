"""
Service for validating activity data.
"""
import logging
from datetime import datetime
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from rest_framework import serializers

from apps.master.models import ActivityType
from apps.assets.models import Asset
from apps.schedule.models import (
    UserGroup, CostTemplate, ChecklistTemplate, Activity
)

logger = logging.getLogger(__name__)


class ActivityValidationService:
    """
    Service for validating activity data.
    """
    
    @staticmethod
    def validate_one_off_activity_data(data):
        """
        Validate data for creating a one-off activity.
        
        Args:
            data (dict): The activity data to validate.
            
        Returns:
            dict: The validated data.
            
        Raises:
            serializers.ValidationError: If validation fails.
        """
        errors = {}
        
        # Validate activity name
        name = data.get('name', '')
        if not name:
            errors['name'] = [_("Activity name is required")]
        elif len(name) > 150:
            errors['name'] = [_("Activity name cannot exceed 150 characters to ensure task_id doesn't exceed database limits")]
        elif Activity.objects.filter(
            is_one_off=True,
            task_id__icontains=name
        ).exists():
            errors['name'] = [_("An activity with this name already exists")]
        
        # Validate activity type
        activity_type_id = data.get('activity_type_id')
        if not activity_type_id:
            errors['activity_type_id'] = [_("Activity type is required")]
        else:
            try:
                ActivityType.objects.get(id=activity_type_id)
            except ActivityType.DoesNotExist:
                errors['activity_type_id'] = [_("Activity type does not exist")]
        
        # Validate assets
        asset_ids = data.get('asset_ids', [])
        if not asset_ids:
            errors['asset_ids'] = [_("At least one asset must be selected")]
        else:
            assets = Asset.objects.filter(id__in=asset_ids)
            if len(assets) != len(asset_ids):
                errors['asset_ids'] = [_("One or more assets do not exist")]
        
        # Validate user group
        user_group_id = data.get('user_group_id')
        if not user_group_id:
            errors['user_group_id'] = [_("User group is required")]
        else:
            try:
                UserGroup.objects.get(id=user_group_id)
            except UserGroup.DoesNotExist:
                errors['user_group_id'] = [_("User group does not exist")]
        
        # Validate start date
        start_date = data.get('start_date')
        if not start_date:
            errors['start_date'] = [_("Start date is required")]
        else:
            today = timezone.now().date()
            if start_date < today:
                errors['start_date'] = [_("Start date cannot be in the past")]
        
        # Validate execution_before
        execution_before = data.get('execution_before')
        if execution_before is None:
            errors['execution_before'] = [_("Execution before days is required")]
        elif execution_before < 0:
            errors['execution_before'] = [_("Execution before days must be a positive number")]
        
        # Validate cost template if provided
        cost_template_id = data.get('cost_template_id')
        if cost_template_id:
            try:
                CostTemplate.objects.get(id=cost_template_id)
            except CostTemplate.DoesNotExist:
                errors['cost_template_id'] = [_("Cost template does not exist")]
        
        # Validate checklist template if provided
        checklist_template_id = data.get('checklist_template_id')
        if checklist_template_id:
            try:
                ChecklistTemplate.objects.get(id=checklist_template_id)
            except ChecklistTemplate.DoesNotExist:
                errors['checklist_template_id'] = [_("Checklist template does not exist")]
        
        # Raise validation error if any errors found
        if errors:
            raise serializers.ValidationError(errors)
        
        return data