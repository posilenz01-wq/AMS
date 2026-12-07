import logging

from apps.core.infrastructure.providers.auth.base import BaseAuthProvider, TokenPayload

logger = logging.getLogger(__name__)


class Auth0Provider(BaseAuthProvider):
    """
    Auth0 implementation of BaseAuthProvider.

    Delegates entirely to the existing validate_jwt() function in
    middleware/auth0.py — no JWT logic is duplicated here. Both the RS256
    (Auth0-issued) and HS256 (internally-issued) token paths are inherited
    for free.
    """

    def get_provider_name(self) -> str:
        return "auth0"

    def validate_token(self, token: str) -> TokenPayload:
        # Late import to avoid circular dependencies at module load time.
        # middleware.auth0 imports from apps.users and apps.company which may
        # not be fully loaded when this module is first imported.
        from middleware.auth0 import validate_jwt

        payload = validate_jwt(token)  # raises AuthenticationFailed on failure
        logger.debug(
            "Auth0Provider.validate_token(): subject=%s org_id=%s",
            payload.get("sub"),
            payload.get("org_id"),
        )
        return TokenPayload(
            subject=payload.get("sub", ""),
            email=payload.get("email"),
            org_id=payload.get("org_id"),
            raw=payload,
        )
