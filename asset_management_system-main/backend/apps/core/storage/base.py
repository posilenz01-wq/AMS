# document_management/storage/base.py

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
from django.core.exceptions import ValidationError
from django.conf import settings
from django.urls import reverse

import os
from django.apps import apps

class URLType(Enum):
    """Types of URLs that can be generated"""
    PUBLIC = "public"           # Direct public URL
    SIGNED = "signed"           # Temporary signed URL
    PROXY = "proxy"             # Application proxy URL

@dataclass
class StorageMetadata:
    """Metadata for stored files"""
    file_path: str
    size: int
    content_type: str
    created_at: datetime
    modified_at: datetime
    etag: Optional[str] = None
    extra: Dict[str, Any] = None

class FilePathFormat:
    """File path formats for storage backends"""
    DEFAULT = "default"   # Use backend default behavior
    ORIGINAL = "original"   # Use original filename
    CALENDAR = "calendar"   # Use calendar-based path (e.g., /2024/06/file.pdf)
    APP_BASED = "app_based" # Use app-based structure (e.g., /app_label/2024/10/file.pdf)

# File upload validators
def validate_file_type(file, allowed_types, raise_exception=False):
    """
    Validate that the file type is allowed.
    """
    if file.content_type not in allowed_types:
        if raise_exception:
            raise ValidationError(f"Unsupported file type: {file.content_type}")
        return False
    return True

def validate_file_size(file, max_size=None, raise_exception=False):
    """
    Validate that the file size is within limits.
    """

    max_size = max_size or settings.MAX_UPLOAD_SIZE

    if file.content_type in settings.ALLOWED_DOCUMENT_TYPES and file.size > settings.MAX_DOCUMENT_UPLOAD_SIZE:
        if raise_exception:
            raise ValidationError(f"File size exceeds the limit of {settings.MAX_DOCUMENT_UPLOAD_SIZE} bytes for documents")
        return False

    if file.content_type in settings.ALLOWED_IMAGE_TYPES and file.size > settings.MAX_IMAGE_UPLOAD_SIZE:
        if raise_exception:
            raise ValidationError(f"File size exceeds the limit of {settings.MAX_IMAGE_UPLOAD_SIZE} bytes for images")
        return False

    if file.size > max_size:
        if raise_exception:
            raise ValidationError(f"File size exceeds the limit of {max_size} bytes.")
        return False
    return True


class BaseStorageBackend(ABC):
    """
    Abstract base class for all storage backends.
    All storage implementations must inherit from this.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize storage backend with configuration
        
        Args:
            config: Backend-specific configuration
                   (credentials, region, bucket name, etc.)
        """
        self.initial_config = config
        self.validate_config()
    
    @abstractmethod
    def validate_config(self) -> None:
        """Validate required configuration parameters"""
        pass

    @abstractmethod
    def get_public_url(self, file_path: str) -> Optional[str]:
        """
        Get permanent public URL for a file
        
        Args:
            file_path: Path to file in storage
            
        Returns:
            str: Public URL or None if not supported/configured
        """
        pass
    
    @abstractmethod
    def get_signed_url(
        self, 
        file_path: str, 
        expire_seconds: int = 3600,
        **kwargs
    ) -> str:
        """
        Generate a temporary signed URL with expiration
        
        Args:
            file_path: Path to file in storage
            expire_seconds: URL expiration time in seconds
            **kwargs: Additional backend-specific parameters
                     (e.g., response_content_disposition for downloads)
            
        Returns:
            str: Signed URL
        """
        pass
    
    @abstractmethod
    def make_public(self, file_path: str) -> bool:
        """
        Make a file publicly accessible
        
        Args:
            file_path: Path to file in storage
            
        Returns:
            bool: Success status
        """
        pass
    
    @abstractmethod
    def make_private(self, file_path: str) -> bool:
        """
        Make a file private (remove public access)
        
        Args:
            file_path: Path to file in storage
            
        Returns:
            bool: Success status
        """
        pass

    def get_calender_path(self, filename: str) -> str:
        """
        Generate a storage file path for calendar files

        /{year}/{month}/{filename}
        
        Args:
            filename: Original filename
        Returns:
            str: Storage file path
        """
        now = datetime.utcnow()
        year = now.strftime("%Y")
        month = now.strftime("%m")
        return os.path.join(year, month, filename)

    def get_app_based_path(self, app_label: str, filename:str) -> str:
        """
        Generate file path based on app structure
        
        Format: documents/{app_label}/{model_name}/{file_type}/{year}/{month}/{filename}
        Example: documents/assets/2025/11/uuid-filename.jpg
        """
        
        # Base path starts with documents
        base_path = 'documents'
        
        
        # App-based structure
        app_path = os.path.join(base_path, app_label)
        
        # Date-based sub-folders for better organization
        now = datetime.now()
        date_path = os.path.join(app_path, str(now.year), f"{now.month:02d}")
        
        file_path = os.path.join(date_path, filename)
        return file_path

    def generate_file_path(self, filename: str, format: str= FilePathFormat.CALENDAR, **kwargs) -> str:
        """
        Generate a storage file path
        
        Args:
            filename: Original filename
            
        Returns:
            str: Storage file path
        """
        if format == FilePathFormat.CALENDAR:
            return self.get_calender_path(filename)
        elif format == FilePathFormat.APP_BASED:
            if "app_label" not in kwargs:
                raise ValueError("app_label is required for APP_BASED file path format")
            return self.get_app_based_path(kwargs["app_label"], filename)
        # Default implementation: use filename directly
        return filename
    
    def get_proxy_url(self, file_path: str, document_id: str) -> str:
        """
        Generate application proxy URL
        
        Args:
            file_path: Path to file in storage
            document_id: Document identifier
            
        Returns:
            str: Proxy URL (relative path)
        """
        # This is handled at application level, not storage level
        return reverse('document-proxy', kwargs={'document_id': document_id})
    
    @abstractmethod
    def save(
        self, 
        file_path: str, 
        file_obj: bytes,
        metadata: Optional[Dict[str, str]] = None,
        *args,
        **kwargs
    ) -> str:
        """
        Save a file to storage
        
        Args:
            file_path: Destination path (including filename)
            file_obj: File object to save
            metadata: Additional metadata to store with file
            
        Returns:
            str: Final storage path/URL
        """
        pass
    
    @abstractmethod
    def open(self, file_path: str) -> bytes:
        """
        Open and return a file object
        
        Args:
            file_path: Path to file in storage
            
        Returns:
            bytes: File content
        """
        pass

    @abstractmethod
    def open_stream(self, file_path: str) -> Any:
        """
        Open and return a file stream object

        Args:
            file_path: Path to file in storage

        Returns:
            stream: File stream object
        """
        pass

    @abstractmethod
    def download_to_file(self, file_path: str, destination_path: str) -> None:
        """
        Stream a file from storage directly to a local path, keeping memory
        usage flat regardless of file size.

        Args:
            file_path: Path to file in storage
            destination_path: Local filesystem path to write the file to
        """
        pass

    @abstractmethod
    def delete(self, file_path: str) -> bool:
        """
        Delete a file from storage
        
        Args:
            file_path: Path to file in storage
            
        Returns:
            bool: Success status
        """
        pass
    
    @abstractmethod
    def exists(self, file_path: str) -> bool:
        """Check if file exists in storage"""
        pass
    
    @abstractmethod
    def size(self, file_path: str) -> int:
        """Get file size in bytes"""
        pass
    
    @abstractmethod
    def url(self, file_path: str, expire: Optional[int] = None) -> str:
        """
        Generate a URL to access the file
        
        Args:
            file_path: Path to file in storage
            expire: URL expiration time in seconds (for signed URLs)
            
        Returns:
            str: Accessible URL
        """
        pass
    
    @abstractmethod
    def get_metadata(self, file_path: str) -> StorageMetadata:
        """Get file metadata"""
        pass
    
    @abstractmethod
    def list_files(
        self, 
        prefix: str = "", 
        limit: Optional[int] = None
    ) -> list:
        """
        List files in storage with optional prefix filter
        
        Args:
            prefix: Path prefix to filter files
            limit: Maximum number of files to return
            
        Returns:
            list: List of file paths
        """
        pass
    
    @abstractmethod
    def copy(self, source_path: str, dest_path: str) -> bool:
        """Copy file within storage"""
        pass
    
    @abstractmethod
    def move(self, source_path: str, dest_path: str) -> bool:
        """Move file within storage"""
        pass
    
    # Optional: For version control
    def save_version(
        self, 
        file_path: str, 
        file_obj: bytes,
        version_id: str
    ) -> str:
        """
        Save a versioned file (if backend supports versioning)
        Default implementation: append version to filename
        """
        versioned_path = f"{file_path}.v{version_id}"
        return self.save(versioned_path, file_obj)
    
    def get_version(self, file_path: str, version_id: str) -> bytes:
        """Get a specific version of a file"""
        versioned_path = f"{file_path}.v{version_id}"
        return self.open(versioned_path)
    
    @abstractmethod
    def setup_cors(self, allowed_origins: list) -> None:
        """
        Setup CORS configuration for the storage backend
        
        Args:
            allowed_origins: List of allowed origins for CORS
        """
        pass