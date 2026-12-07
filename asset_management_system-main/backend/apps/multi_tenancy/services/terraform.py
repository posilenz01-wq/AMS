from logging import config
import os
import subprocess
import json
import shutil
import logging
from typing import Dict, Any, Optional, Literal
from pathlib import Path
from dataclasses import dataclass, fields, asdict, is_dataclass
from django.conf import settings

from apps.multi_tenancy.enums import (
    ConsoleCommandResult
)
from apps.multi_tenancy.signals import terraform_manager
from apps.multi_tenancy.enums import (
        AzureDatabaseResource,
        AzureStorageResource
    )
from apps.multi_tenancy.models import (
    CloudProvider,

    ClientOrganization,
    InfraProvider
    )

logger = logging.getLogger(__name__)

"""
Terraform Infrastructure Manager
Handles the complete lifecycle of Terraform provisioning with proper error handling
"""

# =============================================================================
# Azure PostgreSQL Flexible Server Service
# =============================================================================

@dataclass
class DatabaseOutput:
    """Output data from database provisioning."""
    connection_string: str
    server_name: str
    server_fqdn: str
    host: str       # same as server_fqdn
    database_name: str
    admin_username: str
    admin_password: str
    server_id: str

    identifier: str
    cloud_provider: str

    tenant_id: str

    version:str
    
@dataclass
class TenantInfoOutput:
    """Output data for tenant information."""
    tenant_id: str
    tenant_slug: str
    cloud_provider: str

# =============================================================================
# Azure Storage Account Service
# =============================================================================

@dataclass
class AzureStorageOutput:
    """Configuration for Azure Storage Account provisioning."""
    account_name: str
    account_id: str

    primary_blob_endpoint: str
    primary_file_endpoint:str
    primary_queue_endpoint:str
    primary_table_endpoint:str

    primary_access_key:str
    secondary_access_key:str
    primary_connection_string:str
    secondary_connection_string:str

    primary_container:str

    # Common Variables across terraform service
    identifier:str
    cloud_provider:str
    
    tenant_id:str

    version:str


@dataclass
class TerraformConfig:
    """Configuration for Terraform execution"""

    from apps.multi_tenancy.models import ProvisioningStep

    tenant_id: str
    temp_dir: str
    provider: str # e.g., "azure", "aws", "gcp"
    resource_type: str # e.g., "database", "storage"
    variables: Dict[str, Any]
    provisioning_step: Optional[ProvisioningStep] = None
    tf_old_state: Optional[dict] = None

#=============================================================================
# Terraform Manager
#=============================================================================

class TerraformExecutionError(Exception):
    """Raised when Terraform command execution fails"""
    
    def __init__(self, message: str, result: ConsoleCommandResult = None):
        self.message = message
        self.result = result
        
        # Determine the full message
        if result and result.return_code != 0:
            full_message = f"{message} (Exit Code: {result.return_code})"
        else:
            full_message = message
            
        super().__init__(full_message)

    def to_dict(self) -> dict: # Changed __dict__ to to_dict
        """Returns a dictionary representation of the error for logging/serialization."""
        
        # Safely get ConsoleCommandResult data, using a default empty dict structure
        result_data = {
            "command": self.result.command,
            "return_code": self.result.return_code,
            "stdout": self.result.stdout,
            "stderr": self.result.stderr,
        } if self.result else None
        
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "details": str(self), # Includes the full_message from __init__
            "result": result_data
        }

class TerraformCleanupError(TerraformExecutionError):
    """Raised when cleanup workflow fails"""
    pass


class TerraformProvisioningError(Exception):
    """Raised when provisioning workflow fails"""
    pass

class TerraformNotFoundError(Exception):
    """Raised when Terraform executable is not found."""
    pass


class TerraformManager:
    """
    Manages Terraform lifecycle operations
    
    Lifecycle: temp_dir -> init -> plan -> apply -> output/state -> destroy (on error)
    """
    
    def __init__(self, config: TerraformConfig):
        self.config = config
        self.temp_dir = Path(config.temp_dir)
        self.tf_dir = self._get_terraform_directory()
        self.tf_module_dir = self._get_terraform_module_directory()
        self.state = {}

        # Set environment variables for Terraform
        self.env = os.environ.copy()
        self.env.update({
            'TF_PLUGIN_CACHE_DIR': '/tmp/.terraform.d/plugin-cache',
            # Add Azure authentication environment variables for Terraform
            'ARM_SUBSCRIPTION_ID': settings.AZURE_SUBSCRIPTION_ID,
            'ARM_CLIENT_ID': settings.AZURE_CLIENT_ID,
            'ARM_CLIENT_SECRET': settings.AZURE_CLIENT_SECRET,
            'ARM_TENANT_ID': settings.AZURE_TENANT_ID
        })

        logger.info(f"TerraformManager initialized completed")

    @staticmethod
    def check_terraform_availability() -> bool:
        """
        Check if Terraform is available in the system PATH.
        
        Returns:
            bool: True if Terraform is available
            
        Raises:
            TerraformNotFoundError: If Terraform is not found
        """
        terraform_path = shutil.which('terraform')
        if not terraform_path:
            error_msg = "Terraform is not available in system PATH."
            logger.error(error_msg)
            raise TerraformNotFoundError(error_msg)
        
        logger.info(f"Terraform found at: {terraform_path}")
        return True
        
    def _get_terraform_directory(self) -> Path:
        """Dynamically determine Terraform module directory based on provider and resource"""
        base_path = settings.DJANGO_DIR / "terraform"
        logger.info(f"Terraform source code - base directory: {base_path}")
        return base_path
    
    def _get_terraform_module_directory(self) -> Path:
        """Dynamically determine Terraform module directory based on provider and resource"""
        base_path = settings.DJANGO_DIR / "terraform" / "modules" / self.config.provider
        logger.info(f"Terraform source code - module directory: {base_path}")
        return base_path
    
    def _copy_terraform_files(self):
        """Copy Terraform files to temporary directory"""
        if not self.tf_dir.exists():
            raise FileNotFoundError(f"Terraform directory not found: {self.tf_dir}")
        
        # Copy the folder structure
        os.makedirs(self.temp_dir, exist_ok=True)

        os.makedirs(self.temp_dir / "modules", exist_ok=True)
        
        shutil.copytree(self._get_terraform_module_directory(), self.temp_dir / "modules", dirs_exist_ok=True)

        # copy the {provider}_{resource_type}.tf to main.tf file
        main_tf_path = self.temp_dir / "main.tf"
        provider_resource_tf_path = self.tf_dir / f"{self.config.provider}_{self.config.resource_type}.tf"
        shutil.copy2(provider_resource_tf_path, main_tf_path)

        # walk through terraform directory and print the heriarchy
        for root, dirs, files in os.walk(self.temp_dir):
            level = root.replace(str(self.temp_dir), '').count(os.sep)
            indent = ' ' * 4 * level
            print(f"{indent}{os.path.basename(root)}/")
            subindent = ' ' * 4 * (level + 1)
            for f in files:
                print(f"{subindent}{f}")

    def _write_tfvars(self):
        """Write variables to tfvars.json file"""
        tfvars_path = self.temp_dir / "terraform.tfvars.json"
        with open(tfvars_path, 'w') as f:
            json.dump(self.config.variables, f, indent=2)
    
    def _run_command(self, command: list, check: bool = True) -> subprocess.CompletedProcess:
        """Execute Terraform command"""
        try:
            result = subprocess.run(
                command,
                cwd=self.temp_dir,
                capture_output=True,
                text=True,
                check=check,
                env=self.env,
                timeout=settings.TERRAFORM_COMMAND_TIMEOUT
            )

            if result.returncode != 0:
                
                result_command = ConsoleCommandResult(command, result.returncode, result.stdout, result.stderr)
                raise TerraformExecutionError(
                    f"Command failed: {' '.join(command)}",
                    result = result_command
                )

            return result

        except subprocess.TimeoutExpired:

            result_command = ConsoleCommandResult(command, -1, "", "Command timed out")
            raise TerraformExecutionError(f"Command timed out: {' '.join(command)}", result= result_command)

        except subprocess.CalledProcessError as e:

            result_command = ConsoleCommandResult(
                command, e.returncode, e.stdout, e.stderr
            )

            raise TerraformExecutionError(
                f"Command failed: {' '.join(command)}\n"
                f"stdout: {e.stdout}\n"
                f"stderr: {e.stderr}",
                result = result_command
            )

    def log_provisioning(self, message: str, *args, **kwargs):
        """Log provisioning step if provisioning_step is provided"""
        
        terraform_manager.send(
            self,
            config=self.config,
            action_type="terraform_provisioning",
            message=message,
            *args, 
            **kwargs
        )

        return message
    
    def log_destroy(self, message: str, *args, **kwargs):
        """Log destroy step if provisioning_step is provided"""
        
        terraform_manager.send(
            self,
            config=self.config,
            action_type="terraform_destroy",
            message=message,
            *args, 
            **kwargs
        )

        return message

    def init(self) -> subprocess.CompletedProcess:
        """Initialize Terraform"""
        print(f"Initializing Terraform in {self.temp_dir}")
        self._copy_terraform_files()
        self._write_tfvars()
        return self._run_command(["terraform", "init", '-var-file=terraform.tfvars.json', '-no-color'])
    
    def validate(self) -> subprocess.CompletedProcess:
        """Run Terraform validate"""
        print("Running Terraform validate")
        return self._run_command(["terraform", "validate", '-no-color'])

    def plan(self) -> subprocess.CompletedProcess:
        """Run Terraform plan"""
        print("Running Terraform plan")
        return self._run_command(["terraform", "plan", "-out=tfplan", '-var-file=terraform.tfvars.json', '-no-color'])

    def apply(self) -> subprocess.CompletedProcess:
        """Apply Terraform configuration"""
        print("Applying Terraform configuration")
        return self._run_command(["terraform", "apply", "-auto-approve", "tfplan", '-no-color'])

    def restore_tf_state(self):
        """Restore old Terraform state if provided"""
        if self.config.tf_old_state:
            state_path = self.temp_dir / "terraform.tfstate"
            with open(state_path, 'w') as f:
                json.dump(self.config.tf_old_state, f, indent=2)
            print(f"Restored old Terraform state to {state_path}")
    
    def get_outputs(self) -> Dict:
        """Get Terraform outputs"""
        print("Fetching Terraform outputs")
        result = self._run_command(["terraform", "output", "-json"])
        outputs = json.loads(result.stdout)
        
        # Flatten output structure (remove 'value' wrapper)
        return {key: val.get('value') for key, val in outputs.items()}
    
    def get_state(self) -> Dict:
        """Get Terraform state as JSON"""
        print("Fetching Terraform state")
        result = self._run_command(["terraform", "show", "-json"])
        return json.loads(result.stdout)

    def destroy(self, auto_approve: bool = True, raise_exception: bool = True) -> subprocess.CompletedProcess:
        """Destroy Terraform-managed infrastructure"""
        print("Destroying Terraform infrastructure")
        cmd = ["terraform", "destroy", '-no-color']
        if auto_approve:
            cmd.append("-auto-approve")
        
        
        try:
            return self._run_command(cmd)
        except TerraformExecutionError as exec_err:
            print(f"Terraform destroy error: {str(exec_err)}")
            self.log_destroy(
                f"Terraform destroy error: {str(exec_err)}",
                error=exec_err.to_dict(),
            )
            if raise_exception:
                raise

    def provision(self) -> Dict:
        """
        Complete provisioning lifecycle
        
        Returns:
            Dict containing outputs and state information
        """

        PROVISIONED = False
        provisioning_output = ""

        try:
            # Ensure Terraform is available
            result = self.check_terraform_availability()
            
            provisioning_output += self.log_provisioning(f"Terraform availability check: {result}\n", is_terraform_available=result)

            # Restore old state if provided
            self.restore_tf_state()
            provisioning_output += self.log_provisioning("Restored old Terraform state if provided.\n")

            # Step 1: Initialize
            result = self.init()
            provisioning_output += self.log_provisioning(f"Terraform init output: {result.stdout}\n", output=result.stdout)

            result = self.validate()
            provisioning_output += self.log_provisioning(f"Terraform validate output: {result.stdout}\n", output=result.stdout)

            # Step 2: Plan
            result = self.plan()
            provisioning_output += self.log_provisioning(f"Terraform plan output: {result.stdout}\n", output=result.stdout)

            # Step 3: Apply
            result = self.apply()
            provisioning_output += self.log_provisioning(f"Terraform apply output: {result.stdout}\n", output=result.stdout)

            # Step 4: Get outputs and state
            outputs = self.get_outputs()
            state = self.get_state()
            
            self.state = {
                'status': 'success',
                'outputs': outputs,
                'state': state,
                'provisioning_log': provisioning_output,
                
            }

            PROVISIONED = True
            
            return self.state
        
        except TerraformExecutionError as exec_err:
            print(f"Terraform execution error: {str(exec_err)}")
            self.log_provisioning(
                f"Terraform execution error: {str(exec_err)}",
                error=exec_err.to_dict(),
                )
            raise
            
        except Exception as e:
            print(f"Provisioning failed: {str(e)}")
            self.log_provisioning(
                f"Provisioning failed: {str(e)}",
                error=str(e)
            )
            
            # Re-raise the original error after cleanup attempt
            raise TerraformProvisioningError(f"Provisioning failed: {str(e)}") from e
        
        finally:

            print(provisioning_output)
            
            if not PROVISIONED:
                
                # Attempt cleanup on failure
                try:
                    print("Attempting to destroy partially created resources")
                    self.log_provisioning("Attempting to destroy partially created resources due to provisioning failure.")
                    self.destroy()
                    print("Cleanup completed")
                    self.log_provisioning("Provisioning Cleanup completed successfully.")
                except TerraformExecutionError as e:
                    print(f"Cleanup failed: {str(e)}")
                    self.log_provisioning(
                        f"Provisioning Cleanup failed: {str(e)}",
                        error=e.to_dict()
                    )
                    raise TerraformCleanupError(e.message, e.result) from e


class TerraformService:
    """Generic Terraform output parser that dynamically matches dataclass names."""

    @staticmethod
    def parse_dataclass(tf_output: dict, dataclass_type):
        """
        Parse Terraform output into a dataclass instance dynamically.

        Args:
            tf_output (dict): Terraform output dictionary
            dataclass_type (Type[T]): The dataclass class to instantiate

        Returns:
            dataclass: Dataclass instance or None if missing/invalid
        """
        try:
            # Validate input type
            if not is_dataclass(dataclass_type):
                raise TypeError(f"{dataclass_type} is not a dataclass")

            # Match JSON node name with dataclass class name
            key = dataclass_type.__name__
            if key not in tf_output:
                logger.warning(f"Key '{key}' not found in Terraform output.")
                return None

            # Extract `.value` node if exists
            node = tf_output[key]
            data = node.get("value", node) if isinstance(node, dict) else node

            # Filter unknown keys safely
            allowed_fields = {f.name for f in fields(dataclass_type)}
            clean_data = {k: v for k, v in data.items() if k in allowed_fields}

            return dataclass_type(**clean_data)

        except Exception as e:
            logger.exception(f"Failed to parse {dataclass_type.__name__}: {e}")
            return None

    @staticmethod
    def get_azure_terraform_config(client_org: ClientOrganization, infra_provider: InfraProvider, resource_type: str, include_tfstate: bool= True) -> TerraformConfig:
        """Factory method to create a TerraformManager instance for Azure"""
        from apps.multi_tenancy.models import ClientOrganization, InfraProvider

        if resource_type == "database":

            database_resource:AzureDatabaseResource = infra_provider.get_database()

            # if any tf old state exists, pass it to config
            tf_old_state = None
            try:
                if include_tfstate and database_resource.tf_state_kv_uri:
                    from apps.core.infrastructure.utils import get_vault
                    tf_old_state_content = get_vault().get_secret_by_uri(database_resource.tf_state_kv_uri)
                    tf_old_state = json.loads(tf_old_state_content) if tf_old_state_content else None
            except Exception as e:
                logger.error(f"Failed to retrieve old Terraform state from Key Vault: {str(e)}")
                    
            config = TerraformConfig(
                tenant_id= str(client_org.id),
                temp_dir= None, # to be set by caller
                provider=infra_provider.provider,
                resource_type="database",
                variables={
                    "tenant_id": str(client_org.id),
                    "tenant_slug": client_org.slug,
                    "cloud_provider": CloudProvider.AZURE,
                    "identifier": infra_provider.identifier,
                    "identifier_type": infra_provider.identifier_type,
                    "location": infra_provider.region,
                    "compute_sku": database_resource.compute_sku,
                    "postgresql_version": database_resource.postgres_version,
                    "backup_retention_days": database_resource.backup_retention_days,
                    "geo_redundant_backup": database_resource.geo_redundant_backup,
                    "storage_quota_gb": database_resource.storage_quota_gb,
                    "storage_quota_mb": database_resource.storage_quota_gb * 1024, # convert to MB
                    "database_name": "asset_management",   # likely to be stable not change wo consent
                    "environment": settings.ENVIRONMENT,
                },
                provisioning_step=None,  # to be set by caller
                tf_old_state=tf_old_state
            )

            return config
        
        elif resource_type == 'storage':

            azure_storage:AzureStorageResource = infra_provider.get_storage()

            # if any tf old state exists, pass it to config
            tf_old_state = None
            try:
                if include_tfstate and azure_storage.tf_state_kv_uri:
                    from apps.core.infrastructure.utils import get_vault
                    tf_old_state_content = get_vault().get_secret_by_uri(azure_storage.tf_state_kv_uri)
                    tf_old_state = json.loads(tf_old_state_content) if tf_old_state_content else None
            except Exception as e:
                logger.error(f"Failed to retrieve old Terraform state from Key Vault: {str(e)}")

            config = TerraformConfig(
                tenant_id= str(client_org.id),
                temp_dir= None, # to be set by caller
                provider=infra_provider.provider,
                resource_type=resource_type,
                variables={
                    "tenant_id": str(client_org.id),
                    "tenant_slug": client_org.slug,
                    "cloud_provider": CloudProvider.AZURE,
                    "identifier": infra_provider.identifier,
                    "identifier_type": infra_provider.identifier_type,
                    "location": infra_provider.region,

                    "account_tier": azure_storage.account_tier,
                    "account_replication_type": azure_storage.account_replication_type,
                    "blob_soft_delete_retention_days": azure_storage.blob_soft_delete_retention_days,
                    "container_soft_delete_retention_days": azure_storage.container_soft_delete_retention_days,
                    "enable_public_access": azure_storage.enable_public_access,
                    
                    "environment": settings.ENVIRONMENT,
                },
                provisioning_step=None, # to be set by caller
                tf_old_state=tf_old_state
            )

            return config
            

        raise NotImplementedError(f"Azure Terraform config not implemented for resource type: {resource_type}")

    @staticmethod
    def get_terraform_config(client_org: 'ClientOrganization', infra_provider: 'InfraProvider', resource_type: str, **kwargs) -> TerraformConfig:
        """
        Factory method to create a TerraformConfig instance

        Args:
            client_org (ClientOrganization): Client organization instance
            infra_provider (InfraProvider): Infrastructure provider instance
            resource_type (str): Type of resource to provision (e.g., "database", "storage")
            **kwargs: Additional arguments, e.g., 
                - include_tfstate (bool)
        
        temp_dir and provisioning_step to be set by caller
        """
        
        if infra_provider.provider == CloudProvider.AZURE:
            return TerraformService.get_azure_terraform_config(client_org, infra_provider, resource_type, **kwargs)

        # Add other cloud provider configurations as needed
        raise NotImplementedError(f"Terraform config not implemented for provider: {infra_provider.provider}")

    @staticmethod
    def parse_storage_dataclass(tf_output: dict, infra_provider: InfraProvider):
        """Parse Terraform output into AzureStorageOutput dataclass"""

        if infra_provider.provider == CloudProvider.AZURE:
            logger.warning(f"parse_storage_dataclass called for non-Azure provider: {infra_provider.provider}")
            return TerraformService.parse_dataclass(tf_output, AzureStorageOutput)
        
        raise NotImplementedError(f"Storage output parsing not implemented for provider: {infra_provider.provider}, tf_output: {tf_output}")

    @staticmethod
    def get_infra_resource_from_storage_output(infra_provider:InfraProvider, storage_config):

        """Get InfraResource instance from Terraform output dataclass"""
        from apps.multi_tenancy.models import AzureStorageResource

        if infra_provider.provider == CloudProvider.AZURE:

            existing_resource:AzureStorageResource = infra_provider.get_storage() or AzureStorageResource()

            existing_resource.account_name = storage_config.account_name
            existing_resource.account_id = storage_config.account_id
            
            existing_resource.primary_blob_endpoint = storage_config.primary_blob_endpoint
            existing_resource.primary_file_endpoint = storage_config.primary_file_endpoint
            existing_resource.primary_queue_endpoint = storage_config.primary_queue_endpoint
            existing_resource.primary_table_endpoint = storage_config.primary_table_endpoint
            
            existing_resource.primary_container = storage_config.primary_container
            
            existing_resource.version = storage_config.version

            return existing_resource

        raise NotImplementedError(f"InfraResource creation not implemented for provider: {infra_provider.provider}")
        
    @staticmethod
    def get_kv_from_storage_output(provider:str, storage_config, existing_connections:dict| None=None) -> dict:
        """Get Key Vault dictionary from Storage Output dataclass"""

        if provider == CloudProvider.AZURE:    

            from apps.multi_tenancy.enums import AzureStorageConfig

            existing_connections = existing_connections or {}

            azure_connection = {
                "account_name" : storage_config.account_name,
                
                "primary_access_key" : storage_config.primary_access_key,
                "secondary_access_key" : storage_config.secondary_access_key,
                "primary_connection_string" : storage_config.primary_connection_string,
                "secondary_connection_string" : storage_config.secondary_connection_string,
                
                "primary_container" : storage_config.primary_container,

                "primary" : True
            }
            azure_config = AzureStorageConfig(**azure_connection)
            existing_connections.update({
                provider: asdict(azure_config)
                })

            return existing_connections
        
        raise NotImplementedError(f"Key Vault extraction not implemented for provider: {provider}")