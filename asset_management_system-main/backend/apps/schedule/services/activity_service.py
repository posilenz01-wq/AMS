"""
Services for activity management.
"""
import uuid
import logging
from datetime import datetime, timedelta
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

from apps.schedule.models import (
    Schedule, Activity, ActivityCost, ActivityChecklist,
    CostTemplateItem, ChecklistTemplateItem
)
from apps.schedule.models import ScheduleStatus, TrackingType

User = get_user_model()
logger = logging.getLogger(__name__)


class ActivityService:
    """
    Service for activity operations.
    """
    
    @staticmethod
    def create_one_off_activity(data, user=None):
        """
        Create a one-off activity not associated with a schedule.
        
        Args:
            data (dict): The activity data.
            user (User, optional): The user creating the activity.
            
        Returns:
            list: The list of created activities.
            
        Raises:
            ValueError: If validation fails.
        """
        from apps.schedule.services.activity_validation_service import ActivityValidationService
        from apps.master.models import ActivityType
        from apps.assets.models import Asset
        from apps.schedule.models import (
            UserGroup, CostTemplate, ChecklistTemplate, Activity
        )
        
        try:
            # Validate data
            validated_data = ActivityValidationService.validate_one_off_activity_data(data)
            
            # Get related objects
            activity_type = ActivityType.objects.get(id=validated_data['activity_type_id'])
            assets = Asset.objects.filter(id__in=validated_data['asset_ids'])
            user_group = UserGroup.objects.get(id=validated_data['user_group_id'])
            
            cost_template = None
            if validated_data.get('cost_template_id'):
                cost_template = CostTemplate.objects.get(id=validated_data['cost_template_id'])
                
            checklist_template = None
            if validated_data.get('checklist_template_id'):
                checklist_template = ChecklistTemplate.objects.get(id=validated_data['checklist_template_id'])
            
            # Calculate due date
            from datetime import timedelta
            start_date = validated_data['start_date']
            execution_before = validated_data['execution_before']
            due_date = start_date + timedelta(days=execution_before)
            
            # Create activities for each asset
            created_activities = []
            
            for asset in assets:
                # Generate task_id
                from django.utils import timezone
                today = timezone.now().date()
                activity_type_prefix = activity_type.name[:3].upper() if activity_type else "ACT"
                asset_prefix = asset.asset_tag[:3].upper() if asset else "GEN"
                date_prefix = today.strftime("%Y%m%d")
                random_suffix = str(uuid.uuid4())[:8]
                task_id = f"{activity_type_prefix}-{asset_prefix}-{date_prefix}-{random_suffix}"
                
                # Create activity
                with transaction.atomic():
                    activity = Activity.objects.create(
                        schedule=None,
                        is_one_off=True,
                        activity_type=activity_type,
                        asset=asset,
                        location=asset.location,
                        user_group=user_group,
                        cost_template=cost_template,
                        checklist_template=checklist_template,
                        generation_date=today,
                        due_date=due_date,
                        status='PENDING',
                        task_id=f"{validated_data['name']}-{task_id}",
                        movement_tracking_required=validated_data.get('movement_tracking_required', False),
                        tracking_type=validated_data.get('tracking_type'),
                        vehicle=validated_data.get('vehicle') if validated_data.get('tracking_type') == TrackingType.VEHICLE else None
                    )
                    
                    # Create cost entries if cost template is assigned
                    if cost_template:
                        ActivityService._create_cost_entries(activity, cost_template)
                    
                    # Create checklist entries if checklist template is assigned
                    if checklist_template:
                        ActivityService._create_checklist_entries(activity, checklist_template)
                    
                    # Create notifications
                    if user_group:
                        ActivityService._create_activity_notifications(activity, user_group)
                    
                    created_activities.append(activity)
            
            return created_activities
            
        except Exception as e:
            logger.error(f"Failed to create one-off activity: {str(e)}")
            raise
    
    @staticmethod
    def generate_activity_for_schedule(schedule_id, user=None):
        """
        Generate a new activity for the given schedule.
        
        Args:
            schedule_id (UUID): The schedule ID.
            user (User, optional): The user generating the activity.
            
        Returns:
            Activity: The generated activity.
            
        Raises:
            Schedule.DoesNotExist: If the schedule does not exist.
            ValueError: If the schedule is not active.
        """
        try:
            # Get schedule with related objects
            schedule = Schedule.objects.select_related(
                'activity_type', 'asset', 'location', 'user_group',
                'cost_template', 'checklist_template'
            ).get(id=schedule_id)
            
            # Check if schedule is active
            if schedule.status != ScheduleStatus.ACTIVE:
                raise ValueError(_("Schedule is not active"))
            
            # Calculate due date
            today = datetime.now().date()
            due_date = today
            if schedule.execution_before:
                due_date = today + timedelta(days=schedule.execution_before)
            
            # Start transaction
            with transaction.atomic():
                # Generate task_id
                activity_type_prefix = schedule.activity_type.name[:3].upper() if schedule.activity_type else "ACT"
                asset_prefix = schedule.asset.asset_tag[:3].upper() if schedule.asset else "GEN"
                date_prefix = today.strftime("%Y%m%d")
                random_suffix = str(uuid.uuid4())[:8]
                task_id = f"{activity_type_prefix}-{asset_prefix}-{date_prefix}-{random_suffix}"
                
                # Create activity
                activity = Activity.objects.create(
                    schedule=schedule,
                    activity_type=schedule.activity_type,
                    asset=schedule.asset,
                    location=schedule.location,
                    user_group=schedule.user_group,
                    cost_template=schedule.cost_template,
                    checklist_template=schedule.checklist_template,
                    generation_date=today,
                    due_date=due_date,
                    status='PENDING',
                    task_id=task_id,
                    movement_tracking_required=schedule.movement_tracking_required,
                    tracking_type=schedule.tracking_type
                )
                
                # Create cost entries if cost template is assigned
                if schedule.cost_template:
                    ActivityService._create_cost_entries(activity, schedule.cost_template)
                
                # Create checklist entries if checklist template is assigned
                if schedule.checklist_template:
                    ActivityService._create_checklist_entries(activity, schedule.checklist_template)
                
                # Copy schedule attachments to activity
                ActivityService._copy_schedule_attachments(activity, schedule, user)
                
                # Create notifications
                if schedule.user_group:
                    ActivityService._create_activity_notifications(activity, schedule.user_group)
                    
                    # Schedule reminder notification if reminder_before is set
                    if schedule.reminder_before:
                        reminder_date = due_date - timedelta(days=schedule.reminder_before)
                        ActivityService._schedule_reminder_notification(activity, schedule.user_group, reminder_date)
            
            return activity
            
        except Schedule.DoesNotExist:
            logger.error(f"Schedule with ID {schedule_id} does not exist")
            raise
        except Exception as e:
            logger.error(f"Failed to generate activity for schedule {schedule_id}: {str(e)}")
            raise
    
    @staticmethod
    def _create_cost_entries(activity, cost_template):
        """
        Create cost entries for an activity based on the cost template.
        
        Args:
            activity (Activity): The activity.
            cost_template (CostTemplate): The cost template.
        """
        # Get cost template items
        cost_items = CostTemplateItem.objects.filter(
            cost_template=cost_template
        ).order_by('display_order')
        
        # Create cost entries
        for item in cost_items:
            ActivityCost.objects.create(
                activity=activity,
                cost_template_item=item,
                label=item.label
            )
    
    @staticmethod
    def _create_checklist_entries(activity, checklist_template):
        """
        Create checklist entries for an activity based on the checklist template.
        
        Args:
            activity (Activity): The activity.
            checklist_template (ChecklistTemplate): The checklist template.
        """
        # Get checklist template items
        checklist_items = ChecklistTemplateItem.objects.filter(
            checklist_template=checklist_template
        ).order_by('display_order')
        
        # Create checklist entries
        for item in checklist_items:
            ActivityChecklist.objects.create(
                activity=activity,
                checklist_template_item=item,
                label=item.question,
                is_completed=False
            )
    
    @staticmethod
    def _copy_schedule_attachments(activity:Activity, schedule:Schedule, user=None):
        """
        Copy attachments from schedule to activity.
        
        Args:
            activity (Activity): The activity.
            schedule (Schedule): The schedule.
            user (User, optional): The user copying the attachments.
        """

        from apps.documents.service import DocumentService

        # Get schedule attachments
        documents = schedule.documents.all()
        
        # Copy attachments

        for document in documents:
            
            activity_document = DocumentService.clone_document(
                document=document,
                raise_exception=True
            )
            # Basically raises the error if cloning fails not returns None
            # Assign the cloned document to the activity using the document service API.
            activity_document.assign_to_object(activity)    # Ignore Typo
    
    @staticmethod
    def _create_activity_notifications(activity, user_group):
        """
        Create notifications for users in the assigned group.
        
        Args:
            activity (Activity): The activity.
            user_group (UserGroup): The user group.
        """
        # Get users in the group
        from apps.schedule.models import UserGroupMember
        from django.contrib.auth import get_user_model
        from apps.notifications.services import NotificationService
        from apps.notifications.models import NotificationType
        
        User = get_user_model()
        user_ids = UserGroupMember.objects.filter(
            user_group=user_group
        ).values_list('user_id', flat=True)
        
        # Create notification for each user
        for user_id in user_ids:
            try:
                user = User.objects.get(id=user_id)
                asset_name = activity.asset.asset_name if activity.asset else "No Asset"
                
                # Create context data for notification
                context_data = {
                    'user': {
                        'username': user.username,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                        'email': user.email
                    },
                    'activity': {
                        'id': str(activity.id),
                        'task_id': activity.task_id,
                        'activity_type': activity.activity_type.name,
                        'asset_name': asset_name,
                        'due_date': activity.due_date.isoformat() if activity.due_date else None,
                        'is_one_off': activity.is_one_off
                    },
                    'related_entity_type': 'activity',
                    'related_entity_id': str(activity.id)
                }
                
                # Use the workflow notification service with appropriate notification type
                notification_type = (
                    NotificationType.ONE_OFF_ACTIVITY_CREATED if activity.is_one_off
                    else NotificationType.SCHEDULE_ACTIVITY_GENERATED
                )
                
                NotificationService.create_notification(
                    user=user,
                    notification_type=notification_type,
                    context_data=context_data
                )
            except User.DoesNotExist:
                logger.warning(f"User with ID {user_id} not found")
            except Exception as e:
                logger.error(f"Error creating notification for user {user_id}: {str(e)}")
    
    @staticmethod
    def _schedule_reminder_notification(activity, user_group, reminder_date):
        """
        Schedule a reminder notification for the specified date.
        
        Args:
            activity (Activity): The activity.
            user_group (UserGroup): The user group.
            reminder_date (date): The date to send the reminder.
        """
        # Schedule the reminder using Celery
        from apps.schedule.tasks import create_reminder_notifications
        from apps.core.company_context import get_current_company_id
        
        # Get current company context
        company_id = get_current_company_id()
        if not company_id:
            logger.error("No company context available for scheduling reminder notification")
            return
        
        # Convert reminder_date to datetime for Celery
        reminder_datetime = datetime.combine(reminder_date, datetime.min.time())
        
        # Schedule the task with company context
        create_reminder_notifications.apply_async(
            args=[str(activity.id), str(user_group.id), str(company_id)],
            eta=reminder_datetime
        )


class ActivityGenerationService:
    """
    Service for generating activities from schedules.
    """
    
    @staticmethod
    def generate_activities_for_active_schedules():
        """
        Generate activities for all active schedules that need activity generation.
        
        Returns:
            int: The number of activities generated.
        """
        today = datetime.now().date()
        count = 0
        
        # Get all active schedules that need activity generation
        active_schedules = Schedule.objects.filter(
            status=ScheduleStatus.ACTIVE,
            start_date__lte=today
        ).exclude(
            # Exclude schedules with end date before today
            end_date__lt=today
        )
        
        for schedule in active_schedules:
            try:
                # Check if activity already generated for this cycle
                existing_activity = Activity.objects.filter(
                    schedule=schedule,
                    generation_date=today
                ).exists()
                
                if existing_activity:
                    continue
                
                # Check if this is the first activity or due for next cycle based on frequency
                last_activity = Activity.objects.filter(
                    schedule=schedule
                ).order_by('-generation_date').first()
                
                if not last_activity or (
                    schedule.frequency and 
                    (today - last_activity.generation_date).days >= schedule.frequency
                ):
                    # Generate activity
                    ActivityService.generate_activity_for_schedule(schedule.id)
                    count += 1
                    
            except Exception as e:
                logger.error(f"Failed to generate activity for schedule {schedule.id}: {str(e)}")
        
        return count
