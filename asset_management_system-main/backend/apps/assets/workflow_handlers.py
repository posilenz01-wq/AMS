"""
Workflow handlers for the Asset entity.

Handles post-approval entity actions (create / update / delete) by executing
entity mutations directly within the workflow handler instead of routing through
EntityActionService.
"""

import json
import logging

from apps.multi_tenancy import transaction
from django.utils.translation import gettext_lazy as _
from simple_history.utils import update_change_reason
from rest_framework.exceptions import ValidationError

from apps.assets.models import Asset
from apps.assets.serializers import AssetSerializer
from apps.assets.warranties.serializers import AssetWarrantySerializer
from apps.assets.purchase_info.serializers import AssetPurchaseInfoSerializer
from apps.assets.financial_info.serializers import AssetFinancialInfoSerializer
from apps.assets.purchase_info.models import AssetPurchaseInfo
from apps.assets.financial_info.models import AssetFinancialInfo
from apps.workflows.enums import EventType
from apps.workflows.services.entity_handler import WorkflowEntityHandler

logger = logging.getLogger(__name__)


class AssetWorkflowHandler(WorkflowEntityHandler):
    """
    Handler for Asset create / update / delete workflow events.

    Registered entity_types
    -----------------------
    - 'asset'
    """

    entity_types = ['asset']

    @classmethod
    def get_workflow_serializer_class(cls):
        return AssetSerializer

    @classmethod
    def get_entity_model_class(cls):
        return Asset

    @classmethod
    def handle_approval(cls, workflow_transaction) -> bool:
        event_type = workflow_transaction.workflow_template.event_type
        form_data = workflow_transaction.form_data
        user = workflow_transaction.initiator

        if event_type == EventType.CREATE:
            asset = cls.create_entity(form_data, user)
            workflow_transaction.assign_reference_object(asset)
        elif event_type == EventType.UPDATE:
            instance = Asset.objects.get(id=workflow_transaction.ref_object_id)
            cls.update_entity(instance, form_data, user)
        elif event_type == EventType.DELETE:
            instance = Asset.objects.get(id=workflow_transaction.ref_object_id)
            cls.destroy_entity(instance)
        else:
            logger.warning(
                "AssetWorkflowHandler.handle_approval: unhandled event_type '%s'.",
                event_type,
            )

        return True

    @classmethod
    def handle_rejection(cls, workflow_transaction) -> bool:
        logger.info(
            "Asset workflow %s rejected — no entity state change required.",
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
            warranties = form_data.get("warranties")
            purchase_info = form_data.get("purchase_info")
            financial_info = form_data.get("financial_info")
            serializer_data = {
                k: v for k, v in form_data.items()
                if k not in ("warranties", "purchase_info", "financial_info", "change_reason")
            }

            ser = AssetSerializer(data=serializer_data, context={"user": user})
            ser.is_valid(raise_exception=True)
            asset = ser.save()

            if warranties:
                for index, warranty_data in enumerate(warranties):
                    warranty_serializer = AssetWarrantySerializer(
                        data=warranty_data,
                        context={"user": user, "asset": asset},
                    )
                    try:
                        cls._validated_save(warranty_serializer, asset=asset, created_by=user)
                    except ValidationError as e:
                        raise ValidationError({"warranties": cls._index_errors(e.detail, index, len(warranties))})

            if purchase_info:
                purchase_serializer = AssetPurchaseInfoSerializer(
                    data=purchase_info,
                    context={"user": user, "asset": asset},
                )
                cls._validated_save(purchase_serializer, asset=asset, created_by=user)

            if financial_info:
                financial_serializer = AssetFinancialInfoSerializer(
                    data=financial_info,
                    context={"user": user, "asset": asset},
                )
                cls._validated_save(financial_serializer, asset=asset, created_by=user)

            logger.info(f"Asset created: {asset.id}")
            return asset

        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error creating asset: {str(e)}")
            raise

    @classmethod
    @transaction.atomic
    def update_entity(cls, instance, form_data, user):
        try:
            change_reason = form_data.get("change_reason")

            warranties = form_data.get("warranties")
            if isinstance(warranties, str):
                try:
                    warranties = json.loads(warranties)
                except Exception:
                    warranties = []

            financial_info = form_data.get("financial_info")
            if isinstance(financial_info, str):
                try:
                    financial_info = json.loads(financial_info)
                except Exception:
                    financial_info = {}

            purchase_info = form_data.get("purchase_info")
            if isinstance(purchase_info, str):
                try:
                    purchase_info = json.loads(purchase_info)
                except Exception:
                    purchase_info = {}

            serializer_data = {
                k: v for k, v in form_data.items()
                if k not in ("warranties", "purchase_info", "financial_info", "change_reason")
            }

            ser = AssetSerializer(
                instance=instance,
                data=serializer_data,
                partial=True,
                context={"user": user},
            )
            ser.is_valid(raise_exception=True)
            asset = ser.save()

            if warranties:
                asset.warranties.all().delete()
                for index, warranty_data in enumerate(warranties):
                    warranty_serializer = AssetWarrantySerializer(
                        data=warranty_data,
                        context={"user": user, "asset": asset},
                    )
                    try:
                        cls._validated_save(warranty_serializer, asset=asset, created_by=user)
                    except ValidationError as e:
                        raise ValidationError({"warranties": cls._index_errors(e.detail, index, len(warranties))})

            if financial_info:
                try:
                    existing_financial_info = asset.financial_info
                    financial_serializer = AssetFinancialInfoSerializer(
                        existing_financial_info,
                        data=financial_info,
                        partial=True,
                        context={"user": user, "asset": asset},
                    )
                except AssetFinancialInfo.DoesNotExist:
                    financial_serializer = AssetFinancialInfoSerializer(
                        data=financial_info,
                        context={"user": user, "asset": asset},
                    )
                cls._validated_save(financial_serializer, asset=asset, created_by=user)

            if purchase_info:
                try:
                    existing_purchase_info = asset.purchase_info
                    purchase_serializer = AssetPurchaseInfoSerializer(
                        existing_purchase_info,
                        data=purchase_info,
                        partial=True,
                        context={"user": user, "asset": asset},
                    )
                except AssetPurchaseInfo.DoesNotExist:
                    purchase_serializer = AssetPurchaseInfoSerializer(
                        data=purchase_info,
                        context={"user": user, "asset": asset},
                    )
                cls._validated_save(purchase_serializer, asset=asset, created_by=user)

            if change_reason:
                update_change_reason(asset, change_reason)

            logger.info(f"Asset updated: {asset.id}")
            return asset

        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error updating asset: {str(e)}")
            raise

    @classmethod
    @transaction.atomic
    def destroy_entity(cls, instance):
        try:
            from apps.assets.validators import validate_asset
            from apps.core.services.delete_service import DeleteService
            validate_asset(instance)
            asset_id = instance.id
            asset_name = instance.asset_name
            logger.info(f"Asset deleted: {asset_id} ({asset_name})")
            DeleteService.soft_delete(instance)
        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error deleting asset: {str(e)}")
            raise

    @staticmethod
    def _index_errors(detail, index, count):
        """
        Wrap a single warranty item's error ``detail`` into the list-shaped
        structure DRF's own ListSerializer uses for per-item errors
        (``[{}, {'warranty_from': [...]}, {}]``), so the frontend can map it
        back to the specific warranty row (``warranties[index].field``)
        instead of only knowing "one of the warranties failed".
        """
        errors = [{}] * count
        errors[index] = detail if isinstance(detail, dict) else {"non_field_errors": detail}
        return errors
