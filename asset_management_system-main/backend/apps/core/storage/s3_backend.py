# document_management/storage/s3_backend.py

import boto3
from botocore.exceptions import ClientError
from django.utils import timezone
from .base import BaseStorageBackend, StorageMetadata
import logging
from typing import BinaryIO, Optional, Dict, Any

logger = logging.getLogger(__name__)

class S3StorageBackend(BaseStorageBackend):
    """AWS S3 Storage Backend"""
    
    REQUIRED_CONFIG = ['bucket_name', 'region_name', 'access_key', 'secret_key']
    
    def validate_config(self) -> None:
        """Validate S3 configuration"""
        missing = [k for k in self.REQUIRED_CONFIG if k not in self.config]
        if missing:
            raise ValueError(f"Missing S3 config: {', '.join(missing)}")
    
    def __init__(self, config: dict):
        super().__init__(config)
        
        # Initialize S3 client
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=config['access_key'],
            aws_secret_access_key=config['secret_key'],
            region_name=config['region_name']
        )
        
        self.bucket_name = config['bucket_name']
        self.base_path = config.get('base_path', '').strip('/')
        
        # Optional: Ensure bucket exists
        if config.get('auto_create_bucket', False):
            self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self) -> None:
        """Create bucket if it doesn't exist"""
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                self.s3_client.create_bucket(
                    Bucket=self.bucket_name,
                    CreateBucketConfiguration={
                        'LocationConstraint': self.config['region_name']
                    }
                )
                logger.info(f"Created S3 bucket: {self.bucket_name}")
    
    def _full_path(self, file_path: str) -> str:
        """Get full S3 key with base path"""
        if self.base_path:
            return f"{self.base_path}/{file_path.lstrip('/')}"
        return file_path.lstrip('/')
    
    def save(
        self, 
        file_path: str, 
        file_obj: bytes,
        metadata: dict = None
    ) -> str:
        """Save file to S3"""
        s3_key = self._full_path(file_path)
        
        extra_args = {}
        if metadata:
            extra_args['Metadata'] = metadata
        
        # Optional: Set server-side encryption
        if self.config.get('encrypt', True):
            extra_args['ServerSideEncryption'] = 'AES256'
        
        try:
            self.s3_client.upload_fileobj(
                file_obj,
                self.bucket_name,
                s3_key,
                ExtraArgs=extra_args
            )
            logger.info(f"Uploaded file to S3: {s3_key}")
            return s3_key
        except ClientError as e:
            logger.error(f"S3 upload failed: {e}")
            raise
    
    def open(self, file_path: str) -> bytes:
        """Open file from S3"""
        s3_key = self._full_path(file_path)
        
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return response['Body']
        except ClientError as e:
            logger.error(f"S3 download failed: {e}")
            raise
    
    def delete(self, file_path: str) -> bool:
        """Delete file from S3"""
        s3_key = self._full_path(file_path)
        
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            logger.info(f"Deleted file from S3: {s3_key}")
            return True
        except ClientError as e:
            logger.error(f"S3 delete failed: {e}")
            return False
    
    def exists(self, file_path: str) -> bool:
        """Check if file exists in S3"""
        s3_key = self._full_path(file_path)
        
        try:
            self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return True
        except ClientError:
            return False
    
    def size(self, file_path: str) -> int:
        """Get file size from S3"""
        s3_key = self._full_path(file_path)
        
        try:
            response = self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return response['ContentLength']
        except ClientError as e:
            logger.error(f"S3 head_object failed: {e}")
            raise
    
    def url(self, file_path: str, expire: int = 3600) -> str:
        """Generate presigned URL for S3 object"""
        s3_key = self._full_path(file_path)
        
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': s3_key
                },
                ExpiresIn=expire
            )
            return url
        except ClientError as e:
            logger.error(f"S3 presigned URL generation failed: {e}")
            raise
    
    def get_metadata(self, file_path: str) -> StorageMetadata:
        """Get file metadata from S3"""
        s3_key = self._full_path(file_path)
        
        try:
            response = self.s3_client.head_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            return StorageMetadata(
                file_path=file_path,
                size=response['ContentLength'],
                content_type=response.get('ContentType', 'application/octet-stream'),
                created_at=response['LastModified'],
                modified_at=response['LastModified'],
                etag=response.get('ETag', '').strip('"'),
                extra=response.get('Metadata', {})
            )
        except ClientError as e:
            logger.error(f"S3 metadata retrieval failed: {e}")
            raise
    
    def list_files(self, prefix: str = "", limit: int = None) -> list:
        """List files in S3 bucket"""
        s3_prefix = self._full_path(prefix)
        
        try:
            paginator = self.s3_client.get_paginator('list_objects_v2')
            
            page_iterator = paginator.paginate(
                Bucket=self.bucket_name,
                Prefix=s3_prefix,
                PaginationConfig={'MaxItems': limit} if limit else {}
            )
            
            files = []
            for page in page_iterator:
                if 'Contents' in page:
                    for obj in page['Contents']:
                        # Remove base_path from returned keys
                        key = obj['Key']
                        if self.base_path and key.startswith(self.base_path):
                            key = key[len(self.base_path):].lstrip('/')
                        files.append(key)
            
            return files
        except ClientError as e:
            logger.error(f"S3 list_files failed: {e}")
            raise
    
    def copy(self, source_path: str, dest_path: str) -> bool:
        """Copy file within S3"""
        source_key = self._full_path(source_path)
        dest_key = self._full_path(dest_path)
        
        try:
            self.s3_client.copy_object(
                Bucket=self.bucket_name,
                CopySource={'Bucket': self.bucket_name, 'Key': source_key},
                Key=dest_key
            )
            logger.info(f"Copied S3 file: {source_key} -> {dest_key}")
            return True
        except ClientError as e:
            logger.error(f"S3 copy failed: {e}")
            return False
    
    def move(self, source_path: str, dest_path: str) -> bool:
        """Move file within S3 (copy + delete)"""
        if self.copy(source_path, dest_path):
            return self.delete(source_path)
        return False

    
    def get_public_url(self, file_path: str) -> Optional[str]:
        """
        Get permanent public URL for S3 object
        
        Note: This only works if:
        1. Bucket has public read policy OR
        2. Object has public ACL OR
        3. CloudFront distribution is configured
        """
        s3_key = self._full_path(file_path)
        
        # If CloudFront is configured, use CDN URL
        if self.cloudfront_domain:
            return f"https://{self.cloudfront_domain}/{s3_key}"
        
        # Standard S3 public URL format
        # Note: This URL only works if object is publicly accessible
        region = self.config['region_name']
        
        # Special case for us-east-1
        if region == 'us-east-1':
            return f"https://{self.bucket_name}.s3.amazonaws.com/{s3_key}"
        else:
            return f"https://{self.bucket_name}.s3.{region}.amazonaws.com/{s3_key}"
    
    def get_signed_url(
        self, 
        file_path: str, 
        expire_seconds: int = 3600,
        **kwargs
    ) -> str:
        """
        Generate presigned URL for S3 object
        
        Additional kwargs:
            response_content_disposition: Force download with specific filename
            response_content_type: Override content type
            version_id: Specific version of the object
        """
        s3_key = self._full_path(file_path)
        
        params = {
            'Bucket': self.bucket_name,
            'Key': s3_key
        }
        
        # Add optional parameters
        if 'response_content_disposition' in kwargs:
            params['ResponseContentDisposition'] = kwargs['response_content_disposition']
        
        if 'response_content_type' in kwargs:
            params['ResponseContentType'] = kwargs['response_content_type']
        
        if 'version_id' in kwargs:
            params['VersionId'] = kwargs['version_id']
        
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params=params,
                ExpiresIn=expire_seconds
            )
            
            logger.info(f"Generated signed URL for {s3_key}, expires in {expire_seconds}s")
            return url
            
        except ClientError as e:
            logger.error(f"Failed to generate signed URL: {e}")
            raise
    
    def get_signed_upload_url(
        self,
        file_path: str,
        expire_seconds: int = 3600,
        content_type: str = None,
        max_size: int = None
    ) -> Dict[str, Any]:
        """
        Generate presigned URL for uploading directly to S3
        Useful for client-side uploads without going through Django
        
        Args:
            file_path: Destination path for upload
            expire_seconds: URL expiration
            content_type: MIME type restriction
            max_size: Maximum file size in bytes
            
        Returns:
            dict: URL and fields for POST upload
        """
        s3_key = self._full_path(file_path)
        
        conditions = []
        fields = {}
        
        if content_type:
            conditions.append({"Content-Type": content_type})
            fields['Content-Type'] = content_type
        
        if max_size:
            conditions.append(["content-length-range", 0, max_size])
        
        try:
            response = self.s3_client.generate_presigned_post(
                Bucket=self.bucket_name,
                Key=s3_key,
                Fields=fields,
                Conditions=conditions,
                ExpiresIn=expire_seconds
            )
            
            logger.info(f"Generated upload URL for {s3_key}")
            return response
            
        except ClientError as e:
            logger.error(f"Failed to generate upload URL: {e}")
            raise
    
    def make_public(self, file_path: str) -> bool:
        """
        Make S3 object publicly accessible
        Sets ACL to public-read
        """
        s3_key = self._full_path(file_path)
        
        try:
            self.s3_client.put_object_acl(
                Bucket=self.bucket_name,
                Key=s3_key,
                ACL='public-read'
            )
            logger.info(f"Made S3 object public: {s3_key}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to make object public: {e}")
            return False
    
    def make_private(self, file_path: str) -> bool:
        """
        Make S3 object private
        Sets ACL to private
        """
        s3_key = self._full_path(file_path)
        
        try:
            self.s3_client.put_object_acl(
                Bucket=self.bucket_name,
                Key=s3_key,
                ACL='private'
            )
            logger.info(f"Made S3 object private: {s3_key}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to make object private: {e}")
            return False
    
    def is_public(self, file_path: str) -> bool:
        """
        Check if an S3 object is publicly accessible
        """
        s3_key = self._full_path(file_path)
        
        try:
            acl = self.s3_client.get_object_acl(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            # Check if any grant gives public read access
            for grant in acl.get('Grants', []):
                grantee = grant.get('Grantee', {})
                permission = grant.get('Permission')
                
                if (grantee.get('Type') == 'Group' and 
                    'AllUsers' in grantee.get('URI', '') and
                    permission in ['READ', 'FULL_CONTROL']):
                    return True
            
            return False
            
        except ClientError as e:
            logger.error(f"Failed to check object ACL: {e}")
            return False
    
    def get_download_signed_url(
        self,
        file_path: str,
        filename: str,
        expire_seconds: int = 3600
    ) -> str:
        """
        Generate signed URL that forces download with specific filename
        
        Args:
            file_path: Path to file in storage
            filename: Filename to use for download
            expire_seconds: URL expiration
            
        Returns:
            str: Signed URL
        """
        return self.get_signed_url(
            file_path,
            expire_seconds=expire_seconds,
            response_content_disposition=f'attachment; filename="{filename}"'
        )
    
    def get_inline_signed_url(
        self,
        file_path: str,
        expire_seconds: int = 3600
    ) -> str:
        """
        Generate signed URL for inline viewing (browser display)
        
        Args:
            file_path: Path to file in storage
            expire_seconds: URL expiration
            
        Returns:
            str: Signed URL
        """
        return self.get_signed_url(
            file_path,
            expire_seconds=expire_seconds,
            response_content_disposition='inline'
        )