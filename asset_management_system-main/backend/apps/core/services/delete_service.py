"""
Common service for handling soft deletion of model instances.
"""
from rest_framework import status
from rest_framework.response import Response
from apps.core.utils.helper import generate_delete_hash
from django.db import models


class DeleteService:
    """
    Service class for handling soft deletion operations.
    Provides a common method that can be used by both views and workflows.
    """

    @staticmethod
    def soft_delete(instance):
        """
        Perform soft deletion on a model instance.
        
        Args:
            instance: The model instance to soft delete

        Returns:
            None - the instance is modified in place and saved.
            
        """
        if hasattr(instance, 'is_active'):
            instance.is_active = False
        instance.is_deleted = True

        unique_fields = instance.get_delete_hashing_fields() if hasattr(instance, 'get_delete_hashing_fields') else []
        hash_string = generate_delete_hash()
        for field in unique_fields:
            current_value = getattr(instance, field, '')
            if current_value is None:
                continue
            new_value = f"{hash_string}{current_value}"
            instance_cls = instance.__class__
            field_object = instance_cls._meta.get_field(field)
            if hasattr(field_object, 'max_length') and isinstance(field_object, (models.CharField, models.TextField)):
                max_length = field_object.max_length
                # Truncate the hash string if it's longer than max_length
                new_value = new_value[:max_length] if max_length else new_value
            setattr(instance, field, new_value)

        instance.save()
        
