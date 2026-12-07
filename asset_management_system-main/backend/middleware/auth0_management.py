"""
Auth0 Management API client for Asset Management System.

This module provides functionality to interact with the Auth0 Management API,
including authentication with client credentials, token caching, and methods
for user creation and role assignment.

Note: Auth0 uses "org_id" in its API responses and metadata, which we consistently
map to "company_id" in our local database.
"""

import json
import logging
import os
import time
from typing import Dict, Any, Optional

import requests
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

# Tenant-aware transaction — used for select_for_update on the 409 conflict path.
try:
    from apps.multi_tenancy import transaction
except ImportError:  # pragma: no cover — only hit outside Django context
    from django.db import transaction

logger = logging.getLogger('apps')


def _safe_mark_invite_failed(user) -> None:
    """
    Best-effort: persist INVITE_FAILED on a user so the retry UI can find them.
    Logs CRITICAL if the save itself fails — at that point only manual DB intervention
    can recover the record.
    """
    from apps.users.models import User as _User
    try:
        user.invite_status = _User.InviteStatus.INVITE_FAILED
        user.save(update_fields=['invite_status'])
    except Exception as e:
        logger.critical(
            f"UNRECOVERABLE: Cannot mark user {user.id} ({user.email}) as "
            f"INVITE_FAILED: {e}. Manual DB intervention required."
        )


class Auth0ManagementClient:
    """
    Client for interacting with the Auth0 Management API.
    
    This client handles authentication with client credentials,
    token caching, and provides methods for user creation and role assignment.
    """
    
    # Cache key for the Auth0 Management API token
    TOKEN_CACHE_KEY = 'auth0_management_token'
    
    def __init__(self):
        """Initialize the Auth0 Management API client."""
        self.domain = getattr(settings, 'AUTH0_DOMAIN', None)
        self.client_id = getattr(settings, 'AUTH0_MANAGEMENT_CLIENT_ID', None)
        self.client_secret = getattr(settings, 'AUTH0_MANAGEMENT_CLIENT_SECRET', None)
        
        # Check if required settings are available
        if not all([self.domain, self.client_id, self.client_secret]):
            logger.warning(
                "Auth0 Management API settings are missing. "
                "Make sure AUTH0_DOMAIN, AUTH0_MANAGEMENT_CLIENT_ID, and "
                "AUTH0_MANAGEMENT_CLIENT_SECRET are defined in settings."
            )
        
        self.audience = f"https://{self.domain}/api/v2/" if self.domain else None
    
    def get_token(self) -> str:
        """
        Get an access token for the Auth0 Management API.
        
        This method first checks if a valid token is cached. If not,
        it requests a new token using client credentials and caches it.
        
        Returns:
            str: The access token.
        
        Raises:
            Exception: If token retrieval fails or if required settings are missing.
        """
        # Check if required settings are available
        if not all([self.domain, self.client_id, self.client_secret, self.audience]):
            error_msg = "Auth0 Management API settings are missing. Cannot get token."
            logger.error(error_msg)
            raise ValueError(error_msg)
            
        # Check if token is cached
        cached_token = cache.get(self.TOKEN_CACHE_KEY)
        if cached_token:
            return cached_token
        
        # If not cached or expired, get a new token
        try:
            payload = {
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'audience': self.audience,
                'grant_type': 'client_credentials'
            }
            
            response = requests.post(
                f"https://{self.domain}/oauth/token",
                json=payload,
                headers={'Content-Type': 'application/json'}
            )
            
            response.raise_for_status()
            token_data = response.json()
            
            # Cache the token (valid for 24h, but we'll cache for 23h to be safe)
            access_token = token_data['access_token']
            cache.set(self.TOKEN_CACHE_KEY, access_token, 23 * 60 * 60)
            
            return access_token
        
        except Exception as e:
            logger.error(f"Failed to get Auth0 Management API token: {str(e)}")
            raise
    
    def create_user(self, email: str, password: str, name: str, company_id: str) -> Dict[str, Any]:
        """
        Create a new user in Auth0.
        
        Args:
            email: The user's email address.
            password: The user's password.
            name: The user's full name.
            company_id: The ID of the company the user belongs to.
            
        Returns:
            Dict[str, Any]: The created user data from Auth0.
            
        Raises:
            Exception: If user creation fails.
        """
        try:
            token = self.get_token()
            
            # Prepare user data
            user_data = {
                'email': email,
                'password': password,
                'name': name,
                'connection': 'Username-Password-Authentication',
                'app_metadata': {
                    'company_id': company_id
                }
            }
            
            # Create user in Auth0
            response = requests.post(
                f"{self.audience}users",
                json=user_data,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to create user in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise
    
    def create_role(self, role_name: str, description: str = "") -> dict:
        """
        Create a new role in Auth0.

        Args:
            role_name: The name of the role to create.
            description: An optional description for the role.

        Returns:
            dict: The created role data from Auth0.

        Raises:
            Exception: If role creation fails.
        """
        try:
            token = self.get_token()
            payload = {
                "name": role_name.lower(),
                "description": description
            }
            response = requests.post(
                f"{self.audience}roles",
                json=payload,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to create role in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

    def assign_role(self, user_id: str, role_id: str) -> bool:
        """
        Assign a role to a user in Auth0.
        
        Args:
            user_id: The Auth0 user ID.
            role_id: The Auth0 role ID to assign.
            
        Returns:
            bool: True if successful, False otherwise.
            
        Raises:
            Exception: If role assignment fails.
        """
        try:
            token = self.get_token()
            
            # Assign role to user
            response = requests.post(
                f"{self.audience}users/{user_id}/roles",
                json={'roles': [role_id]},
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            return True
            
        except Exception as e:
            logger.error(f"Failed to assign role to user in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise
    
    def get_role_id(self, role_name: str) -> Optional[str]:
        """
        Get the ID of a role by name.
        
        Args:
            role_name: The name of the role to find.
            
        Returns:
            Optional[str]: The role ID if found, None otherwise.
            
        Raises:
            Exception: If role retrieval fails.
        """
        try:
            
            # Get all roles
            roles = self.list_roles()
            
            # Find the role with the given name
            for role in roles:
                if role['name'] == role_name:
                    return role['id']
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get role ID from Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

    def list_roles(self, **kwargs) -> Dict[str, Any]:
        """
        List roles from Auth0 with optional pagination.

        kwargs:
            page: The page number (0-based, default 0).
            per_page: The number of items per page (max 100, default 50).

        Returns:
            Dict[str, Any]: The paginated list of roles from Auth0.

        Raises:
            Exception: If role retrieval fails.
        """
        try:
            token = self.get_token()
            params = {}
            
            response = requests.get(
                f"{self.audience}roles",
                params=params,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to list roles from Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

    def create_user_with_role(self, email: str, password: str, name: str, company_id: str, role_name: str = 'user') -> Dict[str, Any]:
        """
        Create a new user in Auth0 and assign a role.
        
        This is a convenience method that combines user creation and role assignment.
        
        Args:
            email: The user's email address.
            password: The user's password.
            name: The user's full name.
            company_id: The ID of the company the user belongs to.
            role_name: The name of the role to assign (default: 'user').
            
        Returns:
            Dict[str, Any]: The created user data from Auth0.
            
        Raises:
            Exception: If user creation or role assignment fails.
        """
        # Create user
        user = self.create_user(email, password, name, company_id)
        
        # Get role ID
        role_id = self.get_role_id(role_name)
        if not role_id:
            logger.error(f"Role '{role_name}' not found in Auth0")
            raise ValueError(f"Role '{role_name}' not found in Auth0")
        
        # Assign role
        self.assign_role(user['user_id'], role_id)
        
        return user
    
    def _create_local_invite_user(self, email: str, first_name: str, last_name: str,
                                   org_id: str = None, role_id=None, language: str = 'en',
                                   inviter_user=None, **kwargs):
        """
        Create (or retrieve) the local User record for an invited user.

        Uses get_or_create so the method is idempotent — safe to call again on retry.
        Returns (user, created) where `created` is True only for brand-new records.
        """
        from django.contrib.auth import get_user_model
        from django.utils import timezone
        from apps.company.models import Company
        from apps.users.models import UserRoleAssignment, UserProfile

        User = get_user_model()

        try:
            company = Company.objects.filter(organization_id=org_id).first() if org_id else None
        except Exception:
            company = None

        user_defaults = {
            'first_name': first_name,
            'last_name': last_name,
            'is_active': False,
            'invitation_sent_at': timezone.now(),
            'company': company,
            'reporting_manager_id': kwargs.get('reporting_manager_id'),
            'employee_id': kwargs.get('employee_id', ''),
            'phone_number': kwargs.get('phone_number', ''),
            # `or ''`: the column is NOT NULL and bulk upload passes None for a blank cell.
            'position': kwargs.get('position') or '',
        }

        user, created = User.objects.get_or_create(username=email, defaults={**user_defaults, 'email': email})

        if created:
            if role_id:
                UserRoleAssignment.objects.create(
                    user=user,
                    role_id=role_id,
                    created_at=timezone.now(),
                    created_by=inviter_user,  # the admin who triggered the invite
                )
            UserProfile.objects.get_or_create(user=user, defaults={'language': language})
            logger.info(f"Local invite user created: {email}")
        else:
            logger.info(f"Local invite user already exists, reusing: {email}")

        return user, created

    def _send_auth0_invitation(self, user, org_id: str, inviter_email: str = None,
                                role_name: str = 'user', company_id: str = None) -> Dict[str, Any]:
        """
        Send an Auth0 organization invitation for an already-persisted local User.

        Handles 409 Conflict by detecting if the email already belongs to an Auth0 user
        and adding them directly as an org member (no invitation email needed).

        Updates user.auth0_invitation_id / user.invite_status on success.
        Raises on unrecoverable errors so the caller can compensate.
        """
        from django.utils import timezone
        from apps.users.models import User as _User

        token = self.get_token()

        auth0_role_ids = []
        if role_name:
            auth0_role_id = self.get_role_id(role_name)
            if not auth0_role_id:
                raise ValueError(f"Role '{role_name}' not found in Auth0")
            auth0_role_ids.append(auth0_role_id)

        connection_id = self._get_connection_id('Username-Password-Authentication')
        if not connection_id:
            raise ValueError("Connection 'Username-Password-Authentication' not found in Auth0")

        invitation_payload = {
            "invitee": {"email": user.email},
            "client_id": getattr(settings, 'AUTH0_CLIENT_ID', None),
            "connection_id": connection_id,
            "send_invitation_email": True,
            "inviter": {"name": inviter_email or "System Administrator"},
            "app_metadata": {
                "local_user_id": str(user.id),
                "company_id": company_id,
            },
        }
        if auth0_role_ids:
            invitation_payload["roles"] = auth0_role_ids

        response = requests.post(
            f"{self.audience}organizations/{org_id}/invitations",
            json=invitation_payload,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {token}',
            },
        )

        if response.status_code == 409:
            # User already exists in Auth0 — add as org member directly
            logger.info(f"Auth0 409 for {user.email}: checking for existing Auth0 user to bind")
            existing_auth0_user = self.get_auth0_user_by_email(user.email)
            if existing_auth0_user:
                auth0_user_id = existing_auth0_user['user_id']
                logger.info(f"Found existing Auth0 user {auth0_user_id} for {user.email}, adding to org {org_id}")

                add_resp = requests.post(
                    f"{self.audience}organizations/{org_id}/members",
                    json={"members": [auth0_user_id]},
                    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'},
                )
                add_resp.raise_for_status()

                if auth0_role_ids:
                    role_resp = requests.post(
                        f"{self.audience}organizations/{org_id}/members/{auth0_user_id}/roles",
                        json={"roles": auth0_role_ids},
                        headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'},
                    )
                    role_resp.raise_for_status()

                # select_for_update prevents a concurrent retry from writing the same
                # fields simultaneously and producing a last-write-wins race condition.
                try:
                    with transaction.atomic():
                        locked_user = _User.objects.select_for_update().get(pk=user.pk)
                        locked_user.auth0_user_id = auth0_user_id
                        locked_user.is_active = True
                        locked_user.invitation_sent_at = None
                        locked_user.invite_status = _User.InviteStatus.INVITE_SENT
                        locked_user.save(update_fields=[
                            'auth0_user_id', 'is_active', 'invitation_sent_at', 'invite_status'
                        ])
                except Exception as save_err:
                    logger.critical(
                        f"BIND_DB_FAIL: Auth0 user {auth0_user_id} was added to org {org_id} "
                        f"for {user.email} but DB update failed: {save_err}. "
                        "Celery will retry — 409 path will re-attempt the save."
                    )
                    raise

                logger.info(f"Existing Auth0 user {user.email} bound to org and activated")
                self._notify_cross_tenant_access(locked_user, org_id)
                return {'bound_existing_user': True, 'auth0_user_id': auth0_user_id, 'local_user_id': str(user.id)}
            else:
                # 409 but no user found — duplicate pending invitation
                raise ValueError(
                    f"Auth0 returned 409 for {user.email} but no existing user found. "
                    "A pending invitation may already exist."
                )

        response.raise_for_status()
        invitation_data = response.json()

        try:
            user.auth0_invitation_id = invitation_data.get('ticket_id')
            # Refreshed on every send, not just the first: the new Auth0 invitation
            # carries its own 7-day expiry, and is_invitation_expired() derives that
            # expiry from invitation_sent_at.
            user.invitation_sent_at = timezone.now()
            user.invite_status = _User.InviteStatus.INVITE_SENT
            user.save(update_fields=['auth0_invitation_id', 'invitation_sent_at', 'invite_status'])
        except Exception as save_err:
            logger.critical(
                f"INVITE_SENT_DB_FAIL: Auth0 invite was sent for {user.email} "
                f"(ticket={invitation_data.get('ticket_id')}) but DB update failed: {save_err}. "
                "Celery will retry — 409 path will reconcile on the next attempt."
            )
            raise  # re-raise → Celery retry → Auth0 returns 409 → 409 path heals it

        return {**invitation_data, 'local_user_id': str(user.id)}

    def _notify_cross_tenant_access(self, user, org_id: str) -> None:
        """
        Send a plain notification email when a user is added to a new org via
        the 409 cross-tenant bind path.  Auth0 does not send any email in this
        case (no invitation ticket is issued), so we notify manually.

        Failures are logged but never propagated — the bind already succeeded.
        """
        try:
            from apps.company.models import Company
            from apps.core.email_backends.manager import MailManager

            company = Company.objects.filter(organization_id=org_id).first()
            org_name = company.name if company else "a new organization"
            login_url = getattr(settings, 'FRONTEND_URL', '').rstrip('/')

            first_name = user.first_name or user.email.split('@')[0]

            html_body = f"""
            <p>Hi {first_name},</p>
            <p>
                You have been granted access to <strong>{org_name}</strong>.
                You can log in using your existing credentials.
            </p>
            {"<p><a href='" + login_url + "'>Log in now</a></p>" if login_url else ""}
            <p>If you have any questions, please contact your administrator.</p>
            """

            text_body = (
                f"Hi {first_name},\n\n"
                f"You have been granted access to {org_name}. "
                f"You can log in using your existing credentials."
                + (f"\n\nLog in: {login_url}" if login_url else "")
                + "\n\nIf you have any questions, please contact your administrator."
            )

            sent = MailManager.send(
                to=user.email,
                subject=f"You've been added to {org_name}",
                html_body=html_body,
                text_body=text_body,
            )
            if sent:
                logger.info(f"Cross-tenant access notification sent to {user.email} for org {org_id}")
            else:
                logger.warning(f"Cross-tenant access notification failed (send returned False) for {user.email}")
        except Exception as notify_err:
            logger.error(
                f"Failed to send cross-tenant access notification to {user.email} "
                f"for org {org_id}: {notify_err}"
            )

    def invite_user_to_org(self, email: str, name: str, org_id: str, inviter_email: str = None,
                           role_name: str = 'user', first_name: str = None, last_name: str = None,
                           company_id: str = None, inviter_user=None, **kwargs) -> Dict[str, Any]:
        """
        Invite a user to an Auth0 organization and store in local database.

        Flow:
        1. Create (or retrieve) local User record — idempotent via get_or_create
        2. Send Auth0 org invitation (or bind existing Auth0 user if 409)
        3. On Auth0 failure:
           - Newly created user: attempt compensating delete; if that also fails, mark
             INVITE_FAILED so the retry UI can surface the record.
           - Pre-existing user: mark INVITE_FAILED (don't delete — data was already there).
        """
        if not first_name or not last_name:
            name_parts = name.split(' ', 1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ''

        user, created = self._create_local_invite_user(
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
            return self._send_auth0_invitation(
                user=user,
                org_id=org_id,
                inviter_email=inviter_email,
                role_name=role_name,
                company_id=company_id,
            )
        except Exception as e:
            error_context = {
                "action": "invite_user_to_org",
                "email": email,
                "org_id": org_id,
                "status": "failed",
                "error_type": type(e).__name__,
                "error_message": str(e),
            }
            if created:
                logger.warning(
                    f"Auth0 invite failed for newly created user {email}, attempting compensating delete. "
                    f"Error: {e}"
                )
                try:
                    user.delete()
                except Exception as delete_err:
                    logger.critical(
                        f"ORPHANED_USER: user {user.id} ({email}) could not be cleaned up after "
                        f"Auth0 failure. Marking INVITE_FAILED for admin retry. "
                        f"Auth0 error: {e}. Delete error: {delete_err}"
                    )
                    _safe_mark_invite_failed(user)
            else:
                # Pre-existing user — never delete, mark failed so admin can retry via UI
                _safe_mark_invite_failed(user)

            logger.error(f"Failed to invite user to organization in Auth0: {str(e)}", extra=error_context)
            raise

    def invite_user_to_org_v1(self, *args, **kwargs):
        raise NotImplementedError(
            "invite_user_to_org_v1 has been removed. Use invite_user_to_org()."
        )

    def invite_user(self, user: object) -> Dict[str, Any]:
        """
        Invite an already-persisted User to their company's Auth0 org.

        Delegates to _send_auth0_invitation() so that invite_status tracking,
        409 handling, and save robustness are consistent with the rest of the
        invite flows.
        """
        userrole_instance = user.role_assignments.first()
        auth0_role_name = userrole_instance.role.role_type if userrole_instance else 'user'

        return self._send_auth0_invitation(
            user=user,
            org_id=str(user.company.organization_id),
            inviter_email=None,
            role_name=auth0_role_name,
            company_id=str(user.company_id),
        )

    def _find_invitation_id_by_ticket(self, org_id: str, ticket_id: str, max_pages: int = 10) -> Optional[str]:
        """
        Resolve an Auth0 organization invitation's `id` from its `ticket_id`.

        The invitation object has two distinct identifiers: `ticket_id` (embedded in the
        invitation email URL, and what we persist as user.auth0_invitation_id) and `id`
        (what the GET/DELETE-by-invitation_id endpoints actually require). The list
        endpoint has no server-side filter for either, so this pages through and matches
        client-side.

        Note: `ticket_id` is not in Auth0's `fields` whitelist for this endpoint
        (passing it returns 400), so full invitation objects are fetched instead.
        """
        token = self.get_token()
        per_page = 100

        for page in range(max_pages):
            response = requests.get(
                f"{self.audience}organizations/{org_id}/invitations",
                params={
                    'page': page,
                    'per_page': per_page,
                },
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}',
                },
            )
            response.raise_for_status()
            invitations = response.json()

            if not invitations:
                return None

            for invitation in invitations:
                if invitation.get('ticket_id') == ticket_id:
                    return invitation.get('id')

            if len(invitations) < per_page:
                return None

        return None

    def delete_organization_invitation(self, org_id: str, invitation_id: str) -> bool:
        """
        Delete a pending organization invitation by its Auth0 invitation `id`.

        A 404 means the invitation is already gone (expired or previously deleted/accepted)
        and is treated as success rather than an error.
        """
        token = self.get_token()

        response = requests.delete(
            f"{self.audience}organizations/{org_id}/invitations/{invitation_id}",
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {token}',
            },
        )

        if response.status_code == 404:
            logger.info(f"Auth0 invitation {invitation_id} in org {org_id} already gone (404)")
            return True

        response.raise_for_status()
        return True

    def resend_invitation(self, user: object) -> Dict[str, Any]:
        """
        Re-send an Auth0 organization invitation for a user already invited once.

        Auth0 has no dedicated "resend" endpoint. This sends a fresh invitation first
        (via invite_user(), which keeps auth0_invitation_id / invite_status tracking
        consistent with every other invite path) and only afterwards best-effort deletes
        the previous pending invitation — so a cleanup failure never leaves the user
        without a working invitation link.
        """
        if not user.company or not user.company.organization_id:
            raise ValueError(f"User {user.email} has no associated company with an Auth0 org.")

        stale_ticket_id = user.auth0_invitation_id
        org_id = str(user.company.organization_id)

        result = self.invite_user(user)

        if stale_ticket_id and stale_ticket_id != user.auth0_invitation_id:
            try:
                stale_invitation_id = self._find_invitation_id_by_ticket(org_id, stale_ticket_id)
                if stale_invitation_id:
                    self.delete_organization_invitation(org_id, stale_invitation_id)
                    logger.info(
                        f"Deleted stale Auth0 invitation for {user.email} "
                        f"(invitation_id={stale_invitation_id})"
                    )
                else:
                    logger.info(
                        f"Stale Auth0 invitation for {user.email} not found in org {org_id} "
                        "(likely already expired or removed)."
                    )
            except Exception as cleanup_err:
                # Best-effort only — the new invitation already succeeded, so a cleanup
                # failure must not fail the resend request.
                logger.warning(
                    f"Failed to delete stale Auth0 invitation for {user.email} "
                    f"(ticket_id={stale_ticket_id}): {cleanup_err}"
                )

        return result

    def _get_connection_id(self, connection_name: str) -> Optional[str]:
        """
        Get the ID of a connection by name, caching the result for 24 hours.

        Connection IDs are stable and never change in practice. Caching prevents
        one redundant GET /connections API call per user invite task.
        """
        cache_key = f'auth0_connection_id_{connection_name}'
        cached = cache.get(cache_key)
        if cached:
            return cached

        try:
            token = self.get_token()

            response = requests.get(
                f"{self.audience}connections",
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )

            response.raise_for_status()
            connections = response.json()

            for connection in connections:
                if connection['name'] == connection_name:
                    cache.set(cache_key, connection['id'], 24 * 60 * 60)
                    return connection['id']

            return None

        except Exception as e:
            logger.error(f"Failed to get connection ID from Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise
    
    def create_organization(self, org_name: str, org_display_name: str, connection_id: str = None) -> Dict[str, Any]:
        """
        Create a new organization in Auth0.
        
        Args:
            org_name: The unique name of the organization.
            org_display_name: The display name of the organization.
            connection_id: The ID of the connection to enable for the organization (optional).
            
        Returns:
            Dict[str, Any]: The created organization data from Auth0.
            
        Raises:
            Exception: If organization creation fails.
        """
        try:
            token = self.get_token()
            
            # Prepare organization data
            org_data = {
                'name': org_name,
                'display_name': org_display_name
            }
            
            # Add enabled connections if connection_id is provided
            if connection_id:
                org_data['enabled_connections'] = [
                    {
                        "connection_id": connection_id,
                        "assign_membership_on_login": True,
                        "show_as_button": True,
                        "is_signup_enabled": True
                    }
                ]
            
            # Create organization in Auth0
            response = requests.post(
                f"{self.audience}organizations",
                json=org_data,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to create organization in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise
    
    def create_organization_and_invite_admin(self, org_name: str, org_display_name: str, admin_email: str) -> Dict[str, Any]:
        """
        Create a new organization in Auth0 and invite an admin user.
        
        Args:
            org_name: The unique name of the organization.
            org_display_name: The display name of the organization.
            admin_email: The email of the admin user to invite.
            
        Returns:
            Dict[str, Any]: A dictionary containing the organization ID (Auth0's "org_id" which maps to
                           "company_id" in our local database), user ID, invitation ID, and status message.
            
        Raises:
            Exception: If organization creation or admin invitation fails.
        """
        try:
            # Get connection ID for Username-Password-Authentication
            connection_id = self._get_connection_id('Username-Password-Authentication')
            if not connection_id:
                raise ValueError("Connection 'Username-Password-Authentication' not found in Auth0")
            
            # Create organization with enabled connection
            organization = self.create_organization(org_name, org_display_name, connection_id)
            org_id = organization.get('id')
            
            # Use the existing invite_user_to_org method to invite the admin user
            invitation = self.invite_user_to_org(
                email=admin_email,
                name="Admin User",  # Generic name since we don't have the actual name
                org_id=org_id,
                inviter_email=None,  # Use default "System Administrator"
                role_name='admin'
            )
            
            # Get user ID from the invitation if available
            user_id = None
            if 'invitee' in invitation and 'user_id' in invitation['invitee']:
                user_id = invitation['invitee']['user_id']
            
            # Return success data
            return {
                'organization_id': org_id,
                'user_id': user_id,
                'invitation_id': invitation.get('id'),
                'message': 'Organization created and admin invited successfully'
            }
            
        except Exception as e:
            logger.error(f"Failed to create organization and invite admin in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

    def update_organization(self, org_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update an organization's information in Auth0.

        Args:
            org_id: The Auth0 organization ID.
            update_data: A dictionary of fields to update (e.g., {'display_name': 'New Name'}).

        Returns:
            Dict[str, Any]: The updated organization data from Auth0.

        Raises:
            Exception: If organization update fails.
        """
        try:
            token = self.get_token()
            response = requests.patch(
                f"{self.audience}organizations/{org_id}",
                json=update_data,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to update organization in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

    def get_organization(self, org_id) -> Dict[str, Any]:
        try:
            # Validate organization ID format
            import re
            if not re.match(r'^org_[a-zA-Z0-9]+$', org_id):
                logger.error(f"Invalid Auth0 organization ID format: {org_id}")
                raise ValueError(f"Invalid Auth0 organization ID format: '{org_id}'. Organization IDs must start with 'org_' followed by alphanumeric characters.")
            
            token = self.get_token()
            # Get organization from Auth0
            response = requests.get(
                f"{self.audience}organizations/{org_id}",
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get organization from Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

    def list_organizations(self, page: int = 0, per_page: int = 10, include_totals=False) -> Dict[str, Any]:
        """
        List organizations from Auth0 with pagination.
        
        Args:
            page: The page number (0-based).
            per_page: The number of items per page (max 100).
            
        Returns:
            Dict[str, Any]: The paginated list of organizations from Auth0. Note that each organization
                           has an "id" field which is Auth0's "org_id" and maps to "company_id" in our local database.
            
        Raises:
            Exception: If organization retrieval fails.
        """
        try:
            token = self.get_token()
            
            # Validate pagination parameters
            page = max(0, int(page))  # Ensure page is non-negative
            per_page = min(100, max(1, int(per_page)))  # Ensure per_page is between 1 and 100
            
            # Get organizations with pagination
            response = requests.get(
                f"{self.audience}organizations",
                params={
                    'page': page,
                    'per_page': per_page,
                    'include_totals': str(include_totals).lower()
                },
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to list organizations from Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

    def organization_slug_availability(self, name: str) -> bool:
        """
        Check if an organization slug (name) is available in Auth0.
        
        Args:
            name: The organization name to check.

        Returns:
            bool: True if the slug is available, False if taken.    
                (If exception occurs, we assume not available to be safe.)
            
        """

        try:

            organizations = []

            # getting the first page
            response = self.list_organizations(per_page=100, include_totals=True)
            for page in range(0, response.get('total', 0) // 100 + 1):
                data = self.list_organizations(page=page, per_page=100)
                
                organizations.extend(data)

            # Check if any organization has the given name
            for org in organizations:
                if org['name'] == name:
                    return False
                
            return True
        
        except Exception as e:
            logger.error(f"Failed to check organization slug availability in Auth0: {str(e)}")          
            return False

    def organization_exists(self, org_id: str) -> bool:
        """
        Check if an organization is available in Auth0.
        
        Args:
            org_id: The organization id to check.

        Returns:
            bool: True if the organization exists, False if not.
                (If exception occurs, we assume not available to be safe.)
            
        """

        try:

            organizations = []

            # getting the first page
            response = self.list_organizations(per_page=100, include_totals=True)
            for page in range(0, response.get('total', 0) // 100 + 1):
                data = self.list_organizations(page=page, per_page=100)
                
                organizations.extend(data)

            # Check if any organization has the given ID
            for org in organizations:
                if org['id'] == org_id:
                    return False
                
            return True
        
        except Exception as e:
            logger.error(f"Failed to check organization slug availability in Auth0: {str(e)}")          
            return False

    
    def get_admin_role_id(self) -> Optional[str]:
        """
        Get the ID of the Admin role.
        
        This method caches the role ID to avoid repeated API calls.
        
        Returns:
            Optional[str]: The Admin role ID if found, None otherwise.
            
        Raises:
            ValueError: If the Admin role is not found in Auth0.
            Exception: If role retrieval fails.
        """
        # Check if role ID is cached
        admin_role_id = cache.get('auth0_admin_role_id')
        if admin_role_id:
            return admin_role_id
            
        # If not cached, get the role ID
        try:
            token = self.get_token()
            
            # Get roles with name filter for Admin
            response = requests.get(
                f"{self.audience}roles",
                params={
                    'name_filter': 'admin'
                },
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            roles = response.json()
            
            # Find the Admin role
            for role in roles:
                if role['name'] == 'admin':
                    # Cache the role ID for 24 hours
                    cache.set('auth0_admin_role_id', role['id'], 24 * 60 * 60)
                    return role['id']
            
            # If we get here, the Admin role was not found
            logger.warning(
                "Admin role not found in Auth0. This role is required for the admin users listing feature.",
                extra={
                    "action": "auth0_admin_role_check",
                    "status": "not_found"
                }
            )
            return None
            
        except Exception as e:
            logger.error(f"Failed to get Admin role ID from Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise
    
    def get_user_by_id(self, user_id: str) -> Dict[str, Any]:
        """
        Get a user's profile from Auth0 by user ID.
        
        Args:
            user_id: The Auth0 user ID.
            
        Returns:
            Dict[str, Any]: The user profile data from Auth0.
            
        Raises:
            Exception: If user retrieval fails.
        """
        try:
            token = self.get_token()
            
            # Get user from Auth0
            response = requests.get(
                f"{self.audience}users/{user_id}",
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to get user profile from Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise
    
    def reset_password(self, user_id: str, new_password: str) -> None:
        """
        Force-set a user's password immediately (admin-triggered reset).

        user_id must be the Auth0 user_id (idp_user_id / auth0_user_id on the
        local User model). Mirrors AuthentikManagementClient.reset_password so
        callers can switch via get_management_client() with no further code
        changes.
        """
        self.update_user_by_id(user_id, {
            "password": new_password,
            "connection": "Username-Password-Authentication",
        })

    def update_user_by_id(self, user_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update a user's profile in Auth0.

        Args:
            user_id: The Auth0 user ID.
            update_data: A dictionary of fields to update (e.g., {"name": "New Name"}).

        Returns:
            Dict[str, Any]: The updated user profile data from Auth0.

        Raises:
            Exception: If user update fails.
        """
        try:
            token = self.get_token()

            response = requests.patch(
                f"{self.audience}users/{user_id}",
                json=update_data,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )

            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Failed to update user in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise
    
    def list_admin_users(self, page: int = 0, per_page: int = 10) -> Dict[str, Any]:
        """
        List users with the Admin role from Auth0 with pagination.
        
        Args:
            page: The page number (0-based).
            per_page: The number of items per page (max 100).
            
        Returns:
            Dict[str, Any]: The paginated list of admin users from Auth0.
            
        Raises:
            Exception: If user retrieval fails.
        """
        try:
            token = self.get_token()
            
            # Validate pagination parameters
            page = max(0, int(page))  # Ensure page is non-negative
            per_page = min(100, max(1, int(per_page)))  # Ensure per_page is between 1 and 100
            
            # Get the Admin role ID
            role_id = self.get_admin_role_id()
            if not role_id:
                raise ValueError(
                    "Admin role not found in Auth0. This role is required for listing admin users. "
                    "Please ensure the 'Admin' role is created in your Auth0 tenant."
                )
            
            # Get users with the Admin role
            response = requests.get(
                f"{self.audience}roles/{role_id}/users",
                params={
                    'page': page,
                    'per_page': per_page,
                    'include_totals': 'true'
                },
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            result = response.json()
            print(result)
            # Transform the response to match the expected format
            users_data = []
            for user in result.get('users', []):
                users_data.append({
                    'user_id': user.get('user_id'),
                    'email': user.get('email'),
                    'name': user.get('name'),
                    'created_at': user.get('created_at')
                })
            
            # Return the transformed response
            return {
                'start': page,
                'limit': per_page,
                'length': len(users_data),
                'total': result.get('total', 0),
                'users': users_data
            }
            
        except Exception as e:
            logger.error(f"Failed to list admin users from Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise
    
    def create_auth0_organization(self, name, display_name):
        """
        Create an organization in Auth0 using Management API
        
        Args:
            name: The name of the organization (will be slugified)
            display_name: The display name of the organization
            
        Returns:
            Dict[str, Any]: The created organization data from Auth0
        """
        token = self.get_token()
        
        # Slugify the name for Auth0 organization name (no spaces, special chars)
        import re
        from django.utils.text import slugify
        
        # Slugify and ensure it only contains allowed characters
        slug_name = slugify(name)
        # Further clean to ensure only alphanumeric, hyphens, and underscores
        slug_name = re.sub(r'[^a-zA-Z0-9-]', '', slug_name)
        
        # Get connection ID for Username-Password-Authentication
        connection_id = self._get_connection_id('Username-Password-Authentication')
        
        org_data = {
            "name": slug_name,  # Slugified name as unique identifier
            "display_name": display_name,  # Human-readable name
            "enabled_connections": [
                {
                    "connection_id": connection_id,
                    "assign_membership_on_login": True
                }
            ]
        }
        
        response = requests.post(
            f"{self.audience}organizations",
            json=org_data,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {token}'
            }
        )
        
        response.raise_for_status()
        return response.json()
    
    def create_auth0_user(self, email, password, first_name, last_name):
        """
        Create a user in Auth0 with direct password setup
        
        Args:
            email: The user's email address
            password: The user's password
            first_name: The user's first name
            last_name: The user's last name
            
        Returns:
            Dict[str, Any]: The created user data from Auth0
        """
        token = self.get_token()
        
        user_data = {
            "email": email,
            "password": password,
            "given_name": first_name,
            "family_name": last_name,
            "name": f"{first_name} {last_name}",
            "connection": "Username-Password-Authentication",
            "email_verified": True  # Set to true to avoid verification step
        }
        
        response = requests.post(
            f"{self.audience}users",
            json=user_data,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {token}'
            }
        )
        
        response.raise_for_status()
        return response.json()
    
    def check_user_availability(self, email: str, connection: str = "Username-Password-Authentication") -> bool:
        """
        Check if a user email is available (not already registered) in Auth0.
        
        Args:
            email: The email address to check
            connection: The Auth0 connection name (default: Username-Password-Authentication)
            
        Returns:
            bool: True if email is available (user doesn't exist), False if email is taken
                Returns False on API failures on safe side.
        """
        try:
            token = self.get_token()
            
            # Build the search query
            query = f'email:"{email}" AND identities.connection:"{connection}"'
            
            response = requests.get(
                f"{self.audience}users",
                params={
                    'q': query,
                    'search_engine': 'v3'
                },
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                },
                timeout=10
            )
            
            # If API call fails, return True to allow registration attempt
            if not response.ok:
                logger.warning(
                    f"Auth0 user availability check failed with status {response.status_code}: {response.text}"
                )
                return False
            
            users = response.json()
            
            # If no users found, email is available
            if not users or len(users) == 0:
                logger.info(f"Email {email} is available in Auth0")
                return True
            
            # If users found, email is taken
            logger.info(f"Email {email} already exists in Auth0")
            return False
            
        except requests.exceptions.Timeout:
            logger.warning(f"Auth0 API timeout while checking user availability for {email}")
            return False
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Auth0 API error while checking user availability: {str(e)}")
            return False
            
        except Exception as e:
            logger.error(f"Unexpected error checking user availability in Auth0: {str(e)}")
            return False

    def get_auth0_user_by_email(self, email: str) -> dict | None:
        """
        Search Auth0 for a user by email address.

        Returns the first matching user dict (includes 'user_id') or None if not found.
        """
        try:
            token = self.get_token()
            query = f'email:"{email}" AND identities.connection:"Username-Password-Authentication"'
            response = requests.get(
                f"{self.audience}users",
                params={'q': query, 'search_engine': 'v3'},
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                },
                timeout=10
            )
            if not response.ok:
                logger.warning(f"Auth0 user search failed ({response.status_code}): {response.text}")
                return None
            users = response.json()
            return users[0] if users else None
        except Exception as e:
            logger.error(f"Error searching Auth0 for user by email: {str(e)}")
            return None

    def get_user_organizations(self, auth0_user_id: str,
                               page: int = 0, per_page: int = 100) -> list:
        """
        Return all Auth0 organizations a user belongs to.

        Used before deletion to decide whether to fully delete the Auth0 account
        (single-org user) or only remove them from the current org (multi-tenant user).
        """
        try:
            token = self.get_token()
            response = requests.get(
                f"{self.audience}users/{auth0_user_id}/organizations",
                params={'page': page, 'per_page': per_page},
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}',
                },
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()
            # Auth0 returns a plain list when include_totals is omitted
            return data if isinstance(data, list) else data.get('organizations', [])
        except Exception as e:
            logger.error(f"Failed to list organizations for Auth0 user {auth0_user_id}: {e}")
            raise

    def assign_user_to_organization(self, auth0_user_id, auth0_org_id, role_id):
        """
        Assign user to organization with specific role
        
        Args:
            auth0_user_id: The Auth0 user ID
            auth0_org_id: The Auth0 organization ID
            role_id: The local role ID
            
        Returns:
            bool: True if successful
        """
        token = self.get_token()
        
        # Get Auth0 role ID that corresponds to the local role_id
        from apps.users.models import Role
        try:
            role = Role.objects.get(id=role_id)
            role_name = role.name
        except Role.DoesNotExist:
            raise ValueError(f"Role with ID {role_id} not found")
        
        # Get Auth0 role ID
        auth0_role_id = self.get_role_id(role_name)
        if not auth0_role_id:
            raise ValueError(f"Auth0 role with name '{role_name}' not found")
        
        # Add user to organization
        response = requests.post(
            f"{self.audience}organizations/{auth0_org_id}/members",
            json={"members": [auth0_user_id]},
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {token}'
            }
        )
        response.raise_for_status()
        
        # Assign role to user in organization
        response = requests.post(
            f"{self.audience}organizations/{auth0_org_id}/members/{auth0_user_id}/roles",
            json={"roles": [auth0_role_id]},
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {token}'
            }
        )
        response.raise_for_status()
        
        return True
       
    def delete_user(self, user_id):
        """
        Delete a user from Auth0 by user ID. (On success, no content is returned else raises an error)

        Args:
            user_id: The Auth0 user ID.

        Returns:
            None
        """
        token = self.get_token()
        response = requests.delete(
            f"{self.audience}users/{user_id}",
            headers={'Authorization': f'Bearer {token}'}
        )
        response.raise_for_status()

    def delete_organization(self, org_id):
        """
        Delete an organization from Auth0 by organization ID. (On success, no content is returned else raises an error)
        Args:
            org_id: The Auth0 organization ID.
        Returns:
            None
        """
        token = self.get_token()
        response = requests.delete(
            f"{self.audience}organizations/{org_id}",
            headers={'Authorization': f'Bearer {token}'}
        )
        response.raise_for_status()
    
    def create_waad_connection(self, connection_data, org_id=None):
        """
        Create a new Azure AD (WAAD) connection in Auth0 and optionally enable it for an organization.
        
        Args:
            connection_data: A dictionary containing the connection configuration:
                - name: The name of the connection
                - display_name: The display name of the connection
                - tenant_domain: The Azure AD tenant domain
                - client_id: The Azure AD client ID
                - client_secret: The Azure AD client secret
                - options: Additional options for the connection
            org_id: Optional. The Auth0 organization ID to enable the connection for.
                
        Returns:
            Dict[str, Any]: The created connection data from Auth0, with additional
                           organization connection data if org_id was provided.
            
        Raises:
            Exception: If connection creation or enabling fails.
        """
        try:
            token = self.get_token()
            
            # Prepare connection data
            # Handle both nested and flat structure for flexibility
            if "options" in connection_data and isinstance(connection_data["options"], dict):
                # Handle nested structure
                options = connection_data["options"]
                tenant_domain = options.get("tenant_domain")
                client_id = options.get("client_id")
                client_secret = options.get("client_secret")
                use_common_endpoint = options.get("useCommonEndpoint", False)
                identity_api = options.get("identity_api", "microsoft-identity-platform-v2.0")
            else:
                # Handle flat structure
                tenant_domain = connection_data.get("tenant_domain")
                client_id = connection_data.get("client_id")
                client_secret = connection_data.get("client_secret")
                use_common_endpoint = connection_data.get("use_common_endpoint", False)
                identity_api = connection_data.get("identity_api_version", "microsoft-identity-platform-v2.0")
            
            payload = {
                "name": connection_data.get("name"),
                "strategy": "waad",
                "display_name": connection_data.get("display_name"),
                "options": {
                    "tenant_domain": tenant_domain,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "useCommonEndpoint": use_common_endpoint,
                    "identity_api": identity_api,
                }
            }
            
            # Create connection in Auth0
            response = requests.post(
                f"{self.audience}connections",
                json=payload,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            connection = response.json()
            
            # If org_id is provided, enable the connection for the organization
            if org_id:
                try:
                    org_connection = self.enable_waad_connection_for_org(org_id, connection['id'])
                    # Add organization connection data to the result
                    connection['organization_connection'] = org_connection
                except Exception as e:
                    logger.error(f"Failed to enable WAAD connection for organization: {str(e)}")
                    # Continue even if enabling fails, as the connection was created successfully
                    connection['organization_connection_error'] = str(e)
            
            return connection
            
        except Exception as e:
            logger.error(f"Failed to create WAAD connection in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise
            
    def enable_waad_connection_for_org(self, org_id: str, connection_id: str) -> Dict[str, Any]:
        """
        Enable a WAAD connection for an organization in Auth0.
        
        Args:
            org_id: The Auth0 organization ID.
            connection_id: The Auth0 connection ID to enable.
            
        Returns:
            Dict[str, Any]: The response data from Auth0.
            
        Raises:
            Exception: If enabling the connection fails.
        """
        try:
            token = self.get_token()
            
            # Prepare payload
            payload = {
                "connection_id": connection_id,
                "assign_membership_on_login": True
            }
            
            # Enable connection for organization
            response = requests.post(
                f"{self.audience}organizations/{org_id}/enabled_connections",
                json=payload,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to enable WAAD connection for organization in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

    def list_waad_connections(self, page: int = 0, per_page: int = 10, include_totals=False, **kwargs) -> Dict[str, Any]:
        """
        List all WAAD connections in Auth0.
        
        Returns:
            List[Dict[str, Any]]: A list of WAAD connection data from Auth0.
        """
        try:
            token = self.get_token()

            params = {
                    'per_page': per_page,  # Adjust as needed
                    'page': page,
                    'include_totals': str(include_totals).lower(),
                }
            
            params.update(kwargs)

            # Get connections with strategy filter for WAAD
            response = requests.get(
                f"{self.audience}connections",
                params=params,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )

            response.raise_for_status()

            return response.json()

        except Exception as e:
            logger.error(f"Failed to list WAAD connections from Auth0: {str(e)}")
            raise

    def connection_name_availability(self, name: str) -> bool:
        """
        Check if a connection name is available in Auth0.
        
        Args:
            name: The connection name to check.
        Returns:
            bool: True if the name is available, False if taken.
            (If exception occurs, we assume not available to be safe.)
        """

        try:
            token = self.get_token()

            # getting the first page
            response = self.list_waad_connections(per_page=100, include_totals=True, name=name)
            
            return True if response else False
        
        except Exception as e:
            logger.error(f"Failed to check connection name availability in Auth0: {str(e)}")          
            return False

    def remove_user_from_organization(self, org_id: str, user_id: str) -> bool:
        """
        Remove a user from an Auth0 organization.
        
        This will remove the user's membership from the organization,
        effectively unbinding them from the organization.
        
        Args:
            org_id: The Auth0 organization ID.
            user_id: The Auth0 user ID to remove.
            
        Returns:
            bool: True if successful, False otherwise.
            
        Raises:
            Exception: If removal fails.
        """
        try:
            token = self.get_token()
            
            # Remove user from organization
            response = requests.delete(
                f"{self.audience}organizations/{org_id}/members/{user_id}",
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            
            logger.info(f"Successfully removed user {user_id} from organization {org_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to remove user from organization in Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

    def list_organization_members(self, org_id: str, page: int = 0, per_page: int = 50, include_totals=False) -> dict:
        """
        List all members of an Auth0 organization.
        
        Args:
            org_id: The Auth0 organization ID.
            page: Page number (0-based).
            per_page: Number of results per page (max 100).
            
        Returns:
            dict: Paginated list of organization members.
            
        Raises:
            Exception: If listing fails.
        """
        try:
            token = self.get_token()
            
            # Validate pagination parameters
            page = max(0, int(page))
            per_page = min(100, max(1, int(per_page)))
            
            response = requests.get(
                f"{self.audience}organizations/{org_id}/members",
                params={
                    'page': page,
                    'per_page': per_page,
                    'include_totals': str(include_totals).lower()
                },
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {token}'
                }
            )
            
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to list organization members from Auth0: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Auth0 response: {e.response.text}")
            raise

# Singleton instance for reuse
_auth0_management_instance = None

def get_auth0_management_client():
    """
    Get or create the Auth0ManagementClient singleton instance.
    
    This function lazily creates the Auth0ManagementClient instance
    when it's first needed, rather than during module import.
    
    Returns:
        Auth0ManagementClient: The singleton instance.
    """
    global _auth0_management_instance
    if _auth0_management_instance is None:
        _auth0_management_instance = Auth0ManagementClient()
    return _auth0_management_instance

# For backwards compatibility
auth0_management = get_auth0_management_client()
