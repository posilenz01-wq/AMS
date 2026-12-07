from django.db import models
from django.utils.translation import gettext_lazy as _
from dataclasses import dataclass, field

# 1. Standardized structure for command results
@dataclass(frozen=True)
class ConsoleCommandResult:
    """Standardized structure for capturing command execution results."""
    command: list[str] = field(default_factory=list) # Optional, defaults to empty list
    return_code: int = 0
    stdout: str = ""
    stderr: str = ""

# 2. Standard structure for database configuration
from dataclasses import dataclass, fields
from typing import Dict, Any, Optional

#------------------------------------
# Data Classes for the Keyvault Secret Objects
#------------------------------------

@dataclass
class DjangoDatabaseConfig:
    """Django-compatible database configuration"""
    # Django standard field names
    NAME: str  # Database name
    USER: str  # Database user
    PASSWORD: str  # Database password
    HOST: str  # Database hostname
    PORT: str = "5432"  # Database port
    ENGINE: str = 'django.db.backends.postgresql'  # Database engine
    
    # # Optional Django fields
    # CONN_MAX_AGE: Optional[int] = None  # Connection max age in seconds
    # ATOMIC_REQUESTS: bool = False  # Wrap each view in a transaction
    # AUTOCOMMIT: bool = True  # Autocommit mode
    # OPTIONS: Optional[Dict[str, Any]] = None  # Backend-specific options
    # TIME_ZONE: Optional[str] = None  # Database timezone
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any], strict: bool = True) -> 'DjangoDatabaseConfig':
        """
        Create instance from dict, rejecting unknown keys.
        
        Args:
            data: Dictionary with database config (can use lowercase or uppercase keys)
            strict: If True, raises error on unknown fields
            
        Raises:
            ValueError: If unknown keys are present (when strict=True)
        """
        valid_fields = {f.name for f in fields(cls)}
        
        # Filter to only valid fields
        filtered_data = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered_data)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to Django DATABASES dictionary format.
        Only includes non-None values.
        """
        config = {
            'ENGINE': self.ENGINE,
            'NAME': self.NAME,
            'USER': self.USER,
            'PASSWORD': self.PASSWORD,
            'HOST': self.HOST,
            'PORT': self.PORT,
        }
        
        # # Add optional fields if they're set
        # if self.CONN_MAX_AGE is not None:
        #     config['CONN_MAX_AGE'] = self.CONN_MAX_AGE
        
        # if self.ATOMIC_REQUESTS:
        #     config['ATOMIC_REQUESTS'] = self.ATOMIC_REQUESTS
        
        # if not self.AUTOCOMMIT:  # Only add if False (True is default)
        #     config['AUTOCOMMIT'] = self.AUTOCOMMIT
        
        # if self.OPTIONS:
        #     config['OPTIONS'] = self.OPTIONS
        
        # if self.TIME_ZONE:
        #     config['TIME_ZONE'] = self.TIME_ZONE
        
        return config
    
    def get_connection_string(self, mask_password: bool = False) -> str:
        """Generate database connection string"""
        password = '***' if mask_password else self.PASSWORD
        
        # Extract driver from ENGINE
        driver_map = {
            'django.db.backends.postgresql': 'postgresql',
            'django.db.backends.mysql': 'mysql',
            'django.db.backends.sqlite3': 'sqlite',
            'django.db.backends.oracle': 'oracle',
        }
        driver = driver_map.get(self.ENGINE, 'postgresql')
        
        return f"{driver}://{self.USER}:{password}@{self.HOST}:{self.PORT}/{self.NAME}"
    
    def __repr__(self) -> str:
        """String representation with masked password"""
        return (
            f"DatabaseConfig(NAME='{self.NAME}', USER='{self.USER}', "
            f"PASSWORD='***', HOST='{self.HOST}', PORT={self.PORT}, "
            f"ENGINE='{self.ENGINE}')"
        )


@dataclass
class AzureStorageConfig:
    """Dataclass for Azure Storage Configuration"""
    account_name: str
    
    primary_access_key: Optional[str] = None
    secondary_access_key: Optional[str] = None
    primary_connection_string: Optional[str] = None
    secondary_connection_string: Optional[str] = None
    
    primary_container: str = "ams"  # default primary container/blob/bucket name

    # System Variable
    primary: bool = False  # indicates if this is the primary storage


@dataclass
class AWSStorageConfig:
    """Dataclass for AWS Storage Configuration"""

    # System Variable
    primary: bool = False  # indicates if this is the primary storage


@dataclass
class GCPStorageConfig:
    """Dataclass for GCP Storage Configuration"""

    # System Variable
    primary: bool = False  # indicates if this is the primary storage


@dataclass
class MinioStorageConfig:
    """Dataclass for MinIO / S3-compatible storage connection (on-prem).

    This is the vault-secret shape for on-prem storage, mirroring
    AzureStorageConfig. Keys match what MinIOStorageBackend expects.
    """
    endpoint: str          # host[:port] or URL of the MinIO/S3 endpoint (Docker/K8s-internal)
    access_key: str
    secret_key: str

    bucket_name: str = "ams"   # default primary bucket name
    secure: bool = False       # True for https endpoints
    region: str = "default"  # S3 region (MinIO ignores it; S3-compatible stores may require it)
    # Browser-reachable endpoint used only to sign presigned URLs. None falls
    # back to `endpoint` (MinIOStorageBackend handles the fallback).
    public_endpoint: str | None = None

    # System Variable
    primary: bool = False  # indicates if this is the primary storage


#------------------------------------
# Data Classes for the InfraProvider's Resource
#------------------------------------
@dataclass
class AzureDatabaseResource:
    
    # Azure Variables
    database_name : str|None = None     # definite attribute
    server_fqdn: str|None = None
    server_name: str|None = None
    server_id: str|None = None

    # Terraform State Variables - definite attributes
    tf_state_kv_uri: str|None = None
    tf_state_content: str|None = None

    # Common Variables
    compute_sku: str|None = None
    storage_quota_gb: int = 32
    postgres_version: str = "16"
    backup_retention_days: int = 7
    high_availability: bool = False
    geo_redundant_backup: bool = False
    public_network_access: bool = False

    # System Variables
    provisioned: bool|None = False

    version:str|None = None

    # Custom Variables
    sku_name: str|None = None
    sku_tier: str|None = None


@dataclass
class AzureStorageResource:
    
    # Azure Variables
    account_name: str|None = None
    account_id: str|None = None
    primary_blob_endpoint: str|None = None
    primary_queue_endpoint: str|None = None
    primary_table_endpoint: str|None = None
    primary_file_endpoint: str|None = None

    primary_container: str|None = "ams"         # Please don't change the default name

    # Terraform State Variables - definite attributes
    tf_state_kv_uri: str|None = None
    tf_state_content: str|None = None

    # Common Variables
    account_tier: str|None = None
    account_replication_type: str|None = None
    blob_soft_delete_retention_days: int = 7
    container_soft_delete_retention_days: int = 7
    enable_public_access: bool = True

    # System Variables
    provisioned: bool = False

    version: str|None = None


@dataclass
class GCPDatabaseResource:
    
    database_name : str     # definite attribute

    # Terraform State Variables - definite attributes
    tf_state_kv_uri: str|None = None
    tf_state_content: str|None = None

    # System Variables
    provisioned: bool|None = False

    version:str|None = None

@dataclass
class GCPStorageResource:
    

    # Terraform State Variables - definite attributes
    tf_state_kv_uri: str|None = None
    tf_state_content: str|None = None

    # System Variables
    provisioned: bool|None = False

    version:str|None = None


@dataclass
class AWSDatabaseResource:

    database_name : str     # definite attribute

    # Terraform State Variables - definite attributes
    tf_state_kv_uri: str|None = None
    tf_state_content: str|None = None

    # System Variables
    provisioned: bool|None = False

    version:str|None = None

@dataclass
class AWSStorageResource:
    
    # Terraform State Variables - definite attributes
    tf_state_kv_uri: str|None = None
    tf_state_content: str|None = None

    # System Variables
    provisioned: bool|None = False

    version:str|None = None


@dataclass
class OnPremDatabaseResource:
    """
    On-prem tenant database resource metadata.

    On-prem databases are NOT provisioned — the admin points the tenant at an
    existing PostgreSQL instance. This holds only NON-secret connection
    metadata; the password lives exclusively in the vault (see
    DjangoDatabaseConfig / tenant-django-database-<id> secret).
    """
    # Connection metadata (non-secret)
    host: str|None = None
    port: str = "5432"
    database_name: str|None = None
    engine: str = "django.db.backends.postgresql"

    # System Variables
    provisioned: bool|None = False

    version:str|None = None

@dataclass
class OnPremStorageResource:
    """
    On-prem tenant storage resource metadata (MinIO / S3-compatible).

    Holds only NON-secret metadata; the access/secret keys live exclusively in
    the vault (see MinioStorageConfig / tenant-<backend>-storage-<id> secret).
    """
    backend_type: str = "minio"     # storage backend key used by StorageManager
    endpoint: str|None = None       # MinIO/S3 endpoint (host[:port] or URL)
    # Browser-reachable endpoint used only to sign presigned URLs (metadata
    # echo of MinioStorageConfig.public_endpoint). For auto-provisioned
    # storage this is resolved from settings/env, never admin-submitted.
    public_endpoint: str|None = None
    bucket_name: str|None = None
    secure: bool = False
    region: str|None = None         # S3 region (metadata echo)

    # System Variables
    provisioned: bool = False
    # True when the bucket was auto-created on the system MinIO (no user creds).
    # Drives edit-time locking of connection/credential fields.
    auto_provisioned: bool = False

    version:str|None = None


#------------------------------------
# Enum Classes for Infra Configurations

@dataclass(frozen=True)
class AzureInfraDatabaseConstants:
    region = [
        "eastus",
        "eastus2",
        "centralus",
        "westeurope"
    ]
    compute_sku = [
        "B_Standard_B1ms",
        "B_Standard_B2s",
        "GP_Standard_D2s_v3",
        "GP_Standard_D4s_v3",
        "GP_Standard_D16s_v3",
        "GP_Standard_D32s_v3"
    ]
    storage_quota_gb = [
        32,
        64,
        128,
        256,
        512,
        1024,
        2048,
    ]
    backup_retention_days = 7
    backup_retention_days__min = 7
    backup_retention_days__max = 35
    
    high_availability = False
    public_network_access = False
    geo_redundant_backup = False


@dataclass(frozen=True)
class AzureInfraStorageConstants:
    account_tier = [
        "Standard",
        "Premium"
    ]
    account_replication_type = [
        "LRS",
        "GRS",
        "RAGRS",
        "ZRS",
        "GZRS",
        "RAGZRS"
    ]
    blob_soft_delete_retention_days = 7
    container_soft_delete_retention_days = 7
    enable_public_access = True


@dataclass(frozen=True)
class OnPremInfraDatabaseConstants:
    # On-prem has a single logical region.
    region = [
        "default"
    ]
    engine = [
        "django.db.backends.postgresql",
    ]
    port = "5432"


@dataclass(frozen=True)
class OnPremInfraStorageConstants:
    # On-prem has a single logical region.
    region = [
        "default"
    ]
    secure = False
    backend_type = [
        "minio",
    ]
#------------------------------------


class CloudProvider(models.TextChoices):
    AZURE = 'azure', _('Microsoft Azure')
    AWS = 'aws', _('Amazon Web Services')
    GCP = 'gcp', _('Google Cloud Platform')
    ONPREM = 'onpremise', _('On-Premises')

    @staticmethod
    def cloud_providers_list():
        return [CloudProvider.AZURE, CloudProvider.AWS, CloudProvider.GCP]

    @staticmethod
    def all_providers_list() -> list:
        """Returns list of all providers including on-prem"""
        return [CloudProvider.AZURE, CloudProvider.AWS, CloudProvider.GCP, CloudProvider.ONPREM]
    
    @staticmethod
    def is_valid_provider(provider: str) -> bool:
        """Check if the given provider is valid"""
        return provider in [choice[0] for choice in CloudProvider.choices]


class CloudIdentifierType(models.TextChoices):
    RESOURCE_GROUP = 'resource_group', _('Azure Resource Group')
    PROJECT = 'project', _('GCP Project')
    STACK_ID = 'stack_id', _('AWS Stack ID')
    NAMESPACE = 'namespace', _('Custom Identifier')


class InfraResources(models.TextChoices):
    POSTGRES = 'database', _('PostgreSQL Database')
    STORAGE = 'storage', _('Storage Account')
    KEYVAULT = 'keyvault', _('Key Vault')
    REDIS = 'redis', _('Redis Cache')
    KUBERNETES = 'kubernetes', _('Kubernetes Cluster')


class UserCreationMode(models.TextChoices):
    """How an organization's admins may add users.

    INVITE: email invite, invitee sets their own password, inactive until accepted.
    DIRECT: admin sets the password up front, user is active immediately.
    """
    INVITE = 'invite', _('Invite Only')
    DIRECT = 'direct', _('Direct Creation Only')


# Feature-flag key (ClientOrganization.feature_flags) gating the MCP server per tenant.
MCP_ENABLED_FLAG = 'mcp_enabled'


class ProvisioningStatus(models.TextChoices):
    """Provisioning status choices."""

    PENDING = 'pending', _('Pending')
    IN_PROGRESS = 'in_progress', _('In Progress')
    COMPLETED = 'completed', _('Completed')
    FAILED = 'failed', _('Failed')
    ARCHIVED = 'archived', _('Archived')

class ProvisioningStepStatus(models.TextChoices):
    """Provisioning Step Status Choices."""
    PENDING = 'pending', _('Pending')
    IN_PROGRESS = 'in_progress', _('In Progress')
    COMPLETED = 'completed', _('Completed')
    FAILED = 'failed', _('Failed')
    SKIPPED = 'skipped', _('Skipped')


class ProvisioningStepName(models.TextChoices):
    """Provisioning Step Name Choices."""
    AP_TENANT_CREATION = 'ap_tenant_creation', _('AP Tenant Creation')
    DB_CREATION = 'database_creation', _('Database Creation')
    DB_SCHEMA_SETUP = 'database_schema_setup', _('Database Schema Setup') # initial
    DB_MIGRATION = 'database_migration', _('Database Migration')
    STORAGE_CREATION = 'storage_creation', _('Storage Creation')
    TENANT_SETUP = 'tenant_setup', _('Tenant Setup')
    POST_TENANT_SETUP_JOBS = 'post_tenant_setup_jobs', _('Post Tenant Setup Jobs')

"""
Provisioning step definitions and execution order.

This list serves as the single source of truth for tenant provisioning steps.
The list index determines the display order and provides hints for execution sequence.

Structure:
    - name: Unique identifier for the step (ProvisioningStepName enum)
    - description: Human-readable description of what the step does
    - dependencies: List of step names that must be COMPLETED before this step can execute
                   If multiple dependencies exist, list order indicates the preferred 
                   completion sequence (earlier items should ideally complete first)

Adding New Steps:
    1. Insert the step config at the appropriate position in this list
    2. Update dependencies of any affected steps
    3. Run sync_provisioning_steps() for existing tenants to add the new step to their DB records
    4. No database migration required - the model structure remains unchanged

Execution Logic:
    - Steps are stored in the database with only: name, description, status
    - Dependencies are evaluated at runtime by looking up this configuration
    - A step becomes executable when ALL its dependencies have status='COMPLETED'
    - The system can execute multiple steps in parallel if they have no dependency conflicts

Example:
    To add a secrets setup step between STORAGE_CREATION and DB_SCHEMA_SETUP:
    
    {
        'name': ProvisioningStepName.SECRETS_SETUP,
        'description': 'Setup secrets in vault',
        'dependencies': [ProvisioningStepName.STORAGE_CREATION]
    }
    
    Then update DB_SCHEMA_SETUP dependencies to include SECRETS_SETUP.
"""

# Note: If any step names are added, update the related task information in get_task_for_provisioning_step()
PROVISIONING_STEPS = [
    {
        'name': ProvisioningStepName.AP_TENANT_CREATION,
        'description': 'Create tenant in Auth0 & in Admin Portal',
        'dependencies': []
    },
    {
        'name': ProvisioningStepName.DB_CREATION,
        'description': 'Create tenant database in Infra Cloud',
        'dependencies': [ProvisioningStepName.AP_TENANT_CREATION]
    },
    {
        'name': ProvisioningStepName.STORAGE_CREATION,
        'description': 'Create tenant storage account in InfraCloud',
        'dependencies': [ProvisioningStepName.DB_CREATION]
    },
    {
        'name': ProvisioningStepName.DB_SCHEMA_SETUP,
        'description': 'Apply initial schema migrations',
        'dependencies': [ProvisioningStepName.DB_CREATION]
    },
    {
        'name': ProvisioningStepName.DB_MIGRATION,
        'description': 'Apply database migrations',
        'dependencies': [ProvisioningStepName.DB_SCHEMA_SETUP]
    },
    {
        'name': ProvisioningStepName.TENANT_SETUP,
        'description': 'Setup tenant',
        'dependencies': [ProvisioningStepName.DB_SCHEMA_SETUP]
    },
    {
        'name': ProvisioningStepName.POST_TENANT_SETUP_JOBS,
        'description': 'Run post-tenant setup jobs',
        'dependencies': [ProvisioningStepName.TENANT_SETUP]
    }
]

# List of all required provisioning steps for a tenant
# Before changging this order, discuss with the team to ensure no side effects occur.
REQUIRED_TENANT_PROVISIONING_STEPS = [
    ProvisioningStepName.AP_TENANT_CREATION,
    ProvisioningStepName.DB_CREATION,
    ProvisioningStepName.DB_SCHEMA_SETUP,
    ProvisioningStepName.TENANT_SETUP,
    ProvisioningStepName.STORAGE_CREATION,
    ProvisioningStepName.POST_TENANT_SETUP_JOBS,
]
    