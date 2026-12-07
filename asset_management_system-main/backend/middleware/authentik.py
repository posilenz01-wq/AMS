"""
Authentik OIDC middleware and DRF authentication class.

Mirrors middleware/auth0.py exactly in terms of request contract so that
TenantMiddleware, CompanyFilterMiddleware, and the full organisation
provisioning chain work without any changes when INFRA_PROVIDER=onpremise.

Token validation uses python-jose with JWKS fetched from Authentik and cached
via connection_string_cache (same pattern as Auth0Middleware).

New Authentik user provisioning delegates to SSOService.create_sso_user() for
consistent role assignment — the 'sub' claim is stored in the auth0_user_id
column, which acts as the generic provider-user-id field.
"""

import json
import logging
from urllib.request import urlopen

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.functional import SimpleLazyObject
from jose import jwt
from rest_framework.exceptions import AuthenticationFailed

from apps.multi_tenancy.connection_cache import connection_string_cache

logger = logging.getLogger(__name__)
User = get_user_model()


# ---------------------------------------------------------------------------
# Token validation
# ---------------------------------------------------------------------------

def _validate_oidc_token(token: str) -> dict:
    """
    Validate an Authentik OIDC JWT (RS256) and return the decoded payload.

    The Admin Portal and Tenant Portal are two separate Authentik
    applications/providers with per-slug issuers and distinct client ids, so a
    single (issuer, audience) pair cannot validate both. This validator verifies
    the signature + expiry against the configured JWKS, then checks the token's
    ``iss``/``aud`` against WHITELISTS (settings.OIDC_ALLOWED_ISSUERS /
    OIDC_ALLOWED_AUDIENCES) that contain both providers' values.

    JWKS keys are fetched from settings.OIDC_JWKS_ENDPOINTS (one or both
    providers) and cached for 3 600 s via connection_string_cache (in-memory +
    Redis), matching the approach used by Auth0Middleware for its JWKS fetch.

    Args:
        token: Raw bearer token string (without 'Bearer ' prefix).

    Returns:
        dict: Decoded JWT payload.

    Raises:
        AuthenticationFailed: On invalid, expired, or unverifiable token.
    """
    jwks_endpoints = list(getattr(settings, "OIDC_JWKS_ENDPOINTS", []))
    if not jwks_endpoints:
        raise AuthenticationFailed(
            "OIDC_OP_JWKS_ENDPOINT is not configured. "
            "Add it to .env.onprem and restart the service."
        )

    allowed_audiences = getattr(settings, "OIDC_ALLOWED_AUDIENCES", set())
    allowed_issuers = getattr(settings, "OIDC_ALLOWED_ISSUERS", set())

    try:
        unverified_header = jwt.get_unverified_header(token)
    except Exception as exc:
        raise AuthenticationFailed(f"Authentik token has an invalid header: {exc}")

    def _fetch_jwks_key(*args, **kwargs) -> dict:
        """
        Fetch the Authentik JWKS from each configured endpoint and return the key
        matching the token's kid. Mirrors get_auth0_rsa_key() in
        middleware/auth0.py — accepts *args so connection_string_cache.get_or_fetch()
        can call it with the cache key.
        """
        kid = unverified_header.get("kid")
        for endpoint in jwks_endpoints:
            jwks = json.loads(urlopen(endpoint).read())
            for key in jwks.get("keys", []):
                if key.get("kid") == kid:
                    return {k: key[k] for k in ("kty", "kid", "use", "n", "e") if k in key}
        raise AuthenticationFailed(
            "Unable to find a matching JWKS key for the Authentik token. "
            "A key rotation may have invalidated the cache — it will refresh automatically."
        )

    # Cache by kid so a key served by either provider's JWKS resolves once.
    rsa_key = connection_string_cache.get_or_fetch(
        f"authentik_jwks:{unverified_header.get('kid')}",
        _fetch_jwks_key,
        expiration=3600,
    )

    try:
        # Verify signature + expiry only; iss/aud are checked against the
        # whitelists below (jose only accepts a single value for each).
        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=["RS256"],
            options={"verify_aud": False, "verify_iss": False},
        )
    except jwt.ExpiredSignatureError:
        raise AuthenticationFailed("Authentik token has expired.")
    except jwt.JWTClaimsError as exc:
        raise AuthenticationFailed(f"Invalid Authentik token claims: {exc}")
    except Exception as exc:
        logger.error("Error validating Authentik token: %s", exc)
        raise AuthenticationFailed(f"Unable to parse Authentik token: {exc}")

    # Issuer whitelist (skipped only when nothing is configured).
    if allowed_issuers:
        token_iss = payload.get("iss")
        if token_iss not in allowed_issuers:
            raise AuthenticationFailed(
                f"Invalid Authentik token issuer: {token_iss!r} is not in the "
                f"allowed set (check OIDC_OP_ISSUER / OIDC_OP_ISSUER_ADMIN)."
            )

    # Audience whitelist. 'aud' may be a string or a list — require an overlap.
    if allowed_audiences:
        token_aud = payload.get("aud")
        token_auds = {token_aud} if isinstance(token_aud, str) else set(token_aud or [])
        if not (token_auds & allowed_audiences):
            raise AuthenticationFailed(
                f"Invalid Authentik token audience: {sorted(token_auds)} does not "
                f"match the allowed set (check OIDC_RP_CLIENT_ID / OIDC_RP_CLIENT_ID_ADMIN)."
            )

    return payload


# ---------------------------------------------------------------------------
# User resolution
# ---------------------------------------------------------------------------

def get_authentik_user_from_request(request, **kwargs):
    """
    Validate the OIDC bearer token, resolve or auto-provision the local
    Django User, and set request.company_id.

    Resolution order:
      1. Existing user matched by auth0_user_id == sub claim.
      2. Existing user matched by email — link sub for future requests.
      3. Auto-provision from OIDC claims via SSOService.create_sso_user()
         (provides consistent company linking and Member role assignment).

    Returns the User instance or None.
    """
    from apps.users.services.user_service import get_detailed_user_qs_for_request

    auth_header = request.META.get("HTTP_AUTHORIZATION", "")
    if not auth_header.startswith("Bearer "):
        return None

    token = auth_header.split(" ", 1)[1]
    logger.debug("AuthentikMiddleware: validating token %s…", token[:10])

    try:
        payload = _validate_oidc_token(token)
    except AuthenticationFailed as exc:
        logger.warning("Authentik token validation failed: %s", exc)
        return None
    except Exception as exc:
        logger.error(
            "Unexpected error during Authentik token validation: %s", exc, exc_info=True
        )
        return None

    subject = payload.get("sub")
    if not subject:
        logger.debug("AuthentikMiddleware: token missing 'sub' claim.")
        return None

    # ------------------------------------------------------------------
    # Resolve org_id → company_id
    # Authentik must expose a custom OIDC property mapping that outputs
    # the ClientOrganization.organization_id value under the claim name
    # configured in OIDC_ORG_ID_CLAIM (default: 'org_id').
    # ------------------------------------------------------------------
    org_id = payload.get("current_org_pk")

    company_id = None
    if org_id:
        from apps.company.models import Company
        try:
            company = Company.objects.filter(
                organization_id=org_id, is_active=True
            ).first()
            if company:
                company_id = str(company.id)
        except Exception as exc:
            logger.error(
                "Error resolving company for org_id '%s': %s", org_id, exc
            )

    request.company_id = company_id
    logger.debug(
        "AuthentikMiddleware: subject=%s org_id=%s company_id=%s",
        subject, org_id, company_id,
    )

    email = payload.get("email")

    # 1. Lookup by provider subject (stored in auth0_user_id column).
    try:
        user = get_detailed_user_qs_for_request(**kwargs).get(auth0_user_id=subject)
        logger.debug("AuthentikMiddleware: user found by subject — %s", user.email)
        return user
    except User.DoesNotExist:
        pass

    # 2. Fallback to email lookup, then link subject.
    if email:
        user = get_detailed_user_qs_for_request(**kwargs).filter(email=email).first()
        if user:
            user.auth0_user_id = subject
            user.save(update_fields=["auth0_user_id"])
            logger.debug(
                "AuthentikMiddleware: user found by email, subject linked — %s", email
            )
            return user

    # 3. Auto-provision from OIDC claims.
    if email:
        from apps.users.services.sso_service import SSOService

        given_name = payload.get("given_name", "")
        family_name = payload.get("family_name", "")
        if not given_name and not family_name:
            parts = payload.get("name", "").split(" ", 1)
            given_name = parts[0]
            family_name = parts[1] if len(parts) > 1 else ""

        try:
            user = SSOService.create_sso_user(
                auth0_user_id=subject,
                email=email,
                first_name=given_name,
                last_name=family_name,
                org_id=org_id,
            )
            logger.info(
                "AuthentikMiddleware: auto-provisioned user %s (subject=%s)",
                email, subject,
            )
            return user
        except Exception as exc:
            logger.error(
                "AuthentikMiddleware: failed to auto-provision user %s: %s",
                email, exc, exc_info=True,
            )

    logger.debug(
        "AuthentikMiddleware: no user resolved for subject=%s", subject
    )
    return None


# ---------------------------------------------------------------------------
# Django middleware
# ---------------------------------------------------------------------------

class AuthentikMiddleware:
    """
    Authentik OIDC Django middleware.

    Injected by settings/base.py when INFRA_PROVIDER=onpremise, replacing
    middleware.auth0.Auth0Middleware at the same position in the stack.

    Request contract (identical to Auth0Middleware):
      - request.user set via SimpleLazyObject (lazy evaluation per request).
      - request.company_id set from the org_id OIDC claim.
      - company context and permission context cleared on response.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.is_admin_portal:
            request.user = SimpleLazyObject(
                lambda: get_authentik_user_from_request(request) or request.user
            )

        if hasattr(request, "company_id") and request.company_id:
            from apps.core.company_context import set_current_company_id
            set_current_company_id(request.company_id)

        response = self.get_response(request)

        if hasattr(request, "company_id") and request.company_id:
            from apps.core.company_context import clear_current_company_id
            clear_current_company_id()

        from apps.core.context import clear_permission_context
        clear_permission_context()

        return response


# ---------------------------------------------------------------------------
# DRF authentication class
# ---------------------------------------------------------------------------

class AuthentikAuthentication:
    """
    DRF authentication class for Authentik OIDC.

    Replaces Auth0Authentication in DEFAULT_AUTHENTICATION_CLASSES when
    INFRA_PROVIDER=onpremise. Maintains the same (user, None) / None / raise
    contract as Auth0Authentication.
    """

    def authenticate(self, request):
        if getattr(request, "is_admin_portal", False):
            # Admin portal identities are resolved by AdminPortalAuthentication
            # against AdminUser (default DB). Falling through to a tenant User
            # lookup here has no tenant context to route with and raises
            # TenantNotAvailableError instead of a clean 401.
            return None
        logger.info("AuthentikAuthentication: entry")
        user = get_authentik_user_from_request(request, detailed_qs=True)
        if user:
            logger.info(
                "AuthentikAuthentication: user %s authenticated.", user.email
            )
            return (user, None)
        logger.info("AuthentikAuthentication: no valid user found.")
        return None

    def authenticate_header(self, request):
        return "Bearer"
