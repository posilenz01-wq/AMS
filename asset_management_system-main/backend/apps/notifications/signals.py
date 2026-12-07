"""
Signal handlers for the notifications app.
"""

import logging

from django.db.models.signals import post_save
from django.db import transaction
from django.dispatch import receiver
from django.db.models import Q

from apps.notifications.models import (
    Notification,
    NotificationChannel,
    NotificationStatus,
    NotificationType
)
from apps.notifications.services import NotificationService
from apps.workflows.models_transaction import (
    WorkflowTransaction,
    WorkflowTransactionHistory,
    ApprovalTask,
    WorkflowStatus,
    ApprovalStatus
)

logger = logging.getLogger(__name__)


def _dispatch(instance, payload):
    """
    Push to every connection for instance.user — tenant-scoped when the
    user's company is resolvable, else the tenant-less fallback group (see
    apps.core.middleware.ws_auth: an app_token connection's company_id claim,
    or a plain JWT connection's own user.company_id, are both a Company id,
    exactly what this needs).
    """
    from apps.notifications.push import push_to_tenant_user, push_to_user_only

    user_id = str(instance.user_id)
    company_id = str(instance.user.company_id) if instance.user.company_id else None

    if company_id:
        push_to_tenant_user(company_id, user_id, payload)
    else:
        push_to_user_only(user_id, payload)


@receiver(post_save, sender=Notification)
def notification_realtime_push(sender, instance, created, update_fields=None, **kwargs):
    """
    Emit a real-time WebSocket event when an in-app notification row is created.

    This closes the gap where direct Notification inserts (outside NotificationService)
    persisted rows but never pushed to connected clients.
    """
    from apps.notifications.transport import build_notification_payload

    # In-app notifications are pushed when created.
    if instance.channel == NotificationChannel.IN_APP and created:
        # Keep API/WS semantics consistent: in-app notifications are surfaced as delivered.
        if instance.status != NotificationStatus.DELIVERED:
            instance.mark_as_delivered()

        payload = build_notification_payload(instance, event="new_notification")

        # Send only after DB commit to avoid phantom notifications on rollback.
        transaction.on_commit(lambda: _dispatch(instance, payload))
        return

    # Push-channel notifications should be emitted to websocket once actually sent.
    if instance.channel == NotificationChannel.PUSH and instance.status in {
        NotificationStatus.SENT,
        NotificationStatus.DELIVERED,
    }:
        if update_fields is not None and "status" not in update_fields:
            return

        payload = build_notification_payload(instance, event="push_notification")
        transaction.on_commit(lambda: _dispatch(instance, payload))


@receiver(post_save, sender=WorkflowTransaction)
def workflow_transaction_notification(sender, instance, created, **kwargs):
    """
    Send notifications when a workflow transaction status changes.

    Args:
        sender: The model class
        instance: The actual instance being saved
        created: A boolean; True if a new record was created
        **kwargs: Additional keyword arguments
    """
    # Only send notifications for status changes, not creation
    if not created:
        # Since we don't have tracker, we can only check current status
        new_status = instance.status

        # Determine the status change type
        if new_status == WorkflowStatus.APPROVED:
            status_change_type = 'approval'
        elif new_status == WorkflowStatus.REJECTED:
            status_change_type = 'rejection'
        elif new_status == WorkflowStatus.COMPLETED:
            status_change_type = 'completion'
        elif new_status == WorkflowStatus.CANCELLED:
            status_change_type = 'cancellation'
        else:
            # No notification for other status changes
            return

        # Pull the most recent history record so rejection reason and actor are available
        last_action = (
            WorkflowTransactionHistory.objects
            .filter(workflow_transaction=instance)
            .order_by('-action_date')
            .first()
        )

        NotificationService.notify_workflow_status_change(
            workflow_transaction=instance,
            status_change_type=status_change_type,
            user=last_action.user if last_action else None,
            comments=last_action.comments if last_action else None,
        )


@receiver(post_save, sender=ApprovalTask)
def approval_task_notification(sender, instance, created, **kwargs):
    """
    Send notifications when an approval task is created or updated.
    
    Args:
        sender: The model class
        instance: The actual instance being saved
        created: A boolean; True if a new record was created
        **kwargs: Additional keyword arguments
    """
    # Send notification for new tasks
    if created and instance.is_current:
        # Process task assignment notification
        if instance.assigned_to_user:
            NotificationService._notify_task_assignment(instance, instance.assigned_to_user)
        elif instance.assigned_to_role:
            # Get users with this role (assigned_to_role holds the role ID)
            from apps.workflows.services.approval_task_service import ApprovalTaskService
            users = ApprovalTaskService.get_role_users(instance.assigned_to_role)

            if not users.exists():
                logger.warning(
                    "No users found with role '%s' for approval task %s — notification not sent.",
                    instance.assigned_to_role,
                    instance.id,
                )
                return

            # For role-based assignments, notify all users with the role
            for user in users:
                NotificationService._notify_task_assignment(instance, user)