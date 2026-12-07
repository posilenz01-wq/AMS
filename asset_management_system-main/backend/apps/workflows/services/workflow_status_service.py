"""
Service for tracking workflow status.
"""

import logging
from datetime import timedelta
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.db.models import Q, Count, Avg, F, ExpressionWrapper, fields
from django.core.exceptions import ValidationError

from apps.workflows.models_transaction import (
    WorkflowTransaction,
    ApprovalTask,
    WorkflowTransactionHistory,
    WorkflowStatus,
    ApprovalStatus
)
from apps.workflows.models import (
    ApprovalLevel,
    SLATimeUnit
)
from apps.users.models import Role

logger = logging.getLogger(__name__)


class WorkflowStatusService:
    """
    Service for tracking workflow status.
    """
    
    @classmethod
    def get_user_workflow_transactions(cls, user, status=None, form_type=None, date_from=None, date_to=None, page=1, page_size=10):
        """
        Get workflow transactions initiated by a user.
        
        Args:
            user: The user who initiated the workflows.
            status: Optional status filter.
            form_type: Optional form type filter.
            date_from: Optional start date filter.
            date_to: Optional end date filter.
            page: Page number for pagination.
            page_size: Number of items per page.
            
        Returns:
            dict: A dictionary containing the workflow transactions and pagination info.
        """
        # Build the query
        query = Q(initiator=user)
        
        # Add status filter if provided
        if status:
            query &= Q(status=status)
        
        # Add entity type filter if provided
        if form_type:
            query &= Q(workflow_template__entity_type=form_type)
        
        # Add date range filter if provided
        if date_from:
            query &= Q(submission_date__gte=date_from)
        if date_to:
            query &= Q(submission_date__lte=date_to)
        
        # Get the total count
        total_count = WorkflowTransaction.objects.filter(query).count()
        
        # Calculate pagination
        total_pages = (total_count + page_size - 1) // page_size
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        
        # Get the transactions
        transactions = WorkflowTransaction.objects.filter(query).order_by('-submission_date')[start_index:end_index]
        
        # Build the response
        result = {
            'transactions': [
                {
                    'id': transaction.id,
                    'transaction_id': transaction.transaction_id,
                    'workflow_template': {
                        'id': transaction.workflow_template.id,
                        'name': transaction.workflow_template.name,
                        'entity_type': transaction.workflow_template.entity_type,
                        'entity_type_display': transaction.workflow_template.get_entity_type_display(),
                        'event_type': transaction.workflow_template.event_type,
                        'event_type_display': transaction.workflow_template.get_event_type_display()
                    },
                    'status': transaction.status,
                    'status_display': transaction.get_status_display(),
                    'current_approval_level': transaction.current_approval_level,
                    'submission_date': transaction.submission_date,
                    'estimated_completion_date': transaction.estimated_completion_date,
                    'completion_date': transaction.completion_date,
                    'reference_object_type': transaction.ref_object_type.model if transaction.ref_object_type else None,
                    'reference_object_id': str(transaction.ref_object_id) if transaction.ref_object_id else None,
                    'ref_object_type': transaction.ref_object_type.model if transaction.ref_object_type else None,
                    'ref_object_id': str(transaction.ref_object_id) if transaction.ref_object_id else None
                }
                for transaction in transactions
            ],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': total_count,
                'total_pages': total_pages
            }
        }
        
        return result
    
    @classmethod
    def get_workflow_transaction_details(cls, transaction_id):
        """
        Get detailed information about a workflow transaction.
        
        Args:
            transaction_id: The ID of the workflow transaction.
            
        Returns:
            dict: A dictionary containing detailed information about the workflow transaction.
        """
        try:
            transaction = WorkflowTransaction.objects.get(id=transaction_id)
        except WorkflowTransaction.DoesNotExist:
            raise ValidationError(_("Workflow transaction not found."))
        
        # Get the approval tasks
        tasks = ApprovalTask.objects.filter(workflow_transaction=transaction).order_by('approval_level__level')
        # Preload role names for any assigned roles to avoid N+1 queries
        role_ids = {task.assigned_to_role for task in tasks if task.assigned_to_role}
        if role_ids:
            roles_qs = Role.objects.filter(id__in=role_ids).values('id', 'name')
            role_map = {str(r['id']): r['name'] for r in roles_qs}
        else:
            role_map = {}

        # ApprovalTask rows are created lazily, one level at a time, as the
        # transaction advances - levels the transaction hasn't reached yet have
        # no task row. Build a full, ordered list of configured levels so the
        # workflow progress view can show every level (defaulting to Pending)
        # instead of only the ones with an existing task.
        all_levels = ApprovalLevel.objects.filter(
            workflow_template=transaction.workflow_template
        ).order_by('level')

        tasks_by_level_id = {}
        for task in tasks:
            tasks_by_level_id.setdefault(task.approval_level_id, []).append(task)

        def _level_status(level):
            level_tasks = tasks_by_level_id.get(level.id, [])
            if not level_tasks:
                return ApprovalStatus.PENDING
            if any(t.status == ApprovalStatus.REJECTED for t in level_tasks):
                return ApprovalStatus.REJECTED
            if all(t.status == ApprovalStatus.APPROVED for t in level_tasks):
                return ApprovalStatus.APPROVED
            return ApprovalStatus.PENDING

        levels_progress = []
        for level in all_levels:
            level_status = _level_status(level)
            levels_progress.append({
                'id': level.id,
                'level': level.level,
                'description': level.description,
                'status': level_status,
                'status_display': level_status.label,
            })

        # Get the transaction history
        history = WorkflowTransactionHistory.objects.filter(workflow_transaction=transaction).order_by('-action_date')
        
        # Build the response
        result = {
            'transaction': {
                'id': transaction.id,
                'transaction_id': transaction.transaction_id,
                'workflow_template': {
                    'id': transaction.workflow_template.id,
                    'name': transaction.workflow_template.name,
                    'entity_type': transaction.workflow_template.entity_type,
                    'entity_type_display': transaction.workflow_template.get_entity_type_display(),
                    'event_type': transaction.workflow_template.event_type,
                    'event_type_display': transaction.workflow_template.get_event_type_display(),
                    'priority': transaction.workflow_template.priority,
                    'priority_display': transaction.workflow_template.get_priority_display()
                },
                'initiator': {
                    'id': transaction.initiator.id,
                    'username': transaction.initiator.username,
                    'email': transaction.initiator.email,
                    'full_name': f"{transaction.initiator.first_name} {transaction.initiator.last_name}".strip()
                },
                'status': transaction.status,
                'status_display': transaction.get_status_display(),
                'current_approval_level': transaction.current_approval_level,
                'submission_date': transaction.submission_date,
                'estimated_completion_date': transaction.estimated_completion_date,
                'completion_date': transaction.completion_date,
                'form_data': transaction.form_data,
                'form_data_snapshot': transaction.form_data_snapshot,
                'reference_object_type': transaction.reference_object_type,
                'reference_object_id': transaction.reference_object_id,
                'ref_object_type': transaction.ref_object_type.model if transaction.ref_object_type else None,
                'ref_object_id': str(transaction.ref_object_id) if transaction.ref_object_id else None
            },
            'tasks': [
                {
                    'id': task.id,
                    'approval_level': {
                        'id': task.approval_level.id,
                        'level': task.approval_level.level,
                        'description': task.approval_level.description,
                        'approval_mode': task.approval_level.approval_mode,
                        'approval_mode_display': task.approval_level.get_approval_mode_display(),
                        'approval_type': task.approval_level.approval_type,
                        'approval_type_display': task.approval_level.get_approval_type_display()
                    },
                    'status': task.status,
                    'status_display': task.get_status_display(),
                    'assigned_date': task.assigned_date,
                    'due_date': task.due_date,
                    'completed_date': task.completed_date,
                    'is_current': task.is_current,
                    'assigned_to_user': {
                        'id': task.assigned_to_user.id,
                        'username': task.assigned_to_user.username,
                        'email': task.assigned_to_user.email,
                        'full_name': f"{task.assigned_to_user.first_name} {task.assigned_to_user.last_name}".strip()
                    } if task.assigned_to_user else None,
                    'assigned_to_role': task.assigned_to_role,
                    'assigned_to_role_name': role_map.get(str(task.assigned_to_role)) if task.assigned_to_role else None,
                    'completed_by': {
                        'id': task.completed_by.id,
                        'username': task.completed_by.username,
                        'email': task.completed_by.email,
                        'full_name': f"{task.completed_by.first_name} {task.completed_by.last_name}".strip()
                    } if task.completed_by else None,
                    'comments': task.comments
                }
                for task in tasks
            ],
            'levels': levels_progress,
            'history': [
                {
                    'id': entry.id,
                    'action_type': entry.action_type,
                    'action_type_display': (
                        'transaction_generated'
                        if entry.action_type == 'level_change' and entry.approval_level == 1
                        else f"moved_to_level_{entry.approval_level}"
                        if (
                            entry.action_type == 'level_change'
                            and entry.approval_level is not None
                            and entry.approval_level > 1
                        )
                        else entry.action_type
                    ),
                    'action_date': entry.action_date,
                    'user': {
                        'id': entry.user.id,
                        'username': entry.user.username,
                        'email': entry.user.email,
                        'full_name': f"{entry.user.first_name} {entry.user.last_name}".strip()
                    } if entry.user else None,
                    'approval_level': entry.approval_level,
                    'comments': entry.comments,
                    'metadata': entry.metadata
                }
                for entry in history
            ],
            'progress': {
                'total_levels': ApprovalLevel.objects.filter(workflow_template=transaction.workflow_template).count(),
                'completed_levels': transaction.current_approval_level - 1 if transaction.status in [WorkflowStatus.PENDING, WorkflowStatus.IN_PROGRESS] else (
                    ApprovalLevel.objects.filter(workflow_template=transaction.workflow_template).count() 
                    if transaction.status == WorkflowStatus.APPROVED else 0
                ),
                'percentage': cls._calculate_progress_percentage(transaction)
            },
            'sla': {
                'is_compliant': cls._is_sla_compliant(transaction),
                'estimated_completion': transaction.estimated_completion_date,
                'time_remaining': cls._calculate_time_remaining(transaction),
                'time_elapsed': cls._calculate_time_elapsed(transaction)
            }
        }
        
        return result
    
    @classmethod
    def get_active_level_details(cls, transaction_id):
        """
        Get detailed information about the active approval level of a workflow transaction.
        
        Args:
            transaction_id: The ID of the workflow transaction.
            
        Returns:
            dict: A dictionary containing detailed information about the active approval level.
        """
        try:
            transaction = WorkflowTransaction.objects.get(id=transaction_id)
        except WorkflowTransaction.DoesNotExist:
            raise ValidationError(_("Workflow transaction not found."))
        
        # Get the active approval level
        try:
            approval_level = ApprovalLevel.objects.get(
                workflow_template=transaction.workflow_template,
                level=transaction.current_approval_level
            )
        except ApprovalLevel.DoesNotExist:
            return {
                'error': _("No active approval level found for this transaction."),
                'transaction_id': transaction.transaction_id,
                'status': transaction.status,
                'status_display': transaction.get_status_display()
            }
        
        # Get the active tasks
        active_tasks = ApprovalTask.objects.filter(
            workflow_transaction=transaction,
            approval_level=approval_level,
            is_current=True
        )
        
        # Build the response
        result = {
            'transaction_id': transaction.transaction_id,
            'status': transaction.status,
            'status_display': transaction.get_status_display(),
            'approval_level': {
                'id': approval_level.id,
                'level': approval_level.level,
                'description': approval_level.description,
                'approval_mode': approval_level.approval_mode,
                'approval_mode_display': approval_level.get_approval_mode_display(),
                'approval_type': approval_level.approval_type,
                'approval_type_display': approval_level.get_approval_type_display()
            },
            'active_tasks': [
                {
                    'id': task.id,
                    'status': task.status,
                    'status_display': task.get_status_display(),
                    'assigned_date': task.assigned_date,
                    'due_date': task.due_date,
                    'assigned_to_user': {
                        'id': task.assigned_to_user.id,
                        'username': task.assigned_to_user.username,
                        'email': task.assigned_to_user.email,
                        'full_name': f"{task.assigned_to_user.first_name} {task.assigned_to_user.last_name}".strip()
                    } if task.assigned_to_user else None,
                    'assigned_to_role': task.assigned_to_role,
                    'assigned_to_role_name': role_map.get(str(task.assigned_to_role)) if task.assigned_to_role else None
                }
                for task in active_tasks
            ],
            'time_at_level': cls._calculate_time_at_level(transaction, approval_level),
            'sla': {
                'is_compliant': cls._is_level_sla_compliant(transaction, approval_level),
                'due_date': cls._calculate_level_due_date(transaction, approval_level),
                'time_remaining': cls._calculate_level_time_remaining(transaction, approval_level)
            }
        }
        
        return result
    
    @classmethod
    def calculate_estimated_completion_date(cls, transaction):
        """
        Calculate the estimated completion date for a workflow transaction.
        
        Args:
            transaction: The workflow transaction.
            
        Returns:
            datetime: The estimated completion date.
        """
        # Get all approval levels for this workflow template
        approval_levels = ApprovalLevel.objects.filter(
            workflow_template=transaction.workflow_template
        ).order_by('level')
        
        # Start with the submission date
        estimated_date = transaction.submission_date
        
        # For each approval level, add the SLA time
        for level in approval_levels:
            if level.reminder_sla_value and level.reminder_sla_unit:
                if level.reminder_sla_unit == SLATimeUnit.MINUTES:
                    estimated_date += timedelta(minutes=level.reminder_sla_value)
                elif level.reminder_sla_unit == SLATimeUnit.HOURS:
                    estimated_date += timedelta(hours=level.reminder_sla_value)
                elif level.reminder_sla_unit == SLATimeUnit.DAYS:
                    estimated_date += timedelta(days=level.reminder_sla_value)
        
        return estimated_date
    
    @classmethod
    def _calculate_progress_percentage(cls, transaction):
        """
        Calculate the progress percentage of a workflow transaction.
        
        Args:
            transaction: The workflow transaction.
            
        Returns:
            int: The progress percentage (0-100).
        """
        # Get the total number of approval levels
        total_levels = ApprovalLevel.objects.filter(
            workflow_template=transaction.workflow_template
        ).count()
        
        if total_levels == 0:
            return 100  # No approval levels means it's complete
        
        # Calculate based on the status
        if transaction.status == WorkflowStatus.APPROVED:
            return 100
        elif transaction.status == WorkflowStatus.REJECTED:
            # Calculate how far it got before rejection
            completed_levels = transaction.current_approval_level - 1
            return int((completed_levels / total_levels) * 100)
        elif transaction.status in [WorkflowStatus.PENDING, WorkflowStatus.IN_PROGRESS]:
            # Calculate based on current level
            completed_levels = transaction.current_approval_level - 1
            return int((completed_levels / total_levels) * 100)
        else:
            # For other statuses (cancelled, etc.)
            return 0
    
    @classmethod
    def _is_sla_compliant(cls, transaction):
        """
        Check if a workflow transaction is compliant with its SLA.
        
        Args:
            transaction: The workflow transaction.
            
        Returns:
            bool: True if the transaction is SLA compliant, False otherwise.
        """
        if not transaction.estimated_completion_date:
            return True  # No SLA defined
        
        if transaction.status in [WorkflowStatus.APPROVED, WorkflowStatus.REJECTED]:
            # Check if it was completed before the estimated completion date
            return transaction.completion_date <= transaction.estimated_completion_date
        
        # For in-progress transactions, check if we're still before the estimated completion date
        return timezone.now() <= transaction.estimated_completion_date
    
    @classmethod
    def _calculate_time_remaining(cls, transaction):
        """
        Calculate the time remaining until the estimated completion date.
        
        Args:
            transaction: The workflow transaction.
            
        Returns:
            timedelta: The time remaining, or None if no estimated completion date.
        """
        if not transaction.estimated_completion_date:
            return None
        
        if transaction.status in [WorkflowStatus.APPROVED, WorkflowStatus.REJECTED]:
            return timedelta(0)  # Already completed
        
        now = timezone.now()
        if now >= transaction.estimated_completion_date:
            return timedelta(0)  # Already past the estimated completion date
        
        return transaction.estimated_completion_date - now
    
    @classmethod
    def _calculate_time_elapsed(cls, transaction):
        """
        Calculate the time elapsed since the submission date.
        
        Args:
            transaction: The workflow transaction.
            
        Returns:
            timedelta: The time elapsed.
        """
        if transaction.status in [WorkflowStatus.APPROVED, WorkflowStatus.REJECTED]:
            return transaction.completion_date - transaction.submission_date
        
        return timezone.now() - transaction.submission_date
    
    @classmethod
    def _calculate_time_at_level(cls, transaction, approval_level):
        """
        Calculate the time spent at a specific approval level.
        
        Args:
            transaction: The workflow transaction.
            approval_level: The approval level.
            
        Returns:
            timedelta: The time spent at the level.
        """
        # Find the history entry for when this level was entered
        try:
            level_entry = WorkflowTransactionHistory.objects.filter(
                workflow_transaction=transaction,
                action_type="level_change",
                approval_level=approval_level.level
            ).order_by('action_date').first()
            
            if not level_entry:
                # If no level change entry, use the submission date for level 1
                if approval_level.level == 1:
                    level_start = transaction.submission_date
                else:
                    return None  # Can't determine when this level was entered
            else:
                level_start = level_entry.action_date
            
            # Check if the level has been completed
            level_completion = WorkflowTransactionHistory.objects.filter(
                workflow_transaction=transaction,
                action_type__in=["approval", "rejection", "level_change"],
                approval_level=approval_level.level
            ).exclude(id=level_entry.id).order_by('action_date').first()
            
            if level_completion:
                return level_completion.action_date - level_start
            
            # If not completed, calculate time from start to now
            return timezone.now() - level_start
            
        except Exception as e:
            logger.error(f"Error calculating time at level: {e}")
            return None
    
    @classmethod
    def _is_level_sla_compliant(cls, transaction, approval_level):
        """
        Check if a specific approval level is compliant with its SLA.
        
        Args:
            transaction: The workflow transaction.
            approval_level: The approval level.
            
        Returns:
            bool: True if the level is SLA compliant, False otherwise.
        """
        if not approval_level.reminder_sla_value or not approval_level.reminder_sla_unit:
            return True  # No SLA defined for this level
        
        due_date = cls._calculate_level_due_date(transaction, approval_level)
        if not due_date:
            return True  # Can't determine due date
        
        # Check if the level has been completed
        tasks = ApprovalTask.objects.filter(
            workflow_transaction=transaction,
            approval_level=approval_level
        )
        
        completed_tasks = tasks.filter(
            status__in=[ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]
        )
        
        if completed_tasks.exists():
            # Check if any task was completed after the due date
            for task in completed_tasks:
                if task.completed_date > due_date:
                    return False
            return True
        
        # If not completed, check if we're still before the due date
        return timezone.now() <= due_date
    
    @classmethod
    def _calculate_level_due_date(cls, transaction, approval_level):
        """
        Calculate the due date for a specific approval level.
        
        Args:
            transaction: The workflow transaction.
            approval_level: The approval level.
            
        Returns:
            datetime: The due date, or None if no SLA defined.
        """
        if not approval_level.reminder_sla_value or not approval_level.reminder_sla_unit:
            return None  # No SLA defined for this level
        
        # Find when this level was entered
        try:
            level_entry = WorkflowTransactionHistory.objects.filter(
                workflow_transaction=transaction,
                action_type="level_change",
                approval_level=approval_level.level
            ).order_by('action_date').first()
            
            if not level_entry:
                # If no level change entry, use the submission date for level 1
                if approval_level.level == 1:
                    level_start = transaction.submission_date
                else:
                    return None  # Can't determine when this level was entered
            else:
                level_start = level_entry.action_date
            
            # Calculate the due date based on the SLA
            if approval_level.reminder_sla_unit == SLATimeUnit.MINUTES:
                return level_start + timedelta(minutes=approval_level.reminder_sla_value)
            elif approval_level.reminder_sla_unit == SLATimeUnit.HOURS:
                return level_start + timedelta(hours=approval_level.reminder_sla_value)
            elif approval_level.reminder_sla_unit == SLATimeUnit.DAYS:
                return level_start + timedelta(days=approval_level.reminder_sla_value)
            
            return None
            
        except Exception as e:
            logger.error(f"Error calculating level due date: {e}")
            return None
    
    @classmethod
    def _calculate_level_time_remaining(cls, transaction, approval_level):
        """
        Calculate the time remaining until the due date for a specific approval level.
        
        Args:
            transaction: The workflow transaction.
            approval_level: The approval level.
            
        Returns:
            timedelta: The time remaining, or None if no SLA defined.
        """
        due_date = cls._calculate_level_due_date(transaction, approval_level)
        if not due_date:
            return None
        
        # Check if the level has been completed
        tasks = ApprovalTask.objects.filter(
            workflow_transaction=transaction,
            approval_level=approval_level
        )
        
        completed_tasks = tasks.filter(
            status__in=[ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]
        )
        
        if completed_tasks.exists():
            return timedelta(0)  # Already completed
        
        now = timezone.now()
        if now >= due_date:
            return timedelta(0)  # Already past the due date
        
        return due_date - now
        
    @classmethod
    def delete_workflow_transaction(cls, transaction_id, user):
        """
        Delete a workflow transaction and all related records.
        
        Args:
            transaction_id: ID of the transaction to delete
            user: User performing the deletion
            
        Returns:
            dict: Result of the operation
        """
        try:
            transaction = WorkflowTransaction.objects.get(id=transaction_id)
            
            # Check if transaction can be deleted
            if transaction.status not in ['pending', 'rejected']:
                return {
                    'success': False,
                    'message': 'Only pending or rejected transactions can be deleted'
                }
            
            # Store transaction ID for logging
            transaction_id_str = transaction.transaction_id
            
            # Delete the transaction (will cascade to related records)
            transaction.delete()
            
            logger.info(f"Workflow transaction {transaction_id_str} deleted by user {user.id}")
            
            return {
                'success': True,
                'message': f"Workflow transaction {transaction_id_str} deleted successfully"
            }
        except WorkflowTransaction.DoesNotExist:
            return {
                'success': False,
                'message': f"Workflow transaction {transaction_id} not found"
            }
        except Exception as e:
            logger.error(f"Error deleting workflow transaction {transaction_id}: {str(e)}")
            return {
                'success': False,
                'message': f"Error deleting workflow transaction: {str(e)}"
            }