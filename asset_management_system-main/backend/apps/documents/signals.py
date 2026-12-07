from django.db.models.signals import pre_delete, post_delete
from django.dispatch import receiver
from django.contrib.contenttypes.models import ContentType
from apps.documents.models import Document, DocumentStatus
import logging

logger = logging.getLogger(__name__)

@receiver(pre_delete)
def handle_related_document_cleanup(sender, instance, **kwargs):
    """
    Handle document cleanup when any model instance is deleted
    Only applies to models that can have documents attached
    """
    
    # Skip if it's already a Document (avoid recursion)
    if isinstance(instance, Document):
        return
    
    # Skip if it's a system model we don't want to track
    skip_models = ['ContentType', 'Permission', 'Group', 'Session']
    if sender.__name__ in skip_models:
        return
    
    try:
        # Find all documents pointing to this instance
        content_type = ContentType.objects.get_for_model(sender)
        orphaned_documents = Document.objects.filter(
            content_type=content_type,
            object_id=instance.pk
        )
        
        if orphaned_documents.exists():
            count = orphaned_documents.count()
            logger.info(f"Found {count} documents attached to {sender.__name__} {instance.pk}")
            
            # Choose cleanup strategy based on settings or model type
            cleanup_strategy = getattr(sender, 'DOCUMENT_CLEANUP_STRATEGY', 'archive')
            
            if cleanup_strategy == 'delete':
                # Delete associated documents
                deleted_count = orphaned_documents.delete()[0]
                logger.info(f"Deleted {deleted_count} documents for {sender.__name__} {instance.pk}")
                
            elif cleanup_strategy == 'archive':
                # Archive documents instead of deleting
                updated_count = orphaned_documents.update(
                    status=DocumentStatus.ARCHIVED,
                    content_type=None,
                    object_id=None
                )
                logger.info(f"Archived {updated_count} documents for {sender.__name__} {instance.pk}")
                
            elif cleanup_strategy == 'orphan':
                # Just detach but keep documents
                updated_count = orphaned_documents.update(
                    status=DocumentStatus.ORPHANED,
                    content_type=None,
                    object_id=None
                )
                logger.info(f"Orphaned {updated_count} documents for {sender.__name__} {instance.pk}")
                
    except Exception as e:
        logger.error(f"Error handling document cleanup for {sender.__name__} {instance.pk}: {str(e)}")