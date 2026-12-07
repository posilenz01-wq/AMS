from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class TokenPayload:
    """
    Provider-agnostic representation of a validated JWT payload.

    Both Auth0Provider and AuthentikProvider produce this type, so all
    downstream code (services, views) stays decoupled from the active provider.
    """

    subject: str
    """'sub' claim — the user's unique identifier within the auth provider."""

    email: Optional[str] = None
    """User's email address."""

    org_id: Optional[str] = None
    """
    Organisation identifier extracted from the token.
    Auth0:     'org_id' claim.
    Authentik: TBD — custom OIDC claim to be configured during deployment.
    """

    raw: Dict[str, Any] = field(default_factory=dict)
    """Full decoded payload for provider-specific fields not covered above."""


class BaseAuthProvider(ABC):
    """
    Abstract interface for authentication providers.

    Implementations decode and validate bearer tokens, returning a
    provider-agnostic TokenPayload. Business logic never imports a concrete
    provider class directly — it uses get_registry().auth instead.
    """

    @abstractmethod
    def validate_token(self, token: str) -> TokenPayload:
        """
        Validate a bearer token string.

        Args:
            token: Raw token value (without 'Bearer ' prefix).

        Returns:
            TokenPayload on success.

        Raises:
            rest_framework.exceptions.AuthenticationFailed on invalid,
            expired, or malformed tokens.
        """

    @abstractmethod
    def get_provider_name(self) -> str:
        """Short identifier for logging. E.g. 'auth0' or 'authentik'."""
