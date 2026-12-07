import logging
import json

from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from azure.core.exceptions import AzureError
from django.conf import settings

logger = logging.getLogger(__name__)


class AzureKeyVaultService:
    """
    Service for interacting with Azure Key Vault.
    Provides methods to store and retrieve secrets in a clean, modular way.
    """

    def __init__(self, key_vault_url: str|None = None):
        self.key_vault_url = key_vault_url
        if not self.key_vault_url:
            raise ValueError("Azure Key Vault URL is not configured")

        logger.info("Initializing Azure Key Vault service...")
        logger.info(f"Azure Key Vault URL: {self.key_vault_url}")

        self._client = None
        self._credential = None

    def _get_credential(self):
        """Get or initialize Azure credentials."""
        if not self._credential:
            try:
                logger.info("Getting Azure credentials...")
                self._credential = DefaultAzureCredential()
                logger.info("Azure credentials obtained successfully")
            except Exception as e:
                logger.error(f"Failed to get Azure credentials: {e}")
                raise
        return self._credential

    def _get_client(self):
        """Get or initialize Key Vault client."""
        if not self._client:
            try:
                logger.info("Creating Key Vault client...")
                self._client = SecretClient(
                    vault_url=self.key_vault_url,
                    credential=self._get_credential()
                )
                logger.info("Key Vault client created successfully")
            except Exception as e:
                logger.error(f"Failed to create Key Vault client: {e}")
                raise
        return self._client

    @staticmethod
    def decode_uri(uri: str) -> tuple:
        """
        Decode an Azure Key Vault secret URI into its components.

        Args:
            uri (str): Full secret URI (e.g.,
                https://<vault-name>.vault.azure.net/secrets/<secret-name>/<version>)

        Returns:
            tuple: (keyvault_url, secret_name, options_dict)
                keyvault_url (str): Base Key Vault URL.
                secret_name (str): Secret name.
                options_dict (dict): {
                    "kv_url": <keyvault_url>,
                    "vault_name": <vault-name>,
                    "secret_name": <secret-name>,
                    "version": <version or None>
                }
        """
        from urllib.parse import urlparse
        parsed = urlparse(uri)

        # Example: netloc = "<vault-name>.vault.azure.net"
        vault_name = parsed.netloc.split(".")[0]
        kv_url = f"{parsed.scheme}://{parsed.netloc}"

        # Example: path = "/secrets/<secret-name>/<version?>"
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

    def set_secret(self, name: str, value: str|dict|list) -> str:
        """
        Store a secret in Key Vault.

        Args:
            name (str): Secret name.
            value (str): Secret value.

        Returns:
            str: Secret URI.
        """
        try:
            if isinstance(value, dict):
                value = json.dumps(value)
            if isinstance(value, list):
                value = json.dumps(value)
                
            logger.info(f"Storing secret in Key Vault: {name}")
            secret = self._get_client().set_secret(name, value)
            logger.info(f"Secret stored successfully: {secret.id}")
            return secret.id
        except AzureError as e:
            logger.error(f"Failed to store secret in Key Vault: {e}")
            raise

    def get_secret(self, name: str) -> str|None:
        """
        Retrieve a secret value from Key Vault.

        Args:
            name (str): Secret name.

        Returns:
            str: Secret value.
        """
        try:
            logger.info(f"Retrieving secret from Key Vault: {name}")
            secret = self._get_client().get_secret(name)
            logger.info("Secret retrieved successfully")
            return secret.value
        except AzureError as e:
            logger.error(f"Failed to retrieve secret from Key Vault: {e}")
            raise

    def get_secret_version(self, name: str, version: str) -> str:
        """
        Retrieve a specific version of a secret from Key Vault.

        Args:
            name (str): Secret name.
            version (str): Version identifier.

        Returns:
            str: Secret value for that version.
        """
        try:
            logger.info(f"Retrieving secret '{name}' with version '{version}' from Key Vault")
            secret = self._get_client().get_secret(name, version=version)
            logger.info("Secret version retrieved successfully")
            return secret.value
        except AzureError as e:
            logger.error(f"Failed to retrieve secret version from Key Vault: {e}")
            raise

    def delete_secret(self, name: str):
        """
        Delete a secret from Key Vault.

        Args:
            name (str): Secret name.
        """
        try:
            logger.info(f"Deleting secret from Key Vault: {name}")
            poller = self._get_client().begin_delete_secret(name)
            poller.wait()
            logger.info("Secret deleted successfully")
        except AzureError as e:
            logger.error(f"Failed to delete secret from Key Vault: {e}")
            raise

    def test_secret(self, raise_exception: bool = False) -> bool:
        """
        Test connectivity to Key Vault by attempting to set, get secrets.

        Returns:
            bool: True if connection is successful, False otherwise.
        """
        try:
            import uuid
            test_secret_name = "test-secret-" + str(uuid.uuid4())
            test_secret_value = "test-value-" + str(uuid.uuid4())

            logger.info("Testing Key Vault connectivity...")
            
            logger.info("Setting test secret...")
            # Set test secret
            secret_uri = self.set_secret(test_secret_name, test_secret_value)
            logger.info(f"Test secret set successfully: {secret_uri}")

            logger.info("Getting test secret...")
            # Get test secret
            retrieved_value = self.get_secret(test_secret_name)
            logger.info(f"Test secret retrieved successfully: {retrieved_value}")
            
            logger.info("deleting test secret...")
            # Clean up
            self.delete_secret(test_secret_name)
            logger.info("Test secret deleted successfully")
            return retrieved_value == test_secret_value
        except Exception as e:
            logger.error(f"Key Vault connectivity test failed: {e}")
            if raise_exception:
                raise
            return False
