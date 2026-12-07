"""
Core services module initialization.
"""

from .uuid_resolver import uuid_resolver, UUIDResolver
from .delete_service import DeleteService

__all__ = [
    'uuid_resolver',
    'UUIDResolver',
    'DeleteService',
]