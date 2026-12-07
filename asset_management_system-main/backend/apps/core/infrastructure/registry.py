import logging
from typing import Any, Optional

from django.core.exceptions import ImproperlyConfigured

from apps.core.infrastructure.utils import get_infra_provider

logger = logging.getLogger(__name__)

_registry: Optional["InfrastructureRegistry"] = None


class InfrastructureRegistry:
    """
    Process-level singleton holding all initialised infrastructure providers.

    Never instantiate directly — use get_registry() after initialize() is called
    in CoreConfig.ready().

    Attributes:
        secrets: VaultManager instance routed to the active backend.
        auth:    BaseAuthProvider instance (Auth0Provider or AuthentikProvider).
    """

    def __init__(self):
        self.secrets: Any = None
        self.auth: Any = None
        self.management: Any = None

    def _initialize(self) -> None:
        self._init_secrets()
        self._init_auth()
        self._init_management()
        logger.info(
            "InfrastructureRegistry initialised — secrets=%s, auth=%s, management=%s",
            type(self.secrets).__name__,
            self.auth.get_provider_name() if self.auth else "none",
            type(self.management).__name__,
        )

    def _init_secrets(self) -> None:
        from apps.core.vault.manager import get_vault_manager

        config = _build_vault_config()
        manager = get_vault_manager(config)
        # Eagerly resolve backend so validate_config() runs at boot (fail-fast).
        manager._resolve_backend()
        self.secrets = manager

    def _init_management(self) -> None:
        infra = get_infra_provider()
        if infra == "onpremise":
            from middleware.authentik_management import get_authentik_management_client
            self.management = get_authentik_management_client()
        else:
            # cloud (azure / google / aws) — Auth0 management API
            from middleware.auth0_management import get_auth0_management_client
            self.management = get_auth0_management_client()

    def _init_auth(self) -> None:
        infra = get_infra_provider()

        if infra in ("azure", "google", "aws"):
            from apps.core.infrastructure.providers.auth.auth0_provider import Auth0Provider
            self.auth = Auth0Provider()

        elif infra == "onpremise":
            from apps.core.infrastructure.providers.auth.authentik_provider import AuthentikProvider
            self.auth = AuthentikProvider()

        else:
            raise ImproperlyConfigured(
                f"Unknown INFRA_PROVIDER='{infra}'. "
                "Valid values: azure | google | aws | onpremise"
            )


# ---------------------------------------------------------------------------
# Vault config builder — maps INFRA_PROVIDER → backend-specific dict
# ---------------------------------------------------------------------------

def _build_vault_config() -> dict:
    from django.conf import settings

    infra = get_infra_provider()

    if infra == "azure":
        url = settings.AZURE_KEY_VAULT_URL
        if not url:
            raise ImproperlyConfigured(
                "INFRA_PROVIDER=azure requires AZURE_KEY_VAULT_URL to be set."
            )
        return {"provider": "azure", "key_vault_url": url}

    if infra == "google":
        project_id = getattr(settings, "GOOGLE_CLOUD_PROJECT_ID", "")
        if not project_id:
            raise ImproperlyConfigured(
                "INFRA_PROVIDER=google requires GOOGLE_CLOUD_PROJECT_ID to be set."
            )
        config = {"provider": "google", "project_id": project_id}
        creds = getattr(settings, "GOOGLE_APPLICATION_CREDENTIALS", None)
        if creds:
            config["credentials_json"] = creds
        return config

    if infra == "aws":
        region = getattr(settings, "AWS_SECRETS_REGION", "")
        if not region:
            raise ImproperlyConfigured(
                "INFRA_PROVIDER=aws requires AWS_SECRETS_REGION to be set."
            )
        config: dict = {"provider": "aws", "region_name": region}
        access_key = getattr(settings, "AWS_ACCESS_KEY_ID", None)
        if access_key:
            config["access_key"] = access_key
            config["secret_key"] = getattr(settings, "AWS_SECRET_ACCESS_KEY", "") or ""
        return config

    if infra == "onpremise":
        vault_url = settings.HASHICORP_VAULT_URL
        if not vault_url:
            raise ImproperlyConfigured(
                "INFRA_PROVIDER=onpremise requires HASHICORP_VAULT_URL to be set."
            )
        config = {
            "provider": "hashicorp",
            "vault_url": vault_url,
            "mount_path": settings.HASHICORP_VAULT_MOUNT,
        }
        token     = settings.HASHICORP_VAULT_TOKEN
        role_id   = settings.HASHICORP_VAULT_ROLE_ID
        secret_id = settings.HASHICORP_VAULT_SECRET_ID
        if token:
            config["token"] = token
        elif role_id and secret_id:
            config["role_id"] = role_id
            config["secret_id"] = secret_id
        else:
            raise ImproperlyConfigured(
                "INFRA_PROVIDER=onpremise requires either HASHICORP_VAULT_TOKEN "
                "or both HASHICORP_VAULT_ROLE_ID and HASHICORP_VAULT_SECRET_ID."
            )
        return config

    raise ImproperlyConfigured(
        f"Unknown INFRA_PROVIDER='{infra}'. "
        "Valid values: azure | google | aws | onpremise"
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def initialize() -> None:
    """
    Initialise the process-level InfrastructureRegistry.

    Called once from CoreConfig.ready(). Idempotent — a second call (e.g. from
    a Celery worker that forked after the first initialisation) is a no-op.
    Raises django.core.exceptions.ImproperlyConfigured on any misconfiguration,
    which causes Django to abort startup (fail-fast guarantee).
    """
    global _registry
    if _registry is not None:
        logger.debug("InfrastructureRegistry already initialised — skipping.")
        return
    registry = InfrastructureRegistry()
    registry._initialize()
    _registry = registry


def get_management_client() -> Any:
    """
    Return the provider-aware IDP management client.

    Auth0ManagementClient on cloud (INFRA_PROVIDER=azure|google|aws).
    AuthentikManagementClient on on-prem (INFRA_PROVIDER=onpremise).
    Must be called after CoreConfig.ready() — never at module import time.
    """
    return get_registry().management


def get_registry() -> InfrastructureRegistry:
    """
    Return the process-level registry.

    Must only be called after CoreConfig.ready() has run (i.e. never at module
    import time). Raises RuntimeError if called before initialisation.
    """
    if _registry is None:
        raise RuntimeError(
            "InfrastructureRegistry has not been initialised. "
            "Ensure CoreConfig.ready() has run before calling get_registry()."
        )
    return _registry
