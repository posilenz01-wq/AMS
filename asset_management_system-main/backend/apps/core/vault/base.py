from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
import json
import uuid
import logging

logger = logging.getLogger(__name__)


@dataclass
class VaultSecretMetadata:
    """Metadata for a vault secret (no value included)"""
    name: str
    version: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    enabled: bool = True
    tags: Dict[str, str] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


class BaseKeyVaultBackend(ABC):
    """
    Abstract base class for all key vault backends.
    All vault implementations must inherit from this class.
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize vault backend with configuration.

        Args:
            config: Backend-specific configuration dict (URLs, credentials, etc.)
        """
        self.config = config
        self.validate_config()

    @abstractmethod
    def validate_config(self) -> None:
        """Validate required configuration parameters. Raise ValueError on failure."""
        pass

    @abstractmethod
    def get_secret(self, name: str, version: Optional[str] = None) -> str:
        """
        Retrieve a secret value.

        Args:
            name: Secret name/key
            version: Optional version identifier (provider-specific format)

        Returns:
            str: Secret value
        """
        pass

    @abstractmethod
    def set_secret(self, name: str, value: str | dict | list) -> str:
        """
        Store a secret. Serialises dict/list to JSON automatically.

        Args:
            name: Secret name/key
            value: Secret value (string, dict, or list)

        Returns:
            str: Provider-specific URI or ID of the stored secret
        """
        pass

    @abstractmethod
    def delete_secret(self, name: str) -> bool:
        """
        Delete a secret permanently.

        Args:
            name: Secret name/key

        Returns:
            bool: True if deleted successfully
        """
        pass

    @abstractmethod
    def list_secrets(self, prefix: str = "") -> List[str]:
        """
        List secret names, optionally filtered by prefix.

        Args:
            prefix: Optional name prefix to filter results

        Returns:
            list[str]: Secret names
        """
        pass

    @abstractmethod
    def secret_exists(self, name: str) -> bool:
        """
        Check whether a secret exists.

        Args:
            name: Secret name/key

        Returns:
            bool: True if the secret exists
        """
        pass

    @abstractmethod
    def get_secret_versions(self, name: str) -> List[str]:
        """
        List all version identifiers for a secret.

        Args:
            name: Secret name/key

        Returns:
            list[str]: Version identifiers (provider-specific format)
        """
        pass

    @abstractmethod
    def get_secret_metadata(self, name: str) -> VaultSecretMetadata:
        """
        Retrieve metadata for a secret without returning its value.

        Args:
            name: Secret name/key

        Returns:
            VaultSecretMetadata: Metadata object
        """
        pass

    # ------------------------------------------------------------------
    # Shared helpers — not abstract, available to all backends
    # ------------------------------------------------------------------

    def _serialize_value(self, value: str | dict | list) -> str:
        """Coerce dict/list to JSON string before storing."""
        if isinstance(value, (dict, list)):
            return json.dumps(value)
        return value

    def decode_uri_to_name_version(self, uri: str) -> tuple[str, Optional[str]]:
        """
        Extract (secret_name, version) from a provider-specific secret URI
        (the value returned by set_secret).

        Backends that support URI-addressed reads must override this.
        """
        raise NotImplementedError(
            f"{type(self).__name__} does not support decoding secret URIs"
        )

    def get_secret_by_uri(self, uri: str) -> str:
        """
        Read a secret given the provider-specific URI returned by set_secret.

        Matches the legacy Azure behavior: resolves the secret NAME from the URI
        and returns its LATEST value (any version embedded in the URI is ignored,
        so rotated secrets are picked up).
        """
        name, _version = self.decode_uri_to_name_version(uri)
        return self.get_secret(name)

    def test_connection(self, raise_exception: bool = False) -> bool:
        """
        Verify connectivity by performing a set → get → delete round-trip.

        Args:
            raise_exception: If True, re-raise any exception instead of returning False.

        Returns:
            bool: True if the vault is reachable and functional.
        """
        test_name = f"test-secret-{uuid.uuid4()}"
        test_value = f"test-value-{uuid.uuid4()}"
        try:
            logger.info("Testing vault connectivity...")
            uri = self.set_secret(test_name, test_value)
            logger.info(f"Test secret set: {uri}")
            retrieved = self.get_secret(test_name)
            self.delete_secret(test_name)
            success = retrieved == test_value
            logger.info(f"Vault connectivity test {'passed' if success else 'failed'}")
            return success
        except Exception as exc:
            logger.error(f"Vault connectivity test failed: {exc}")
            if raise_exception:
                raise
            return False
