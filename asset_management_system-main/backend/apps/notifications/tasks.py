"""
Celery tasks for the notifications app.
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_notification_async(self, notification_id, client_org_id):
    """
    Send a single non-in_app notification asynchronously.

    Auto-retries up to 3 times with exponential backoff on any failure.
    After all retries are exhausted Celery marks the task as failed and
    the notification status is set to FAILED via on_failure.
    """
    from apps.core.company_context import company_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.notifications.models import Notification, NotificationStatus
    from apps.notifications.services import NotificationService

    with company_context(client_org_id):
        client_org = ClientOrganization.objects.filter(id=client_org_id).first()
        if not client_org:
            logger.error(f"ClientOrganization {client_org_id} not found, cannot send notification {notification_id}")
            return

        setup_tenant_database(client_org)

        notification = Notification.objects.filter(id=notification_id).first()
        if not notification:
            logger.warning(f"Notification {notification_id} not found, skipping")
            return

        if notification.status != NotificationStatus.PENDING:
            logger.info(
                f"Notification {notification_id} already processed (status={notification.status}), skipping"
            )
            return

        NotificationService.send_notification(notification)

        # The above function itself handles the failed status update, so need not catch exceptions here. 

    logger.info(f"Notification {notification_id} processed successfully")


@shared_task
def process_pending_notifications_job():
    """
    Safety-net sweeper for unprocessed non-in_app notifications.

    Runs periodically to re-queue any PENDING notifications older than
    STALE_THRESHOLD that were not picked up by the on-create dispatch
    (e.g. due to a worker crash at creation time).
    Does NOT re-queue FAILED notifications — those have exhausted all retries.
    """
    from datetime import timedelta

    from django.utils import timezone

    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.core.company_context import company_context
    from apps.notifications.models import Notification, NotificationChannel, NotificationStatus

    STALE_THRESHOLD = timedelta(minutes=15)
    cutoff = timezone.now() - STALE_THRESHOLD

    for client_org in ClientOrganization.objects.all():
        try:
            with company_context(client_org.id):
                setup_tenant_database(client_org)

                stale_pending = Notification.objects.filter(
                    channel__in=[
                        NotificationChannel.EMAIL,
                        NotificationChannel.SMS,
                        NotificationChannel.PUSH,
                    ],
                    status=NotificationStatus.PENDING,
                    created_date__lte=cutoff,
                ).values_list("id", flat=True)

                count = 0
                for notification_id in stale_pending:
                    send_notification_async.delay(str(notification_id), str(client_org.id))
                    count += 1

                if count:
                    logger.info(f"Re-queued {count} stale notifications for org {client_org.id}")

        except Exception as e:
            logger.error(
                f"Failed to process notifications for org {client_org.id}: {e}",
                exc_info=True,
            )
