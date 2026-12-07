"""
Models for workflow transactions and approval tasks.
"""

import uuid
import logging
from django.apps import apps
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from apps.core.enums import EntityTypeMapping
from apps.core.models import BaseModel
from apps.workflows.models import (
    WorkflowTemplate, 
    ApprovalLevel,
    ApprovalMode
)
from apps.core.managers import CompanyManager
from apps.multi_tenancy import transaction

logger = logging.getLogger(__name__)

class WorkflowStatus(models.TextChoices):
    """
    Status options for workflow transactions.
    """
    DRAFT = 'draft', _('Draft')
    PENDING = 'pending', _('Pending')
    IN_PROGRESS = 'in_progress', _('In Progress')
    APPROVED = 'approved', _('Approved')
    REJECTED = 'rejected', _('Rejected')
    CANCELLED = 'cancelled', _('Cancelled')
    COMPLETED = 'completed', _('Completed')


class ApprovalStatus(models.TextChoices):
    """
    Status options for approval tasks.
    """
    PENDING = 'pending', _('Pending')
    APPROVED = 'approved', _('Approved')
    REJECTED = 'rejected', _('Rejected')
    DELEGATED = 'delegated', _('Delegated')
    ESCALATED = 'escalated', _('Escalated')
    CANCELLED = 'cancelled', _('Cancelled')
    SKIPPED = 'skipped', _('Skipped')


class WorkflowTransaction(BaseModel):
    """
    Model for workflow transactions.
    
    A workflow transaction represents an instance of a workflow template
    that is being processed through the approval workflow.
    """
    transaction_id = models.CharField(
        max_length=50,
        verbose_name=_("Transaction ID"),
        help_text=_("Unique identifier for this transaction")
    )
    workflow_template = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name=_("Workflow Template")
    )
    initiator = models.ForeignKey(
        get_user_model(),
        on_delete=models.PROTECT,
        related_name='initiated_workflows',
        verbose_name=_("Initiator")
    )
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="workflow_transactions",
        verbose_name=_("Company"),
        null=True,
        blank=True,
        help_text=_("The company this workflow transactions belongs to")
    )
    status = models.CharField(
        max_length=20,
        choices=WorkflowStatus.choices,
        default=WorkflowStatus.PENDING,
        verbose_name=_("Status")
    )
    current_approval_level = models.PositiveIntegerField(default=1, verbose_name=_("Current Approval Level"))
    form_data = models.JSONField(
        help_text=_("The form data that triggered this workflow"),
        verbose_name=_("Form Data")
    )
    form_data_snapshot = models.JSONField(
        help_text=_("Snapshot of form data at workflow initiation"),
        blank=True,
        null=True,
        verbose_name=_("Form Data Snapshot")
    )
    # reference_object_type - deprecated - use generic relationship instead
    reference_object_type = models.CharField(
        max_length=100,
        help_text=_("The type of object this workflow is for (e.g., Asset, Location)"),
        blank=True,
        verbose_name=_("Reference Object Type")
    )
    # reference_object_id - deprecated - use generic relationship instead
    reference_object_id = models.CharField(
        max_length=100,
        help_text=_("The ID of the object this workflow is for"),
        blank=True,
        verbose_name=_("Reference Object ID")
    )
    # Generic relationship - attach to ANY model
    ref_object_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        help_text="Type of object this document is attached to",
        null=True,
        verbose_name=_("Reference Object Type")
    )
    ref_object_id = models.UUIDField(
        _("Reference Object ID"),
        help_text="ID of the object this document is attached to",
        null=True,
        blank=True,
    )
    reference_object = GenericForeignKey('ref_object_type', 'ref_object_id')
    submission_date = models.DateTimeField(auto_now_add=True, verbose_name=_("Submission Date"))
    estimated_completion_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name=_("Estimated Completion Date")
    )
    completion_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name=_("Completion Date")
    )

    # when the template is_deleted, we keep the transaction but we want to make sure it doesn't interfere with any uniqueness constraints
    is_deleted = models.BooleanField(default=False, verbose_name=_("Deleted"))

    objects = CompanyManager()
    
    class Meta:
        verbose_name = _('Workflow Transaction')
        verbose_name_plural = _('Workflow Transactions')
        unique_together = ('transaction_id', 'company')
        ordering = ['-submission_date']
    
    def __str__(self):
        return f"{self.transaction_id} - {self.workflow_template.name} ({self.get_status_display()})"

    @property
    def get_reference_obj_model(self):
        """
        Get the model class of the reference object.
        """
        if self.ref_object_type:
            return self.ref_object_type.model_class()
        return None
    
    def set_reference_obj_model(self, model_cls, **kwargs):
        """
        Set only the content Type using the given model
        """
        if not model_cls:
            logger.warning(f"Attempted to set reference object model with invalid model class: {model_cls}")
            return  

        self.ref_object_type = ContentType.objects.get_for_model(model_cls)
        self.ref_object_id = None  # Clear the object ID when changing the model
        if kwargs.get('auto_save', True):
            self.save(update_fields=['ref_object_type', 'ref_object_id'])
    
    def assign_reference_object(self, obj, **kwargs):
        """
        Assign the reference object based on the deprecated reference_object_type and reference_object_id fields.
        """
        if not obj:
            logger.warning(f"Attempted to assign reference object with invalid object: {obj}")
            return

        self.ref_object_type = ContentType.objects.get_for_model(obj)
        self.ref_object_id = obj.pk
        if kwargs.get('auto_save', True):
            self.save(update_fields=['ref_object_type', 'ref_object_id'])

    def remove_reference_object(self, **kwargs):
        """
        Remove the reference object association.
        """
        self.ref_object_type = None
        self.ref_object_id = None
        if kwargs.get('auto_save', True):
            self.save(update_fields=['ref_object_type', 'ref_object_id'])

    def migrate_reference_object(self, *args, **kwargs):
        """
        Recommended : Bulk Update Method
        Migrate the deprecated reference_object_type and reference_object_id fields to the new generic relationship.
        This should be called during a data migration to populate the new fields based on existing data.
        
        auto_save : If True, the model instance will be saved after migration. Default is True.
        """

        if self.reference_object_type and not self.ref_object_type:
            
            model_path = EntityTypeMapping.get_model_path(self.reference_object_type.lower())
            if model_path:
                app_label, model_name = model_path.split('.')
                model_class = apps.get_model(app_label, model_name)
                
                self.set_reference_obj_model(model_class, **kwargs)

        if self.reference_object_id and not self.ref_object_id:
            try:
                id = uuid.UUID(self.reference_object_id)
                self.ref_object_id = id
                if kwargs.get('auto_save', True):
                    self.save(update_fields=['ref_object_id'])
            except Exception as error:
                logger.error(f"Error migrating reference object for WorkflowTransaction {self.id}: {error}")


    def save(self, *args, **kwargs):
        """
        Override save method to generate transaction ID if not provided.
        """
        if not self.transaction_id:
            # Generate a transaction ID with prefix WF and current year
            year = timezone.now().year
            prefix = f"WF{year}"

            with transaction.atomic():            
                # Get the last transaction ID with this prefix.
                # is_deleted__in=[True, False] bypasses the soft-delete filter so that
                # previously soft-deleted IDs are treated as already taken.
                # select_for_update() prevents concurrent requests from reading the
                # same last ID before either has committed (race condition).
                last_transaction = (
                    WorkflowTransaction.objects
                    .select_for_update()
                    .filter(
                        transaction_id__startswith=prefix,
                        is_deleted__in=[True, False],
                    )
                    .order_by('transaction_id')
                    .last()
                )
                
                if last_transaction:
                    # Extract the number from the last transaction ID
                    last_number = int(last_transaction.transaction_id[len(prefix):])
                    # Increment the number
                    new_number = last_number + 1
                else:
                    # Start with 1
                    new_number = 1
                
                # Create the new transaction ID
                self.transaction_id = f"{prefix}{new_number:06d}"
        
        # Create a snapshot of the form data if not already created
        if not self.form_data_snapshot and self.form_data:
            self.form_data_snapshot = self.form_data.copy()
        
        super().save(*args, **kwargs)
    
    def clean(self):
        """
        Validate the workflow transaction.
        """
        # Ensure the current approval level is valid
        if self.workflow_template:
            max_level = self.workflow_template.approval_levels.count()
            if max_level > 0 and self.current_approval_level > max_level:
                raise ValidationError({
                    'current_approval_level': _(f"Current approval level cannot be greater than the maximum level ({max_level}).")
                })


class ApprovalTask(BaseModel):
    """
    Model for approval tasks.
    
    An approval task represents a specific approval step within a workflow transaction
    that needs to be completed by an approver.
    """
    workflow_transaction = models.ForeignKey(
        WorkflowTransaction,
        on_delete=models.CASCADE,
        related_name='approval_tasks',
        verbose_name=_("Workflow Transaction")
    )
    approval_level = models.ForeignKey(
        ApprovalLevel,
        on_delete=models.PROTECT,
        related_name='approval_tasks',
        verbose_name=_("Approval Level")
    )
    assigned_to_user = models.ForeignKey(
        get_user_model(),
        on_delete=models.PROTECT,
        related_name='assigned_approval_tasks',
        blank=True,
        null=True,
        verbose_name=_("Assigned To User")
    )
    assigned_to_role = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name=_("Assigned To Role")
    )
    status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        verbose_name=_("Status")
    )
    assigned_date = models.DateTimeField(auto_now_add=True, verbose_name=_("Assigned Date"))
    due_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name=_("Due Date")
    )
    completed_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name=_("Completed Date")
    )
    completed_by = models.ForeignKey(
        get_user_model(),
        on_delete=models.PROTECT,
        related_name='completed_approval_tasks',
        blank=True,
        null=True,
        verbose_name=_("Completed By")
    )
    comments = models.TextField(blank=True, null=True, help_text=_("Comments provided by the approver when completing the task"), verbose_name=_("Comments"))
    is_current = models.BooleanField(
        default=True,
        help_text=_("Indicates if this is the current active task for the workflow"),
        verbose_name=_("Is Current")
    )

    is_deleted = models.BooleanField(default=False, verbose_name=_("Deleted"))

    objects = CompanyManager()
    
    class Meta:
        verbose_name = _('Approval Task')
        verbose_name_plural = _('Approval Tasks')
        ordering = ['workflow_transaction', 'approval_level__level']
    
    def __str__(self):
        return f"{self.workflow_transaction.transaction_id} - Level {self.approval_level.level} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        """
        Override save method to update completed_date when status changes.
        """
        if self.status in [
            ApprovalStatus.APPROVED,
            ApprovalStatus.REJECTED,
            ApprovalStatus.DELEGATED,
            ApprovalStatus.ESCALATED,
            ApprovalStatus.CANCELLED,
            ApprovalStatus.SKIPPED
        ] and not self.completed_date:
            self.completed_date = timezone.now()
        
        super().save(*args, **kwargs)
    
    def clean(self):
        """
        Validate the approval task.
        """
        # Ensure either assigned_to_user or assigned_to_role is set based on approval mode
        if self.approval_level.approval_mode == ApprovalMode.SPECIFIC_USER and not self.assigned_to_user:
            raise ValidationError({
                'assigned_to_user': _("Assigned user is required for Specific User approval mode.")
            })
        
        if self.approval_level.approval_mode == ApprovalMode.USER_ROLE and not self.assigned_to_role:
            raise ValidationError({
                'assigned_to_role': _("Assigned role is required for User Role approval mode.")
            })
        
        # Ensure completed_by is set when status is not pending
        if self.status != ApprovalStatus.PENDING and not self.completed_by:
            raise ValidationError({
                'completed_by': _("Completed by user is required when status is not pending.")
            })


class WorkflowTransactionHistory(BaseModel):
    """
    Model for workflow transaction history.
    
    Workflow transaction history records all actions performed on a workflow transaction,
    providing a complete audit trail of the workflow's progression.
    """
    workflow_transaction = models.ForeignKey(
        WorkflowTransaction,
        on_delete=models.CASCADE,
        related_name='history',
        verbose_name=_("Workflow Transaction")
    )
    action_type = models.CharField(
        max_length=50,
        help_text=_("Type of action (submission, approval, rejection, etc.)"),
        verbose_name=_("Action Type")
    )
    action_date = models.DateTimeField(auto_now_add=True, verbose_name=_("Action Date"))
    user = models.ForeignKey(
        get_user_model(),
        on_delete=models.PROTECT,
        related_name='workflow_history_actions',
        verbose_name=_("User")
    )
    approval_level = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text=_("Level at which action occurred"),
        verbose_name=_("Approval Level")
    )
    comments = models.TextField(blank=True, verbose_name=_("Comments"))
    metadata = models.JSONField(
        blank=True,
        null=True,
        help_text=_("Additional contextual information"),
        verbose_name=_("Metadata")
    )
    ip_address = models.GenericIPAddressField(
        blank=True,
        null=True,
        verbose_name=_("IP Address")
    )
    user_agent = models.TextField(blank=True, verbose_name=_("User Agent"))

    objects = CompanyManager()
    
    class Meta:
        verbose_name = _('Workflow Transaction History')
        verbose_name_plural = _('Workflow Transaction History')
        ordering = ['workflow_transaction', '-action_date']

    def __str__(self):
        return f"{self.workflow_transaction.transaction_id} - {self.action_type} by {self.user}"

    @classmethod
    def log_form_data_edit(
        cls,
        workflow_transaction,
        user,
        approval_level,
        old_form_data,
        new_form_data,
        changed_fields,
        ip_address=None,
        user_agent=None,
    ):
        """
        Record a form_data edit as a history entry with ``action_type='edit'``.

        Stores the diff (changed field names + before/after values for those
        fields) in the existing ``metadata`` JSONField so no migration is needed.
        """
        before = {k: (old_form_data or {}).get(k) for k in changed_fields}
        after = {k: (new_form_data or {}).get(k) for k in changed_fields}
        approval_level_num = getattr(approval_level, 'level', None)
        return cls.objects.create(
            workflow_transaction=workflow_transaction,
            action_type='edit',
            user=user,
            approval_level=approval_level_num,
            comments=f"Edited fields: {changed_fields}" if changed_fields else "",
            metadata={
                'changed_fields': changed_fields,
                'before': before,
                'after': after,
            },
            ip_address=ip_address,
            user_agent=user_agent or "",
        )