import logging
from typing import Any, Dict, List, Optional

from apps.core.vault.base import BaseKeyVaultBackend, VaultSecretMetadata

logger = logging.getLogger(__name__)


class GoogleSecretManagerBackend(BaseKeyVaultBackend):
    """
    GCP Secret Manager backend using google-cloud-secret-manager.

    Required config keys:
        project_id (str): GCP project ID

    Optional config keys:
        credentials_json (str | dict): Path to service-account JSON file, or
                                       the JSON content as a dict. When omitted,
                                       Application Default Credentials are used.
    """

    def __init__(self, config: Dict[str, Any]):
        self._client = None
        super().__init__(config)

    def validate_config(self) -> None:
        if not self.config.get("project_id"):
            raise ValueError("GoogleSecretManagerBackend requires 'project_id' in config")

    # ------------------------------------------------------------------
    # Lazy client initialisation
    # ------------------------------------------------------------------

    def _get_client(self):
        if not self._client:
            try:
                from google.cloud import secretmanager
                credentials_json = self.config.get("credentials_json")
                if credentials_json:
                    import json
                    from google.oauth2 import service_account
                    if isinstance(credentials_json, str):
                        import os
                        if os.path.isfile(credentials_json):
                            with open(credentials_json) as fh:
                                info = json.load(fh)
                        else:
                            info = json.loads(credentials_json)
                    else:
                        info = credentials_json
                    credentials = service_account.Credentials.from_service_account_info(info)
                    self._client = secretmanager.SecretManagerServiceClient(credentials=credentials)
                else:
                    self._client = secretmanager.SecretManagerServiceClient()
                logger.info("GCP Secret Manager client created successfully")
            except Exception as exc:
                logger.error(f"Failed to create GCP Secret Manager client: {exc}")
                raise
        return self._client

    # ------------------------------------------------------------------
    # Path helpers
    # ------------------------------------------------------------------

    def _project_path(self) -> str:
        return f"projects/{self.config['project_id']}"

    def _secret_path(self, name: str) -> str:
        return f"{self._project_path()}/secrets/{name}"

    def _version_path(self, name: str, version: str = "latest") -> str:
        return f"{self._secret_path(name)}/versions/{version}"

    # ------------------------------------------------------------------
    # Abstract method implementations
    # ------------------------------------------------------------------

    def get_secret(self, name: str, version: Optional[str] = None) -> str:
        try:
            ver = version or "latest"
            logger.info(f"Retrieving secret '{name}' version '{ver}' from GCP Secret Manager")
            response = self._get_client().access_secret_version(
                request={"name": self._version_path(name, ver)}
            )
            return response.payload.data.decode("utf-8")
        except Exception as exc:
            logger.error(f"Failed to retrieve secret '{name}': {exc}")
            raise

    def set_secret(self, name: str, value: str | dict | list) -> str:
        payload = self._serialize_value(value).encode("utf-8")
        client = self._get_client()
        secret_path = self._secret_path(name)
        try:
            # Create the secret resource if it does not yet exist
            if not self.secret_exists(name):
                logger.info(f"Creating secret resource '{name}' in GCP Secret Manager")
                client.create_secret(
                    request={
                        "parent": self._project_path(),
                        "secret_id": name,
                        "secret": {"replication": {"automatic": {}}},
                    }
                )
            logger.info(f"Adding version to secret '{name}'")
            version = client.add_secret_version(
                request={"parent": secret_path, "payload": {"data": payload}}
            )
            logger.info(f"Secret version created: {version.name}")
            return version.name
        except Exception as exc:
            logger.error(f"Failed to set secret '{name}': {exc}")
            raise

    def delete_secret(self, name: str) -> bool:
        try:
            logger.info(f"Deleting secret '{name}' from GCP Secret Manager")
            self._get_client().delete_secret(request={"name": self._secret_path(name)})
            logger.info(f"Secret '{name}' deleted")
            return True
        except Exception as exc:
            logger.error(f"Failed to delete secret '{name}': {exc}")
            raise

    def list_secrets(self, prefix: str = "") -> List[str]:
        try:
            logger.info("Listing secrets in GCP Secret Manager")
            secrets = self._get_client().list_secrets(request={"parent": self._project_path()})
            names = []
            for s in secrets:
                short_name = s.name.split("/")[-1]
                if short_name.startswith(prefix):
                    names.append(short_name)
            logger.info(f"Found {len(names)} secrets")
            return names
        except Exception as exc:
            logger.error(f"Failed to list secrets: {exc}")
            raise

    def secret_exists(self, name: str) -> bool:
        try:
            from google.api_core.exceptions import NotFound
            self._get_client().get_secret(request={"name": self._secret_path(name)})
            return True
        except Exception as exc:
            # google.api_core.exceptions.NotFound is the expected miss
            if "NotFound" in type(exc).__name__ or getattr(exc, "code", None) == 404:
                return False
            raise

    def get_secret_versions(self, name: str) -> List[str]:
        try:
            logger.info(f"Listing versions for secret '{name}'")
            versions = self._get_client().list_secret_versions(
                request={"parent": self._secret_path(name)}
            )
            ids = [v.name.split("/")[-1] for v in versions]
            logger.info(f"Found {len(ids)} versions")
            return ids
        except Exception as exc:
            logger.error(f"Failed to list versions for secret '{name}': {exc}")
            raise

    def get_secret_metadata(self, name: str) -> VaultSecretMetadata:
        try:
            logger.info(f"Retrieving metadata for secret '{name}'")
            secret = self._get_client().get_secret(request={"name": self._secret_path(name)})
            created = secret.create_time.ToDatetime() if secret.create_time else None
            return VaultSecretMetadata(
                name=name,
                created_at=created,
                tags=dict(secret.labels) if secret.labels else {},
                extra={"project_id": self.config["project_id"]},
            )
        except Exception as exc:
            logger.error(f"Failed to retrieve metadata for secret '{name}': {exc}")
            raise
