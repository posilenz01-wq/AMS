import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from apps.core.vault.base import BaseKeyVaultBackend, VaultSecretMetadata

logger = logging.getLogger(__name__)


class AzureKeyVaultBackend(BaseKeyVaultBackend):
    """
    Azure Key Vault backend using azure-keyvault-secrets.

    Required config keys:
        key_vault_url (str): e.g. https://<vault-name>.vault.azure.net/
    """

    def __init__(self, config: Dict[str, Any]):
        self._client = None
        self._credential = None
        super().__init__(config)

    def validate_config(self) -> None:
        if not self.config.get("key_vault_url"):
            raise ValueError("AzureKeyVaultBackend requires 'key_vault_url' in config")

    # ------------------------------------------------------------------
    # Lazy client initialisation (mirrors existing AzureKeyVaultService)
    # ------------------------------------------------------------------

    def _get_credential(self):
        if not self._credential:
            try:
                from azure.identity import DefaultAzureCredential
                logger.info("Obtaining Azure credentials...")
                self._credential = DefaultAzureCredential()
                logger.info("Azure credentials obtained successfully")
            except Exception as exc:
                logger.error(f"Failed to obtain Azure credentials: {exc}")
                raise
        return self._credential

    def _get_client(self):
        if not self._client:
            try:
                from azure.keyvault.secrets import SecretClient
                logger.info("Creating Azure Key Vault client...")
                self._client = SecretClient(
                    vault_url=self.config["key_vault_url"],
                    credential=self._get_credential(),
                )
                logger.info("Azure Key Vault client created successfully")
            except Exception as exc:
                logger.error(f"Failed to create Azure Key Vault client: {exc}")
                raise
        return self._client

    # ------------------------------------------------------------------
    # Abstract method implementations
    # ------------------------------------------------------------------

    def get_secret(self, name: str, version: Optional[str] = None) -> str:
        from azure.core.exceptions import AzureError
        try:
            logger.info(f"Retrieving secret '{name}' from Azure Key Vault")
            secret = self._get_client().get_secret(name, version=version)
            logger.info("Secret retrieved successfully")
            return secret.value
        except AzureError as exc:
            logger.error(f"Failed to retrieve secret '{name}': {exc}")
            raise

    def set_secret(self, name: str, value: str | dict | list) -> str:
        from azure.core.exceptions import AzureError
        try:
            value = self._serialize_value(value)
            logger.info(f"Storing secret '{name}' in Azure Key Vault")
            secret = self._get_client().set_secret(name, value)
            logger.info(f"Secret stored: {secret.id}")
            return secret.id
        except AzureError as exc:
            logger.error(f"Failed to store secret '{name}': {exc}")
            raise

    def delete_secret(self, name: str) -> bool:
        from azure.core.exceptions import AzureError
        try:
            logger.info(f"Deleting secret '{name}' from Azure Key Vault")
            poller = self._get_client().begin_delete_secret(name)
            poller.wait()
            logger.info(f"Secret '{name}' deleted successfully")
            return True
        except AzureError as exc:
            logger.error(f"Failed to delete secret '{name}': {exc}")
            raise

    def list_secrets(self, prefix: str = "") -> List[str]:
        from azure.core.exceptions import AzureError
        try:
            logger.info("Listing secrets in Azure Key Vault")
            props = self._get_client().list_properties_of_secrets()
            names = [p.name for p in props if p.name and p.name.startswith(prefix)]
            logger.info(f"Found {len(names)} secrets")
            return names
        except AzureError as exc:
            logger.error(f"Failed to list secrets: {exc}")
            raise

    def secret_exists(self, name: str) -> bool:
        from azure.core.exceptions import ResourceNotFoundError
        try:
            self._get_client().get_secret(name)
            return True
        except ResourceNotFoundError:
            return False
        except Exception as exc:
            logger.error(f"Error checking existence of secret '{name}': {exc}")
            raise

    def get_secret_versions(self, name: str) -> List[str]:
        from azure.core.exceptions import AzureError
        try:
            logger.info(f"Listing versions for secret '{name}'")
            versions = self._get_client().list_properties_of_secret_versions(name)
            ids = [v.version for v in versions if v.version]
            logger.info(f"Found {len(ids)} versions")
            return ids
        except AzureError as exc:
            logger.error(f"Failed to list versions for secret '{name}': {exc}")
            raise

    def get_secret_metadata(self, name: str) -> VaultSecretMetadata:
        from azure.core.exceptions import AzureError
        try:
            logger.info(f"Retrieving metadata for secret '{name}'")
            props = self._get_client().get_secret(name).properties
            return VaultSecretMetadata(
                name=props.name,
                version=props.version,
                created_at=props.created_on,
                updated_at=props.updated_on,
                enabled=props.enabled if props.enabled is not None else True,
                tags=dict(props.tags) if props.tags else {},
                extra={"vault_url": self.config["key_vault_url"]},
            )
        except AzureError as exc:
            logger.error(f"Failed to retrieve metadata for secret '{name}': {exc}")
            raise

    # ------------------------------------------------------------------
    # Azure-specific helpers
    # ------------------------------------------------------------------

    @staticmethod
    def decode_uri(uri: str) -> tuple:
        """
        Decode an Azure Key Vault secret URI into its components.

        Args:
            uri: Full secret URI, e.g.
                 https://<vault-name>.vault.azure.net/secrets/<secret-name>/<version>

        Returns:
            tuple: (kv_url, secret_name, options_dict)
        """
        parsed = urlparse(uri)
        vault_name = parsed.netloc.split(".")[0]
        kv_url = f"{parsed.scheme}://{parsed.netloc}"
        parts = parsed.path.strip("/").split("/")
        secret_name = parts[1] if len(parts) >= 2 else None
        version = parts[2] if len(parts) >= 3 else None
        options = {
            "kv_url": kv_url,
            "vault_name": vault_name,
            "secret_name": secret_name,
            "version": version,
        }
        return kv_url, secret_name, options

    def decode_uri_to_name_version(self, uri: str):
        _kv_url, secret_name, options = self.decode_uri(uri)
        return secret_name, options.get("version")
