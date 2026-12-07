"""
Service for handling workflow triggers.
"""

import logging
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from rest_framework.exceptions import ValidationError as DRFValidationError

from apps.workflows.enums import EntityType, EventType
from apps.workflows.models import WorkflowTemplate
from apps.workflows.models_transaction import WorkflowTransaction
from apps.workflows.services.approval_action_service import ApprovalActionService
from apps.workflows.services.form_data_validator import WorkflowFormDataValidator

logger = logging.getLogger(__name__)


class BaseWorkflowTrigger:
    """
    Base class for workflow triggers.
    """
    
    @classmethod
    def prepare_form_data(cls, request_data, user):
        """
        Prepare form data for workflow triggering from request data.
        
        Args:
            request_data: The request data
            user: The user triggering the workflow
            
        Returns:
            dict: The prepared form data
        """
        return request_data


class WorkflowTriggerService:
    """
    Service for handling workflow triggers.
    """
    
    @classmethod
    def trigger_workflow(cls, entity_type, event_type, form_data, user, reference_object=None, ref_obj_class=None, **kwargs):
        """
        Trigger a workflow based on entity type and event type.
        
        Args:
            entity_type: The type of entity (e.g., 'location', 'asset')
            event_type: The type of event (e.g., 'create', 'update')
            form_data: The form data that triggered the workflow
            user: The user who initiated the action
            reference_object: The reference object (optional)
            ref_obj_class: The class of the reference object (optional)
        Returns:
            dict: A dictionary containing the created workflow transaction or error message
        """
        try:
            # Check if user is authenticated
            if not user.is_authenticated:
                logger.error("Cannot trigger workflow with unauthenticated user")
                return {
                    'success': False,
                    'message': "Authentication required to trigger workflow"
                }
                
            # Find matching workflow templates with conditions
            from apps.workflows.services.workflow_template_service import WorkflowTemplateService
            
            matching_templates = WorkflowTemplateService.find_matching_templates(
                entity_type=entity_type,
                event_type=event_type,
                user=user,
                form_data=form_data
            )
            
            if not matching_templates:
                logger.info(f"No matching workflow template found for {entity_type} - {event_type}")
                return {
                    'success': False,
                    'message': f"No matching workflow template found for {entity_type} - {event_type}"
                }
            
            # Get the highest priority template
            template_info = max(matching_templates, key=lambda t: t['priority'])
            template = WorkflowTemplate.objects.get(id=template_info['id'])
            
            # Check if user has permission to trigger this workflow
            if not cls._user_can_trigger_workflow(user, template):
                logger.warning(f"User {user.id} does not have permission to trigger workflow {template.id}")
                return {
                    'success': False,
                    'message': "You do not have permission to trigger this workflow"
                }
            
            # Ensure form_data is JSON serializable
            import json
            try:
                # Test if form_data is JSON serializable
                json.dumps(form_data)
            except TypeError as e:
                logger.error(f"Form data is not JSON serializable: {str(e)}")
                return {
                    'success': False,
                    'message': f"Form data is not JSON serializable: {str(e)}"
                }
            
            # =================Validation before transaction creation=================
            # This is done in view so here commenting out.

            # # Validate form_data against the target entity's serializer BEFORE
            # # creating the transaction. Catches invalid payloads at submission
            # # time instead of letting them propagate through every approval
            # # stage and surface only at the final apply.
            # try:
            #     WorkflowFormDataValidator.validate(
            #         entity_type=entity_type,
            #         event_type=event_type,
            #         form_data=form_data,
            #         reference_object=reference_object,
            #         user=user,
            #     )
            # except DRFValidationError as e:
            #     logger.info(
            #         "WorkflowTriggerService: validation failed for %s/%s: %s",
            #         entity_type, event_type, e.detail,
            #     )
            #     return {
            #         'success': False,
            #         'message': "Form data validation failed.",
            #         'errors': e.detail,
            #     }

            # Create the workflow transaction
            with transaction.atomic():
                workflow_transaction = WorkflowTransaction.objects.create(
                    workflow_template=template,
                    initiator=user,
                    form_data=form_data,
                    # reference_object_type=entity_type,            # Deprecated
                    # reference_object_id=reference_object_id or ""  # Deprecated : Use empty string if reference_object_id is None
                )

                if reference_object:
                    workflow_transaction.assign_reference_object(reference_object)
                elif not reference_object and ref_obj_class and reference_object is not None:
                    workflow_transaction.set_reference_obj_model(ref_obj_class)

                # Create the initial approval tasks
                first_level = template.approval_levels.filter(level=1).first()
                if first_level:
                    ApprovalActionService._create_approval_tasks(workflow_transaction, first_level)
                
                logger.info(f"Workflow triggered: {workflow_transaction.transaction_id} for {entity_type} - {event_type}")
                
                return {
                    'success': True,
                    'transaction': {
                        'id': workflow_transaction.id,
                        'transaction_id': workflow_transaction.transaction_id,
                        'workflow_template': {
                            'id': template.id,
                            'name': template.name
                        },
                        'status': workflow_transaction.status,
                        'current_approval_level': workflow_transaction.current_approval_level,
                        'submission_date': workflow_transaction.submission_date,
                        'estimated_completion_date': workflow_transaction.estimated_completion_date,
                        'entity_creation_status': 'pending'  # Indicate that entity creation is pending
                    }
                }
        
        except Exception as e:
            logger.error(f"Error triggering workflow: {str(e)}")
            return {
                'success': False,
                'message': f"Error triggering workflow: {str(e)}"
            }
    
    @classmethod
    def trigger_location_workflow(cls, event_type, location_data, user, **kwargs):
        """
        Trigger a location workflow.
        
        Args:
            event_type: The type of event (e.g., 'create', 'update')
            location_data: The location data
            user: The user who initiated the action
            reference_object: The reference object (optional)
            ref_obj_class: The class of the reference object (optional)
            
        Returns:
            dict: A dictionary containing the created workflow transaction or error message
        """
        return cls.trigger_workflow(
            entity_type=EntityType.LOCATION,
            event_type=event_type,
            form_data=location_data,
            user=user,
            **kwargs
        )
    
    @classmethod
    def trigger_asset_disposal_workflow(cls, event_type, disposal_data, user, **kwargs):
        """
        Trigger an asset disposal workflow.
        
        Args:
            event_type: The type of event (e.g., 'create', 'update')
            disposal_data: The disposal data
            user: The user who initiated the action
            reference_object: The reference object (optional)
            ref_obj_class: The class of the reference object (optional)
            
        Returns:
            dict: A dictionary containing the created workflow transaction or error message
        """
        return cls.trigger_workflow(
            entity_type=EntityType.ASSET_DISPOSAL,
            event_type=event_type,
            form_data=disposal_data,
            user=user,
            **kwargs
        )
    
    @classmethod
    def _user_can_trigger_workflow(cls, user, template):
        """
        Check if user has permission to trigger the workflow template.
        
        Args:
            user: The user attempting to trigger the workflow
            template: The workflow template
            
        Returns:
            bool: True if user can trigger the workflow, False otherwise
        """
        try:
            # Get user's roles from UserRoleAssignment
            from apps.users.models import UserRoleAssignment
            user_role_ids = list(UserRoleAssignment.objects.filter(
                user=user
            ).values_list('role__id', flat=True))
            
            # Convert to strings for comparison
            user_roles = [str(role_id) for role_id in user_role_ids]
            
            # Get assigned roles for the template
            assigned_roles = template.role_assignments.values_list('role', flat=True)
            
            # If no roles assigned, allow all authenticated users
            if not assigned_roles.exists():
                return True
            
            # Check if user has any of the assigned roles
            return any(role in assigned_roles for role in user_roles)
            
        except Exception as e:
            logger.error(f"Error checking user workflow permissions: {str(e)}")
            return False

    @classmethod
    def trigger_asset_workflow(cls, event_type, asset_data, user, **kwargs):
        """
        Trigger a asset workflow.

        Args:
            event_type: The type of event (e.g., 'create', 'update')
            asset_data: The asset data
            user: The user who initiated the action
            reference_object: The reference object (optional)
            ref_obj_class: The class of the reference object (optional)

        Returns:
            dict: A dictionary containing the created workflow transaction or error message
        """
        print("Triggering asset workflow")
        return cls.trigger_workflow(
            entity_type=EntityType.ASSET,
            event_type=event_type,
            form_data=asset_data,
            user=user,
            **kwargs
        )
        
    @classmethod
    def trigger_user_workflow(cls, event_type, user_data, user, **kwargs):
        """
        Trigger a user workflow.

        Args:
            event_type: The type of event (e.g., 'create', 'update')
            user_data: The user data
            user: The user who initiated the action
            reference_object: The reference object (optional)
            ref_obj_class: The class of the reference object (optional)

        Returns:
            dict: A dictionary containing the created workflow transaction or error message
        """
        return cls.trigger_workflow(
            entity_type=EntityType.USER,
            event_type=event_type,
            form_data=user_data,
            user=user,
            **kwargs
        )

    