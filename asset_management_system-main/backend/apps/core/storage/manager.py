# document_management/storage/manager.py

from typing import Optional, BinaryIO, Dict, Any, Union
from io import BytesIO
from django.core.cache import cache
from django.core.files.uploadedfile import UploadedFile
from apps.core.storage.base import BaseStorageBackend, StorageMetadata
# from apps.core.storage.s3_backend import S3StorageBackend
from apps.core.storage.azure_backend import AzureBlobStorageBackend
from apps.core.storage.minio_backend import MinIOStorageBackend
# from apps.core.storage.ftp_backend import FTPStorageBackend, SFTPStorageBackend
from apps.multi_tenancy.models import ClientOrganization
import logging
import json

# S3StorageBackend, MinIOStorageBackend, FTPStorageBackend, SFTPStorageBackend are
# deliberately not imported here: none of them are registered in BACKENDS below
# (commented out pending implementation/testing), and each one drags in a heavy,
# otherwise-unused SDK (boto3/paramiko/etc.) into every Django process's startup
# import graph. Import the specific backend module lazily in _get_backend() if/when
# one of them is re-enabled.

logger = logging.getLogger(__name__)

class URLType:
    PUBLIC = 'public'
    SIGNED = 'signed'
    PROXY = 'proxy'

class StorageManager:
    """
    Unified Storage Manager
    Routes storage operations to appropriate backend based on tenant configuration
    """
    
    # Registry of available storage backends
    BACKENDS = {
        # 's3': S3StorageBackend,               # Before uncommenting, ensure S3Backend is implemented and Tested
        'azure': AzureBlobStorageBackend,
        'minio': MinIOStorageBackend,           # on-prem (S3-compatible)
        # 'ftp': FTPStorageBackend,             # Before uncommenting, ensure FTPBackend is implemented and Tested
        # 'sftp': SFTPStorageBackend,           # Before uncommenting, ensure SFTPBackend is implemented and Tested
    }
    
    def __init__(self, tenant_id: Optional[str] = None):
        """
        Initialize Storage Manager for a specific tenant
        
        Args:
            tenant_id: Tenant identifier (None for system-wide operations)
        """
        self.tenant_id = tenant_id
        self._backend: Optional[BaseStorageBackend] = None
    
    def _get_tenant_storage_config(self) -> Dict[str, Any]:
        """
        Get storage configuration for the tenant
        
        Returns:
            dict: Storage configuration including backend type and credentials
        """
        if not self.tenant_id:
            raise ValueError("Tenant ID is required for storage operations")
        client_org = ClientOrganization.objects.select_related('connection_configuration').get(id=self.tenant_id)  # Validate tenant exists

        # Imported lazily: apps.multi_tenancy.service pulls in the tenant
        # provisioning/Terraform/Key Vault stack (azure-identity, msal, ...), which
        # would otherwise be loaded into every Django process just because this
        # module is imported by apps.documents.models at app-startup time.
        from apps.multi_tenancy.service import ConnectionService

        config = ConnectionService.get_storage_connection_string(client_org.connection_configuration)    # type: ignore using related name
        
        if config is None:
            logger.error(f"No storage configuration found for tenant: {self.tenant_id}")
            raise ValueError(f"Storage not configured for tenant: {self.tenant_id}")
        
        config = json.loads(config) # Assuming config is stored as JSON string and it will be an dict
        
        return config
    
    def _get_default_storage_config(self, config) -> tuple[str, dict]:
        """
        Get default storage configuration for the particular tenant
        
        Returns:
            dict: Default storage configuration
        """
        # Example of config structure:
        # {
        #     "azure" : {
        #         "primary": True
        #     },
        #     "s3" : {                
        #     }
        # }

        # Iterate through config to find primary

        for backend_type, backend_config in config.items():
            if backend_config.get('primary', False):
                return (backend_type, backend_config)
            
        # Implement logic to fetch default storage config if needed
        raise NotImplementedError("Default storage configuration was not set. Please set a primary storage backend.")
    
    def _get_backend(self) -> BaseStorageBackend:
        """
        Get or create storage backend instance for the tenant
        
        Returns:
            BaseStorageBackend: Initialized storage backend
        """
        if self._backend is None:
            storage_config = self._get_tenant_storage_config()

            backend_type, backend_config = self._get_default_storage_config(storage_config)
            
            if backend_type not in self.BACKENDS:
                raise ValueError(f"Unknown storage backend: {backend_type}")
            
            backend_class = self.BACKENDS[backend_type]
            self._backend = backend_class(backend_config)
            
            logger.info(f"Initialized {backend_type} storage backend for tenant: {self.tenant_id}")
        
        return self._backend
    
    @property
    def backend(self) -> BaseStorageBackend:
        """Get the storage backend instance"""
        return self._get_backend()
    
    # Proxy all methods to the backend

    @staticmethod
    def _as_file_like(file_obj: Union[bytes, bytearray, BinaryIO]) -> BinaryIO:
        """Backends require a seekable stream; wrap raw bytes so every backend sees the same contract."""
        if isinstance(file_obj, (bytes, bytearray)):
            return BytesIO(file_obj)
        return file_obj

    def save(
        self,
        file_path: str,
        file_obj: Union[bytes, BinaryIO],
        metadata: Optional[Dict[str, str]] = None
    ) -> str:
        """Save a file to storage"""
        backend = self._get_backend()
        return backend.save(file_path, self._as_file_like(file_obj), metadata)
    
    def open(self, file_path: str) -> bytes:
        """Open and return a file object"""
        backend = self._get_backend()
        return backend.open(file_path)

    def download_to_file(self, file_path: str, destination_path: str) -> None:
        """Download a file from storage directly to a local path (memory-flat)"""
        backend = self._get_backend()
        backend.download_to_file(file_path, destination_path)

    def delete(self, file_path: str) -> bool:
        """Delete a file from storage"""
        backend = self._get_backend()
        return backend.delete(file_path)
    
    def exists(self, file_path: str) -> bool:
        """Check if file exists"""
        backend = self._get_backend()
        return backend.exists(file_path)
    
    def size(self, file_path: str) -> int:
        """Get file size in bytes"""
        backend = self._get_backend()
        return backend.size(file_path)
    
    def url(self, file_path: str, expire: Optional[int] = None) -> str:
        """Generate a URL to access the file"""
        backend = self._get_backend()
        return backend.url(file_path, expire)
    
    def get_metadata(self, file_path: str) -> StorageMetadata:
        """Get file metadata"""
        backend = self._get_backend()
        return backend.get_metadata(file_path)
    
    def list_files(
        self, 
        prefix: str = "", 
        limit: Optional[int] = None
    ) -> list:
        """List files in storage"""
        backend = self._get_backend()
        return backend.list_files(prefix, limit)
    
    def copy(self, source_path: str, dest_path: str) -> bool:
        """Copy file within storage"""
        backend = self._get_backend()
        return backend.copy(source_path, dest_path)
    
    def move(self, source_path: str, dest_path: str) -> bool:
        """Move file within storage"""
        backend = self._get_backend()
        return backend.move(source_path, dest_path)
    
    def save_version(
        self,
        file_path: str,
        file_obj: Union[bytes, BinaryIO],
        version_id: str
    ) -> str:
        """Save a versioned file"""
        backend = self._get_backend()
        return backend.save_version(file_path, self._as_file_like(file_obj), version_id)
    
    def get_version(self, file_path: str, version_id: str) -> bytes:
        """Get a specific version of a file"""
        backend = self._get_backend()
        return backend.get_version(file_path, version_id)
    
    @classmethod
    def get_available_backends(cls) -> list:
        """Get list of available storage backend types"""
        return list(cls.BACKENDS.keys())
    
    def get_url(
        self,
        file_path: str,
        url_type: str = URLType.SIGNED,
        expire_seconds: int = 3600,
        **kwargs
    ) -> str:
        """
        Get URL for accessing a file based on desired type
        
        Args:
            file_path: Path to file in storage
            url_type: Type of URL to generate (PUBLIC, SIGNED, or PROXY)
            expire_seconds: Expiration time for signed URLs
            **kwargs: Additional parameters for specific URL types
            
        Returns:
            str: URL to access the file
        """
        backend = self._get_backend()
        
        if url_type == URLType.PUBLIC:
            url = backend.get_public_url(file_path)
            if url is None:
                logger.warning(f"Public URL not available for {file_path}, falling back to signed URL")
                url = backend.get_signed_url(file_path, expire_seconds)
            return url
            
        elif url_type == URLType.SIGNED:
            return backend.get_signed_url(file_path, expire_seconds, **kwargs)
            
        elif url_type == URLType.PROXY:
            # Proxy URLs are handled at application level
            document_id = kwargs.get('document_id')
            if not document_id:
                raise ValueError("document_id required for proxy URLs")
            return backend.get_proxy_url(file_path, document_id)
        
        else:
            raise ValueError(f"Unknown URL type: {url_type}")
    
    def get_download_url(
        self,
        file_path: str,
        filename: str,
        expire_seconds: int = 3600
    ) -> str:
        """
        Get URL that forces file download with specific filename
        
        Args:
            file_path: Path to file in storage
            filename: Desired download filename
            expire_seconds: URL expiration
            
        Returns:
            str: Download URL
        """
        backend = self._get_backend()
        
        if hasattr(backend, 'get_download_signed_url'):
            return backend.get_download_signed_url(file_path, filename, expire_seconds)
        else:
            # Fallback for backends without specific download URL method
            return backend.get_signed_url(
                file_path,
                expire_seconds,
                response_content_disposition=f'attachment; filename="{filename}"'
            )
    
    def get_inline_url(
        self,
        file_path: str,
        expire_seconds: int = 3600
    ) -> str:
        """
        Get URL for inline viewing (browser display)
        
        Args:
            file_path: Path to file in storage
            expire_seconds: URL expiration
            
        Returns:
            str: Inline viewing URL
        """
        backend = self._get_backend()
        
        if hasattr(backend, 'get_inline_signed_url'):
            return backend.get_inline_signed_url(file_path, expire_seconds)
        else:
            # Fallback for backends without specific inline URL method
            return backend.get_signed_url(
                file_path,
                expire_seconds,
                response_content_disposition='inline'
            )
    
    def get_upload_url(
        self,
        file_path: str,
        expire_seconds: int = 3600,
        content_type: str = None,
        max_size: int = None
    ) -> Dict[str, Any]:
        """
        Get presigned URL for direct upload to storage (client-side)
        
        Args:
            file_path: Destination path for upload
            expire_seconds: URL expiration
            content_type: MIME type restriction
            max_size: Maximum file size in bytes
            
        Returns:
            dict: Upload URL and parameters
        """
        backend = self._get_backend()
        
        if hasattr(backend, 'get_signed_upload_url'):
            return backend.get_signed_upload_url(
                file_path,
                expire_seconds,
                content_type,
                max_size
            )
        else:
            raise NotImplementedError(
                f"Backend {backend.__class__.__name__} does not support direct upload URLs"
            )
    
    def make_public(self, file_path: str) -> bool:
        """Make a file publicly accessible"""
        backend = self._get_backend()
        return backend.make_public(file_path)
    
    def make_private(self, file_path: str) -> bool:
        """Make a file private"""
        backend = self._get_backend()
        return backend.make_private(file_path)
    
    def is_public(self, file_path: str) -> bool:
        """Check if a file is publicly accessible"""
        backend = self._get_backend()
        
        if hasattr(backend, 'is_public'):
            return backend.is_public(file_path)
        return False
    
    def get_django_compatible_fileobject(self, file_path: str) -> UploadedFile:
        """
        Get a Django-compatible file-like object for the given file path
        
        Args:
            file_path: Path to file in storage
            
        Returns:
            UploadedFile: Django-compatible file-like object
        """
        backend = self._get_backend()
        file_content = backend.open(file_path)
        return UploadedFile(file=BytesIO(file_content), name=file_path.split("/")[-1])


# Convenience function for easy access
def get_storage_manager(tenant_id: str) -> StorageManager:
    """
    Factory function to get a StorageManager instance for a tenant
    
    Args:
        tenant_id: Tenant identifier
        
    Returns:
        StorageManager: Configured storage manager
    """
    return StorageManager(tenant_id=tenant_id)