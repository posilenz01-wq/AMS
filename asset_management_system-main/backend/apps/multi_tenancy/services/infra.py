"""
Azure Infrastructure Service
============================

A comprehensive Python service to deploy Azure infrastructure components:
- PostgreSQL Flexible Server
- Storage Account with Blob Container
- Key Vault for secrets management

This service provides an alternative to Terraform with dynamic configuration,
error handling, and idempotent operations.

Author: Infrastructure Team
Version: 1.0.0
"""

from azure.identity import DefaultAzureCredential
from azure.mgmt.rdbms.postgresql_flexibleservers import PostgreSQLManagementClient
from azure.mgmt.storage import StorageManagementClient
from azure.mgmt.keyvault import KeyVaultManagementClient
from azure.keyvault.secrets import SecretClient
from azure.mgmt.resource import ResourceManagementClient
from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
import secrets
import string
from types import SimpleNamespace
from typing import Dict, Optional, List
from dataclasses import dataclass
from enum import Enum
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


import os
from typing import Optional, Dict, Any, List
from azure.identity import DefaultAzureCredential, ClientSecretCredential
from azure.mgmt.resource import ResourceManagementClient
from azure.mgmt.resource.resources.models import ResourceGroup
from azure.core.exceptions import ResourceNotFoundError, HttpResponseError

from apps.multi_tenancy.enums import CloudIdentifierType, CloudProvider


class AzureManagementService:
    """Service for managing Azure Resource Groups."""

    IDENTIFIER_TYPE = CloudIdentifierType.RESOURCE_GROUP

    def __init__(self):
        """Initialize the Azure Management Service with credentials from environment."""
        self.subscription_id = settings.AZURE_SUBSCRIPTION_ID
        self.tenant_id = settings.AZURE_TENANT_ID
        self.client_id = settings.AZURE_CLIENT_ID
        self.client_secret = settings.AZURE_CLIENT_SECRET

        missing = [
            name for name, val in [
                ("AZURE_SUBSCRIPTION_ID", self.subscription_id),
                ("AZURE_TENANT_ID", self.tenant_id),
                ("AZURE_CLIENT_ID", self.client_id),
                ("AZURE_CLIENT_SECRET", self.client_secret),
            ]
            if not val
        ]
        if missing:
            raise EnvironmentError(
                f"Missing required Azure credential settings: {', '.join(missing)}. "
                "Ensure these environment variables are set in production."
            )

        self.credential = self._get_credential()
        self.resource_client = ResourceManagementClient(
            self.credential, 
            self.subscription_id
        )

    def _get_credential(self) -> ClientSecretCredential:
        """Create Azure credential from environment variables."""
        return ClientSecretCredential(
            tenant_id=self.tenant_id,
            client_id=self.client_id,
            client_secret=self.client_secret
        )

    def create_resource_group(
        self, 
        name: str, 
        location: str, 
        tags: Optional[Dict[str, str]] = None
    ) -> ResourceGroup:
        """
        Create a new Azure Resource Group.

        Args:
            name: Name of the resource group
            location: Azure region (e.g., 'eastus', 'westeurope')
            tags: Optional dictionary of tags for the resource group

        Returns:
            ResourceGroup: The created resource group object

        Raises:
            HttpResponseError: If the creation fails
        """
        parameters = ResourceGroup(location=location, tags=tags or {})
        
        try:
            rg = self.resource_client.resource_groups.create_or_update(
                name, 
                parameters
            )
            print(f"✓ Resource group '{name}' created successfully in {location}")
            return rg
        except HttpResponseError as e:
            print(f"✗ Failed to create resource group '{name}': {e.message}")
            raise

    def get_resource_group(self, name: str) -> Optional[ResourceGroup]:
        """
        Get an existing resource group by name.

        Args:
            name: Name of the resource group

        Returns:
            ResourceGroup object if found, None otherwise
        """
        try:
            return self.resource_client.resource_groups.get(name)
        except ResourceNotFoundError:
            print(f"Resource group '{name}' not found")
            return None

    def delete_resource_group(self, name: str) -> bool:
        """
        Delete a resource group.

        Args:
            name: Name of the resource group to delete

        Returns:
            bool: True if deletion initiated successfully
        """
        try:
            poller = self.resource_client.resource_groups.begin_delete(name)
            print(f"⏳ Deleting resource group '{name}'...")
            poller.wait()
            print(f"✓ Resource group '{name}' deleted successfully")
            return True
        except ResourceNotFoundError:
            print(f"✗ Resource group '{name}' not found")
            return False
        except HttpResponseError as e:
            print(f"✗ Failed to delete resource group '{name}': {e.message}")
            return False

    def list_resource_groups(self) -> List[ResourceGroup]:
        """
        List all resource groups in the subscription.

        Returns:
            List of ResourceGroup objects.
        """
        try:
            return list(self.resource_client.resource_groups.list())
        except HttpResponseError as e:
            print(f"✗ Failed to list resource groups: {e.message}")
            return []

    def resource_group_exists(self, name: str) -> bool:
        """
        Check if a resource group exists.

        Args:
            name: Name of the resource group

        Returns:
            bool: True if exists, False otherwise
        """
        try:
            self.resource_client.resource_groups.get(name)
            return True
        except ResourceNotFoundError:
            return False

    def update_resource_group_tags(
        self, 
        name: str, 
        tags: Dict[str, str]
    ) -> Optional[ResourceGroup]:
        """
        Update tags for an existing resource group.

        Args:
            name: Name of the resource group
            tags: Dictionary of tags to set

        Returns:
            Updated ResourceGroup object or None if failed
        """
        try:
            rg = self.resource_client.resource_groups.get(name)
            parameters = ResourceGroup(location=rg.location, tags=tags)
            updated_rg = self.resource_client.resource_groups.create_or_update(
                name, 
                parameters
            )
            print(f"✓ Tags updated for resource group '{name}'")
            return updated_rg
        except ResourceNotFoundError:
            print(f"✗ Resource group '{name}' not found")
            return None
        except HttpResponseError as e:
            print(f"✗ Failed to update tags: {e.message}")
            return None


class OnPremManagementService:
    """Stub management service for on-prem deployments.

    On-prem has no cloud account to create resources in, so identifier
    "creation" is a no-op: the caller-provided identifier (a namespace string)
    is simply accepted and returned. This mirrors the AzureManagementService
    surface used by ap_tenant_creation.
    """

    IDENTIFIER_TYPE = CloudIdentifierType.NAMESPACE

    def create_resource_group(self, name: str, location=None, tags=None):
        """No-op: return a lightweight object exposing `.name` like Azure's RG."""
        logger.info(f"[on-prem] Using namespace identifier '{name}' (no provisioning).")
        return SimpleNamespace(name=name)


class InfraManagementService:
    """Facade for cloud infrastructure management services."""

    SERVICES = {
        CloudProvider.AZURE: AzureManagementService,
        CloudProvider.ONPREM: OnPremManagementService,
    }

    def __init__(self, provider: CloudProvider):
        if provider not in self.SERVICES:
            raise ValueError(f"Unsupported provider: {provider}")
        self.service = self.SERVICES[provider]()
        self.provider = provider

    def __getattr__(self, name: str) -> Any:
        return getattr(self.service, name)

    def create_identifier(self, name: str, region, **kwargs):

        if self.provider == CloudProvider.AZURE:
            rg = self.service.create_resource_group(name, region, **kwargs)

            # return the resource group name as the identifier
            return rg.name

        if self.provider == CloudProvider.ONPREM:
            # No cloud provisioning — accept the namespace identifier as-is.
            rg = self.service.create_resource_group(name, region, **kwargs)
            return rg.name

        raise ValueError(f"create_identifier not implemented for provider: {self.provider}")

