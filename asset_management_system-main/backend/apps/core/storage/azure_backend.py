# document_management/storage/azure_backend.py

from azure.storage.blob import BlobServiceClient, generate_blob_sas, BlobSasPermissions, PublicAccess
from azure.core.exceptions import ResourceNotFoundError
from datetime import datetime, timedelta
from .base import BaseStorageBackend, StorageMetadata, FilePathFormat
import logging
from apps.multi_tenancy.enums import AzureStorageConfig
from azure.storage.blob import CorsRule 

logger = logging.getLogger(__name__)

# Bounds per-request memory for blob downloads (open(), open_stream(),
# download_to_file()) - without this the SDK defaults to a 32 MiB initial
# fetch plus 4 MiB chunks, which is still bounded but not made explicit here.
AZURE_DOWNLOAD_CHUNK_SIZE = 4 * 1024 * 1024

class AzureBlobStorageBackend(BaseStorageBackend):
    """Azure Blob Storage Backend"""

    # Extend required config from base as required
    REQUIRED_CONFIG = ['account_name', 'primary_access_key', 'primary_container']

    def validate_config(self) -> None:
        """Validate Azure configuration"""
        missing = [k for k in self.REQUIRED_CONFIG if k not in self.initial_config]
        if missing:
            raise ValueError(f"Missing Azure config: {', '.join(missing)}")
    
    def __init__(self, config: dict):
        super().__init__(config)

        # Parse the config and get a config dataclass

        self.config = AzureStorageConfig(**config)

        # Initialize Azure Blob Service Client
        connection_string = self.config.primary_connection_string
        if not connection_string:
            raise ValueError("Azure Primary connection string is required in config")
        
        self.blob_service_client = BlobServiceClient.from_connection_string(
            connection_string,
            max_single_get_size=AZURE_DOWNLOAD_CHUNK_SIZE,
            max_chunk_get_size=AZURE_DOWNLOAD_CHUNK_SIZE,
        )
        
        self.container_name = self.config.primary_container
        self.base_path = ""        # Base path within container | self.config.base_path or "" 

        self.filepath_format = FilePathFormat.CALENDAR

        # Ensure container exists
        self._ensure_container_exists()
    
    def _ensure_container_exists(self) -> None:
        """Create container if it doesn't exist"""
        try:
            container_client = self.blob_service_client.get_container_client(
                self.container_name
            )
            container_client.get_container_properties()
        except ResourceNotFoundError:
            self.blob_service_client.create_container(self.container_name)
            logger.info(f"Created Azure container: {self.container_name}")
    
    def _full_path(self, file_path: str) -> str:
        """Get full blob name with base path"""
        if self.base_path:
            return f"{self.base_path}/{file_path.lstrip('/')}"
        return file_path.lstrip('/')
    
    def save(
        self, 
        file_path: str, 
        file_obj: bytes,
        metadata: dict = None
    ) -> str:
        """Save file to Azure Blob"""
        blob_name = self._full_path(file_path)
        
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )
            
            blob_client.upload_blob(
                file_obj,
                metadata=metadata,
                overwrite=True
            )
            
            logger.info(f"Uploaded file to Azure Blob: {blob_name}")
            return blob_name
        except Exception as e:
            logger.error(f"Azure Blob upload failed: {e}")
            raise
    
    def open(self, file_path: str) -> bytes:
        """Open file from Azure Blob"""
        blob_name = self._full_path(file_path)
        
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )
            
            return blob_client.download_blob().readall()
        except Exception as e:
            logger.error(f"Azure Blob download failed: {e}")
            raise

    def open_stream(self, file_path: str):
        """Memory-efficient streaming reader"""
        blob_name = self._full_path(file_path)

        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )

            return blob_client.download_blob()

        except Exception as e:
            logger.error(f"Azure Blob stream open failed: {e}")
            raise

    def download_to_file(self, file_path: str, destination_path: str) -> None:
        """Stream file from Azure Blob straight to a local path (memory-flat)."""
        blob_name = self._full_path(file_path)

        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )

            with open(destination_path, 'wb') as f:
                blob_client.download_blob().readinto(f)
        except Exception as e:
            logger.error(f"Azure Blob streamed download failed: {e}")
            raise

    def delete(self, file_path: str) -> bool:
        """Delete file from Azure Blob"""
        blob_name = self._full_path(file_path)
        
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )
            blob_client.delete_blob()
            logger.info(f"Deleted file from Azure Blob: {blob_name}")
            return True
        except Exception as e:
            logger.error(f"Azure Blob delete failed: {e}")
            return False
    
    def exists(self, file_path: str) -> bool:
        """Check if file exists in Azure Blob"""
        blob_name = self._full_path(file_path)
        
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )
            blob_client.get_blob_properties()
            return True
        except ResourceNotFoundError:
            return False
    
    def size(self, file_path: str) -> int:
        """Get file size from Azure Blob"""
        blob_name = self._full_path(file_path)
        
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )
            properties = blob_client.get_blob_properties()
            return properties.size
        except Exception as e:
            logger.error(f"Azure Blob size retrieval failed: {e}")
            raise
    
    def url(self, file_path: str, expire: int = 3600) -> str:
        """Generate SAS URL for Azure Blob"""
        blob_name = self._full_path(file_path)
        
        try:
            sas_token = generate_blob_sas(
                account_name=self.config.account_name,
                container_name=self.container_name,
                blob_name=blob_name,
                account_key=self.config.primary_access_key,
                permission=BlobSasPermissions(read=True),
                expiry=datetime.utcnow() + timedelta(seconds=expire)
            )
            
            url = (
                f"https://{self.config.account_name}.blob.core.windows.net/"
                f"{self.container_name}/{blob_name}?{sas_token}"
            )
            return url
        except Exception as e:
            logger.error(f"Azure Blob SAS URL generation failed: {e}")
            raise
    
    def get_metadata(self, file_path: str) -> StorageMetadata:
        """Get file metadata from Azure Blob"""
        blob_name = self._full_path(file_path)
        
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=blob_name
            )
            properties = blob_client.get_blob_properties()
            
            return StorageMetadata(
                file_path=file_path,
                size=properties.size,
                content_type=properties.content_settings.content_type,
                created_at=properties.creation_time,
                modified_at=properties.last_modified,
                etag=properties.etag.strip('"'),
                extra=properties.metadata or {}
            )
        except Exception as e:
            logger.error(f"Azure Blob metadata retrieval failed: {e}")
            raise
    
    def list_files(self, prefix: str = "", limit: int = None) -> list:
        """List files in Azure Blob container"""
        blob_prefix = self._full_path(prefix)
        
        try:
            container_client = self.blob_service_client.get_container_client(
                self.container_name
            )
            
            blobs = container_client.list_blobs(
                name_starts_with=blob_prefix
            )
            
            files = []
            for blob in blobs:
                # Remove base_path from returned names
                name = blob.name
                if self.base_path and name.startswith(self.base_path):
                    name = name[len(self.base_path):].lstrip('/')
                files.append(name)
                
                if limit and len(files) >= limit:
                    break
            
            return files
        except Exception as e:
            logger.error(f"Azure Blob list_files failed: {e}")
            raise
    
    def copy(self, source_path: str, dest_path: str) -> bool:
        """Copy file within Azure Blob"""
        source_name = self._full_path(source_path)
        dest_name = self._full_path(dest_path)
        
        try:
            source_blob = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=source_name
            )
            dest_blob = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=dest_name
            )
            
            dest_blob.start_copy_from_url(source_blob.url)
            logger.info(f"Copied Azure Blob: {source_name} -> {dest_name}")
            return True
        except Exception as e:
            logger.error(f"Azure Blob copy failed: {e}")
            return False
    
    def move(self, source_path: str, dest_path: str) -> bool:
        """Move file within Azure Blob (copy + delete)"""
        if self.copy(source_path, dest_path):
            return self.delete(source_path)
        return False
    
    def get_public_url(self, file_path: str) -> str:
        """
        Get permanent public URL for Azure Blob
        
        Note: Only works if container is public or blob is public
        """
        blob_name = self._full_path(file_path)
        
        # If CDN is configured, use CDN URL
        # if self.cdn_endpoint:
        #     return f"https://{self.cdn_endpoint}/{self.container_name}/{blob_name}"
        
        # Standard Azure Blob URL
        return (
            f"https://{self.config.account_name}.blob.core.windows.net/"
            f"{self.container_name}/{blob_name}"
        )
    
    def get_signed_url(
        self, 
        file_path: str, 
        expire_seconds: int = 3600,
        **kwargs
    ) -> str:
        """
        Generate SAS URL for Azure Blob
        
        Additional kwargs:
            content_disposition: Force download with specific filename
            content_type: Override content type
        """
        blob_name = self._full_path(file_path)
        
        # Generate SAS token
        sas_token = generate_blob_sas(
            account_name=self.config.account_name,
            container_name=self.container_name,
            blob_name=blob_name,
            account_key=self.config.primary_access_key,
            permission=BlobSasPermissions(read=True),
            expiry=datetime.utcnow() + timedelta(seconds=expire_seconds),
            content_disposition=kwargs.get('content_disposition'),
            content_type=kwargs.get('content_type')
        )
        
        url = (
            f"https://{self.config.account_name}.blob.core.windows.net/"
            f"{self.container_name}/{blob_name}?{sas_token}"
        )
        
        logger.info(f"Generated SAS URL for {blob_name}, expires in {expire_seconds}s")
        return url
    
    def get_signed_upload_url(
        self,
        file_path: str,
        expire_seconds: int = 3600,
        content_type: str = None
    ) -> str:
        """
        Generate SAS URL for uploading directly to Azure Blob
        """
        blob_name = self._full_path(file_path)
        
        # Generate SAS token with write permission
        sas_token = generate_blob_sas(
            account_name=self.config.account_name,
            container_name=self.container_name,
            blob_name=blob_name,
            account_key=self.config.primary_access_key,
            permission=BlobSasPermissions(write=True, create=True),
            expiry=datetime.utcnow() + timedelta(seconds=expire_seconds),
            content_type=content_type
        )
        
        url = (
            f"https://{self.config.account_name}.blob.core.windows.net/"
            f"{self.container_name}/{blob_name}?{sas_token}"
        )
        
        logger.info(f"Generated upload SAS URL for {blob_name}")
        return url
    
    def make_public(self, file_path: str) -> bool:
        """
        Make Azure Blob publicly accessible
        Note: Azure doesn't support per-blob public access like S3
        Instead, we set the container to public (if not already)
        """
        try:
            container_client = self.blob_service_client.get_container_client(
                self.container_name
            )
            
            # Set container public access to blob level
            container_client.set_container_access_policy(
                signed_identifiers={},
                public_access=PublicAccess.BLOB
            )
            
            logger.info(f"Set container {self.container_name} to public (blob level)")
            return True
            
        except Exception as e:
            logger.error(f"Failed to make container public: {e}")
            return False
    
    def make_private(self, file_path: str) -> bool:
        """
        Make Azure Blob private
        Note: This sets the entire container to private
        """
        try:
            container_client = self.blob_service_client.get_container_client(
                self.container_name
            )
            
            # Remove public access from container
            container_client.set_container_access_policy(
                signed_identifiers={},
                public_access=None
            )
            
            logger.info(f"Set container {self.container_name} to private")
            return True
            
        except Exception as e:
            logger.error(f"Failed to make container private: {e}")
            return False
    
    def is_public(self, file_path: str) -> bool:
        """
        Check if Azure Blob container is publicly accessible
        """
        try:
            container_client = self.blob_service_client.get_container_client(
                self.container_name
            )
            
            properties = container_client.get_container_properties()
            public_access = properties.get('public_access')
            
            return public_access is not None
            
        except Exception as e:
            logger.error(f"Failed to check container access: {e}")
            return False
    
    def get_download_signed_url(
        self,
        file_path: str,
        filename: str,
        expire_seconds: int = 3600
    ) -> str:
        """Generate SAS URL that forces download"""
        return self.get_signed_url(
            file_path,
            expire_seconds=expire_seconds,
            content_disposition=f'attachment; filename="{filename}"'
        )
    
    def get_inline_signed_url(
        self,
        file_path: str,
        expire_seconds: int = 3600
    ) -> str:
        """Generate SAS URL for inline viewing"""
        return self.get_signed_url(
            file_path,
            expire_seconds=expire_seconds,
            content_disposition='inline'
        )
    
    def setup_cors(self, allowed_origins: list, max_age_seconds: int = 3600) -> None:
        """Setup CORS rules for Azure Blob Storage"""
        try:
            cors_rule = CorsRule(
                allowed_origins=allowed_origins,
                allowed_methods=['GET', 'HEAD', 'OPTIONS'],
                allowed_headers=['*'],
                exposed_headers=['*'],
                #max_age_in_seconds=max_age_seconds
            )
            
            self.blob_service_client.set_service_properties(cors=[cors_rule])
            logger.info("Configured CORS for Azure Blob Storage")
        except Exception as e:
            logger.error(f"Failed to configure CORS: {e}")
            raise
