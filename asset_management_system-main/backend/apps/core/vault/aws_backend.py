import logging
from typing import Any, Dict, List, Optional

from apps.core.vault.base import BaseKeyVaultBackend, VaultSecretMetadata

logger = logging.getLogger(__name__)


class AWSSecretsManagerBackend(BaseKeyVaultBackend):
    """
    AWS Secrets Manager backend using boto3.

    Required config keys:
        region_name (str): AWS region, e.g. 'us-east-1'

    Optional config keys:
        access_key (str):  AWS access key ID (omit to rely on IAM role / env vars)
        secret_key (str):  AWS secret access key
    """

    def __init__(self, config: Dict[str, Any]):
        self._client = None
        super().__init__(config)

    def validate_config(self) -> None:
        if not self.config.get("region_name"):
            raise ValueError("AWSSecretsManagerBackend requires 'region_name' in config")

    # ------------------------------------------------------------------
    # Lazy client initialisation
    # ------------------------------------------------------------------

    def _get_client(self):
        if not self._client:
            try:
                import boto3
                kwargs: Dict[str, Any] = {"region_name": self.config["region_name"]}
                if self.config.get("access_key"):
                    kwargs["aws_access_key_id"] = self.config["access_key"]
                if self.config.get("secret_key"):
                    kwargs["aws_secret_access_key"] = self.config["secret_key"]
                self._client = boto3.client("secretsmanager", **kwargs)
                logger.info("AWS Secrets Manager client created successfully")
            except Exception as exc:
                logger.error(f"Failed to create AWS Secrets Manager client: {exc}")
                raise
        return self._client

    # ------------------------------------------------------------------
    # Abstract method implementations
    # ------------------------------------------------------------------

    def get_secret(self, name: str, version: Optional[str] = None) -> str:
        try:
            logger.info(f"Retrieving secret '{name}' from AWS Secrets Manager")
            kwargs: Dict[str, Any] = {"SecretId": name}
            if version:
                kwargs["VersionId"] = version
            response = self._get_client().get_secret_value(**kwargs)
            if "SecretString" in response:
                return response["SecretString"]
            # Binary secret — return as decoded string
            return response["SecretBinary"].decode("utf-8")
        except Exception as exc:
            logger.error(f"Failed to retrieve secret '{name}': {exc}")
            raise

    def set_secret(self, name: str, value: str | dict | list) -> str:
        value = self._serialize_value(value)
        client = self._get_client()
        try:
            if self.secret_exists(name):
                logger.info(f"Updating existing secret '{name}' in AWS Secrets Manager")
                response = client.update_secret(SecretId=name, SecretString=value)
                arn = response["ARN"]
            else:
                logger.info(f"Creating secret '{name}' in AWS Secrets Manager")
                response = client.create_secret(Name=name, SecretString=value)
                arn = response["ARN"]
            logger.info(f"Secret stored: {arn}")
            return arn
        except Exception as exc:
            logger.error(f"Failed to set secret '{name}': {exc}")
            raise

    def delete_secret(self, name: str) -> bool:
        try:
            logger.info(f"Deleting secret '{name}' from AWS Secrets Manager")
            self._get_client().delete_secret(
                SecretId=name,
                ForceDeleteWithoutRecovery=True,
            )
            logger.info(f"Secret '{name}' deleted")
            return True
        except Exception as exc:
            logger.error(f"Failed to delete secret '{name}': {exc}")
            raise

    def list_secrets(self, prefix: str = "") -> List[str]:
        try:
            logger.info("Listing secrets in AWS Secrets Manager")
            paginator = self._get_client().get_paginator("list_secrets")
            filters = [{"Key": "name", "Values": [prefix]}] if prefix else []
            names = []
            for page in paginator.paginate(Filters=filters):
                for s in page.get("SecretList", []):
                    names.append(s["Name"])
            logger.info(f"Found {len(names)} secrets")
            return names
        except Exception as exc:
            logger.error(f"Failed to list secrets: {exc}")
            raise

    def secret_exists(self, name: str) -> bool:
        try:
            self._get_client().describe_secret(SecretId=name)
            return True
        except Exception as exc:
            if "ResourceNotFoundException" in type(exc).__name__:
                return False
            raise

    def get_secret_versions(self, name: str) -> List[str]:
        try:
            logger.info(f"Listing versions for secret '{name}'")
            response = self._get_client().list_secret_version_ids(SecretId=name)
            ids = [v["VersionId"] for v in response.get("Versions", [])]
            logger.info(f"Found {len(ids)} versions")
            return ids
        except Exception as exc:
            logger.error(f"Failed to list versions for secret '{name}': {exc}")
            raise

    def get_secret_metadata(self, name: str) -> VaultSecretMetadata:
        try:
            logger.info(f"Retrieving metadata for secret '{name}'")
            desc = self._get_client().describe_secret(SecretId=name)
            return VaultSecretMetadata(
                name=desc.get("Name", name),
                created_at=desc.get("CreatedDate"),
                updated_at=desc.get("LastChangedDate"),
                tags={t["Key"]: t["Value"] for t in desc.get("Tags", [])},
                extra={"arn": desc.get("ARN"), "region": self.config["region_name"]},
            )
        except Exception as exc:
            logger.error(f"Failed to retrieve metadata for secret '{name}': {exc}")
            raise
