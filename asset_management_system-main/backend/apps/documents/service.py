# core/apps/document_core/services.py
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import Q
from django.core.files.uploadedfile import UploadedFile
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from typing import Optional, Dict, Any, List
import hashlib
import logging
import mimetypes
import os
from django.core.exceptions import ValidationError

from apps.multi_tenancy import transaction
from apps.multi_tenancy.models import (

    ClientOrganization,
    InfraProvider,
    ConnectionConfiguration
)
from apps.core.storage.manager import get_storage_manager, StorageManager
from apps.documents.models import Document, DocumentAccessLog, DocumentStatus, DocumentAction

logger = logging.getLogger(__name__)

def get_file_extension(filename):
    """Extract and return lowercase file extension"""
    return os.path.splitext(filename)[1].lower()


def get_all_allowed_extensions() -> List[str]:
    """
    Get a list of all allowed file extensions from settings
    """

    allowed_extensions = []
    for category, config in settings.FILE_CATEGORIES.items():
        allowed_extensions.extend(config.get('extensions', []))
    
    return allowed_extensions

def get_file_type_category(filename: str) -> str:
    """
    Determine the file type category based on extension
    """

    file_extension = get_file_extension(filename)

    for category, config in settings.FILE_CATEGORIES.items():
        if file_extension in config.get('extensions', []):
            return category
    return 'other'

class DocumentService:
    """
    Centralized service for document operations
    Used by all apps (asset_management, hr, finance, etc.)
    """
    
    @staticmethod
    def validate_file(file_obj: UploadedFile, raise_exception=False, **kwargs) -> bool:
        """
        Validate uploaded file (size, type, etc.)
        
        Args:
            file_obj: Uploaded file object
            
        Returns:
            True if valid, raises ValidationError if not
        """

        allowed_file_categories = kwargs.get('allowed_fc', [])

        file_extension = get_file_extension(file_obj.name)
        
        try:

            file_type = get_file_type_category(file_obj.name)
            if allowed_file_categories and file_type not in allowed_file_categories:
                raise ValidationError(f"File type {file_type} is not allowed for this upload")

            # validate the file extension based on settings.FILE_CATEGORIES
            if file_extension not in get_all_allowed_extensions():
                raise ValidationError(f"File extension {file_extension} is not allowed")
            
            # check the global limit on sizes
            max_size_bytes = settings.MAX_UPLOAD_SIZE * 1024 * 1024  # Convert MB to bytes

            if file_obj.size > max_size_bytes:
                raise ValidationError(f"File size exceeds GLOBAL {settings.MAX_UPLOAD_SIZE} MB limit")

            # validate file size based on category-specific limits
            allowed_types = []
            for category, config in settings.FILE_CATEGORIES.items():
                limit_size_mb = config.get('max_size_mb', settings.MAX_UPLOAD_SIZE)
                limit_size_bytes = limit_size_mb * 1024 * 1024
                if file_extension in config.get('extensions', []):
                    if file_obj.size > limit_size_bytes:
                        raise ValidationError(f"File size exceeds {category} limit of {limit_size_mb} MB")         

            return True
        
        except ValidationError as ve:
            logger.warning(f"File validation failed: {ve}")
            if raise_exception:
                raise
            return False

    @staticmethod
    def upload_document(
        manager: StorageManager,
        file_obj: UploadedFile,
        uploaded_by: Any,
        **kwargs
    ) -> Document:
        """
        Upload a document and attach it to any Django model
        
        Args:
            manager: Tenant instance
            file_obj: Uploaded file object
            uploaded_by: User who uploaded
            kwargs: Additional arguments
                - related_object: Any Django model instance (Asset, Employee, Invoice, etc.)
                - raise_exception: If True, raise exceptions on failure
                - async_mode: If True, trigger async file upload & processing
                - allowed_fc: List of allowed file categories for this upload

        Returns:
            Document instance
        """

        async_mode = kwargs.get('async_mode', False)

        raise_exception = kwargs.get('raise_exception', False)
        related_object = kwargs.get('related_object')

        allowed_file_categories = kwargs.get('allowed_fc', [])
        
        # Validate file
        DocumentService.validate_file(
            file_obj, 
            raise_exception=raise_exception, 
            allowed_fc=allowed_file_categories
            )
        
        extension = get_file_extension(file_obj.name)

        # Generate checksums
        file_obj.seek(0)
        md5_hash = hashlib.md5()
        
        for chunk in file_obj.chunks():
            md5_hash.update(chunk)
        
        file_obj.seek(0)  # Reset file pointer
        
        # Get content type for generic relation
        content_type = ContentType.objects.get_for_model(related_object) if related_object else None

        file_type = get_file_type_category(file_obj.name)   
        mime_type, _ = mimetypes.guess_type(file_obj.name)
        if not mime_type:
            mime_type = 'application/octet-stream'

        # Create document record
        with transaction.atomic():

            document = Document.objects.create(
                content_type=content_type,
                object_id=related_object.pk if related_object else None,
                file_type=file_type,
                filename=file_obj.name,
                file_size=file_obj.size,
                mime_type=mime_type,
                uploaded_by=uploaded_by,
                checksum_md5=md5_hash.hexdigest(),
                status=DocumentStatus.UPLOADING
            )
            
            # Generate file path
            # Use document id as hexfile name to avoid collisions
            id = str(document.id)
            filename = f"{id}{extension}"

            file_path = manager.backend.generate_file_path(filename)

            document.file_path = file_path
            document.save(update_fields=['file_path'])
            
            # Upload to storage
            try:

                metadata = {
                    'uploaded_by': str(uploaded_by.email) if uploaded_by else '-',
                    'original_filename': file_obj.name,
                }
                
                if async_mode:
                    
                    # Trigger async upload task
                    # As celery wont accept UploadedFile directly, pass the file object
                    pass
                
                else:
                    manager.save(document.file_path, file_obj, metadata)

                    # Update document status
                    document.status = DocumentStatus.ACTIVE
                    document.save()
                
                # Trigger async tasks (OCR, thumbnail generation)
                #  Place Holder
                
                logger.info(f"Document uploaded: {document.id} for {content_type} {related_object}")
                
                return document
                
            except Exception as e:
                document.status = DocumentStatus.FAILED
                document.save(update_fields=['status'])
                logger.error(f"Document upload failed: {e}")
                raise

    @staticmethod
    def upload_document_from_path(
        manager: StorageManager,
        file_path: str,
        uploaded_by: Any,
        **kwargs
    ) -> Document:
        """
        Upload a document from a file path
        
        Args:
            manager: Storage manager instance
            file_path: Full path to the file on local filesystem
            uploaded_by: User who uploaded the document
            kwargs: Additional arguments
                - related_object: Any Django model instance (Asset, Employee, Invoice, etc.)
                - raise_exception: If True, raise exceptions on failure
                - async_mode: If True, trigger async file upload & processing
                - allowed_fc: List of allowed file categories for this upload
                
        Returns:
            Document instance
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValidationError: If file validation fails
            Exception: Other upload errors
        """
        
        # Check if file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not os.path.isfile(file_path):
            raise ValidationError(f"Path is not a regular file: {file_path}")
        
        async_mode = kwargs.get('async_mode', False)
        raise_exception = kwargs.get('raise_exception', False)
        related_object = kwargs.get('related_object')
        allowed_file_categories = kwargs.get('allowed_fc', [])
        
        # Get filename - use custom or extract from path
        filename = os.path.basename(file_path)
        
        # Get file stats
        file_stat = os.stat(file_path)
        file_size = file_stat.st_size
        
        # Compute checksum via chunked read so multi-GB files are never fully buffered in memory
        md5_hash = hashlib.md5()
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
                    md5_hash.update(chunk)
        except (OSError, IOError) as e:
            error_msg = f"Failed to read file {file_path}: {e}"
            logger.error(error_msg)
            if raise_exception:
                raise ValidationError(error_msg)
            raise
        checksum_md5 = md5_hash.hexdigest()

        # Detect MIME type
        mime_type, _ = mimetypes.guess_type(filename)
        if not mime_type:
            mime_type = 'application/octet-stream'

        # Lightweight stand-in for validation; validate_file() only inspects name/size, never content
        temp_file = SimpleUploadedFile(
            name=filename,
            content=b'',
            content_type=mime_type
        )
        temp_file.size = file_size  # Set the size explicitly
        
        # Validate file using existing validation logic
        DocumentService.validate_file(
            temp_file, 
            raise_exception=raise_exception, 
            allowed_fc=allowed_file_categories
        )
        
        extension = get_file_extension(filename)

        # Get content type for generic relation
        content_type = ContentType.objects.get_for_model(related_object) if related_object else None
        
        file_type = get_file_type_category(filename)
        
        # Create document record
        with transaction.atomic():
            
            document = Document.objects.create(
                content_type=content_type,
                object_id=related_object.pk if related_object else None,
                file_type=file_type,
                filename=filename,
                file_size=file_size,
                mime_type=mime_type,
                uploaded_by=uploaded_by,
                checksum_md5=checksum_md5,
                status=DocumentStatus.UPLOADING
            )
            
            # Generate storage file path
            # Use document id as filename to avoid collisions
            document_id = str(document.id)
            storage_filename = f"{document_id}{extension}"
            storage_file_path = manager.backend.generate_file_path(storage_filename)
            
            document.file_path = storage_file_path
            document.save(update_fields=['file_path'])
            
            # Upload to storage
            try:
                metadata = {
                    'uploaded_by': str(uploaded_by.email) if uploaded_by else '-',
                    'original_filename': filename,
                }
                
                if async_mode:
                    # For async mode, you might want to trigger an async task
                    # Pass the file_path and document_id to the task
                    # from apps.documents.tasks import upload_document_async_task
                    # upload_document_async_task.delay(document.id, file_path)
                    logger.info(f"Queued async upload for document {document.id}")
                else:
                    # Stream the file straight from disk instead of buffering it in memory
                    with open(file_path, 'rb') as f:
                        manager.save(storage_file_path, f, metadata)

                    # Update document status
                    document.status = DocumentStatus.ACTIVE
                    document.save(update_fields=['status'])
                
                logger.info(f"Document uploaded from path: {document.id} for {content_type} {related_object}")
                
                return document
                
            except Exception as e:
                document.status = DocumentStatus.FAILED
                document.save(update_fields=['status'])
                logger.error(f"Document upload from path failed: {e}")
                raise
    
    @staticmethod
    def get_documents_for_object(
        related_object: Any,
        status: str = DocumentStatus.ACTIVE
    ) -> List[Document]:
        """
        Get all documents attached to an object
        
        Args:
            related_object: Django model instance
            category: Filter by category
            status: Filter by status
            
        Returns:
            List of Document instances
        """
        content_type = ContentType.objects.get_for_model(related_object)
        
        queryset = Document.objects.filter(
            content_type=content_type,
            object_id=related_object.pk,
            status=status
        ).select_related('uploaded_by')        
        
        return list(queryset.order_by('-created_at'))
    
    @staticmethod
    def download_document(document: Document, user) -> str:
        """
        Get download URL for document
        
        Args:
            document: Document instance
            user: User requesting download
            
        Returns:
            Signed download URL
        """
        # Get storage manager
        storage_manager = document.storage_manager
        
        # Generate signed URL
        url = storage_manager.get_download_url(
            document.file_path,
            expire_seconds=3600
        )
        
        # Log access
        DocumentAccessLog.objects.create(
            document=document,
            user=user,
            action=DocumentAction.DOWNLOAD
        )
        
        return url
    
    
    @staticmethod
    def delete_document(document: Document, user, hard_delete: bool = False):
        """
        Delete document (soft or hard delete)
        
        Args:
            document: Document instance
            user: User requesting deletion
            hard_delete: If True, permanently delete. If False, mark as deleted.
        """
        
        if hard_delete:
            # Delete from storage
            storage_manager = document.storage_manager
            storage_manager.delete(document.file_path)
            
            # Delete thumbnails if exist
            if document.thumbnail_path:
                try:
                    storage_manager.delete(document.thumbnail_path)
                except Exception as e:
                    logger.warning(f"Failed to delete thumbnail: {e}")
            
            # Log deletion
            DocumentAccessLog.objects.create(
                document=document,
                user=user,
                action=DocumentAction.DELETE,
                metadata={'hard_delete': True}
            )
            
            # Hard delete from database
            document.delete()
            
            logger.info(f"Document hard deleted: {document.id}")
        else:
            # Soft delete
            document.status = DocumentStatus.DELETED
            document.save(update_fields=['status'])
            
            # Log deletion
            DocumentAccessLog.objects.create(
                document=document,
                user=user,
                action=DocumentAction.DELETE,
                metadata={'hard_delete': False}
            )
            
            logger.info(f"Document soft deleted: {document.id}")
    
    @staticmethod
    def search_documents(
        query: str = '',
        content_type: Optional[ContentType] = None,
        uploaded_by: Optional[Any] = None,
        date_from: Optional[timezone.datetime] = None,
        date_to: Optional[timezone.datetime] = None,
    ) -> List[Document]:
        """
        Search documents with filters
        
        Args:
            query: Search query (searches name, description, ocr_text)
            content_type: Filter by related object type
            uploaded_by: Filter by uploader
            date_from: Filter by creation date (from)
            date_to: Filter by creation date (to)
            access_level: Filter by access level
            
        Returns:
            List of Document instances
        """
        
        queryset = Document.objects.filter(
            company=company,
            status=Document.Status.ACTIVE
        )
        
        # Text search
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query) |
                Q(original_filename__icontains=query) |
                Q(ocr_text__icontains=query)
            )
        
        if content_type:
            queryset = queryset.filter(content_type=content_type)
        
        if uploaded_by:
            queryset = queryset.filter(uploaded_by=uploaded_by)
        
        if date_from:
            queryset = queryset.filter(created_at__gte=date_from)
        
        if date_to:
            queryset = queryset.filter(created_at__lte=date_to)

        return list(queryset.select_related('uploaded_by').order_by('-created_at'))
    
    @staticmethod
    def handle_case_unknown_uploader()->int:
        """
        Handle documents with unknown uploader
        """
        orphaned_docs = Document.objects.filter(
            status=DocumentStatus.ACTIVE,
            uploaded_by__isnull=True,
            created_at__lt=timezone.now() - timezone.timedelta(hours=24)
        )

        if orphaned_docs.exists():
            count_case_1 = orphaned_docs.update(status=DocumentStatus.ORPHANED)
        
            return count_case_1
        
        return 0
        
    @staticmethod
    def handle_case_upload_error()->int:
        """
        Handle documents stuck in uploading state
        """
        uploading_docs = Document.objects.filter(
            status=DocumentStatus.UPLOADING,
            created_at__lt=timezone.now() - timezone.timedelta(hours=24)
        )
        if uploading_docs.exists():
            count_case_2 = uploading_docs.update(status=DocumentStatus.FAILED, is_deleted=False)
            return count_case_2
        
        return 0
    
    @staticmethod
    def handle_case_missing_binding()->int:
        """
        Handle documents with missing content type or object id
        """
        docs_to_archive = Document.objects.filter(
            status=DocumentStatus.ACTIVE,
            content_type__isnull=True,
            object_id__isnull=True,
            updated_at__lt=timezone.now() - timezone.timedelta(days=7)
        )

        if docs_to_archive.exists():
            docs_to_archive_count = docs_to_archive.update(status=DocumentStatus.ARCHIVED)
            return docs_to_archive_count

        return 0
    
    @staticmethod
    def handle_case_orphaned_documents(storage_manager:StorageManager)->int:

        orphaned_old_docs = Document.objects.filter(
            status=DocumentStatus.ORPHANED,
            updated_at__lt=timezone.now() - timezone.timedelta(days=7)
        ).exclude(
            # Never delete the blob of a document currently referenced as a company logo.
            company_logos__isnull=False
        )

        deleted_count = 0
        for doc in orphaned_old_docs:
            try:
                # Delete file from storage
                storage_manager.delete(doc.file_path)
                # Update document record
                doc.is_deleted = True
                doc.status = DocumentStatus.DELETED
                doc.save()
                deleted_count += 1
            except Exception as e:
                logger.error(f"Error deleting file for document ID {doc.id}: {str(e)}")
                continue

        return deleted_count
    
    @staticmethod
    def clone_document(
        document: Document,
        raise_exception: bool = False
    ) -> Document | None:
        """
        Clone an existing document and attach to a new object
        Args:
            document: Document instance to clone
            raise_exception: If True, raise exceptions on failure
        Returns:
            New Document instance
        """

        non_clone_fields = [
            'id', 
            'content_type',
            'object_id',
            'created_at', 
            'updated_at', 
            'file_path', 
            'thumbnail_path', 
            'status',
            'is_deleted',
            'archived_at'
        ]

        entry_created = None
        # Create new document instance
        new_document = Document()

        try:
            
            for field in document._meta.fields:
                field_name = field.name
                if field_name not in non_clone_fields:
                    setattr(new_document, field_name, getattr(document, field_name))
            
            new_document.status = DocumentStatus.UPLOADING
            new_document.save()

            entry_created = True

            # Clone file in storage
            storage_manager: StorageManager = document.storage_manager
            new_file_path = storage_manager.backend.generate_file_path(
                f"{new_document.id}{get_file_extension(document.filename)}"
            )

            storage_manager.copy(
                source_path=document.file_path,
                dest_path=new_file_path
            )

            # Update new document record
            new_document.file_path = new_file_path
            new_document.status = DocumentStatus.ACTIVE
            new_document.save(update_fields=['file_path', 'status'])

            return new_document

        except Exception as e:
            logger.error(f"Error cloning document ID {document.id}: {str(e)}")
            
            if raise_exception:
                raise
            return None
        
        finally:
            if entry_created and 'new_document' in locals():
                new_document.status = DocumentStatus.FAILED
                new_document.save(update_fields=['status'])

