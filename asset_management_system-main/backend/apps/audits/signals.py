import logging

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from apps.audits.models import AuditRequest, AuditStatus, AuditType

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=AuditRequest)
def audit_request_pre_save(sender, instance, **kwargs):
    """
    Stash the previously persisted assigned_auditor/status on the instance so
    the post_save handler can tell a fresh assignment/transition apart from an
    unrelated update, regardless of which code path (view, service, admin)
    triggered the save.
    """
    previous = None
    if instance.pk:
        previous = AuditRequest.objects.filter(pk=instance.pk).values(
            'assigned_auditor_id', 'status'
        ).first()

    instance._previous_assigned_auditor_id = previous['assigned_auditor_id'] if previous else None
    instance._previous_status = previous['status'] if previous else None


@receiver(post_save, sender=AuditRequest)
def audit_request_post_save(sender, instance, created, **kwargs):
    """
    Notify the assigned auditor when an aided audit is created or reassigned,
    and notify the re-verifier once the audit reaches the re-verification stage.
    """
    if instance.audit_type != AuditType.AIDED:
        return

    from apps.notifications.models import NotificationType
    from apps.notifications.services import NotificationService

    audit_context = {
        'audit': {
            'id': str(instance.id),
            'name': instance.name,
            'start_date': str(instance.start_date),
            'end_date': str(instance.end_date),
        },
        'related_entity_type': 'audit_request',
        'related_entity_id': str(instance.id),
    }

    previous_auditor_id = getattr(instance, '_previous_assigned_auditor_id', None)
    if instance.assigned_auditor_id and (created or instance.assigned_auditor_id != previous_auditor_id):
        try:
            NotificationService.create_notification(
                user=instance.assigned_auditor,
                notification_type=NotificationType.AUDIT_ASSIGNMENT,
                context_data=audit_context,
            )
        except Exception:
            # A notification-delivery hiccup (e.g. broker unreachable) must never
            # fail the audit save it's reacting to.
            logger.exception(f"Failed to send audit assignment notification for audit {instance.id}")

    previous_status = getattr(instance, '_previous_status', None)
    if (
        instance.re_verifier_id
        and instance.status == AuditStatus.PENDING_REVERIFIER
        and previous_status != AuditStatus.PENDING_REVERIFIER
    ):
        try:
            NotificationService.create_notification(
                user=instance.re_verifier,
                notification_type=NotificationType.AUDIT_REVERIFICATION,
                context_data=audit_context,
            )
        except Exception:
            logger.exception(f"Failed to send audit re-verification notification for audit {instance.id}")