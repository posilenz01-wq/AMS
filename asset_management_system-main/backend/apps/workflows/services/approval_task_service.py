"""
Service for managing approval tasks.
"""

import logging
import uuid
from django.utils.translation import gettext_lazy as _
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
import json
from django.core.serializers.json import DjangoJSONEncoder

from apps.workflows.models_transaction import (
    WorkflowTransaction,
    ApprovalTask,
    ApprovalStatus
)
from apps.workflows.models import (
    ApprovalLevel,
    ApprovalMode,
    ApprovalType
)
from apps.core.services.uuid_resolver import uuid_resolver

User = get_user_model()
logger = logging.getLogger(__name__)


class ApprovalTaskService:
    """
    Service for managing approval tasks.
    """
    
    @classmethod
    def get_approval_task_details(cls, task_id):
        """
        Get detailed information about an approval task.
        
        Args:
            task_id: The ID of the approval task.
            
        Returns:
            dict: A dictionary containing detailed information about the approval task.
        """
        try:
            task = ApprovalTask.objects.get(id=task_id)
        except ApprovalTask.DoesNotExist:
            raise ValidationError(_("Approval task not found."))
        
        # Get the workflow transaction
        transaction = task.workflow_transaction
        
        # Get the approval level
        approval_level = task.approval_level
        
        # Below document related code is Deprecated.
        # # Get the attachments
        # attachments = WorkflowAttachment.objects.filter(workflow_transaction=transaction).order_by('-upload_date')
        
        # Get previous approval tasks for this transaction
        previous_tasks = ApprovalTask.objects.filter(
            workflow_transaction=transaction,
            approval_level__level__lt=approval_level.level
        ).order_by('approval_level__level')

        data_changes = {}
        event_type = transaction.workflow_template.event_type.lower()
        if (event_type == 'update'):
            entity_type = transaction.workflow_template.entity_type.lower()
            entity_id = transaction.reference_object_id

            entity = transaction.reference_object   # This will give you that specific instance of the model.

            serializer_cls = entity.get_workflow_serializer_class()  # This is the new way to get the serializer class directly from the model instance.

            # Serialize via DjangoJSONEncoder to convert UUIDs/datetimes, then parse back to a plain dict
            old_json_data = json.loads(json.dumps(serializer_cls(entity).data, cls=DjangoJSONEncoder))  
            new_json_data = transaction.form_data  # form_data is already a raw dict — no need to re-serialize

            print("Old JSON data:", old_json_data)
            print("New JSON data:", new_json_data)

            old_parsed_data = uuid_resolver.resolve_payload(old_json_data)
            new_parsed_data = uuid_resolver.resolve_payload(new_json_data)

            data_changes = cls._get_data_changes(old_parsed_data, new_parsed_data)
        
        # Build the response
        result = {
            'task': {
                'id': task.id,
                'status': task.status,
                'status_display': task.get_status_display(),
                'assigned_date': task.assigned_date,
                'due_date': task.due_date,
                'completed_date': task.completed_date,
                'is_current': task.is_current,
                'comments': task.comments
            },
            'approval_level': {
                'id': approval_level.id,
                'level': approval_level.level,
                'description': approval_level.description,
                'modifiable_fields': approval_level.modifiable_fields,
                'approval_mode': approval_level.approval_mode,
                'approval_mode_display': approval_level.get_approval_mode_display(),
                'approval_type': approval_level.approval_type,
                'approval_type_display': approval_level.get_approval_type_display()
            },
            'workflow_transaction': {
                'id': transaction.id,
                'transaction_id': transaction.transaction_id,
                'status': transaction.status,
                'status_display': transaction.get_status_display(),
                'current_approval_level': transaction.current_approval_level,
                'submission_date': transaction.submission_date,
                'estimated_completion_date': transaction.estimated_completion_date,
                'completion_date': transaction.completion_date,
                'form_name': transaction.workflow_template.name,
                'form_data': transaction.form_data,
                'form_data_snapshot': transaction.form_data_snapshot,
                'category': transaction.workflow_template.entity_type,
                'initiated_by': {
                    'id': transaction.initiator.id,
                    'name': f"{transaction.initiator.first_name} {transaction.initiator.last_name}".strip()
                }
            },
            'workflow_template': {
                'id': transaction.workflow_template.id,
                'name': transaction.workflow_template.name,
                'description': transaction.workflow_template.description,
                'entity_type': transaction.workflow_template.entity_type,
                'entity_type_display': transaction.workflow_template.get_entity_type_display(),
                'event_type': transaction.workflow_template.event_type,
                'event_type_display': transaction.workflow_template.get_event_type_display(),
                'priority': transaction.workflow_template.priority,
                'priority_display': transaction.workflow_template.get_priority_display()
            },
            'data_changes': data_changes,
            'comments': [],
            # 'attachments': [
            #     {
            #         'id': attachment.id,
            #         'filename': attachment.filename,
            #         'file_type': attachment.file_type,
            #         'file_size': attachment.file_size,
            #         'uploaded_by': {
            #             'id': attachment.uploaded_by.id,
            #             'username': attachment.uploaded_by.username,
            #             'email': attachment.uploaded_by.email,
            #             'full_name': f"{attachment.uploaded_by.first_name} {attachment.uploaded_by.last_name}".strip()
            #         },
            #         'upload_date': attachment.upload_date,
            #         'description': attachment.description,
            #         'file_url': attachment.file.url if attachment.file else None
            #     }
            #     for attachment in attachments
            # ],
            'previous_approvals': [
                {
                    'id': prev_task.id,
                    'level': prev_task.approval_level.level,
                    'status': prev_task.status,
                    'status_display': prev_task.get_status_display(),
                    'completed_date': prev_task.completed_date,
                    'completed_by': {
                        'id': prev_task.completed_by.id,
                        'username': prev_task.completed_by.username,
                        'email': prev_task.completed_by.email,
                        'full_name': f"{prev_task.completed_by.first_name} {prev_task.completed_by.last_name}".strip()
                    } if prev_task.completed_by else None,
                    'comments': prev_task.comments
                }
                for prev_task in previous_tasks
            ]
        }
        
        # Add assigned user information if available
        if task.assigned_to_user:
            result['task']['assigned_to_user'] = {
                'id': task.assigned_to_user.id,
                'username': task.assigned_to_user.username,
                'email': task.assigned_to_user.email,
                'full_name': f"{task.assigned_to_user.first_name} {task.assigned_to_user.last_name}".strip()
            }
        
        # Add assigned role information if available
        if task.assigned_to_role:
            result['task']['assigned_to_role'] = task.assigned_to_role
        
        # Add completed by information if available
        if task.completed_by:
            result['task']['completed_by'] = {
                'id': task.completed_by.id,
                'username': task.completed_by.username,
                'email': task.completed_by.email,
                'full_name': f"{task.completed_by.first_name} {task.completed_by.last_name}".strip()
            }
        
        return result

    @classmethod
    def _get_data_changes(cls, old_data: dict, new_data: dict):
        """
        Deep compare two JSON objects.
        Returns:
            [
                {
                    "field": "a.b[0].c",
                    "old_value": "...",
                    "new_value": "..."
                }
            ]
        """
        changes = []

        def compare(old, new, path=""):
            # Case 1: Both dicts
            if isinstance(old, dict) and isinstance(new, dict):
                # Compare only matching keys
                for key in old.keys() & new.keys():
                    new_path = f"{path}.{key}" if path else key
                    compare(old[key], new[key], new_path)

            # Case 2: Both lists (order matters)
            elif isinstance(old, list) and isinstance(new, list):
                min_len = min(len(old), len(new))

                # Compare common indices
                for i in range(min_len):
                    new_path = f"{path}[{i}]"
                    compare(old[i], new[i], new_path)

                # Extra items in old
                for i in range(min_len, len(old)):
                    new_path = f"{path}[{i}]"
                    changes.append({
                        "field": new_path,
                        "old_value": str(old[i]),
                        "new_value": None
                    })

                # Extra items in new
                for i in range(min_len, len(new)):
                    new_path = f"{path}[{i}]"
                    changes.append({
                        "field": new_path,
                        "old_value": None,
                        "new_value": str(new[i])
                    })

            # Case 3: Primitive comparison
            else:
                if old != new:
                    changes.append({
                        "field": path,
                        "old_value": str(old) if old is not None else None,
                        "new_value": str(new) if new is not None else None
                    })

        compare(old_data, new_data)
        return changes
    
    @classmethod
    def get_approval_tasks_for_user(cls, user, status=None, role_ids=None, has_override_permission=False):
        """
        Get approval tasks assigned to a user or their role.

        Visibility follows the same entitlements as acting on a task: users only see
        tasks they can approve / reject. A role such as Admin or Approver does not show
        other users' tasks by itself; only the "Override task" permission does.

        Args:
            user: The user to get tasks for.
            status: Optional status filter.
            role_ids: List of role IDs from the token.
            has_override_permission: Whether the user has the "Override task" permission.

        Returns:
            list: A list of approval tasks.
        """
        logger = logging.getLogger(__name__)
        logger.info(f"Getting approval tasks for user: {user}, status: {status}, role_ids: {role_ids}")
        logger.info(f"Has override permission: {has_override_permission}")

        # Users with the Override task permission can act on every task, so they see all tasks
        if has_override_permission:
            logger.info("User has the Override task permission, returning all tasks")
            # If status is provided, filter by status
            if status:
                return ApprovalTask.objects.filter(status=status).order_by('-assigned_date')
            else:
                return ApprovalTask.objects.all().order_by('-assigned_date')
        
        # Build the query for user-specific tasks
        query = Q(assigned_to_user=user)
        
        # Add role-based tasks if role_ids are provided
        if role_ids:
            role_query = Q(assigned_to_role__in=role_ids)
            query |= role_query
            logger.info(f"Added role query for role_ids: {role_ids}")
        
        # Add status filter if provided
        if status:
            query &= Q(status=status)
        
        # Get the tasks
        tasks = ApprovalTask.objects.filter(query).order_by('-assigned_date')
        logger.info(f"Found {tasks.count()} tasks for user")
        
        return tasks
    
    @classmethod
    def get_role_users(cls, role_value):
        """
        Get the active users holding the role an approval task is assigned to.

        Tasks store the role ID in ``assigned_to_role``; older rows may hold the role name.
        Profile-only users (has_app_access=False) are active but can't log in to act on
        the task, so they are left out.

        Args:
            role_value: The role ID (or name) stored on the task.

        Returns:
            QuerySet: The users with that role.
        """
        if not role_value:
            return User.objects.none()

        try:
            role_filter = Q(role_assignments__role_id=uuid.UUID(str(role_value)))
        except ValueError:
            role_filter = Q(role_assignments__role__name=role_value)

        return User.objects.filter(role_filter, is_active=True, has_app_access=True).distinct()

    @classmethod
    def get_override_task_users(cls, company_id=None, search=None):
        """
        Get the active users who hold the "Override task" permission through any of their roles
        (owner system roles hold every permission). Only these users can be selected when
        reassigning an approval task. Profile-only users (has_app_access=False) are left out:
        a task reassigned to them could never be acted on.

        Args:
            company_id: Optional company to limit the users to.
            search: Optional text to match against first name, last name or email.

        Returns:
            QuerySet: The matching users.
        """
        from apps.core.enums import PermissionAction, PermissionEntityType

        has_override = Q(
            role_assignments__role__permissions__permission__action=PermissionAction.OVERRIDE.value,
            role_assignments__role__permissions__permission__entity_type=PermissionEntityType.WORKFLOW.value,
        )
        is_owner = Q(
            role_assignments__role__is_system_role=True,
            role_assignments__role__role_type='owner',
        )
        users = User.objects.filter(is_active=True, has_app_access=True).filter(has_override | is_owner)

        if company_id:
            users = users.filter(company_id=company_id)

        if search:
            users = users.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search)
            )

        return users.distinct().order_by('first_name', 'last_name')

    @classmethod
    def get_task_context_information(cls, task_id):
        """
        Get contextual information about an approval task.
        
        Args:
            task_id: The ID of the approval task.
            
        Returns:
            dict: A dictionary containing contextual information about the approval task.
        """
        try:
            task = ApprovalTask.objects.get(id=task_id)
        except ApprovalTask.DoesNotExist:
            raise ValidationError(_("Approval task not found."))
        
        # Get the approval level
        approval_level = task.approval_level
        
        # Build the context information
        context = {
            'approval_level': {
                'id': approval_level.id,
                'level': approval_level.level,
                'description': approval_level.description,
                'approval_mode': approval_level.approval_mode,
                'approval_mode_display': approval_level.get_approval_mode_display(),
                'approval_type': approval_level.approval_type,
                'approval_type_display': approval_level.get_approval_type_display()
            },
            'guidance': {
                'description': approval_level.description,
                'requirements': []
            }
        }
        
        # Add approval mode specific guidance
        if approval_level.approval_mode == ApprovalMode.USER_ROLE:
            context['guidance']['requirements'].append(
                _("This approval requires a user with the role '{}'.").format(approval_level.user_role)
            )
        elif approval_level.approval_mode == ApprovalMode.SPECIFIC_USER:
            context['guidance']['requirements'].append(
                _("This approval requires the specific user '{}'.").format(approval_level.specific_user)
            )
        elif approval_level.approval_mode == ApprovalMode.REPORTING_HIERARCHY:
            context['guidance']['requirements'].append(
                _("This approval requires a manager at level {} in the reporting hierarchy.").format(approval_level.reporting_level)
            )
        
        # Add approval type specific guidance
        if approval_level.approval_type == ApprovalType.SEQUENTIAL:
            context['guidance']['requirements'].append(
                _("This approval is part of a sequential approval process.")
            )
        elif approval_level.approval_type == ApprovalType.PARALLEL:
            if approval_level.parallel_approvers_required:
                context['guidance']['requirements'].append(
                    _("This approval requires {} out of all assigned approvers.").format(approval_level.parallel_approvers_required)
                )
            else:
                context['guidance']['requirements'].append(
                    _("This approval requires all assigned approvers.")
                )
        elif approval_level.approval_type == ApprovalType.CONDITIONAL:
            context['guidance']['requirements'].append(
                _("This approval is conditional based on the field '{}' with value '{}'.").format(
                    approval_level.conditional_field,
                    approval_level.conditional_value
                )
            )
        
        return context