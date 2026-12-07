"""
WebSocket authentication middleware for Django Channels — the single auth
layer for every WS route in the app (ws/events/ and RFID alike).

Accepts either of two credential types, read from the query string:
    `token` / `access_token` — a JWT (Auth0 RS256 or custom HS256), validated
                                via the existing validate_jwt(). Two query-param
                                names for the exact same credential: `token` is
                                the original name (ws/events/, RFID); `access_token`
                                is an alias historically used by mobile clients.
                                Both are accepted everywhere so one middleware
                                can serve every route.
    `app_token`               — a self-contained device credential minted by
                                registering a device over REST (see
                                apps.users.views.DeviceRegistrationView
                                and apps.core.token_utils.create_app_token) — a
                                signed token carrying the auth0 id, internal
                                user id, company id, device id and platform,
                                so it authenticates on its own with no DB read.
                                Only consulted when no `token`/`access_token`
                                is present.

The middleware attaches:
    scope["user"]       — authenticated User (or, for app_token, a lightweight
                           stand-in — see _authenticate_device) or AnonymousUser
    scope["company_id"] — str UUID or None
    scope["platform"]   — "android"/"ios"/"web" for an app_token connection
                           (see apps.users.models.DevicePlatform), else None —
                           this is how EventConsumer tells a registered device
                           apart from a plain browser tab, to pick its payload
                           shape accordingly (see
                           apps.notifications.transport.reshape_for_platform)
    scope["device_id"]  — the app_token's device_id, else None — lets the
                           consumer join that device's revocation group (see
                           apps.notifications.transport.build_device_group)
"""

import logging
import os
from types import SimpleNamespace
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth.models import AnonymousUser

from apps.core.device_revocation import is_device_revoked

logger = logging.getLogger(__name__)
WS_AUTH_TOKEN_PARAM = os.environ.get("WS_AUTH_TOKEN_PARAM", "token")


class JWTWebSocketAuthMiddleware(BaseMiddleware):
    """
    ASGI middleware that validates a JWT or app_token carried in the WebSocket
    handshake query-string and populates scope["user"] / scope["company_id"].

    Placed once in asgi.py — no per-consumer or per-route auth code required.
    """

    async def __call__(self, scope, receive, send):
        token, app_token = self._extract_tokens(scope)
        if token:
            user, company_id = await self._authenticate(token)
            platform, device_id = None, None
        elif app_token:
            user, company_id, platform, device_id = self._authenticate_device(app_token)
        else:
            user, company_id, platform, device_id = AnonymousUser(), None, None, None

        scope["user"] = user
        scope["company_id"] = company_id
        scope["platform"] = platform
        scope["device_id"] = device_id
        return await super().__call__(scope, receive, send)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_tokens(scope) -> tuple[str | None, str | None]:
        qs = parse_qs(scope.get("query_string", b"").decode())
        jwt_values = qs.get(WS_AUTH_TOKEN_PARAM) or qs.get("access_token")
        app_token_values = qs.get("app_token")
        return (
            jwt_values[0] if jwt_values else None,
            app_token_values[0] if app_token_values else None,
        )

    @database_sync_to_async
    def _authenticate(self, token: str):
        """
        Validate the token and return (user, company_id).
        Runs in a thread-pool worker because validate_jwt may hit the DB
        and the JWKS cache (both synchronous operations).
        """
        from django.contrib.auth import get_user_model
        from rest_framework.exceptions import AuthenticationFailed

        from middleware.auth0 import validate_jwt

        User = get_user_model()

        try:
            payload = validate_jwt(token)
        except AuthenticationFailed as exc:
            logger.warning("WS auth failed – invalid token: %s", exc)
            return AnonymousUser(), None
        except Exception as exc:
            logger.error("WS auth unexpected error: %s", exc, exc_info=True)
            return AnonymousUser(), None

        auth0_user_id = payload.get("sub")
        if not auth0_user_id:
            return AnonymousUser(), None

        # Resolve company from org_id claim
        company_id = None
        org_id = payload.get("org_id")
        if org_id:
            try:
                from apps.company.models import Company
                company = Company.objects.filter(organization_id=org_id, is_active=True).first()
                if company:
                    company_id = str(company.id)
            except Exception as exc:
                logger.error("WS auth: company lookup failed for org_id %s: %s", org_id, exc)

        # Resolve user — Auth0 sub first, fall back to email
        try:
            user = User.objects.get(auth0_user_id=auth0_user_id)
            return user, company_id or (str(user.company_id) if user.company_id else None)
        except User.DoesNotExist:
            pass

        email = payload.get("email")
        if email:
            user = User.objects.filter(email=email).first()
            if user:
                return user, company_id or (str(user.company_id) if user.company_id else None)

        logger.debug("WS auth: no local user for sub=%s", auth0_user_id)
        return AnonymousUser(), None

    @staticmethod
    def _authenticate_device(app_token: str):
        """
        Resolve (user, company_id, platform, device_id) straight from
        app_token's own claims — no DB read, since create_app_token() already
        signed everything needed into the token at register time. Never
        raises — an invalid/tampered/revoked token resolves to
        (AnonymousUser(), None, None, None).

        `user` is a lightweight stand-in, not a real User instance — the only
        consumer that receives an app_token-authenticated scope is
        NotificationConsumer, which only needs `.id`/`.is_authenticated`, and
        building a real User would require a tenant-scoped DB lookup this
        credential is specifically meant to avoid.

        is_device_revoked() is a Redis cache read (see device_revocation.py),
        not a DB read — safe here for the same reason. It's what makes a
        de-registered device's app_token stop authenticating on its next
        connect attempt; an already-open connection is instead force-closed
        directly — see apps.core.websocket.consumers's device_revoked handler.
        """
        from middleware.auth0 import validate_jwt

        try:
            payload = validate_jwt(app_token)
        except Exception as exc:
            logger.debug("WS auth: invalid app_token: %s", exc)
            return AnonymousUser(), None, None, None

        user_id = payload.get("user_id")
        device_id = payload.get("device_id")
        if not user_id:
            return AnonymousUser(), None, None, None

        if device_id and is_device_revoked(device_id):
            logger.debug("WS auth: app_token rejected — device %s revoked", device_id)
            return AnonymousUser(), None, None, None

        user = SimpleNamespace(id=user_id, is_authenticated=True)
        company_id = payload.get("company_id")
        platform = payload.get("platform")
        return user, company_id, platform, device_id
