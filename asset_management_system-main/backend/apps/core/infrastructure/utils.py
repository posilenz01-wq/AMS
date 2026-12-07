"""
Centralised infrastructure-mode helpers.

Single source of truth for answering "is this an on-prem deployment or a
cloud deployment?" and for reaching the process-level infrastructure
providers (vault, auth, management) held on the InfrastructureRegistry.

Two distinct "provider" concepts exist in this codebase — keep them straight:

1. Process-level deployment mode — ``settings.INFRA_PROVIDER`` — one of
   ``azure | google | aws | onpremise``. Selects the vault backend, the auth
   middleware and the IdP management client at boot. This is what the helpers
   below inspect.

2. Per-tenant infrastructure provider — the ``CloudProvider`` enum
   (``azure | aws | gcp | onpremise``) stored on ``InfraProvider.provider``.
   This drives per-tenant DB/storage provisioning.

The two are distinct concepts but share the string ``onpremise`` for on-prem.
``tenant_cloud_provider_default()`` maps the deployment mode to the matching
``CloudProvider`` so callers never have to special-case it.

Do NOT call these at module import time — ``get_vault()`` requires the
InfrastructureRegistry to have been initialised in ``CoreConfig.ready()``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.conf import settings

if TYPE_CHECKING:  # pragma: no cover - typing only
    from apps.core.vault.manager import VaultManager


# Canonical string for the on-prem deployment mode (settings.INFRA_PROVIDER).
ONPREMISE = "onpremise"


def get_infra_provider() -> str:
    """Return the normalised process-level deployment mode.

    One of ``azure | google | aws | onpremise``. Defaults to ``azure``.
    """
    return str(getattr(settings, "INFRA_PROVIDER", "azure") or "azure").lower()


def is_onprem() -> bool:
    """True when the process is running in the on-prem deployment mode."""
    return get_infra_provider() == ONPREMISE


def is_cloud() -> bool:
    """True when the process is running in a cloud deployment mode."""
    return not is_onprem()


def tenant_cloud_provider_default():
    """Return the default per-tenant ``CloudProvider`` for this deployment.

    On-prem deployments default new tenants to ``CloudProvider.ONPREM``; cloud
    deployments default to ``CloudProvider.AZURE`` (the only fully implemented
    cloud provider today).
    """
    from apps.multi_tenancy.enums import CloudProvider

    return CloudProvider.ONPREM if is_onprem() else CloudProvider.AZURE


def get_vault() -> "VaultManager":
    """Return the process-level provider-agnostic vault manager.

    Routes secret operations to the active backend (Azure Key Vault on cloud,
    HashiCorp Vault on-prem). Must be called after ``CoreConfig.ready()``.
    """
    from apps.core.infrastructure.registry import get_registry

    return get_registry().secrets
