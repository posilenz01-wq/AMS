"""
Infrastructure status service.

Reports live status of the deployment's infrastructure components. Unlike the
settings-only EnvironmentCheckService, this performs live network probes, so it
is exposed via a separate endpoint to keep the instant env-var check fast and
resilient to a slow/unreachable Vault.

Key Vault status uses two independent, explicit state machines so the UI never
has to guess:

  availability: available | unavailable | not_configured | not_applicable
      available      — reachable over the network
      unavailable    — on-prem but the probe failed (DNS/refused/timeout)
      not_configured — on-prem but HASHICORP_VAULT_URL is empty
      not_applicable — not an on-prem environment

  seal_state:   sealed | unsealed | unknown | not_applicable
      sealed / unsealed — read from a reachable HashiCorp Vault
      unknown           — on-prem but could not be determined (Vault unreachable
                          or unconfigured)
      not_applicable    — cloud deployment (no seal concept)

`detail` carries a concise, admin-friendly reason; the full technical error is
only ever written to the server log, never returned to the client.
"""

import logging

from django.conf import settings

from apps.core.infrastructure.utils import get_infra_provider, get_vault, is_onprem

logger = logging.getLogger(__name__)


class InfraStatusService:
    """Live infrastructure status probes for the admin portal."""

    @staticmethod
    def _probe_error_detail(exc: Exception, vault_url: str) -> str:
        """Concise, actionable reason for a failed probe.

        The full technical exception is logged separately — we never leak raw
        connection-pool / stack detail into the API response.
        """
        try:
            import requests  # hvac's HTTP layer; always installed on-prem
        except Exception:  # pragma: no cover - defensive
            requests = None

        if requests is not None:
            if isinstance(exc, requests.exceptions.Timeout):
                return f"Vault did not respond within the timeout at {vault_url}."
            if isinstance(exc, requests.exceptions.ConnectionError):
                return (
                    f"Vault is not reachable at {vault_url}. Check HASHICORP_VAULT_URL "
                    "and that Vault is running and reachable on the network."
                )
        return f"Vault status check failed ({type(exc).__name__})."

    @classmethod
    def keyvault_status(cls) -> dict:
        # Seal is a HashiCorp-only concept; on cloud the whole probe is N/A.
        if not is_onprem():
            return {
                "availability": "not_applicable",
                "seal_state": "not_applicable",
                "detail": "Not an on-prem environment.",
            }

        vault_url = (getattr(settings, "HASHICORP_VAULT_URL", "") or "").strip()
        if not vault_url:
            return {
                "availability": "not_configured",
                "seal_state": "unknown",
                "detail": "Vault URL is not configured (HASHICORP_VAULT_URL).",
            }

        try:
            seal = get_vault().get_seal_status()
            return {
                "availability": "available",
                "seal_state": "sealed" if seal["sealed"] else "unsealed",
                "detail": None,
            }
        except Exception as exc:  # unreachable Vault, bad host, timeout, etc.
            logger.warning("Key Vault seal-status probe failed: %s", exc)
            return {
                "availability": "unavailable",
                "seal_state": "unknown",
                "detail": cls._probe_error_detail(exc, vault_url),
            }

    @classmethod
    def check(cls) -> dict:
        return {
            "is_onprem": is_onprem(),
            "provider": get_infra_provider(),
            "keyvault": cls.keyvault_status(),
        }
