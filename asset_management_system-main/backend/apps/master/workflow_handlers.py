"""
Workflow handlers for the Location entity.

Handles post-approval entity actions (create / update / delete) by executing
entity mutations directly within the workflow handler instead of routing through
EntityActionService.
"""

import logging

from apps.multi_tenancy import transaction
from django.utils.translation import gettext_lazy as _
from simple_history.utils import update_change_reason
from rest_framework.exceptions import ValidationError

from apps.master.models import Location
from apps.users.models import RoleLocationAccess
from apps.core.services.delete_service import DeleteService
from apps.master.validators import validate_location
from apps.workflows.enums import EventType
from apps.workflows.services.entity_handler import WorkflowEntityHandler

logger = logging.getLogger(__name__)


class LocationWorkflowHandler(WorkflowEntityHandler):
    """
    Handler for Location create / update / delete workflow events.

    Registered entity_types
    -----------------------
    - 'location'
    """

    entity_types = ['location']

    @classmethod
    def get_workflow_serializer_class(cls):
        from apps.master.serializers import LocationSerializer
        return LocationSerializer

    @classmethod
    def get_entity_model_class(cls):
        return Location

    @classmethod
    def handle_approval(cls, workflow_transaction) -> bool:
        event_type = workflow_transaction.workflow_template.event_type
        form_data = workflow_transaction.form_data
        user = workflow_transaction.initiator

        if event_type == EventType.CREATE:
            location = cls.create_entity(form_data, user)
            workflow_transaction.assign_reference_object(location)
        elif event_type == EventType.UPDATE:
            instance = Location.objects.get(id=workflow_transaction.ref_object_id)
            cls.update_entity(instance, form_data, user)
        elif event_type == EventType.DELETE:
            instance = Location.objects.get(id=workflow_transaction.ref_object_id)
            cls.destroy_entity(instance)
        else:
            logger.warning(
                "LocationWorkflowHandler.handle_approval: unhandled event_type '%s'.",
                event_type,
            )

        return True

    @classmethod
    def handle_rejection(cls, workflow_transaction) -> bool:
        logger.info(
            "Location workflow %s rejected — no entity state change required.",
            workflow_transaction.transaction_id,
        )
        return True

    @classmethod
    def handle_without_wftemplate(cls, entity_instance) -> bool:
        return True

    # ------------------------------------------------------------------
    # Public entity mutation methods — used by both handle_approval and
    # the view's direct (no-workflow) path.
    # ------------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def create_entity(cls, form_data, user):
        try:
            ser_class = cls.get_workflow_serializer_class()
            ser = ser_class(data=form_data, context={"user": user})
            ser.is_valid(raise_exception=True)
            location = ser.save()
            logger.info(f"Location created: {location.id}")
            return location
        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error creating location: {str(e)}")
            raise

    @classmethod
    @transaction.atomic
    def update_entity(cls, instance, form_data, user):
        try:
            change_reason = form_data.get("change_reason")
            serializer_data = {k: v for k, v in form_data.items() if k != "change_reason"}

            ser_class = cls.get_workflow_serializer_class()
            ser = ser_class(
                instance=instance,
                data=serializer_data,
                partial=True,
                context={"user": user},
            )
            ser.is_valid(raise_exception=True)
            location = ser.save()

            if change_reason:
                update_change_reason(location, change_reason)

            logger.info(f"Location updated: {location.id}")
            return location
        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error updating location: {str(e)}")
            raise

    @classmethod
    @transaction.atomic
    def destroy_entity(cls, instance):
        try:
            validate_location(instance)
            location_id = instance.id
            location_name = instance.name

            accesses = RoleLocationAccess.objects.filter(location=instance)
            if accesses.exists():
                accesses.delete()

            logger.info(f"Location deleted: {location_id} ({location_name})")
            DeleteService.soft_delete(instance)
        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error deleting location: {str(e)}")
            raise
