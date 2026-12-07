from celery import shared_task
import logging
from apps.core.company_context import company_context
from apps.multi_tenancy import transaction
# dajngo timezone
from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.service import setup_tenant_database

logger = logging.getLogger(__name__)


@shared_task(bind=True,)
def generate_tiles_for_floor_plan(self, company_id, floor_plan_id, uploaded_by=None):
    """
    Periodic task to find and cleanup orphaned documents
    Run this daily or weekly via celery beat
    """

    #  Get the Floor Plan
    from apps.floor_plans.models import FloorPlan, FloorPlanTile
    from apps.floor_plans.services import FloorPlanProcessingService
    from apps.users.models import User
            

    try:

        with company_context(company_id):
        
            client_org = ClientOrganization.objects.filter(id=company_id).first()
            if not client_org:
                raise ValueError(f"ClientOrganization not found for company_id: {company_id}")

            setup_tenant_database(client_org)

            floor_plan = FloorPlan.objects.filter(id=floor_plan_id).first()
            if not floor_plan:
                raise ValueError(f"FloorPlan not found for id: {floor_plan_id}")
            
            # Get the original document
            original_document = floor_plan.original_document
            if not original_document:
                raise ValueError(f"Original document not found for FloorPlan id: {floor_plan_id}")
            
            uploaded_by = User.objects.filter(id=uploaded_by).first() if uploaded_by else None

            with transaction.atomic():
                
                # Process file
                processing_result = FloorPlanProcessingService.process(
                    storage_manager=original_document.storage_manager,
                    original_document=original_document,
                    validation_result={},
                    floor_plan=floor_plan,
                    uploaded_by=uploaded_by,
                    generate_previews=False,
                    generate_tiles=True
                )

                floor_plan.metadata = processing_result.get('metadata', {})

                # Create tile records if tiles were generated
                tiles = processing_result.get('tile_documents', [])

                # Delete all the existing tiles for this floor plan before creating new ones
                FloorPlanTile.objects.filter(floor_plan=floor_plan).delete()

                tiles_objects = []
                for tile in tiles:
                    tile_obj = FloorPlanTile(
                        floor_plan=floor_plan,
                        zoom_level=tile['zoom'],
                        tile_x=tile['x'],
                        tile_y=tile['y'],
                        tile_document=tile['document'],
                    )
                    tiles_objects.append(tile_obj)

                if tiles_objects:
                    FloorPlanTile.objects.bulk_create(tiles_objects, ignore_conflicts=True, batch_size=1000)

                floor_plan.save()

        logger.info(f"Successfully generated tiles for FloorPlan id: {floor_plan_id} from tenant: {company_id}")

    except Exception as e:
        logger.error(f"Error during orphaned document cleanup: {str(e)}")
        raise e


