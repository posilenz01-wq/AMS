# document_management/storage/minio_backend.py

from minio import Minio
from minio.error import S3Error
from datetime import timedelta
from .base import BaseStorageBackend, StorageMetadata
import logging

logger = logging.getLogger(__name__)

def _normalize_endpoint(endpoint: str, secure_default: bool) -> tuple[str, bool]:
    """Strip any scheme prefix from a MinIO endpoint and infer the secure flag.

    The minio SDK's Minio() constructor prepends http:// or https:// (based on
    the `secure` arg) onto whatever endpoint string it's given. If the stored
    endpoint already includes a scheme (e.g. "http://minio:9000", as set from
    AWS_S3_ENDPOINT_URL for on-prem deployments), the result is a doubled-up
    URL like "http://http://minio:9000" that the SDK rejects with
    "path in endpoint is not allowed".
    """
    endpoint = (endpoint or "").strip()
    if endpoint.startswith("https://"):
        return endpoint[len("https://"):].rstrip("/"), True
    if endpoint.startswith("http://"):
        return endpoint[len("http://"):].rstrip("/"), False
    return endpoint.rstrip("/"), secure_default

MIN_PRESIGNED_EXPIRE_SECONDS = 1
MAX_PRESIGNED_EXPIRE_SECONDS = 7 * 24 * 60 * 60  # 604800s - SigV4 presigned URL ceiling enforced by the minio SDK

def _clamp_expire_seconds(expire_seconds: int) -> int:
    """MinIO's SDK hard-rejects expiries outside [1s, 7d] (SigV4 rule); clamp instead of failing callers that ask for longer-lived links."""
    clamped = max(MIN_PRESIGNED_EXPIRE_SECONDS, min(expire_seconds, MAX_PRESIGNED_EXPIRE_SECONDS))
    if clamped != expire_seconds:
        logger.warning(
            f"Requested presigned URL expiry {expire_seconds}s exceeds MinIO's supported range; clamped to {clamped}s"
        )
    return clamped

class MinIOStorageBackend(BaseStorageBackend):
    """MinIO Storage Backend (S3-compatible)"""

    REQUIRED_CONFIG = ['endpoint', 'access_key', 'secret_key', 'bucket_name']

    def validate_config(self) -> None:
        """Validate MinIO configuration"""
        missing = [k for k in self.REQUIRED_CONFIG if k not in self.initial_config]
        if missing:
            raise ValueError(f"Missing MinIO config: {', '.join(missing)}")

    def __init__(self, config: dict):
        super().__init__(config)

        endpoint, secure = _normalize_endpoint(config['endpoint'], config.get('secure', True))

        # Initialize MinIO client used for all direct server-side calls (this
        # runs inside the backend's own network, so it needs the
        # Docker/K8s-internal address).
        self.client = Minio(
            endpoint,
            access_key=config['access_key'],
            secret_key=config['secret_key'],
            secure=secure,
            region=config.get('region') or None,
        )

        # Separate client used ONLY to sign presigned/public URLs. Signing is a
        # local HMAC computation - no network call is made here - but the host
        # baked into the signature must be the one the browser will actually
        # connect to. Falls back to the internal endpoint when no distinct
        # public endpoint is configured (e.g. existing tenants provisioned
        # before this field existed).
        public_endpoint, public_secure = _normalize_endpoint(
            config.get('public_endpoint') or config['endpoint'],
            config.get('secure', True),
        )
        if public_endpoint == endpoint:
            self.public_client = self.client
        else:
            self.public_client = Minio(
                public_endpoint,
                access_key=config['access_key'],
                secret_key=config['secret_key'],
                secure=public_secure,
                region=config.get('region') or None,
            )

        self.bucket_name = config['bucket_name']
        self.base_path = config.get('base_path', '').strip('/')
        self.endpoint = endpoint
        self.secure = secure
        self.public_endpoint = public_endpoint
        self.public_secure = public_secure

        # Optional: Ensure bucket exists
        if config.get('auto_create_bucket', False):
            self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self) -> None:
        """Create bucket if it doesn't exist"""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Created MinIO bucket: {self.bucket_name}")
        except S3Error as e:
            logger.error(f"MinIO bucket creation failed: {e}")
            raise
    
    def _full_path(self, file_path: str) -> str:
        """Get full object name with base path"""
        if self.base_path:
            return f"{self.base_path}/{file_path.lstrip('/')}"
        return file_path.lstrip('/')
    
    def save(
        self, 
        file_path: str, 
        file_obj: bytes,
        metadata: dict = None
    ) -> str:
        """Save file to MinIO"""
        object_name = self._full_path(file_path)
        
        try:
            # Get file size
            file_obj.seek(0, 2)  # Seek to end
            file_size = file_obj.tell()
            file_obj.seek(0)  # Seek back to start
            
            self.client.put_object(
                self.bucket_name,
                object_name,
                file_obj,
                length=file_size,
                metadata=metadata
            )
            
            logger.info(f"Uploaded file to MinIO: {object_name}")
            return object_name
        except S3Error as e:
            logger.error(f"MinIO upload failed: {e}")
            raise
    
    def open(self, file_path: str) -> bytes:
        """Open file from MinIO"""
        object_name = self._full_path(file_path)
        response = None

        try:
            response = self.client.get_object(
                self.bucket_name,
                object_name
            )
            return response.read()
        except S3Error as e:
            logger.error(f"MinIO download failed: {e}")
            raise
        finally:
            if response is not None:
                response.close()
                response.release_conn()

    def open_stream(self, file_path: str):
        """Open file from MinIO as a stream (same underlying response as open())"""
        object_name = self._full_path(file_path)

        try:
            return self.client.get_object(
                self.bucket_name,
                object_name
            )
        except S3Error as e:
            logger.error(f"MinIO stream open failed: {e}")
            raise

    def download_to_file(self, file_path: str, destination_path: str) -> None:
        """Stream file from MinIO straight to a local path (memory-flat)."""
        object_name = self._full_path(file_path)

        try:
            self.client.fget_object(self.bucket_name, object_name, destination_path)
        except S3Error as e:
            logger.error(f"MinIO streamed download failed: {e}")
            raise

    def delete(self, file_path: str) -> bool:
        """Delete file from MinIO"""
        object_name = self._full_path(file_path)
        
        try:
            self.client.remove_object(
                self.bucket_name,
                object_name
            )
            logger.info(f"Deleted file from MinIO: {object_name}")
            return True
        except S3Error as e:
            logger.error(f"MinIO delete failed: {e}")
            return False
    
    def exists(self, file_path: str) -> bool:
        """Check if file exists in MinIO"""
        object_name = self._full_path(file_path)
        
        try:
            self.client.stat_object(self.bucket_name, object_name)
            return True
        except S3Error:
            return False
    
    def size(self, file_path: str) -> int:
        """Get file size from MinIO"""
        object_name = self._full_path(file_path)
        
        try:
            stat = self.client.stat_object(self.bucket_name, object_name)
            return stat.size
        except S3Error as e:
            logger.error(f"MinIO stat failed: {e}")
            raise
    
    def url(self, file_path: str, expire: int = 3600) -> str:
        """Generate presigned URL for MinIO object"""
        object_name = self._full_path(file_path)

        try:
            url = self.public_client.presigned_get_object(
                self.bucket_name,
                object_name,
                expires=timedelta(seconds=_clamp_expire_seconds(expire))
            )
            return url
        except S3Error as e:
            logger.error(f"MinIO presigned URL generation failed: {e}")
            raise
    
    def get_metadata(self, file_path: str) -> StorageMetadata:
        """Get file metadata from MinIO"""
        object_name = self._full_path(file_path)
        
        try:
            stat = self.client.stat_object(self.bucket_name, object_name)
            
            return StorageMetadata(
                file_path=file_path,
                size=stat.size,
                content_type=stat.content_type,
                created_at=stat.last_modified,
                modified_at=stat.last_modified,
                etag=stat.etag.strip('"'),
                extra=stat.metadata or {}
            )
        except S3Error as e:
            logger.error(f"MinIO metadata retrieval failed: {e}")
            raise
    
    def list_files(self, prefix: str = "", limit: int = None) -> list:
        """List files in MinIO bucket"""
        object_prefix = self._full_path(prefix)
        
        try:
            objects = self.client.list_objects(
                self.bucket_name,
                prefix=object_prefix,
                recursive=True
            )
            
            files = []
            for obj in objects:
                # Remove base_path from returned names
                name = obj.object_name
                if self.base_path and name.startswith(self.base_path):
                    name = name[len(self.base_path):].lstrip('/')
                files.append(name)
                
                if limit and len(files) >= limit:
                    break
            
            return files
        except S3Error as e:
            logger.error(f"MinIO list_files failed: {e}")
            raise
    
    def copy(self, source_path: str, dest_path: str) -> bool:
        """Copy file within MinIO"""
        source_name = self._full_path(source_path)
        dest_name = self._full_path(dest_path)
        
        try:
            from minio.commonconfig import CopySource
            self.client.copy_object(
                self.bucket_name,
                dest_name,
                CopySource(self.bucket_name, source_name)
            )
            logger.info(f"Copied MinIO object: {source_name} -> {dest_name}")
            return True
        except S3Error as e:
            logger.error(f"MinIO copy failed: {e}")
            return False
    
    def move(self, source_path: str, dest_path: str) -> bool:
        """Move file within MinIO (copy + delete)"""
        if self.copy(source_path, dest_path):
            return self.delete(source_path)
        return False
    
    def get_public_url(self, file_path: str) -> str| None:
        """
        Get permanent public URL for MinIO object
        Only works if bucket policy allows public read
        """
        object_name = self._full_path(file_path)
        protocol = 'https' if self.public_secure else 'http'

        return f"{protocol}://{self.public_endpoint}/{self.bucket_name}/{object_name}"
    
    def get_signed_url(
        self, 
        file_path: str, 
        expire_seconds: int = 3600,
        **kwargs
    ) -> str:
        """
        Generate presigned URL for MinIO object

        Additional kwargs:
            response_headers: Dict of response headers
            internal: If True, sign against the internal (cluster-local)
                      endpoint instead of the public one. Only for URLs the
                      backend itself will fetch server-side — never hand an
                      internal-signed URL to the browser, it won't resolve.
        """
        object_name = self._full_path(file_path)
        client = self.client if kwargs.get('internal') else self.public_client

        try:
            url = client.presigned_get_object(
                self.bucket_name,
                object_name,
                expires=timedelta(seconds=_clamp_expire_seconds(expire_seconds)),
                response_headers=kwargs.get('response_headers')
            )

            logger.info(f"Generated signed URL for {object_name}, expires in {expire_seconds}s")
            return url
            
        except S3Error as e:
            logger.error(f"Failed to generate signed URL: {e}")
            raise
    
    def get_signed_upload_url(
        self,
        file_path: str,
        expire_seconds: int = 3600
    ) -> str:
        """Generate presigned URL for uploading to MinIO"""
        object_name = self._full_path(file_path)
        
        try:
            url = self.public_client.presigned_put_object(
                self.bucket_name,
                object_name,
                expires=timedelta(seconds=_clamp_expire_seconds(expire_seconds))
            )

            logger.info(f"Generated upload URL for {object_name}")
            return url
            
        except S3Error as e:
            logger.error(f"Failed to generate upload URL: {e}")
            raise
    
    def make_public(self, file_path: str) -> bool:
        """
        Make MinIO object publicly accessible
        Sets bucket policy to allow public read
        """
        from minio.commonconfig import ENABLED
        from minio.policy import Policy
        
        try:
            # Create policy that allows public read access
            policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": "*"},
                        "Action": ["s3:GetObject"],
                        "Resource": [f"arn:aws:s3:::{self.bucket_name}/*"]
                    }
                ]
            }
            
            import json
            self.client.set_bucket_policy(self.bucket_name, json.dumps(policy))
            
            logger.info(f"Made MinIO bucket {self.bucket_name} public")
            return True
            
        except S3Error as e:
            logger.error(f"Failed to make bucket public: {e}")
            return False
    
    def make_private(self, file_path: str) -> bool:
        """
        Make MinIO object private
        Removes bucket policy for public access
        """
        try:
            self.client.delete_bucket_policy(self.bucket_name)
            logger.info(f"Made MinIO bucket {self.bucket_name} private")
            return True
            
        except S3Error as e:
            logger.error(f"Failed to make bucket private: {e}")
            return False
    
    def is_public(self, file_path: str) -> bool:
        """Check if MinIO bucket has public access policy"""
        try:
            policy = self.client.get_bucket_policy(self.bucket_name)
            return policy is not None and len(policy) > 0
        except:
            return False
    
    def get_download_signed_url(
        self,
        file_path: str,
        filename: str,
        expire_seconds: int = 3600
    ) -> str:
        """Generate signed URL that forces download"""
        response_headers = {
            'response-content-disposition': f'attachment; filename="{filename}"'
        }
        
        return self.get_signed_url(
            file_path,
            expire_seconds=expire_seconds,
            response_headers=response_headers
        )
    
    def get_inline_signed_url(
        self,
        file_path: str,
        expire_seconds: int = 3600
    ) -> str:
        """Generate signed URL for inline viewing

        Signed against the internal endpoint: the caller (documents
        views.py's `inline` action) fetches this URL itself server-side and
        streams the bytes to the browser, so the browser never sees this URL
        and it never needs to resolve outside the cluster.
        """
        response_headers = {
            'response-content-disposition': 'inline'
        }

        return self.get_signed_url(
            file_path,
            expire_seconds=expire_seconds,
            response_headers=response_headers,
            internal=True
        )

    def setup_cors(self, allowed_origins: list) -> None:
        """
        MinIO does not expose a per-bucket CORS API through the S3 protocol.
        CORS is configured server-wide via `mc admin config set <alias> api
        cors_allow_origin=<origins>`, not per bucket like Azure/S3 buckets.
        """
        raise NotImplementedError(
            "MinIO CORS is configured server-wide via "
            "'mc admin config set <alias> api cors_allow_origin=...', "
            "not per-bucket through the S3 API."
        )

