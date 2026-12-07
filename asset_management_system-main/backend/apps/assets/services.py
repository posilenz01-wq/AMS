import logging
from apps.multi_tenancy import transaction
from apps.assets.models import Asset
from apps.assets.serializers import AssetSerializer
from apps.assets.financial_info.models import AssetFinancialInfo
from apps.assets.purchase_info.models import AssetPurchaseInfo

logger = logging.getLogger(__name__)

class AssetService:

    # 2.3 Create one to one relationship model instances for asset if not exist (for transition)
    @staticmethod
    def create_financial_info_for_assets_without_it():
        """
        Note:
        1. List the asset_ids from the AssetFinancialInfo table
        2. List the assets from the Asset table excluding the asset_ids from step 1
        3. For each asset from step 2, create an AssetFinancialInfo instance with the asset and created_by fields
        4. The above creation process should be bulk for better performance
        
        """
        try:
            logger.info("Starting creation of financial info for assets without it")  # Log the start of the process

            with transaction.atomic():
                
                # 2. List the assets from the Asset table excluding the asset_ids from step 1
                assets_without_financial_info = Asset.objects.filter(
                        financial_info__isnull=True
                        ).only(
                            'id', 
                            'created_by_id'
                            )

                # 3. For each asset from step 2, create an AssetFinancialInfo instance with the asset and created_by fields

                # critical aspect is except the asset all fields need to be nullable or have default values to avoid integrity errors during bulk creation.
                financial_info_instances = []
                for asset in assets_without_financial_info.iterator(chunk_size=5000):
                    financial_info_instances.append(AssetFinancialInfo(
                        asset_id=asset.id,
                        created_by_id=asset.created_by_id
                    ))

                # 4. The above creation process should be bulk for better performance
                AssetFinancialInfo.objects.bulk_create(financial_info_instances)

                logger.info(f"Total Financial Assets created now : {len(financial_info_instances)}")

        except Exception as error:
            logger.error(f"Error in creating financial info for assets without it: {str(error)}", exc_info=True)


    @staticmethod
    def create_purchase_info_for_assets_without_it():
        """
        Note:
        1. List the asset_ids from the AssetPurchaseInfo table
        2. List the assets from the Asset table excluding the asset_ids from step 1
        3. For each asset from step 2, create an AssetPurchaseInfo instance with the asset and created_by fields
        4. The above creation process should be bulk for better performance
            
        """

        try:
            logger.info("Starting creation of purchase info for assets without it")  # Log the start of the process

            with transaction.atomic():

                # 2. List the assets from the Asset table excluding the asset_ids from step 1
                assets_without_purchase_info = Asset.objects.filter(
                        purchase_info__isnull=True
                        ).only(
                            'id', 
                            'created_by_id'
                            )

                # 3. For each asset from step 2, create an AssetPurchaseInfo instance with the asset and created_by fields

                # critical aspect is except the asset all fields need to be nullable or have default values to avoid integrity errors during bulk creation.
                purchase_info_instances = []
                for asset in assets_without_purchase_info.iterator(chunk_size=5000):
                    purchase_info_instances.append(AssetPurchaseInfo(
                        asset_id=asset.id,
                        created_by_id=asset.created_by_id
                    ))

                # 4. The above creation process should be bulk for better performance
                AssetPurchaseInfo.objects.bulk_create(purchase_info_instances)

                logger.info(f"Total Purchase Info Assets created now : {len(purchase_info_instances)}")

        except Exception as error:
            logger.error(f"Error in creating purchase info for assets without it: {str(error)}", exc_info=True)

    @classmethod
    def create_direct_related_models_for_assets_without_it(cls):
        """
        This method will call the below two methods to create the related models for assets without it.
        1. create_financial_info_for_assets_without_it
        2. create_purchase_info_for_assets_without_it
        """
        cls.create_financial_info_for_assets_without_it()
        cls.create_purchase_info_for_assets_without_it()

    # 2.14 Clean up references to removed Asset fields (VAMSG-1795: far_reference / eam_reference)
    REMOVED_ASSET_FIELDS = ("far_reference", "eam_reference")

    @classmethod
    def cleanup_removed_asset_field_references(cls) -> dict:
        """
        Remove tenant configuration that still points at Asset fields which no
        longer exist (REMOVED_ASSET_FIELDS). Idempotent — safe to run repeatedly.

        Note:
        1. Delete the Asset SystemFieldVisibility records for the removed fields
           (otherwise they keep appearing, label-less, in the form schema).
        2. Drop the removed fields from ApprovalLevel.modifiable_fields on Asset
           workflow templates; every other entry is kept.
        3. Report — but do NOT change — Asset workflow conditions and approval
           level conditions on the removed fields. Such a condition can never
           match again, so the template/level silently stops applying; deleting
           it instead would make it apply more broadly. Either way it changes
           approval routing, so the workflow owner has to decide.

        Returns {"system_fields_deleted": int, "approval_levels_updated": int,
                 "conditions_to_review": list[str], "errors": list[str]}.
        """
        from django.contrib.contenttypes.models import ContentType
        from apps.custom_forms.models import SystemFieldVisibility
        from apps.workflows.enums import EntityType
        from apps.workflows.models import ApprovalLevel, WorkflowCondition

        removed = set(cls.REMOVED_ASSET_FIELDS)
        result = {
            "system_fields_deleted": 0,
            "approval_levels_updated": 0,
            "conditions_to_review": [],
            "errors": [],
        }

        try:
            with transaction.atomic():

                # 1. Delete the Asset SystemFieldVisibility records for the removed fields
                asset_ct = ContentType.objects.get_for_model(Asset)
                result["system_fields_deleted"], _ = SystemFieldVisibility.objects.filter(
                    content_type=asset_ct,
                    slug__in=removed,
                ).delete()

                # 2. Drop the removed fields from ApprovalLevel.modifiable_fields (Asset workflows)
                asset_levels = ApprovalLevel.objects.filter(
                    workflow_template__entity_type=EntityType.ASSET,
                    modifiable_fields__isnull=False,
                ).only("id", "modifiable_fields")

                for level in asset_levels.iterator(chunk_size=1000):
                    if not isinstance(level.modifiable_fields, list):
                        continue
                    kept = [f for f in level.modifiable_fields if f not in removed]
                    if len(kept) != len(level.modifiable_fields):
                        ApprovalLevel.objects.filter(pk=level.pk).update(modifiable_fields=kept)
                        result["approval_levels_updated"] += 1

            # 3. Report the conditions on the removed fields (read-only)
            conditions = WorkflowCondition.objects.filter(
                workflow_template__entity_type=EntityType.ASSET,
                field_name__in=removed,
            ).select_related("workflow_template")
            for condition in conditions:
                result["conditions_to_review"].append(
                    f"Workflow template '{condition.workflow_template.name}' "
                    f"({condition.workflow_template_id}): condition on '{condition.field_name}'"
                )

            conditional_levels = ApprovalLevel.objects.filter(
                workflow_template__entity_type=EntityType.ASSET,
                conditional_field__in=removed,
            ).select_related("workflow_template")
            for level in conditional_levels:
                result["conditions_to_review"].append(
                    f"Workflow template '{level.workflow_template.name}' "
                    f"({level.workflow_template_id}): approval level {level.id} conditional on '{level.conditional_field}'"
                )

            for item in result["conditions_to_review"]:
                logger.warning(f"Needs review — references a removed Asset field: {item}")

            logger.info(
                f"Removed Asset field cleanup: {result['system_fields_deleted']} system field record(s) deleted, "
                f"{result['approval_levels_updated']} approval level(s) updated, "
                f"{len(result['conditions_to_review'])} condition(s) to review"
            )

        except Exception as error:
            logger.error(f"Error in cleaning up removed Asset field references: {str(error)}", exc_info=True)
            result["errors"].append(str(error))

        return result