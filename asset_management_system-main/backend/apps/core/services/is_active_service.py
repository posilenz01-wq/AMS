import logging
from apps.multi_tenancy import transaction
from apps.master.models import Site, Location, AssetStatus, AssetCondition, Model
from apps.company.models import Department
from apps.suppliers.models import Supplier
from apps.assets.categories.models import AssetCategory
from apps.assets.manufacturers.models import Manufacturer
from apps.assets.models import Asset
from apps.workflows.models import WorkflowTemplate
from apps.core.services.delete_service import DeleteService

logger = logging.getLogger(__name__)


class ActiveStatusService:

    @staticmethod
    def adjust_is_active_inconsistency(raise_exception=False) -> None:
        """
        Adjust is_active field inconsistency for existing tenants.
        Get all records with is_active=False and soft delete them.
        """

        entities = [
            Site, Location, AssetStatus, AssetCategory, AssetCondition,
            Department, Supplier, Manufacturer, Model, Asset, WorkflowTemplate
        ]

        try:
            logger.info("Starting is_active field inconsistency adjustment")

            with transaction.atomic():
                total_adjusted = 0

                for entity in entities:
                    if not hasattr(entity, 'is_active'):
                        logger.warning(f"Skipping {entity.__name__} - does not have is_active field")
                        continue

                    inactive_records = list(entity.objects.filter(is_active=False, is_deleted=False))
                    count = len(inactive_records)

                    if count > 0:
                        for record in inactive_records:
                            DeleteService.soft_delete(record)

                        total_adjusted += count
                        logger.info(f"Soft deleted {count} {entity.__name__} records with is_active=False")

                logger.info(f"Successfully adjusted is_active inconsistency for {total_adjusted} total records")

        except Exception as e:
            logger.error(f"Error adjusting is_active inconsistency: {str(e)}")
            if raise_exception:
                raise