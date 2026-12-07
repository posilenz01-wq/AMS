"""
Authentik Management API client — on-prem equivalent of auth0_management.py.

Wraps the Authentik REST API v3 with the same method signatures as
Auth0ManagementClient so callers can switch without any per-callsite logic
changes. All admin operations (user CRUD, group CRUD, invitation flow) talk
to Authentik instead of Auth0 when INFRA_PROVIDER=onpremise.

Required settings (add to .env.onprem before using admin operations):
    AUTHENTIK_URL              e.g. http://localhost:9080
    AUTHENTIK_API_TOKEN        admin API token — Authentik Admin UI → System → Tokens
                               → Create, select type "API Token"
    AUTHENTIK_INVITATION_FLOW  slug of the enrollment flow used for invitations
                               (default: "default-enrollment") — must have an
                               Invitation Stage bound to it

Authentik concept mapping:
    Auth0 organization  →  Authentik group
    Auth0 user ID       →  Authentik user uuid (OIDC 'sub', stored in auth0_user_id);
                           the integer pk is stored in idp_reference for CRUD/groups
    Auth0 role          →  AMS local Role (managed in DB; no Authentik concept)
    WAAD connection     →  Not applicable — Authentik uses its own federation flows
"""

import logging
from typing import Any, Dict, List, Optional

import requests
from django.conf import settings

from apps.core.utils.helper import split_authentik_identifiers

logger = logging.getLogger('apps')

# System groups that gate portal access, created manually in Authentik per
# docs/onprem/authentik_initial_setup.md (Step 5). Kept here as the single
# source of truth so provisioning code doesn't duplicate the literal strings.
ADMIN_GROUP_NAME = "ams-admin-users"
TENANT_GROUP_NAME = "ams-tenant-users"


def _safe_mark_invite_failed(user) -> None:
    """
    Best-effort: persist INVITE_FAILED so the retry UI can surface the record.
    Identical to auth0_management._safe_mark_invite_failed.
    """
    from apps.users.models import User as _User
    try:
        user.invite_status = _User.InviteStatus.INVITE_FAILED
        user.save(update_fields=['invite_status'])
    except Exception as e:
        logger.critical(
            "UNRECOVERABLE: Cannot mark user %s (%s) as INVITE_FAILED: %s. "
            "Manual DB intervention required.",
            user.id, user.email, e,
        )


class AuthentikManagementClient:
    """
    Client for the Authentik REST API v3.

    Method signatures mirror Auth0ManagementClient so all callsites can
    switch via get_management_client() with no further code changes.
    """

    def __init__(self):
        self.base_url = getattr(settings, 'AUTHENTIK_URL', '').rstrip('/')
        self.api_token = getattr(settings, 'AUTHENTIK_API_TOKEN', '')
        if not self.base_url or not self.api_token:
            logger.warning(
                "AUTHENTIK_URL or AUTHENTIK_API_TOKEN is not configured. "
                "Add both to .env.onprem before using Authentik management operations."
            )

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _headers(self) -> Dict[str, str]:
        return {
            'Authorization': f'Bearer {self.api_token}',
            'Content-Type': 'application/json',
        }

    def _api(self, method: str, path: str, **kwargs) -> Any:
        """Make an authenticated request to the Authentik API v3."""
        url = f"{self.base_url}/api/v3/{path.lstrip('/')}"
        resp = requests.request(method, url, headers=self._headers(), timeout=10, **kwargs)
        resp.raise_for_status()
        return resp.json() if resp.content else {}

    @staticmethod
    def _normalize_user(user: Dict) -> Dict:
        """Add user_id alias for pk so the response contract matches Auth0."""
        if user and 'pk' in user:
            return {**user, 'user_id': str(user['pk'])}
        return user

    @staticmethod
    def _normalize_group(group: Dict) -> Dict:
        """Add id alias for pk so the response contract matches Auth0."""
        if group and 'pk' in group:
            return {**group, 'id': str(group['pk'])}
        return group

    # ── Token (no-op) ──────────────────────────────────────────────────────────

    def get_token(self) -> str:
        """No-op: Authentik uses static API tokens set via AUTHENTIK_API_TOKEN."""
        return self.api_token

    # ── User methods ───────────────────────────────────────────────────────────

    def create_user(
        self,
        email: str,
        password: Optional[str] = None,
        name: str = '',
        company_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a user in Authentik.

        Sets a password immediately if provided; otherwise the user can be
        assigned a password later or via an Authentik invitation flow.
        """
        data = {
            'username': email,
            'name': name or email,
            'email': email,
            'is_active': True,
            'path': 'users',
        }
        user = self._api('POST', 'core/users/', json=data)
        if password:
            self._api(
                'POST',
                f"core/users/{user['pk']}/set_password/",
                json={'password': password},
            )
        return self._normalize_user(user)

    def create_auth0_user(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
    ) -> Dict[str, Any]:
        """
        Create a user in Authentik.
        Same signature as Auth0ManagementClient.create_auth0_user.
        Returns a dict with 'user_id' so callers need no changes.
        """
        name = f"{first_name} {last_name}".strip()
        user = self.create_user(email=email, password=password, name=name)
        return {'user_id': str(user['pk']), 'email': email, 'name': name}

    def create_user_with_role(
        self,
        email: str,
        password: str,
        name: str,
        company_id: str,
        role_name: str = 'user',
    ) -> Dict[str, Any]:
        """
        Create a user in Authentik.
        Role assignment is handled in local DB by the calling view.
        Returns a dict compatible with Auth0ManagementClient.create_user_with_role.
        """
        user = self.create_user(email=email, password=password, name=name)
        return {
            'user_id': str(user['pk']),
            'email': email,
            'name': name,
            'company_id': company_id,
        }

    def reset_password(self, user_id: str, new_password: str) -> None:
        """
        Force-set a user's password immediately (admin-triggered reset).

        user_id must be the Authentik integer pk (idp_reference on the local
        User model), not the uuid subject — same identifier create_user()
        uses for this same endpoint. Mirrors Auth0ManagementClient.reset_password
        so callers can switch via get_management_client() with no further
        code changes.
        """
        self._api('POST', f"core/users/{user_id}/set_password/", json={'password': new_password})

    def get_user_by_id(self, user_id: str) -> Dict[str, Any]:
        return self._normalize_user(self._api('GET', f'core/users/{user_id}/'))

    def get_auth0_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Search for a user by email. Returns the first match or None."""
        result = self._api('GET', 'core/users/', params={'email': email})
        results = result.get('results', [])
        return self._normalize_user(results[0]) if results else None

    def check_user_availability(self, email: str, connection: str = '') -> bool:
        """Return True if the email is NOT already registered in Authentik."""
        try:
            return self.get_auth0_user_by_email(email) is None
        except Exception as exc:
            logger.warning("Authentik user availability check failed for %s: %s", email, exc)
            return True

    def update_user_by_id(self, user_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        return self._api('PATCH', f'core/users/{user_id}/', json=update_data)

    def delete_user(self, user_id: str) -> bool:
        self._api('DELETE', f'core/users/{user_id}/')
        return True

    def get_user_organizations(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Return the list of Authentik groups the user belongs to.
        Each entry has at least an 'id' key — equivalent to Auth0 org list.
        """
        try:
            user = self.get_user_by_id(user_id)
            groups = user.get('groups_obj', user.get('groups', []))
            return [
                {'id': str(g['pk']) if isinstance(g, dict) else str(g)}
                for g in groups
            ]
        except Exception:
            return []

    # ── Local DB (shared with Auth0ManagementClient — no API calls) ───────────

    def _create_local_invite_user(
        self,
        email: str,
        first_name: str,
        last_name: str,
        org_id: Optional[str] = None,
        role_id=None,
        language: str = 'en',
        inviter_user=None,
        **kwargs,
    ):
        """
        Create the local User + UserProfile + role assignment record.

        This is a pure DB operation with no Authentik API calls. Delegates to
        Auth0ManagementClient._create_local_invite_user() to avoid duplicating
        ~60 lines of identical local-DB logic.
        """
        from middleware.auth0_management import get_auth0_management_client
        return get_auth0_management_client()._create_local_invite_user(
            email=email,
            first_name=first_name,
            last_name=last_name,
            org_id=org_id,
            role_id=role_id,
            language=language,
            inviter_user=inviter_user,
            **kwargs,
        )

    # ── Invitation ─────────────────────────────────────────────────────────────

    def _send_authentik_invitation(
        self,
        local_user,
        email: str,
        name: str,
    ) -> Dict[str, Any]:
        """
        Create an Authentik enrollment invitation and email the link to the user.

        Uses POST /api/v3/stages/invitation/invitations/ to generate a one-time
        enrollment URL, then sends it via Django's email backend.
        Parallel to Auth0ManagementClient._send_auth0_invitation().

        Requires AUTHENTIK_INVITATION_FLOW to match the slug of an Authentik
        enrollment flow that has an Invitation Stage bound to it.
        """
        from datetime import datetime, timedelta
        from django.conf import settings as _settings
        from django.core.mail import send_mail
        from django.utils import timezone
        from django.contrib.auth import get_user_model

        User = get_user_model()
        flow_slug = getattr(_settings, 'AUTHENTIK_INVITATION_FLOW', 'default-enrollment')
        expires = (datetime.utcnow() + timedelta(days=7)).isoformat() + 'Z'

        invitation = self._api('POST', 'stages/invitation/invitations/', json={
            'name': f'ams-{local_user.id}',
            'expires': expires,
            'fixed_data': {'email': email, 'name': name},
            'single_use': True,
            'flow': flow_slug,
        })

        invitation_token = str(invitation['pk'])
        enrollment_url = f"{self.base_url}/if/flow/{flow_slug}/?itoken={invitation_token}"

        local_user.auth0_invitation_id = invitation_token
        local_user.invitation_sent_at = timezone.now()
        local_user.invite_status = User.InviteStatus.INVITE_SENT
        local_user.save(update_fields=['auth0_invitation_id', 'invitation_sent_at', 'invite_status'])

        send_mail(
            subject='You have been invited',
            message=(
                f"Hello {name},\n\n"
                f"You have been invited to the Asset Management System.\n"
                f"Click the link below to set up your account:\n\n"
                f"{enrollment_url}\n\n"
                f"This link expires in 7 days."
            ),
            from_email=getattr(_settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
            recipient_list=[email],
            fail_silently=False,
        )

        logger.info(
            "Authentik enrollment invitation sent to %s (token=%s)",
            email, invitation_token,
        )
        return {'id': invitation_token, 'local_user_id': str(local_user.id)}

    def invite_user_to_org(
        self,
        email: str,
        name: str,
        org_id: str,
        inviter_email: Optional[str] = None,
        role_name: str = 'user',
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        company_id: Optional[str] = None,
        inviter_user=None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Create local User record, provision the user in Authentik, and send an
        enrollment invitation email via Authentik's invitation API.

        Flow:
          1. _create_local_invite_user() → DB record
          2. create_user()               → Authentik user (pk → auth0_user_id)
          3. _send_authentik_invitation() → invitation token + enrollment email
        """
        if not first_name or not last_name:
            parts = (name or email).split(' ', 1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) > 1 else ''

        local_user, _ = self._create_local_invite_user(
            email=email,
            first_name=first_name,
            last_name=last_name,
            org_id=org_id,
            role_id=kwargs.get('role_id'),
            language=kwargs.get('language', 'en'),
            inviter_user=inviter_user,
            **{k: v for k, v in kwargs.items() if k not in ('role_id', 'language')},
        )

        try:
            # Pre-create user in Authentik. Store the uuid as the login subject
            # (auth0_user_id, matched against the OIDC 'sub' claim) and the integer
            # pk as idp_reference (used for CRUD/group-membership calls). This lets
            # AuthentikMiddleware link by sub on first login without an email fallback.
            auth_user = self.create_user(email=email, name=name)
            subject, reference = split_authentik_identifiers(auth_user)
            local_user.auth0_user_id = subject
            local_user.idp_reference = reference
            local_user.save(update_fields=['auth0_user_id', 'idp_reference'])

            return self._send_authentik_invitation(local_user, email, name)

        except Exception as exc:
            logger.error("Authentik invitation failed for %s: %s", email, exc, exc_info=True)
            _safe_mark_invite_failed(local_user)
            raise

    # ── Organization (Group) methods ───────────────────────────────────────────

    def create_organization(
        self,
        org_name: str,
        org_display_name: str,
        connection_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create an Authentik group to represent an AMS organisation."""
        return self._api('POST', 'core/groups/', json={'name': org_name, 'is_superuser': False})

    def create_auth0_organization(self, name: str, display_name: str) -> Dict[str, Any]:
        """
        Create an Authentik group.
        Same signature as Auth0ManagementClient.create_auth0_organization.
        Returns {'id': str(group_pk), 'name': name} so callers need no changes.
        """
        group = self.create_organization(name, display_name)
        return {'id': str(group['pk']), 'name': name}

    def update_organization(self, org_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        return self._normalize_group(self._api('PATCH', f'core/groups/{org_id}/', json=update_data))

    def get_organization(self, org_id: str) -> Dict[str, Any]:
        return self._normalize_group(self._api('GET', f'core/groups/{org_id}/'))

    def delete_organization(self, org_id: str) -> bool:
        self._api('DELETE', f'core/groups/{org_id}/')
        return True

    def organization_slug_availability(self, name: str) -> bool:
        """On-prem: no Auth0 org namespace — local DB uniqueness is sufficient."""
        return True

    def organization_exists(self, org_id: str) -> bool:
        try:
            self.get_organization(org_id)
            return True
        except Exception:
            return False

    def list_organizations(
        self,
        page: int = 0,
        per_page: int = 10,
        include_totals: bool = False,
    ) -> Dict[str, Any]:
        result = self._api(
            'GET', 'core/groups/',
            params={'page': page + 1, 'page_size': per_page},
        )
        orgs = [{'id': str(g['pk']), 'name': g['name']} for g in result.get('results', [])]
        if include_totals:
            return {'organizations': orgs, 'total': result.get('count', 0), 'start': page}
        return {'organizations': orgs}

    def get_group_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Look up an Authentik group (e.g. ADMIN_GROUP_NAME) by exact name match."""
        result = self._api('GET', 'core/groups/', params={'name': name})
        results = result.get('results', [])
        return self._normalize_group(results[0]) if results else None

    # ── User ↔ Organisation ────────────────────────────────────────────────────

    def assign_user_to_organization(
        self,
        auth0_user_id: str,
        auth0_org_id: str,
        role_id=None,
    ) -> bool:
        """Add a user to an Authentik group."""
        self._api(
            'POST',
            f'core/groups/{auth0_org_id}/add_user/',
            json={'pk': int(auth0_user_id)},
        )
        return True

    def remove_user_from_organization(self, org_id: str, user_id: str) -> bool:
        """Remove a user from an Authentik group."""
        self._api(
            'POST',
            f'core/groups/{org_id}/remove_user/',
            json={'pk': int(user_id)},
        )
        return True

    def list_organization_members(
        self,
        org_id: str,
        page: int = 0,
        per_page: int = 50,
        include_totals: bool = False,
    ) -> Any:
        group = self._api('GET', f'core/groups/{org_id}/')
        members = [
            {'user_id': str(u['pk']), 'email': u.get('email', '')}
            for u in group.get('users_obj', [])
        ]
        if include_totals:
            return {'members': members, 'total': len(members)}
        return members

    # ── Roles (local DB only — no Authentik concept) ───────────────────────────

    def assign_role(self, user_id: str, role_id: str) -> bool:
        """No-op: AMS roles are managed entirely in the local DB."""
        return True

    def get_role_id(self, role_name: str) -> Optional[str]:
        """Returns None — AMS roles have no Authentik equivalent."""
        return None

    def list_roles(self, **kwargs) -> Dict[str, Any]:
        return {'roles': []}

    def get_admin_role_id(self) -> Optional[str]:
        return None

    # ── Admin users ────────────────────────────────────────────────────────────

    def list_admin_users(self, page: int = 0, per_page: int = 10) -> Dict[str, Any]:
        result = self._api(
            'GET', 'core/users/',
            params={'is_superuser': True, 'page': page + 1, 'page_size': per_page},
        )
        return {'users': result.get('results', []), 'total': result.get('count', 0)}

    # ── WAAD/SSO connections (Auth0-specific — not applicable on on-prem) ──────

    def create_waad_connection(
        self,
        connection_data: Dict[str, Any],
        org_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        raise NotImplementedError(
            "WAAD connections are Auth0/Azure AD specific and not available on on-prem. "
            "Configure Authentik OIDC providers or LDAP sources in the Authentik admin UI instead."
        )

    def enable_waad_connection_for_org(self, org_id: str, connection_id: str) -> Dict[str, Any]:
        raise NotImplementedError(
            "WAAD connections are not available on on-prem."
        )

    def list_waad_connections(self, **kwargs) -> Dict[str, Any]:
        return {'connections': []}

    def connection_name_availability(self, name: str) -> bool:
        """On-prem: no WAAD namespace — always available."""
        return True

    def create_organization_and_invite_admin(
        self,
        org_name: str,
        org_display_name: str,
        admin_email: str,
    ) -> Dict[str, Any]:
        """Create group + admin user in Authentik."""
        group = self.create_organization(org_name, org_display_name)
        return {'org_id': str(group['pk']), 'admin_email': admin_email}

    def invite_user(self, user) -> Dict[str, Any]:
        """Create Authentik user for an already-persisted local User."""
        try:
            name = f"{user.first_name} {user.last_name}".strip() or user.email
            auth_user = self.create_user(email=user.email, name=name)
            from django.contrib.auth import get_user_model
            User = get_user_model()
            subject, reference = split_authentik_identifiers(auth_user)
            user.auth0_user_id = subject          # uuid → OIDC 'sub' login subject
            user.idp_reference = reference          # pk  → CRUD/group-membership calls
            user.is_active = True
            user.invite_status = User.InviteStatus.INVITE_SENT
            user.save(update_fields=['auth0_user_id', 'idp_reference', 'is_active', 'invite_status'])
            return {'user_id': str(auth_user['pk']), 'email': user.email}
        except Exception as exc:
            logger.error("Authentik invite_user failed for %s: %s", user.email, exc, exc_info=True)
            _safe_mark_invite_failed(user)
            raise


# ── Module-level singleton ─────────────────────────────────────────────────────

_authentik_management_instance: Optional[AuthentikManagementClient] = None


def get_authentik_management_client() -> AuthentikManagementClient:
    """Return the process-level AuthentikManagementClient singleton."""
    global _authentik_management_instance
    if _authentik_management_instance is None:
        _authentik_management_instance = AuthentikManagementClient()
    return _authentik_management_instance


# For backwards compatibility

authentik_management = get_authentik_management_client()