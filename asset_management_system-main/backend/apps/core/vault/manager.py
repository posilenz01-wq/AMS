import logging
from typing import Any, Dict, List, Optional

from apps.core.vault.base import BaseKeyVaultBackend, VaultSecretMetadata
from apps.core.vault.azure_backend import AzureKeyVaultBackend
from apps.core.vault.google_backend import GoogleSecretManagerBackend
from apps.core.vault.aws_backend import AWSSecretsManagerBackend
from apps.core.vault.hashicorp_backend import HashiCorpVaultBackend

logger = logging.getLogger(__name__)


class VaultManager:
    """
    Unified Key Vault Manager.

    Routes secret operations to the appropriate backend based on the
    'provider' key in the supplied config dict.

    Mirrors the StorageManager pattern in apps/core/storage/manager.py.
    """

    # Registry of available vault backends.
    # Comment out providers that are not yet deployed/tested in production.
    BACKENDS: Dict[str, type] = {
        'azure': AzureKeyVaultBackend,
        'google': GoogleSecretManagerBackend,
        'aws': AWSSecretsManagerBackend,
        'hashicorp': HashiCorpVaultBackend,
    }

    def __init__(self, config: Dict[str, Any]):
        """
        Initialise the VaultManager.

        Args:
            config: Dict containing at minimum a 'provider' key (e.g. 'azure')
                    plus any provider-specific credentials / URLs.
        """
        self.config = config
        self._backend: Optional[BaseKeyVaultBackend] = None

    def _resolve_backend(self) -> BaseKeyVaultBackend:
        if self._backend is not None:
            return self._backend

        provider = self.config.get("provider", "").lower()
        if not provider:
            raise ValueError("VaultManager config must include a 'provider' key")

        backend_cls = self.BACKENDS.get(provider)
        if backend_cls is None:
            available = ", ".join(self.BACKENDS.keys())
            raise ValueError(
                f"Unknown vault provider '{provider}'. "
                f"Available providers: {available}"
            )

        logger.info(f"Initialising vault backend: {provider}")
        self._backend = backend_cls(self.config)
        return self._backend

    # ------------------------------------------------------------------
    # Delegated public interface — mirrors BaseKeyVaultBackend methods
    # ------------------------------------------------------------------

    def get_secret(self, name: str, version: Optional[str] = None) -> str:
        return self._resolve_backend().get_secret(name, version=version)

    def get_secret_by_uri(self, uri: str) -> str:
        """Read a secret by the provider-specific URI returned by set_secret."""
        return self._resolve_backend().get_secret_by_uri(uri)

    def set_secret(self, name: str, value: str | dict | list) -> str:
        return self._resolve_backend().set_secret(name, value)

    def delete_secret(self, name: str) -> bool:
        return self._resolve_backend().delete_secret(name)

    def list_secrets(self, prefix: str = "") -> List[str]:
        return self._resolve_backend().list_secrets(prefix=prefix)

    def secret_exists(self, name: str) -> bool:
        return self._resolve_backend().secret_exists(name)

    def get_secret_versions(self, name: str) -> List[str]:
        return self._resolve_backend().get_secret_versions(name)

    def get_secret_metadata(self, name: str) -> VaultSecretMetadata:
        return self._resolve_backend().get_secret_metadata(name)

    def test_connection(self, raise_exception: bool = False) -> bool:
        return self._resolve_backend().test_connection(raise_exception=raise_exception)

    def get_seal_status(self) -> Dict[str, Any]:
        """Report Vault reachability/seal state (HashiCorp backend only).

        Callers must ensure the active backend supports it (on-prem/HashiCorp);
        other backends do not implement a seal concept.
        """
        return self._resolve_backend().get_seal_status()


def get_vault_manager(config: Dict[str, Any]) -> VaultManager:
    """
    Factory function to obtain a VaultManager for the given config.

    Args:
        config: Must include 'provider' plus provider-specific keys.

    Returns:
        VaultManager: Configured manager instance.
    """
    return VaultManager(config=config)
