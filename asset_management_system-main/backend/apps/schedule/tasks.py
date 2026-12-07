"""
Celery tasks for the schedule app.
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task
def generate_activities_job():
    """
    Daily job to generate activities for active schedules.
    """
    from apps.schedule.services.activity_service import ActivityGenerationService
    
    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database

    try:
        # Iterate through all client organizations
        for client_org in ClientOrganization.objects.all():
            try:
                # Set up tenant database context
                setup_tenant_database(client_org)
                
                with tenant_context(client_org.id):
                    
                    logger.info(f"Generating activities for client organization: {client_org.name}")

                    # Generate activities
                    count = ActivityGenerationService.generate_activities_for_active_schedules()
                    logger.info(f"Generated {count} activities")
                    # return count
                    
            except Exception as e:
                logger.error(
                    f"Failed to generate activities for organization {client_org.name} "
                    f"(ID: {client_org.id}): {str(e)}. Continuing with remaining organizations."
                )
                # Continue processing other organizations
                continue
            
    except Exception as e:
        logger.error(f"Failed to generate activities: {str(e)}")
        raise


@shared_task
def create_reminder_notifications(activity_id, user_group_id, company_id):
    """
    Create reminder notifications for users in the assigned group.
    
    Args:
        activity_id (str): The activity ID.
        user_group_id (str): The user group ID.
        company_id (str): The company ID for tenant context.
    """
    from apps.schedule.models import Activity, UserGroup
    from apps.notifications.services import NotificationService
    from apps.notifications.models import NotificationType
    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    
    try:
        # Get client organization and setup tenant database context
        client_org = ClientOrganization.objects.get(id=company_id)
        setup_tenant_database(client_org)
        
        with tenant_context(client_org.id):
            # Get activity
            activity = Activity.objects.select_related('activity_type', 'asset').get(id=activity_id)
            
            # Skip if activity is already completed
            if activity.status == 'COMPLETED':
                logger.info(f"Activity {activity_id} is already completed, skipping reminder")
                return
            
            # Get users in the group using the reverse relationship - more efficient
            user_group_with_members = UserGroup.objects.prefetch_related('members__user').get(id=user_group_id)
            users = [member.user for member in user_group_with_members.members.all()]
            
            # Prepare common data once
            asset_name = activity.asset.asset_name if activity.asset else "No Asset"
            base_message = f"Reminder: Activity due soon - {activity.activity_type.name} for {asset_name}"
            
            # Create notifications for all users
            count = 0
            successful_users = []
            failed_users = []
            
            for user in users:
                try:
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
                            'due_date': activity.due_date.isoformat() if activity.due_date else None
                        },
                        'message': base_message,
                        'related_entity_type': 'activity',
                        'related_entity_id': str(activity.id)
                    }
                    
                    # Use the workflow notification service with schedule-specific notification type
                    NotificationService.create_notification(
                        user=user,
                        notification_type=NotificationType.SCHEDULE_ACTIVITY_DUE,
                        context_data=context_data
                    )
                    count += 1
                    successful_users.append(user.username)
                except Exception as e:
                    failed_users.append(f"{user.username} ({str(e)})")
                    logger.error(f"Error creating notification for user {user.username} (ID: {user.id}): {str(e)}")
            
            # Log summary at INFO level
            logger.info(f"Created {count} reminder notifications for activity {activity_id} in tenant {client_org.name}")
            
            # Log details at DEBUG level if enabled
            if logger.isEnabledFor(logging.DEBUG):
                if successful_users:
                    logger.debug(f"Successfully notified users: {', '.join(successful_users)}")
                if failed_users:
                    logger.debug(f"Failed to notify users: {', '.join(failed_users)}")
            return count
            
    except ClientOrganization.DoesNotExist:
        logger.error(f"Client organization with ID {company_id} does not exist")
    except Activity.DoesNotExist:
        logger.error(f"Activity with ID {activity_id} does not exist")
    except UserGroup.DoesNotExist:
        logger.error(f"User group with ID {user_group_id} does not exist")
    except Exception as e:
        logger.error(f"Failed to create reminder notifications: {str(e)}")
        raise


@shared_task
def check_expired_schedules_job():
    """
    Daily job to check and update schedules that have passed their end date.
    
    This task runs daily to check for schedules that have passed their end date
    and are still active, then marks them as inactive and completed.
    
    Returns:
        int: The number of schedules that were marked as expired
    """
    from apps.schedule.models import Schedule, ScheduleStatus
    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from django.utils import timezone
    from django.db import transaction

    try:
        total_updated = 0
        today = timezone.now().date()
        
        # Iterate through all client organizations
        for client_org in ClientOrganization.objects.all():
            try:
                # Set up tenant database context
                setup_tenant_database(client_org)
                
                with tenant_context(client_org.id):
                    logger.info(f"Checking expired schedules for client organization: {client_org.name}")

                    # Find schedules that have passed their end date and are still active
                    with transaction.atomic():
                        expired_schedules_query = Schedule.objects.filter(
                            end_date__lt=today,
                            status=ScheduleStatus.ACTIVE
                        )

                        # Get count and details for logging before bulk update
                        count = expired_schedules_query.count()
                        
                        if count > 0:
                            # For debugging purposes, log individual schedules at DEBUG level
                            if logger.isEnabledFor(logging.DEBUG):
                                expired_schedules_details = expired_schedules_query.select_related('activity_type', 'asset')
                                for schedule in expired_schedules_details:
                                    asset_name = schedule.asset.asset_name if schedule.asset else "No Asset"
                                    logger.debug(
                                        f"Schedule '{schedule.name}' for {asset_name} marked as expired "
                                        f"(end date: {schedule.end_date})"
                                    )
                            
                            # Perform bulk update for better performance
                            expired_schedules_query.update(status=ScheduleStatus.COMPLETED)
                            
                            total_updated += count
                            logger.info(f"Bulk updated {count} expired schedules for {client_org.name}")
                        else:
                            logger.info(f"No expired schedules found for {client_org.name}")
                        
            except Exception as e:
                logger.error(
                    f"Failed to check expired schedules for organization {client_org.name} "
                    f"(ID: {client_org.id}): {str(e)}. Continuing with remaining organizations."
                )
                # Continue processing other organizations
                continue
        
        logger.info(f"Total expired schedules updated across all organizations: {total_updated}")
        return total_updated
        
    except Exception as e:
        logger.error(f"Failed to check expired schedules: {str(e)}")
        raise


@shared_task
def check_breached_activities_job():
    """
    Daily job to mark overdue IN_PROGRESS activities as BREACHED and restore asset ownership.

    An activity is considered breached when its due_date has passed and it is still IN_PROGRESS.
    """
    from apps.schedule.models import Activity, ActivityStatus, ActivityStatusHistory
    from apps.multi_tenancy.tenant_context import tenant_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from django.utils import timezone
    from django.db import transaction

    try:
        total_breached = 0
        today = timezone.now().date()

        for client_org in ClientOrganization.objects.all():
            try:
                setup_tenant_database(client_org)

                with tenant_context(client_org.id):
                    logger.info(f"Checking breached activities for client organization: {client_org.name}")

                    overdue_activities = Activity.objects.filter(
                        status=ActivityStatus.IN_PROGRESS,
                        due_date__lt=today,
                    ).select_related('asset', 'original_asset_owner')

                    count = 0
                    for activity in overdue_activities:
                        try:
                            with transaction.atomic():
                                if activity.asset:
                                    activity.asset.assigned_to = activity.original_asset_owner
                                    activity.asset.save(update_fields=['assigned_to'])

                                activity.status = ActivityStatus.BREACHED
                                activity.save(update_fields=['status'])

                                ActivityStatusHistory.objects.create(
                                    activity=activity,
                                    status=ActivityStatus.BREACHED,
                                    comments='Automatically breached due to overdue due date',
                                )
                                count += 1
                        except Exception as e:
                            logger.error(
                                f"Failed to breach activity {activity.id}: {str(e)}"
                            )
                            continue

                    total_breached += count
                    logger.info(f"Breached {count} activities for {client_org.name}")

            except Exception as e:
                logger.error(
                    f"Failed to check breached activities for organization {client_org.name} "
                    f"(ID: {client_org.id}): {str(e)}. Continuing with remaining organizations."
                )
                continue

        logger.info(f"Total breached activities across all organizations: {total_breached}")
        return total_breached

    except Exception as e:
        logger.error(f"Failed to check breached activities: {str(e)}")
        raise