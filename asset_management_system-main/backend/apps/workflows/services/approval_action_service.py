"""
Service for handling approval actions.
"""

import logging
import uuid
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from rest_framework.exceptions import APIException

from apps.workflows.models_transaction import (
    WorkflowTransaction,
    ApprovalTask,
    WorkflowTransactionHistory,
    ApprovalStatus,
    WorkflowStatus
)
from apps.workflows.models import (
    ApprovalLevel,
    ApprovalType,
    ApprovalMode
)
from apps.workflows.services.entity_handler import WorkflowHandlerRegistry
from apps.workflows.permissions import has_override_task_permission

User = get_user_model()
logger = logging.getLogger(__name__)


class ApprovalActionService:
    """
    Service for handling approval actions.
    """
    
    @classmethod
    def approve_task(cls, task_id, user, comments=None, ip_address=None, user_agent=None):
        """
        Approve an approval task.
        
        Args:
            task_id: The ID of the approval task.
            user: The user approving the task.
            comments: Optional comments for the approval.
            ip_address: Optional IP address of the user.
            user_agent: Optional user agent of the user.
            
        Returns:
            dict: A dictionary containing the result of the approval action.
        """
        try:
            task = ApprovalTask.objects.get(id=task_id)
        except ApprovalTask.DoesNotExist:
            raise ValidationError(_("Approval task not found."))
        
        # Check if the task is already completed
        if task.status != ApprovalStatus.PENDING:
            raise ValidationError(_("This task has already been completed."))
        
        # Check if the user has permission to approve this task
        if not cls._can_user_approve_task(task, user):
            raise ValidationError(_("You do not have permission to approve this task."))

        is_override = not cls._is_task_assignee(task, user)

        # Get the workflow transaction
        workflow_transaction = task.workflow_transaction
        
        # Get the approval level
        approval_level = task.approval_level
        
        # Update the task
        task.status = ApprovalStatus.APPROVED
        task.completed_date = timezone.now()
        task.completed_by = user
        task.comments = comments if comments else ""
        task.save()
        
        # Create a history record
        WorkflowTransactionHistory.objects.create(
            workflow_transaction=workflow_transaction,
            action_type="approval",
            user=user,
            approval_level=approval_level.level,
            comments=comments,
            ip_address=ip_address,
            user_agent=user_agent or "",  # Provide empty string if user_agent is None
            metadata={
                "task_id": str(task.id),
                "approval_level_id": str(approval_level.id),
                "is_override": is_override
            }
        )
        
        # Check if this is a parallel approval
        if approval_level.approval_type == ApprovalType.PARALLEL:
            # Check if all required approvals have been received
            cls._handle_parallel_approval(workflow_transaction, approval_level)
        else:
            # Move to the next approval level
            cls._move_to_next_approval_level(workflow_transaction, approval_level)
        
        return {
            "success": True,
            "message": _("Task approved successfully."),
            "task_id": task.id,
            "workflow_transaction_id": workflow_transaction.id,
            "transaction_id": workflow_transaction.transaction_id,
            "status": workflow_transaction.status,
            "status_display": workflow_transaction.get_status_display()
        }

    @classmethod
    def bulk_approve_tasks(cls, task_ids, user, comments=None, ip_address=None, user_agent=None):
        """
        Approve several approval tasks, each one in its own transaction.

        Args:
            task_ids: The IDs of the approval tasks to approve.
            user: The user approving the tasks.
            comments: Optional comments, saved on every approved task.
            ip_address: Optional IP address of the user.
            user_agent: Optional user agent of the user.

        Returns:
            dict: The approved (succeeded) and failed tasks with their counts.
        """
        return cls._run_bulk_action(cls.approve_task, task_ids, user, comments, ip_address, user_agent)

    @classmethod
    def bulk_reject_tasks(cls, task_ids, user, comments, ip_address=None, user_agent=None):
        """
        Reject several approval tasks, each one in its own transaction.

        Args:
            task_ids: The IDs of the approval tasks to reject.
            user: The user rejecting the tasks.
            comments: The rejection reason (required), saved on every rejected task.
            ip_address: Optional IP address of the user.
            user_agent: Optional user agent of the user.

        Returns:
            dict: The rejected (succeeded) and failed tasks with their counts.
        """
        return cls._run_bulk_action(cls.reject_task, task_ids, user, comments, ip_address, user_agent)

    @classmethod
    def _run_bulk_action(cls, action, task_ids, user, comments, ip_address, user_agent):
        """
        Run a single-task action (approve_task / reject_task) for every task ID.

        Each task runs in its own transaction: a task that fails is rolled back on its
        own and reported in ``failed`` with the reason; it does not block the others.
        """
        task_ids = list(dict.fromkeys(task_ids))  # drop duplicates, keep the selection order

        # Transaction IDs let the user recognise failed tasks (looked up once, before acting)
        transaction_ids = {
            str(task_id): transaction_id
            for task_id, transaction_id in ApprovalTask.objects.filter(id__in=task_ids).values_list(
                'id', 'workflow_transaction__transaction_id'
            )
        }

        succeeded, failed = [], []
        for task_id in task_ids:
            try:
                with transaction.atomic():
                    result = action(
                        task_id=task_id,
                        user=user,
                        comments=comments,
                        ip_address=ip_address,
                        user_agent=user_agent
                    )
            except Exception as exc:
                if not isinstance(exc, (ValidationError, APIException)):
                    logger.exception(f"Bulk action: unexpected error for approval task {task_id}")
                failed.append({
                    "task_id": task_id,
                    "transaction_id": transaction_ids.get(str(task_id)),
                    "reason": cls._get_error_message(exc)
                })
            else:
                succeeded.append({
                    "task_id": result["task_id"],
                    "transaction_id": result["transaction_id"],
                    "status": result["status"],
                    "status_display": result["status_display"]
                })

        return {
            "succeeded_count": len(succeeded),
            "failed_count": len(failed),
            "succeeded": succeeded,
            "failed": failed
        }

    @classmethod
    def _get_error_message(cls, exc):
        """
        Get a readable message for an error raised while acting on a single task.
        """
        if isinstance(exc, ValidationError):
            return " ".join(str(message) for message in exc.messages)
        if isinstance(exc, APIException):
            return " ".join(cls._flatten_error_detail(exc.detail))
        return str(_("Unexpected error while processing this task."))

    @classmethod
    def _flatten_error_detail(cls, detail):
        """
        Flatten a DRF error detail (string, list or dict) into a list of messages.
        """
        if isinstance(detail, dict):
            return [message for value in detail.values() for message in cls._flatten_error_detail(value)]
        if isinstance(detail, (list, tuple)):
            return [message for item in detail for message in cls._flatten_error_detail(item)]
        return [str(detail)]

    @classmethod
    @transaction.atomic
    def reject_task(cls, task_id, user, comments, ip_address=None, user_agent=None):
        """
        Reject an approval task.
        
        Args:
            task_id: The ID of the approval task.
            user: The user rejecting the task.
            comments: Comments for the rejection (required).
            ip_address: Optional IP address of the user.
            user_agent: Optional user agent of the user.
            
        Returns:
            dict: A dictionary containing the result of the rejection action.
        """
        if not comments:
            raise ValidationError(_("Comments are required for rejection."))
        
        try:
            task = ApprovalTask.objects.get(id=task_id)
        except ApprovalTask.DoesNotExist:
            raise ValidationError(_("Approval task not found."))
        
        # Check if the task is already completed
        if task.status != ApprovalStatus.PENDING:
            raise ValidationError(_("This task has already been completed."))
        
        # Check if the user has permission to reject this task
        if not cls._can_user_approve_task(task, user):
            raise ValidationError(_("You do not have permission to reject this task."))

        is_override = not cls._is_task_assignee(task, user)

        # Get the workflow transaction
        workflow_transaction = task.workflow_transaction
        
        # Get the approval level
        approval_level = task.approval_level
        
        # Update the task
        task.status = ApprovalStatus.REJECTED
        task.completed_date = timezone.now()
        task.completed_by = user
        task.comments = comments if comments else ""
        task.save()
        
        # Create a history record
        WorkflowTransactionHistory.objects.create(
            workflow_transaction=workflow_transaction,
            action_type="rejection",
            user=user,
            approval_level=approval_level.level,
            comments=comments,
            ip_address=ip_address,
            user_agent=user_agent or "",  # Provide empty string if user_agent is None
            metadata={
                "task_id": str(task.id),
                "approval_level_id": str(approval_level.id),
                "is_override": is_override
            }
        )
        
        # Reject the workflow transaction
        workflow_transaction.status = WorkflowStatus.REJECTED
        workflow_transaction.completion_date = timezone.now()
        workflow_transaction.save()
        
        # Notify registered entity handler of rejection
        entity_type = workflow_transaction.workflow_template.entity_type
        WorkflowHandlerRegistry.dispatch_rejection(entity_type, workflow_transaction)

        # Mark all other pending tasks as cancelled
        ApprovalTask.objects.filter(
            workflow_transaction=workflow_transaction,
            status=ApprovalStatus.PENDING
        ).exclude(id=task.id).update(
            status=ApprovalStatus.CANCELLED,
            completed_date=timezone.now(),
            comments=_("Cancelled due to rejection at level {}.").format(approval_level.level)
        )
        
        return {
            "success": True,
            "message": _("Task rejected successfully."),
            "task_id": task.id,
            "workflow_transaction_id": workflow_transaction.id,
            "transaction_id": workflow_transaction.transaction_id,
            "status": workflow_transaction.status,
            "status_display": workflow_transaction.get_status_display()
        }
    
    @classmethod
    @transaction.atomic
    def cancel_workflow(cls, workflow_transaction_id, user, comments=None, ip_address=None, user_agent=None, extra_metadata=None):
        """
        Cancel a workflow transaction.

        Args:
            workflow_transaction_id: The ID of the workflow transaction.
            user: The user cancelling the workflow.
            comments: Optional comments for the cancellation.
            ip_address: Optional IP address of the user.
            user_agent: Optional user agent of the user.
            extra_metadata: Optional additional metadata for the history record.

        Returns:
            dict: A dictionary containing the result of the cancellation action.
        """
        try:
            workflow_transaction = WorkflowTransaction.objects.get(id=workflow_transaction_id)
        except WorkflowTransaction.DoesNotExist:
            raise ValidationError(_("Workflow transaction not found."))
        
        # Check if the workflow is already completed
        if workflow_transaction.status in [
            WorkflowStatus.APPROVED, 
            WorkflowStatus.REJECTED, 
            WorkflowStatus.CANCELLED,
            WorkflowStatus.COMPLETED
        ]:
            raise ValidationError(_("This workflow has already been completed."))
        
        # Update the workflow transaction
        workflow_transaction.status = WorkflowStatus.CANCELLED
        workflow_transaction.completion_date = timezone.now()
        workflow_transaction.save()
        
        # Notify registered entity handler of cancellation
        entity_type = workflow_transaction.workflow_template.entity_type
        WorkflowHandlerRegistry.dispatch_cancel(entity_type, workflow_transaction)

        # Mark all pending tasks as cancelled
        ApprovalTask.objects.filter(
            workflow_transaction=workflow_transaction,
            status=ApprovalStatus.PENDING
        ).update(
            status=ApprovalStatus.CANCELLED,
            completed_date=timezone.now(),
            completed_by=user,
            comments=comments or _("Cancelled by user.")
        )
        
        # Create a history record
        WorkflowTransactionHistory.objects.create(
            workflow_transaction=workflow_transaction,
            action_type="cancellation",
            user=user,
            approval_level=workflow_transaction.current_approval_level,
            comments=comments or _("Workflow cancelled by user."),
            ip_address=ip_address,
            user_agent=user_agent or "",
            metadata={
                "cancelled_by": str(user.id),
                **(extra_metadata or {})
            }
        )
        
        return {
            "success": True,
            "message": _("Workflow cancelled successfully."),
            "workflow_transaction_id": workflow_transaction.id,
            "transaction_id": workflow_transaction.transaction_id,
            "status": workflow_transaction.status,
            "status_display": workflow_transaction.get_status_display()
        }
    
    @classmethod
    @transaction.atomic
    def reassign_task(cls, task_id, user, reason, assigned_to_user_id=None, assigned_to_role_id=None, ip_address=None, user_agent=None):
        """
        Reassign a pending approval task to another user or role.

        Only the running task is changed; the workflow template is left untouched.
        The target follows the approval type of the task's level: a Specific User task goes
        to a user (with the "Override task" permission), a User Role task goes to a role.

        Args:
            task_id: The ID of the approval task.
            user: The user performing the reassignment.
            reason: The reason for the reassignment (required).
            assigned_to_user_id: The ID of the user to assign the task to (Specific User tasks).
            assigned_to_role_id: The ID of the role to assign the task to (User Role tasks).
            ip_address: Optional IP address of the user.
            user_agent: Optional user agent of the user.

        Returns:
            dict: A dictionary containing the result of the reassignment.
        """
        if not reason or not reason.strip():
            raise ValidationError(_("A reason is required for reassignment."))

        if bool(assigned_to_user_id) == bool(assigned_to_role_id):
            raise ValidationError(_("Select either a user or a role to reassign the task to."))

        try:
            task = ApprovalTask.objects.get(id=task_id)
        except ApprovalTask.DoesNotExist:
            raise ValidationError(_("Approval task not found."))

        if task.status != ApprovalStatus.PENDING:
            raise ValidationError(_("Only pending tasks can be reassigned."))

        if not cls._can_user_approve_task(task, user):
            raise ValidationError(_("You are not authorized to reassign this task."))

        is_override = not cls._is_task_assignee(task, user)
        workflow_transaction = task.workflow_transaction
        is_role_task = task.approval_level.approval_mode == ApprovalMode.USER_ROLE

        if is_role_task and not assigned_to_role_id:
            raise ValidationError(_("This task is assigned to a role. Select a role to reassign it to."))
        if not is_role_task and assigned_to_role_id:
            raise ValidationError(_("This task is assigned to a user. Select a user to reassign it to."))

        previous_assignee = cls._describe_assignee(task.assigned_to_user, task.assigned_to_role)

        if is_role_task:
            role, role_users = cls._get_reassign_role(task, workflow_transaction, assigned_to_role_id)
            task.assigned_to_user = None
            task.assigned_to_role = str(role.id)
            new_assignee_details = {"type": "role", "id": str(role.id), "name": role.name}
            users_to_notify = list(role_users)
        else:
            new_assignee = cls._get_reassign_user(task, workflow_transaction, assigned_to_user_id)
            task.assigned_to_user = new_assignee
            task.assigned_to_role = None
            new_assignee_details = cls._describe_assignee(new_assignee, None)
            users_to_notify = [new_assignee]

        task.save()

        WorkflowTransactionHistory.objects.create(
            workflow_transaction=workflow_transaction,
            action_type="reassignment",
            user=user,
            approval_level=task.approval_level.level,
            comments=reason,
            ip_address=ip_address,
            user_agent=user_agent or "",
            metadata={
                "task_id": str(task.id),
                "approval_level_id": str(task.approval_level.id),
                "previous_assignee": previous_assignee,
                "new_assignee": new_assignee_details,
                "is_override": is_override
            }
        )

        # Let the new approver(s) know about the task. A failed notification must not undo the reassignment.
        from apps.notifications.services import NotificationService
        for user_to_notify in users_to_notify:
            try:
                NotificationService._notify_task_assignment(task, user_to_notify)
            except Exception as e:
                logger.error(f"Error sending reassignment notification for approval task {task.id} to user {user_to_notify.id}: {str(e)}")

        return {
            "success": True,
            "message": _("Task reassigned successfully."),
            "task_id": task.id,
            "workflow_transaction_id": workflow_transaction.id,
            "transaction_id": workflow_transaction.transaction_id,
            "assigned_to_user": task.assigned_to_user.id if task.assigned_to_user else None,
            "assigned_to_role": task.assigned_to_role,
            "previous_assignee": previous_assignee,
            "new_assignee": new_assignee_details
        }

    @classmethod
    def _get_reassign_user(cls, task, workflow_transaction, assigned_to_user_id):
        """
        Validate and return the user a Specific User task is reassigned to.
        Only users with the "Override task" permission can be selected.
        """
        try:
            new_assignee = User.objects.get(id=assigned_to_user_id, is_active=True)
        except User.DoesNotExist:
            raise ValidationError(_("Assigned user not found."))

        if (
            workflow_transaction.company_id
            and new_assignee.company_id
            and new_assignee.company_id != workflow_transaction.company_id
        ):
            raise ValidationError(_("Assigned user not found."))

        if task.assigned_to_user_id == new_assignee.id:
            raise ValidationError(_("The task is already assigned to this user."))

        from apps.workflows.services.approval_task_service import ApprovalTaskService
        if not ApprovalTaskService.get_override_task_users().filter(id=new_assignee.id).exists():
            raise ValidationError(_("The task can only be reassigned to a user with the Override task permission."))

        return new_assignee

    @classmethod
    def _get_reassign_role(cls, task, workflow_transaction, assigned_to_role_id):
        """
        Validate and return the role a User Role task is reassigned to, with its active users.
        The role must belong to the company and have at least one active user.
        """
        from apps.users.models import Role
        from apps.workflows.services.approval_task_service import ApprovalTaskService

        role = Role.objects.filter(id=assigned_to_role_id).first()
        if not role or (
            workflow_transaction.company_id
            and role.company_id
            and role.company_id != workflow_transaction.company_id
        ):
            raise ValidationError(_("Selected role not found."))

        # Older tasks may store the role name instead of the role ID
        if str(task.assigned_to_role) in (str(role.id), role.name):
            raise ValidationError(_("The task is already assigned to this role."))

        role_users = ApprovalTaskService.get_role_users(role.id)
        if not role_users.exists():
            raise ValidationError(_("The selected role has no users assigned."))

        return role, role_users

    @classmethod
    def _describe_assignee(cls, assigned_user, assigned_role):
        """
        Build a readable snapshot of a task assignee for the transaction history.

        Args:
            assigned_user: The assigned user, if any.
            assigned_role: The assigned role (role ID or name), if any.

        Returns:
            dict: The assignee's type, ID and display name.
        """
        if assigned_user:
            return {
                "type": "user",
                "id": str(assigned_user.id),
                "name": f"{assigned_user.first_name} {assigned_user.last_name}".strip() or assigned_user.email
            }

        if assigned_role:
            from apps.users.models import Role
            role_name = assigned_role
            try:
                role = Role.objects.filter(id=uuid.UUID(str(assigned_role))).first()
                if role:
                    role_name = role.name
            except ValueError:
                # Older tasks may store the role name instead of its ID
                pass
            return {
                "type": "role",
                "id": str(assigned_role),
                "name": role_name
            }

        return None

    @classmethod
    def _is_task_assignee(cls, task, user):
        """
        Check if a user is the assignee of a task (directly or through their role).

        Args:
            task: The approval task.
            user: The user to check.

        Returns:
            bool: True if the task is assigned to the user or one of their roles.
        """
        # If the task is assigned to a specific user, check if it's this user
        if task.assigned_to_user and task.assigned_to_user == user:
            return True

        # If the task is assigned to a role, check if the user has this role
        if task.assigned_to_role and user.has_role(task.assigned_to_role):
            return True

        # If the task is assigned to a reporting level, check if the user is at this level
        # This would require additional logic based on your reporting hierarchy implementation

        # For now, return False for any other case
        return False

    @classmethod
    def _can_user_approve_task(cls, task, user):
        """
        Check if a user can approve a task.

        The assignee can always act on the task. Users with the "Override task"
        permission can act on any task.

        Args:
            task: The approval task.
            user: The user to check.

        Returns:
            bool: True if the user can approve the task, False otherwise.
        """
        return cls._is_task_assignee(task, user) or has_override_task_permission(user)
    
    @classmethod
    def _handle_parallel_approval(cls, workflow_transaction, approval_level):
        """
        Handle parallel approval logic.
        
        Args:
            workflow_transaction: The workflow transaction.
            approval_level: The approval level.
        """
        # Get all tasks for this approval level
        tasks = ApprovalTask.objects.filter(
            workflow_transaction=workflow_transaction,
            approval_level=approval_level
        )
        
        # Count approved and total tasks
        total_tasks = tasks.count()
        approved_tasks = tasks.filter(status=ApprovalStatus.APPROVED).count()
        
        # Check if we have enough approvals
        required_approvals = approval_level.parallel_approvers_required or total_tasks
        
        if approved_tasks >= required_approvals:
            # We have enough approvals, move to the next level
            cls._move_to_next_approval_level(workflow_transaction, approval_level)
        else:
            # Not enough approvals yet, do nothing
            pass
    
    @classmethod
    def _move_to_next_approval_level(cls, workflow_transaction:WorkflowTransaction, current_approval_level):
        """
        Move a workflow transaction to the next approval level.
        
        Args:
            workflow_transaction: The workflow transaction.
            current_approval_level: The current approval level.
        """
        # Get the next approval level
        next_level = current_approval_level.level + 1

        next_approval_level = ApprovalLevel.objects.filter(
            workflow_template=workflow_transaction.workflow_template,
            level=next_level
        ).first()

        if next_approval_level:
            workflow_transaction.current_approval_level = next_level
            workflow_transaction.save()
            cls._create_approval_tasks(workflow_transaction, next_approval_level)
        else:
            # No next level found, complete the workflow
            from apps.workflows.services.workflow_transaction_service import WorkflowTransactionService
            WorkflowTransactionService.complete_workflow_transaction(
                workflow_transaction,
                current_approval_level
            )
            return

    @classmethod
    def _create_approval_tasks(cls, workflow_transaction, approval_level):
        """
        Create approval tasks for an approval level.
        
        Args:
            workflow_transaction: The workflow transaction.
            approval_level: The approval level.
        """
        # Mark all current tasks as not current
        ApprovalTask.objects.filter(
            workflow_transaction=workflow_transaction,
            is_current=True
        ).update(is_current=False)
        
        # Create tasks based on the approval mode
        if approval_level.approval_mode == ApprovalMode.USER_ROLE:
            # Create a task for the role
            ApprovalTask.objects.create(
                workflow_transaction=workflow_transaction,
                approval_level=approval_level,
                assigned_to_role=approval_level.user_role,
                is_current=True
            )
        elif approval_level.approval_mode == ApprovalMode.SPECIFIC_USER:
            # Create a task for the specific user
            ApprovalTask.objects.create(
                workflow_transaction=workflow_transaction,
                approval_level=approval_level,
                assigned_to_user=approval_level.specific_user,
                is_current=True
            )
        elif approval_level.approval_mode == ApprovalMode.REPORTING_HIERARCHY:
            # This would require additional logic based on your reporting hierarchy implementation
            # For now, create a placeholder task
            ApprovalTask.objects.create(
                workflow_transaction=workflow_transaction,
                approval_level=approval_level,
                is_current=True
            )
        else:
            # Default case - create a task with the role if available, otherwise just create a task
            logger.warning(f"Unknown approval mode: {approval_level.approval_mode}. Creating default task.")
            if approval_level.user_role:
                ApprovalTask.objects.create(
                    workflow_transaction=workflow_transaction,
                    approval_level=approval_level,
                    assigned_to_role=approval_level.user_role,
                    is_current=True
                )
            else:
                ApprovalTask.objects.create(
                    workflow_transaction=workflow_transaction,
                    approval_level=approval_level,
                    is_current=True
                )

        WorkflowTransactionHistory.objects.create(
            workflow_transaction=workflow_transaction,
            action_type="level_change",
            user=workflow_transaction.initiator,
            approval_level=approval_level.level,
            comments=_("Workflow moved to approval level {}.").format(approval_level.level),
            user_agent="",  # Provide empty string for user_agent
            metadata={
                "approval_level_id": str(approval_level.id)
            }
        )

        # Update the workflow transaction status
        workflow_transaction.status = WorkflowStatus.IN_PROGRESS
        workflow_transaction.save()
