import logging

from django.conf import settings

from apps.core.infrastructure.providers.auth.base import BaseAuthProvider, TokenPayload

logger = logging.getLogger(__name__)


class AuthentikProvider(BaseAuthProvider):
    """
    Authentik OIDC implementation of BaseAuthProvider.

    Delegates token validation to middleware.authentik._validate_oidc_token()
    (same pattern as Auth0Provider delegating to middleware.auth0.validate_jwt).

    """

    def get_provider_name(self) -> str:
        return "authentik"

    def validate_token(self, token: str) -> TokenPayload:
        # Late import to avoid circular deps at module load time.
        from middleware.authentik import _validate_oidc_token

        payload = _validate_oidc_token(token)  # raises AuthenticationFailed on failure

        # parse the org_id claim from th payload 
        org_id_claim = "current_org_pk"

        logger.debug(
            "AuthentikProvider.validate_token(): subject=%s org_id_claim=%s",
            payload.get("sub"),
            org_id_claim,
        )
        return TokenPayload(
            subject=payload.get("sub", ""),
            email=payload.get("email"),
            org_id=payload.get(org_id_claim),
            raw=payload,
        )
