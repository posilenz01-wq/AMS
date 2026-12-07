from celery import shared_task
from apps.documents.models import Document, DocumentStatus
import logging
from apps.core.company_context import company_context
from apps.core.storage.manager import StorageManager
from apps.multi_tenancy import transaction
# dajngo timezone
from django.utils import timezone
from apps.documents.service import DocumentService
from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.service import setup_tenant_database
from apps.multi_tenancy.tenant_context import tenant_context
logger = logging.getLogger(__name__)


@shared_task
def periodic_orphaned_document_cleanup():
    """
    Periodic task to find and cleanup orphaned documents
    Run this daily or weekly via celery beat
    """

    # Cases 1: Documents created (status= 'active') but uploaded_by is null and created over 24 hours ago
    #   Mark it as orphaned

    # Cases 2: Documents with status 'uploading' and created at older than 24 hours
    #   Mark it as FAILED 
    #   Mark it as is_deleted=False
    
    # Cases 3: Documents with status 'active' but no file exists in storage
    #   Mark it as DELETED
    #   Mark is_deleted=True

    # Case 4: any(Content type or object id) is null for more than 7 days
    #   Mark it as ARCHIVED

    # Case 5: Documents with orphanded status for more than 7 days (updated_at).
    #   Delete the file from storage
    #   Mark is_deleted=True & Mark status='deleted' 

    try:

        organizations = ClientOrganization.objects.filter(is_active=True)

        for org in organizations:
            try:

                setup_tenant_database(org)

                with tenant_context(org.id):

                    storage_manager = StorageManager(str(org.id))

                    with transaction.atomic():

                        # Case 1
                        count = DocumentService.handle_case_unknown_uploader()
                        logger.info(f"Org: {org.name} - Marked {count} documents as ORPHANED due to unknown uploader")

                        # Case 2
                        count = DocumentService.handle_case_upload_error()
                        logger.info(f"Org: {org.name} - Marked {count} documents as FAILED from UPLOADING")
    
                        # Case 3                       
                        #  Need to handle differently in the storage manager while checking file existence

                        # Case 4
                        count = DocumentService.handle_case_missing_binding()
                        logger.info(f"Org: {org.name} - Archived {count} documents with missing content objects")

                        # Case 5
                        count = DocumentService.handle_case_orphaned_documents(storage_manager)
                        logger.info(f"Org: {org.name} - Deleted {count} orphaned documents older than 7 days")

            except Exception as e:
                logger.error(f"Error processing organization {org.name}: {str(e)}")
                continue

    except Exception as e:
        logger.error(f"Error during orphaned document cleanup: {str(e)}")
        raise e