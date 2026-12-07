"""
Signal handlers for the workflows app.
"""

import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction
from apps.workflows.models import WorkflowTemplate
from apps.workflows.models_transaction import WorkflowTransaction, ApprovalTask

logger = logging.getLogger(__name__)


@receiver(post_save, sender=WorkflowTemplate)
def cascade_soft_delete_on_workflow_template(sender, instance, **kwargs):
    """
    When a WorkflowTemplate is soft deleted, cascade the soft delete to all
    associated WorkflowTransactions and their ApprovalTasks.
    """
    if not instance.is_deleted:
        return

    with transaction.atomic():
        # Evaluate to a list immediately — reusing a lazy queryset after the
        # transactions are marked deleted would re-run the subquery with the
        # is_deleted=False filter and return nothing for the ApprovalTask update.
        transaction_ids = list(
            WorkflowTransaction.objects.filter(
                workflow_template=instance,
                is_deleted=False,
            ).values_list('id', flat=True)
        )

        if not transaction_ids:
            return

        updated_transactions = WorkflowTransaction.objects.filter(
            id__in=transaction_ids,
        ).update(is_deleted=True)

        updated_tasks = ApprovalTask.objects.filter(
            workflow_transaction_id__in=transaction_ids,
            is_deleted=False,
        ).update(is_deleted=True)

        logger.info(
            "Cascaded soft delete from WorkflowTemplate '%s' (id=%s): "
            "%d transaction(s) and %d approval task(s) marked as deleted.",
            instance.name,
            instance.pk,
            updated_transactions,
            updated_tasks,
        )