import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from simple_history.models import HistoricalRecords
import mimetypes
from apps.core.managers import CompanyManager

from apps.core.storage.manager import get_storage_manager

User = get_user_model()


# Document status choices
class DocumentStatus(models.TextChoices):
    UPLOADING = 'uploading', _('Uploading')
    PROCESSING = 'processing', _('Processing')
    ACTIVE = 'active', _('Active')
    ARCHIVED = 'archived', _('Archived')
    DELETED = 'deleted', _('Deleted')
    FAILED = 'failed', _('Failed')
    ORPHANED = 'orphaned', _('Orphaned')

class DocumentAction(models.TextChoices):
    VIEW = 'view', _('Viewed')
    DOWNLOAD = 'download', _('Downloaded')
    EDIT = 'edit', _('Edited')
    DELETE = 'delete', _('Deleted')
    SHARE = 'share', _('Shared')
    UPLOAD = 'upload', _('Uploaded')
    VERSION = 'version', _('Created Version')


class DocumentFileType(models.TextChoices):
    # File types for document classification
    # Refer base.py for metadata extraction mappings

    IMAGE = 'image', _('Image')
    FILE = 'file', _('File')
    MEDIA = 'media', _('Media')
    ARCHIVE = 'archive', _('Archive')
    OTHER = 'other', _('Other')


class Document(models.Model):
    """
    Centralized document model using Generic Relations
    Can be attached to any model (Asset, Employee, Invoice, etc.)
    """
    
    # Primary identification
    id = models.UUIDField(
        primary_key=True, 
        default=uuid.uuid4, 
        editable=False
        )
    
    # Company relationship (CRITICAL for multi-tenancy)
    company = models.ForeignKey(
        'company.Company',
        on_delete=models.CASCADE,
        related_name='documents',
        verbose_name=_("Company"),
        blank=True,
        null=True,
        help_text="Company owning this document"
    )
    
    # Generic relationship - attach to ANY model
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        help_text="Type of object this document is attached to",
        verbose_name=_("Content Type"),
        null=True,
    )
    object_id = models.UUIDField(
        help_text="ID of the object this document is attached to",
        verbose_name=_("Object ID"),
        null=True,
        blank=True,
    )
    related_object = GenericForeignKey('content_type', 'object_id')

    # Document file type
    file_type = models.CharField(
        _("File Type"),
        max_length=20,
        choices=DocumentFileType.choices,
        default=DocumentFileType.FILE,
        help_text="Type of the document file"
    )
    
    # Document metadata
    filename = models.TextField(
        _("File Name"),
        help_text="Original filename with extension"
    )
    file_path = models.TextField(
        _("File Path"),
        help_text="Path in storage backend"
    )
    file_size = models.BigIntegerField(
        _("File Size"),
        help_text="Size in bytes"
        )
    mime_type = models.CharField(
        _("MIME Type"),
        max_length=100, 
        null=True, 
        blank=True, 
        help_text="MIME type of the file"
        )
    checksum_md5 = models.CharField(
        _("MD5 Checksum"),
        max_length=32, 
        blank=True
        )
    
    # Search and indexing
    ocr_text = models.TextField(
        _("OCR Text"),
        null=True,
        blank=True,
        help_text="Extracted text from OCR"
    )
    is_indexed = models.BooleanField(
        _("Is Indexed"),
        default=False,
        help_text="Whether document is indexed for search"
        )
    
    # Thumbnails
    thumbnail_path = models.TextField(
        _("Thumbnail Path"),
        null=True,
        blank=True, 
        help_text="Path to thumbnail image"
        )
    
    # Status and workflow
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=DocumentStatus.choices,
        default=DocumentStatus.UPLOADING,
    )

    is_deleted = models.BooleanField(_("Is Deleted"), default=False)
    
    # Ownership
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_documents',
        verbose_name=_("Uploaded By")
    )

    # Timestamps
    archived_at = models.DateTimeField(_("Archived At"), null=True, blank=True)
    
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)

    history = HistoricalRecords(use_base_model_db=True)

    objects = CompanyManager()
    
    class Meta:
        verbose_name = _("Document")
        verbose_name_plural = _("Documents")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['company', 'status']),
            models.Index(fields=['company', 'content_type', 'object_id']),
            models.Index(fields=['company', 'created_at']),
            models.Index(fields=['uploaded_by', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.filename}"
    
    def save(self, *args, **kwargs):
        """Override save to extract file metadata"""
        if not self.mime_type and self.filename:
            self.mime_type = mimetypes.guess_type(self.filename)[0] or 'application/octet-stream'

        super().save(*args, **kwargs)
    
    @property
    def storage_manager(self) -> 'StorageManager':
        """Get storage manager for this document's company"""
        
        return get_storage_manager(str(self.company_id))
    
    def assign_to_object(self, obj):
        """
        Assign this document to a model instance.
        """
        self.content_type = ContentType.objects.get_for_model(obj)
        self.object_id = obj.pk
        self.save(update_fields=['content_type', 'object_id'])

    def remove_assignment(self):
        """
        Remove the assignment to any model instance.
        """
        self.content_type = None
        self.object_id = None
        self.save(update_fields=['content_type', 'object_id'])    
    
    def get_download_url(self, expire_seconds: int = 3600) -> str:
        """
        Generate signed URL for downloading document
        
        Args:
            expire_seconds: URL expiration time (default: 1 hour)
            
        Returns:
            str: Signed download URL
        """
        backend = self.storage_manager.backend
        return backend.get_download_signed_url(
            file_path=self.file_path,
            filename=self.filename,
            expire_seconds=expire_seconds
        )
    
    def get_inline_url(self, expire_seconds: int = 3600) -> str:
        """
        Generate signed URL for inline viewing
        
        Args:
            expire_seconds: URL expiration time (default: 1 hour)
            
        Returns:
            str: Signed inline URL
        """
        backend = self.storage_manager.backend
        return backend.get_inline_signed_url(
            file_path=self.file_path,
            expire_seconds=expire_seconds
        )
    
    def get_file_size_display(self):
        """Return human-readable file size"""
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} PB"
    
    def is_image(self):
        """Check if document is an image"""
        return self.mime_type.startswith('image/')
    
    def is_pdf(self):
        """Check if document is a PDF"""
        return self.mime_type == 'application/pdf'
    
    def is_office_document(self):
        """Check if document is an office document"""
        office_types = [
            'application/msword',
            'application/vnd.openxmlformats-officedocument',
            'application/vnd.ms-excel',
            'application/vnd.ms-powerpoint',
        ]
        return any(self.mime_type.startswith(t) for t in office_types)
    
    def can_preview(self):
        """Check if document can be previewed"""
        return self.is_image() or self.is_pdf()
    
    def get_django_fileobject(self):
        """Get a Django file-like object for this document"""
        return self.storage_manager.get_django_compatible_fileobject(self.file_path)

    def download_to_file(self, destination_path: str) -> None:
        """Download this document directly from storage to a local path"""
        self.storage_manager.download_to_file(self.file_path, destination_path)


class DocumentAccessLog(models.Model):
    """
    Audit log for document access
    """
    
    id = models.UUIDField(
        primary_key=True, 
        default=uuid.uuid4, 
        editable=False
        )
    
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='access_logs',
        verbose_name=_("Document")
    )
    
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_("User")
    )
    
    action = models.CharField(
        max_length=20, 
        choices=DocumentAction.choices,
        default=DocumentAction.VIEW,
        verbose_name=_("Action")
    )
    
    # Request details
    ip_address = models.TextField(
        _("IP Address"),
        null=True, 
        blank=True,
        help_text="IP address of the user performing the action"
    )
    user_agent = models.TextField(
        _("User Agent"),
        null=True,
        blank=True,
        help_text="User agent string of the user's browser or client"
    )
    
    # Additional context
    metadata = models.JSONField(
        _("Metadata"),
        default=dict, 
        blank=True
        )
    
    timestamp = models.DateTimeField(
        _("Timestamp"),
        auto_now_add=True, 
        db_index=True
        )
    
    objects = CompanyManager()
    
    class Meta:
        verbose_name = _("Document Access Log")
        verbose_name_plural = _("Document Access Logs")
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['document', 'timestamp']),
            models.Index(fields=['user', 'action', 'timestamp']),
        ]
    
    def __str__(self):
        user_str = self.user.username if self.user else 'Anonymous'
        return f"{user_str} {self.action} {self.document.filename} at {self.timestamp}"

