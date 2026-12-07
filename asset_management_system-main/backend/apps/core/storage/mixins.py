
# apps/documents/mixins.py
from django.contrib.contenttypes.fields import GenericRelation
from django.db.models import QuerySet, Q, Count
from django.db import models
from django.contrib.contenttypes.models import ContentType
from apps.documents.models import Document, DocumentFileType

from rest_framework import serializers
from apps.documents.serializers import DocumentSerializer  # Your existing serializer
import logging
logger = logging.getLogger(__name__)

def validate_document_ids_helper(value):
    """
    Clean and flatten document_ids from form-data.
    Handles: [[]], [''], [['uuid1', 'uuid2']], or ['uuid1', 'uuid2']
    """
    if not value:
        return []
    
    result = []
    for item in value:
        # If nested list, extend with its contents
        if isinstance(item, list):
            result.extend([str(x) for x in item if x and x != ''])
        # If string UUID, add it
        elif item and item != '':
            result.append(str(item))

    return result


class DocumentModelMixin(models.Model):
    """Mixin to add document functionality to models"""

    # Make this an abstract model
    class Meta:
        abstract = True
    
    # This will be added to models that use this mixin
    documents = GenericRelation(
        Document,
        content_type_field='content_type',
        object_id_field='object_id'
    )
    
    def get_documents(self, **filters):
        """Get documents attached to this object which includes image, media, archive, other types"""
        return self.documents.filter(**filters)
    
    
    def get_all_documents(self, include_deleted=False, **filters):
        """Get all documents (with option to include deleted)"""
        queryset = self.documents.all()
        
        if not include_deleted:
            queryset = queryset.filter(is_deleted=False)
        
        if filters:
            queryset = queryset.filter(**filters)
        
        return queryset
    
    # ==========================================
    # FILE TYPE SPECIFIC METHODS
    # ==========================================
    
    def get_images(self, **filters)-> QuerySet[Document]:
        """Get only image documents"""
        return self.documents.filter(
            file_type=DocumentFileType.IMAGE,
            **filters
        )
    
    def get_non_image_documents(self)-> QuerySet[Document]:
        """Get only non-image documents"""
        return self.documents.exclude(
            file_type=DocumentFileType.IMAGE
        )
    
    def get_files(self, **filters)-> QuerySet[Document]:
        """Get only document type files (PDFs, Word docs, etc.)"""
        return self.documents.filter(
            file_type=DocumentFileType.FILE,
            **filters
        )
    
    def get_media(self, **filters)-> QuerySet[Document]:
        """Get only media documents (videos, audio)"""
        return self.documents.filter(
            file_type=DocumentFileType.MEDIA,
            **filters
        )
    
    def get_archives(self, **filters)-> QuerySet[Document]:
        """Get only archive documents (ZIP, RAR, etc.)"""
        return self.documents.filter(
            file_type=DocumentFileType.ARCHIVE,
            **filters
        )
    
    def get_other_files(self, **filters)-> QuerySet[Document]:
        """Get other type documents"""
        return self.documents.filter(
            file_type=DocumentFileType.OTHER,
            **filters
        )
    
    # ==========================================
    # COUNT METHODS
    # ==========================================

    def get_document_count(self)-> int:
        """Get count of active documents"""
        return self.documents.all().count()
    
    # ==========================================
    # EXISTS METHODS
    # ==========================================

    def has_documents(self)-> bool:
        """Check if object has any documents which includes image, media, archive, other types"""
        return self.documents.all().exists()
    
    def has_images(self)-> bool:
        """Check if object has any image documents"""
        return self.documents.filter(
            file_type=DocumentFileType.IMAGE
        ).exists()
    
    def has_files(self)-> bool:
        """Check if object has any document type files"""
        return self.documents.filter(
            file_type=DocumentFileType.FILE
        ).exists()
    
    # ==========================================
    # DOCUMENT TYPE SUMMARY METHODS
    # ==========================================
    
    def get_document_type_counts(self, include_deleted=False) -> dict:
        """
        Get dictionary map of document type counts
        Returns: {
            'image': 5,
            'file': 12,
            'media': 3,
            'archive': 1,
            'other': 0,
            'total': 21
        }
        """
        base_filter = Q()
        if not include_deleted:
            base_filter = Q(is_deleted=False)
        
        # Use aggregation for efficient counting
        counts = self.documents.filter(base_filter).aggregate(
            total=Count('id'),
            image=Count('id', filter=Q(file_type=DocumentFileType.IMAGE) & base_filter),
            file=Count('id', filter=Q(file_type=DocumentFileType.FILE) & base_filter),
            media=Count('id', filter=Q(file_type=DocumentFileType.MEDIA) & base_filter),
            archive=Count('id', filter=Q(file_type=DocumentFileType.ARCHIVE) & base_filter),
            other=Count('id', filter=Q(file_type=DocumentFileType.OTHER) & base_filter),
        )
        
        return counts
    
    # ==========================================
    # DOCUMENT COMPATIBILITY TEST METHOD
    # ==========================================

    def supports_documents(self) -> bool:
        """Check if the model supports documents"""
        return hasattr(self, 'documents')   # Remove: and isinstance(self.documents, GenericRelation)
    

class GenericDocumentSerializerMixin(serializers.Serializer):
    """
    Mixin for DRF serializers to handle related documents.
    - `documents`: list of document IDs (write)
    - `documents_detail`: serialized document info (read-only)
    """

    document_ids = serializers.ListField(
        write_only=True, 
        required=False,
        allow_empty=True
    )
    documents_detail = serializers.SerializerMethodField(read_only=True)

    def validate_document_ids(self, value):
        """
        Clean and flatten document_ids from form-data.
        Handles: [[]], [''], [['uuid1', 'uuid2']], or ['uuid1', 'uuid2']
        """
        return validate_document_ids_helper(value)

    def get_documents_detail(self, obj):
        if hasattr(obj, "supports_documents") and obj.supports_documents():
            print("trying the get_all_documents method... in get_documents_detail")
            docs = obj.get_all_documents()
            return DocumentSerializer(docs, many=True).data
        return []

    def _handle_documents(self, instance, document_ids):
        """
        Assign/remove documents for the instance based on the provided IDs.
        """
        
        GenericDocumentSerializerMixin.handle_documents_for_instance(
            instance,   
            document_ids
        )

    @staticmethod
    def handle_documents_for_instance(instance, document_ids):
        """
        Assign/remove documents for the instance based on the provided IDs.
        """
        if not hasattr(instance, "supports_documents") or not instance.supports_documents():
            logger.warning(f"Instance does not support documents : {instance}")
            return
        
        if document_ids is None:
            logger.info("No document IDs provided; skipping document handling.")
            return

        current_doc_ids = set(str(doc.id) for doc in instance.get_all_documents())
        new_doc_ids = set(str(doc_id) for doc_id in document_ids or [])

        # Add new documents
        for doc_id in new_doc_ids - current_doc_ids:
            try:
                doc = Document.objects.get(id=doc_id)
                doc.assign_to_object(instance)
            except Document.DoesNotExist:
                continue

        # Remove documents not in new list
        for doc_id in current_doc_ids - new_doc_ids:
            try:
                doc = Document.objects.get(id=doc_id, object_id=instance.pk)
                doc.remove_assignment()
            except Document.DoesNotExist:
                continue


class GalleryDocumentSerializerMixin(serializers.Serializer):
    """
    Mixin for DRF serializers to handle images and documents separately.
    - `image_ids`: list of image document IDs (write)
    - `images_detail`: serialized image documents (read-only)
    - `document_ids`: list of non-image document IDs (write)
    - `documents_detail`: serialized non-image documents (read-only)
    """

    image_ids = serializers.ListField(
        write_only=True, 
        required=False,
        allow_empty=True
    )
    images_detail = serializers.SerializerMethodField(read_only=True)

    document_ids = serializers.ListField(
        write_only=True, 
        required=False,
        allow_empty=True
    )
    documents_detail = serializers.SerializerMethodField(read_only=True)

    def validate_image_ids(self, value):
        """
        Clean and flatten image_ids from form-data.
        Handles: [[]], [''], [['uuid1', 'uuid2']], or ['uuid1', 'uuid2']
        """
        return validate_document_ids_helper(value)
    
    def validate_document_ids(self, value):
        """
        Clean and flatten document_ids from form-data.
        Handles: [[]], [''], [['uuid1', 'uuid2']], or ['uuid1', 'uuid2']
        """
        return validate_document_ids_helper(value)

    def get_images_detail(self, obj):
        if hasattr(obj, "supports_documents") and obj.supports_documents():
            images = obj.get_images()
            return DocumentSerializer(images, many=True).data
        return []

    def get_documents_detail(self, obj):
        if hasattr(obj, "supports_documents") and obj.supports_documents():
            docs = obj.get_non_image_documents()
            return DocumentSerializer(docs, many=True).data
        return []

    def _handle_gallery_documents(self, instance:DocumentModelMixin, image_ids=None, document_ids=None):
        """
        Assign/remove images and documents for the instance based on the provided IDs.
        """
        GalleryDocumentSerializerMixin.handle_gallery_documents_for_instance(
            instance,   
            image_ids,
            document_ids
        )
        
    @staticmethod        
    def handle_gallery_documents_for_instance(instance:DocumentModelMixin, image_ids=None, document_ids=None):    
        """
        Assign/remove images and documents for the instance based on the provided IDs.
        """
        if not hasattr(instance, "supports_documents") or not instance.supports_documents():
            return

        # Handle images
        if image_ids is not None:
            current_image_ids = set(str(doc.id) for doc in instance.get_images())
            new_image_ids = set(str(doc_id) for doc_id in image_ids or [])
            for doc_id in new_image_ids - current_image_ids:
                try:
                    doc = Document.objects.get(id=doc_id, file_type=DocumentFileType.IMAGE)
                    doc.assign_to_object(instance)
                except Document.DoesNotExist:
                    continue
            for doc_id in current_image_ids - new_image_ids:
                try:
                    doc = Document.objects.get(id=doc_id, object_id=instance.pk, file_type=DocumentFileType.IMAGE)
                    doc.remove_assignment()
                except Document.DoesNotExist:
                    continue

        # Handle other documents
        if document_ids is not None:
            current_doc_ids = set(str(doc.id) for doc in (
                instance.get_non_image_documents() 
            ))
            new_doc_ids = set(str(doc_id) for doc_id in document_ids or [])
            for doc_id in new_doc_ids - current_doc_ids:
                try:
                    doc = Document.objects.get(id=doc_id)
                    if doc.file_type != DocumentFileType.IMAGE: # Ensure not an image - spl case
                        doc.assign_to_object(instance)
                except Document.DoesNotExist:
                    continue
            for doc_id in current_doc_ids - new_doc_ids:
                try:
                    doc = Document.objects.get(id=doc_id, object_id=instance.pk)
                    if doc.file_type != DocumentFileType.IMAGE: # Ensure not an image - spl case
                        doc.remove_assignment()
                except Document.DoesNotExist:
                    continue
