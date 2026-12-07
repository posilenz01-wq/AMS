# document_management/storage/ftp_backend.py

import paramiko
from ftplib import FTP, FTP_TLS
from io import BytesIO
from datetime import datetime
from .base import BaseStorageBackend, StorageMetadata
import logging
import os

logger = logging.getLogger(__name__)

class FTPStorageBackend(BaseStorageBackend):
    """FTP Storage Backend"""
    
    REQUIRED_CONFIG = ['host', 'username', 'password']
    
    def validate_config(self) -> None:
        """Validate FTP configuration"""
        missing = [k for k in self.REQUIRED_CONFIG if k not in self.config]
        if missing:
            raise ValueError(f"Missing FTP config: {', '.join(missing)}")
    
    def __init__(self, config: dict):
        super().__init__(config)
        
        self.host = config['host']
        self.port = config.get('port', 21)
        self.username = config['username']
        self.password = config['password']
        self.use_tls = config.get('use_tls', False)
        self.base_path = config.get('base_path', '/').rstrip('/')
        
        self.connection = None
    
    def _connect(self):
        """Establish FTP connection"""
        if self.connection is None:
            try:
                if self.use_tls:
                    self.connection = FTP_TLS()
                else:
                    self.connection = FTP()
                
                self.connection.connect(self.host, self.port)
                self.connection.login(self.username, self.password)
                
                if self.use_tls:
                    self.connection.prot_p()
                
                logger.info(f"Connected to FTP server: {self.host}")
            except Exception as e:
                logger.error(f"FTP connection failed: {e}")
                raise
    
    def _disconnect(self):
        """Close FTP connection"""
        if self.connection:
            try:
                self.connection.quit()
            except:
                self.connection.close()
            self.connection = None
    
    def _full_path(self, file_path: str) -> str:
        """Get full FTP path with base path"""
        return os.path.join(self.base_path, file_path.lstrip('/'))
    
    def _ensure_directory(self, path: str):
        """Ensure directory exists on FTP server"""
        self._connect()
        
        parts = path.split('/')
        current_path = ''
        
        for part in parts[:-1]:  # Exclude filename
            if not part:
                continue
            
            current_path += '/' + part
            try:
                self.connection.cwd(current_path)
            except:
                try:
                    self.connection.mkd(current_path)
                    logger.info(f"Created FTP directory: {current_path}")
                except Exception as e:
                    logger.warning(f"Could not create directory {current_path}: {e}")
    
    def save(
        self, 
        file_path: str, 
        file_obj: bytes,
        metadata: dict = None
    ) -> str:
        """Save file to FTP server"""
        ftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            self._ensure_directory(ftp_path)
            
            # Reset file pointer
            file_obj.seek(0)
            
            self.connection.storbinary(f'STOR {ftp_path}', file_obj)
            logger.info(f"Uploaded file to FTP: {ftp_path}")
            
            return ftp_path
        except Exception as e:
            logger.error(f"FTP upload failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def open(self, file_path: str) -> bytes:
        """Open file from FTP server"""
        ftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            
            bio = BytesIO()
            self.connection.retrbinary(f'RETR {ftp_path}', bio.write)
            bio.seek(0)
            
            return bio
        except Exception as e:
            logger.error(f"FTP download failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def delete(self, file_path: str) -> bool:
        """Delete file from FTP server"""
        ftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            self.connection.delete(ftp_path)
            logger.info(f"Deleted file from FTP: {ftp_path}")
            return True
        except Exception as e:
            logger.error(f"FTP delete failed: {e}")
            return False
        finally:
            self._disconnect()
    
    def exists(self, file_path: str) -> bool:
        """Check if file exists on FTP server"""
        ftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            # Try to get file size (will fail if doesn't exist)
            self.connection.size(ftp_path)
            return True
        except:
            return False
        finally:
            self._disconnect()
    
    def size(self, file_path: str) -> int:
        """Get file size from FTP server"""
        ftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            size = self.connection.size(ftp_path)
            return size if size else 0
        except Exception as e:
            logger.error(f"FTP size retrieval failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def url(self, file_path: str, expire: int = None) -> str:
        """Generate URL for FTP file (not really accessible via HTTP)"""
        ftp_path = self._full_path(file_path)
        # FTP doesn't support HTTP URLs, return FTP URL
        return f"ftp://{self.host}{ftp_path}"
    
    def get_metadata(self, file_path: str) -> StorageMetadata:
        """Get file metadata from FTP server"""
        ftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            
            size = self.connection.size(ftp_path)
            mod_time = self.connection.voidcmd(f"MDTM {ftp_path}")
            
            # Parse MDTM response (format: 213 YYYYMMDDhhmmss)
            timestamp_str = mod_time.split()[1]
            modified_at = datetime.strptime(timestamp_str, '%Y%m%d%H%M%S')
            
            return StorageMetadata(
                file_path=file_path,
                size=size or 0,
                content_type='application/octet-stream',
                created_at=modified_at,
                modified_at=modified_at,
                etag=None,
                extra={}
            )
        except Exception as e:
            logger.error(f"FTP metadata retrieval failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def list_files(self, prefix: str = "", limit: int = None) -> list:
        """List files on FTP server"""
        ftp_prefix = self._full_path(prefix)
        
        try:
            self._connect()
            
            files = []
            self.connection.cwd(ftp_prefix if ftp_prefix else '/')
            
            file_list = []
            self.connection.retrlines('LIST', file_list.append)
            
            for line in file_list:
                # Parse FTP LIST output (Unix-style)
                parts = line.split()
                if len(parts) >= 9 and not parts[0].startswith('d'):
                    filename = ' '.join(parts[8:])
                    files.append(filename)
                    
                    if limit and len(files) >= limit:
                        break
            
            return files
        except Exception as e:
            logger.error(f"FTP list_files failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def copy(self, source_path: str, dest_path: str) -> bool:
        """Copy file on FTP server (download + upload)"""
        try:
            # FTP doesn't have native copy, so download and re-upload
            file_obj = self.open(source_path)
            self.save(dest_path, file_obj)
            return True
        except Exception as e:
            logger.error(f"FTP copy failed: {e}")
            return False
    
    def move(self, source_path: str, dest_path: str) -> bool:
        """Move file on FTP server"""
        source_ftp_path = self._full_path(source_path)
        dest_ftp_path = self._full_path(dest_path)
        
        try:
            self._connect()
            self.connection.rename(source_ftp_path, dest_ftp_path)
            logger.info(f"Moved FTP file: {source_ftp_path} -> {dest_ftp_path}")
            return True
        except Exception as e:
            logger.error(f"FTP move failed: {e}")
            return False
        finally:
            self._disconnect()


class SFTPStorageBackend(BaseStorageBackend):
    """SFTP Storage Backend (SSH File Transfer Protocol)"""
    
    REQUIRED_CONFIG = ['host', 'username']
    
    def validate_config(self) -> None:
        """Validate SFTP configuration"""
        missing = [k for k in self.REQUIRED_CONFIG if k not in self.config]
        if missing:
            raise ValueError(f"Missing SFTP config: {', '.join(missing)}")
        
        # Either password or key_file must be provided
        if 'password' not in self.config and 'key_file' not in self.config:
            raise ValueError("Either 'password' or 'key_file' must be provided for SFTP")
    
    def __init__(self, config: dict):
        super().__init__(config)
        
        self.host = config['host']
        self.port = config.get('port', 22)
        self.username = config['username']
        self.password = config.get('password')
        self.key_file = config.get('key_file')
        self.base_path = config.get('base_path', '/').rstrip('/')
        
        self.ssh_client = None
        self.sftp_client = None
    
    def _connect(self):
        """Establish SFTP connection"""
        if self.sftp_client is None:
            try:
                self.ssh_client = paramiko.SSHClient()
                self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                
                connect_kwargs = {
                    'hostname': self.host,
                    'port': self.port,
                    'username': self.username
                }
                
                if self.key_file:
                    connect_kwargs['key_filename'] = self.key_file
                elif self.password:
                    connect_kwargs['password'] = self.password
                
                self.ssh_client.connect(**connect_kwargs)
                self.sftp_client = self.ssh_client.open_sftp()
                
                logger.info(f"Connected to SFTP server: {self.host}")
            except Exception as e:
                logger.error(f"SFTP connection failed: {e}")
                raise
    
    def _disconnect(self):
        """Close SFTP connection"""
        if self.sftp_client:
            self.sftp_client.close()
            self.sftp_client = None
        
        if self.ssh_client:
            self.ssh_client.close()
            self.ssh_client = None
    
    def _full_path(self, file_path: str) -> str:
        """Get full SFTP path with base path"""
        return os.path.join(self.base_path, file_path.lstrip('/'))
    
    def _ensure_directory(self, path: str):
        """Ensure directory exists on SFTP server"""
        self._connect()
        
        parts = path.split('/')
        current_path = ''
        
        for part in parts[:-1]:  # Exclude filename
            if not part:
                continue
            
            current_path += '/' + part
            try:
                self.sftp_client.stat(current_path)
            except FileNotFoundError:
                try:
                    self.sftp_client.mkdir(current_path)
                    logger.info(f"Created SFTP directory: {current_path}")
                except Exception as e:
                    logger.warning(f"Could not create directory {current_path}: {e}")
    
    def save(
        self, 
        file_path: str, 
        file_obj: bytes,
        metadata: dict = None
    ) -> str:
        """Save file to SFTP server"""
        sftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            self._ensure_directory(sftp_path)
            
            # Reset file pointer
            file_obj.seek(0)
            
            self.sftp_client.putfo(file_obj, sftp_path)
            logger.info(f"Uploaded file to SFTP: {sftp_path}")
            
            return sftp_path
        except Exception as e:
            logger.error(f"SFTP upload failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def open(self, file_path: str) -> bytes:
        """Open file from SFTP server"""
        sftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            
            bio = BytesIO()
            self.sftp_client.getfo(sftp_path, bio)
            bio.seek(0)
            
            return bio
        except Exception as e:
            logger.error(f"SFTP download failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def delete(self, file_path: str) -> bool:
        """Delete file from SFTP server"""
        sftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            self.sftp_client.remove(sftp_path)
            logger.info(f"Deleted file from SFTP: {sftp_path}")
            return True
        except Exception as e:
            logger.error(f"SFTP delete failed: {e}")
            return False
        finally:
            self._disconnect()
    
    def exists(self, file_path: str) -> bool:
        """Check if file exists on SFTP server"""
        sftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            self.sftp_client.stat(sftp_path)
            return True
        except FileNotFoundError:
            return False
        finally:
            self._disconnect()
    
    def size(self, file_path: str) -> int:
        """Get file size from SFTP server"""
        sftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            stat = self.sftp_client.stat(sftp_path)
            return stat.st_size
        except Exception as e:
            logger.error(f"SFTP size retrieval failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def url(self, file_path: str, expire: int = None) -> str:
        """Generate URL for SFTP file"""
        sftp_path = self._full_path(file_path)
        return f"sftp://{self.host}{sftp_path}"
    
    def get_metadata(self, file_path: str) -> StorageMetadata:
        """Get file metadata from SFTP server"""
        sftp_path = self._full_path(file_path)
        
        try:
            self._connect()
            
            stat = self.sftp_client.stat(sftp_path)
            
            return StorageMetadata(
                file_path=file_path,
                size=stat.st_size,
                content_type='application/octet-stream',
                created_at=datetime.fromtimestamp(stat.st_mtime),
                modified_at=datetime.fromtimestamp(stat.st_mtime),
                etag=None,
                extra={}
            )
        except Exception as e:
            logger.error(f"SFTP metadata retrieval failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def list_files(self, prefix: str = "", limit: int = None) -> list:
        """List files on SFTP server"""
        sftp_prefix = self._full_path(prefix)
        
        try:
            self._connect()
            
            files = []
            
            def recursive_list(path, files_list, current_limit):
                if current_limit is not None and len(files_list) >= current_limit:
                    return
                
                try:
                    for entry in self.sftp_client.listdir_attr(path):
                        full_path = os.path.join(path, entry.filename)
                        
                        if stat.S_ISDIR(entry.st_mode):
                            recursive_list(full_path, files_list, current_limit)
                        else:
                            # Remove base_path from returned paths
                            relative_path = full_path
                            if self.base_path and relative_path.startswith(self.base_path):
                                relative_path = relative_path[len(self.base_path):].lstrip('/')
                            
                            files_list.append(relative_path)
                            
                            if current_limit and len(files_list) >= current_limit:
                                return
                except Exception as e:
                    logger.warning(f"Could not list directory {path}: {e}")
            
            recursive_list(sftp_prefix if sftp_prefix else '/', files, limit)
            
            return files
        except Exception as e:
            logger.error(f"SFTP list_files failed: {e}")
            raise
        finally:
            self._disconnect()
    
    def copy(self, source_path: str, dest_path: str) -> bool:
        """Copy file on SFTP server"""
        try:
            # SFTP doesn't have native copy, so download and re-upload
            file_obj = self.open(source_path)
            self.save(dest_path, file_obj)
            return True
        except Exception as e:
            logger.error(f"SFTP copy failed: {e}")
            return False
    
    def move(self, source_path: str, dest_path: str) -> bool:
        """Move file on SFTP server"""
        source_sftp_path = self._full_path(source_path)
        dest_sftp_path = self._full_path(dest_path)
        
        try:
            self._connect()
            self.sftp_client.rename(source_sftp_path, dest_sftp_path)
            logger.info(f"Moved SFTP file: {source_sftp_path} -> {dest_sftp_path}")
            return True
        except Exception as e:
            logger.error(f"SFTP move failed: {e}")
            return False
        finally:
            self._disconnect()