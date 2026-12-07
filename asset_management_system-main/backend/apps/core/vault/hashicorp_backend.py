import logging
import time
from typing import Any, Dict, List, Optional

from apps.core.vault.base import BaseKeyVaultBackend, VaultSecretMetadata

logger = logging.getLogger(__name__)


class HashiCorpVaultBackend(BaseKeyVaultBackend):
    """
    HashiCorp Vault backend using hvac (KV v2 secrets engine).

    Required config keys:
        vault_url (str): Vault server URL, e.g. 'http://vault:8200'

    One of:
        token (str):               Vault root / service token
        role_id + secret_id (str): AppRole credentials (preferred for production)

    Optional config keys:
        mount_path (str): KV v2 mount path (default: 'secret')
    """

    def __init__(self, config: Dict[str, Any]):
        self._client = None
        self._token_acquired_at: float | None = None  # monotonic time of AppRole login
        self._token_period: int | None = None          # lease_duration from login response
        super().__init__(config)

    def validate_config(self) -> None:
        if not self.config.get("vault_url"):
            raise ValueError("HashiCorpVaultBackend requires 'vault_url' in config")
        has_token = bool(self.config.get("token"))
        has_approle = bool(self.config.get("role_id") and self.config.get("secret_id"))
        if not has_token and not has_approle:
            raise ValueError(
                "HashiCorpVaultBackend requires either 'token' or both 'role_id' and 'secret_id'"
            )

    @property
    def _mount_path(self) -> str:
        return self.config.get("mount_path", "ams")

    # ------------------------------------------------------------------
    # Lazy client initialisation
    # ------------------------------------------------------------------

    def _get_client(self):
        if not self._client:
            try:
                import hvac
                client = hvac.Client(url=self.config["vault_url"])
                if self.config.get("token"):
                    client.token = self.config["token"]
                    # Static token — no period tracking
                else:
                    # AppRole authentication — capture period for renewal
                    response = client.auth.approle.login(
                        role_id=self.config["role_id"],
                        secret_id=self.config["secret_id"],
                    )
                    self._token_period = response["auth"]["lease_duration"]
                    self._token_acquired_at = time.monotonic()
                if not client.is_authenticated():
                    raise ValueError("HashiCorp Vault authentication failed")
                self._client = client
                logger.info("HashiCorp Vault client created and authenticated successfully")
            except Exception as exc:
                logger.error(f"Failed to initialise HashiCorp Vault client: {exc}")
                raise
        return self._client

    # ------------------------------------------------------------------
    # Periodic token renewal (AppRole path only)
    # ------------------------------------------------------------------

    def _ensure_valid_token(self) -> None:
        """Renew the AppRole periodic token when <20% of the period remains.

        No-op for static token auth (_token_period is None in that case).
        Re-authenticates via AppRole if the token has already expired.
        """
        if not self._token_period or self._token_acquired_at is None:
            return
        elapsed = time.monotonic() - self._token_acquired_at
        remaining = self._token_period - elapsed
        if remaining <= 0:
            logger.warning("Vault periodic token expired; re-authenticating via AppRole")
            self._client = None
            self._token_acquired_at = None
            self._get_client()
        elif remaining < self._token_period * 0.2:
            self._get_client().auth.token.renew_self()
            self._token_acquired_at = time.monotonic()
            logger.info(
                "Vault periodic token renewed (period=%ds, had %ds remaining)",
                self._token_period, int(remaining),
            )

    # ------------------------------------------------------------------
    # Health / seal status (lightweight, unauthenticated probe)
    # ------------------------------------------------------------------

    def get_seal_status(self) -> Dict[str, Any]:
        """Report Vault reachability and seal state.

        Uses the unauthenticated ``sys/seal-status`` endpoint, so it works even
        when the configured token/AppRole is invalid — this lets callers tell a
        *sealed* Vault apart from an *unreachable* one. A short timeout ensures a
        down Vault fails fast rather than hanging the request.

        Raises the underlying connection error if the server is unreachable;
        callers are expected to treat that as "not available".
        """
        import hvac

        client = hvac.Client(url=self.config["vault_url"], timeout=5)
        status = client.sys.read_seal_status()
        return {
            "sealed": bool(status.get("sealed")),
            "initialized": bool(status.get("initialized")),
        }

    # ------------------------------------------------------------------
    # Abstract method implementations
    # ------------------------------------------------------------------

    def get_secret(self, name: str, version: Optional[str] = None) -> str:
        self._ensure_valid_token()
        try:
            logger.info(f"Retrieving secret '{name}' from HashiCorp Vault")
            kwargs: Dict[str, Any] = {"path": name, "mount_point": self._mount_path}
            if version:
                kwargs["version"] = int(version)
            response = self._get_client().secrets.kv.v2.read_secret_version(**kwargs)
            data = response["data"]["data"]
            # Convention: single-key secrets store value under "value" key;
            # multi-key secrets are JSON-encoded.
            if "value" in data and len(data) == 1:
                return data["value"]
            import json
            return json.dumps(data)
        except Exception as exc:
            logger.error(f"Failed to retrieve secret '{name}': {exc}")
            raise

    def set_secret(self, name: str, value: str | dict | list) -> str:
        self._ensure_valid_token()
        try:
            raw = self._serialize_value(value)
            # Always store under a "value" key so get_secret can unpack it cleanly
            secret_data = {"value": raw}
            logger.info(f"Storing secret '{name}' in HashiCorp Vault")
            response = self._get_client().secrets.kv.v2.create_or_update_secret(
                path=name,
                secret=secret_data,
                mount_point=self._mount_path,
            )
            version = str(response["data"]["version"])
            uri = f"{self.config['vault_url']}/v1/{self._mount_path}/data/{name}?version={version}"
            logger.info(f"Secret stored: {uri}")
            return uri
        except Exception as exc:
            logger.error(f"Failed to store secret '{name}': {exc}")
            raise

    def delete_secret(self, name: str) -> bool:
        self._ensure_valid_token()
        try:
            logger.info(f"Deleting secret '{name}' from HashiCorp Vault")
            self._get_client().secrets.kv.v2.delete_metadata_and_all_versions(
                path=name,
                mount_point=self._mount_path,
            )
            logger.info(f"Secret '{name}' deleted")
            return True
        except Exception as exc:
            logger.error(f"Failed to delete secret '{name}': {exc}")
            raise

    def list_secrets(self, prefix: str = "") -> List[str]:
        self._ensure_valid_token()
        try:
            logger.info(f"Listing secrets in HashiCorp Vault (prefix='{prefix}')")
            response = self._get_client().secrets.kv.v2.list_secrets(
                path=prefix or "",
                mount_point=self._mount_path,
            )
            keys = response["data"].get("keys", [])
            logger.info(f"Found {len(keys)} secrets")
            return keys
        except Exception as exc:
            logger.error(f"Failed to list secrets: {exc}")
            raise

    def secret_exists(self, name: str) -> bool:
        self._ensure_valid_token()
        try:
            self._get_client().secrets.kv.v2.read_secret_version(
                path=name,
                mount_point=self._mount_path,
            )
            return True
        except Exception as exc:
            if "InvalidPath" in type(exc).__name__ or "404" in str(exc):
                return False
            raise

    def get_secret_versions(self, name: str) -> List[str]:
        self._ensure_valid_token()
        try:
            logger.info(f"Listing versions for secret '{name}'")
            metadata = self._get_client().secrets.kv.v2.read_secret_metadata(
                path=name,
                mount_point=self._mount_path,
            )
            versions = metadata["data"].get("versions", {})
            ids = [str(v) for v in sorted(versions.keys())]
            logger.info(f"Found {len(ids)} versions")
            return ids
        except Exception as exc:
            logger.error(f"Failed to list versions for secret '{name}': {exc}")
            raise

    def decode_uri_to_name_version(self, uri: str):
        """
        Decode a HashiCorp secret URI of the form
        ``{vault_url}/v1/{mount}/data/{name}?version={n}`` into (name, version).
        """
        from urllib.parse import urlparse, parse_qs

        parsed = urlparse(uri)
        parts = [p for p in parsed.path.split("/") if p]  # e.g. ['v1', mount, 'data', name...]
        if "data" in parts:
            data_idx = parts.index("data")
            name = "/".join(parts[data_idx + 1:])
        else:
            name = parts[-1] if parts else ""
        version = parse_qs(parsed.query).get("version", [None])[0]
        return name, version

    def get_secret_metadata(self, name: str) -> VaultSecretMetadata:
        self._ensure_valid_token()
        try:
            logger.info(f"Retrieving metadata for secret '{name}'")
            meta = self._get_client().secrets.kv.v2.read_secret_metadata(
                path=name,
                mount_point=self._mount_path,
            )
            data = meta["data"]
            versions = data.get("versions", {})
            latest_ver = str(data.get("current_version", ""))
            ver_info = versions.get(int(latest_ver), {}) if latest_ver else {}
            created_str = ver_info.get("created_time")
            from datetime import datetime
            created = (
                datetime.fromisoformat(created_str.rstrip("Z"))
                if created_str
                else None
            )
            return VaultSecretMetadata(
                name=name,
                version=latest_ver or None,
                created_at=created,
                tags=dict(data.get("custom_metadata") or {}),
                extra={
                    "vault_url": self.config["vault_url"],
                    "mount_path": self._mount_path,
                    "current_version": latest_ver,
                },
            )
        except Exception as exc:
            logger.error(f"Failed to retrieve metadata for secret '{name}': {exc}")
            raise
