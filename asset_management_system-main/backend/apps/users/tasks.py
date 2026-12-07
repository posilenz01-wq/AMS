import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_user_invite_task(self, user_id, org_id, inviter_email, role_name, company_id, client_org_id):
    """
    Send an Auth0 organization invitation for a single user.

    Used by the bulk invite flow: local User records are created inside a DB
    transaction, then this task is queued per user so Auth0 calls happen outside
    any transaction boundary. Also used by the retry-invite endpoint.

    Auto-retries up to 3 times with exponential backoff.
    On each failure, invite_status is set to INVITE_FAILED so the UI can show
    partial status; a successful retry overwrites it to INVITE_SENT.
    """
    from apps.core.company_context import company_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database

    with company_context(client_org_id):
        client_org = ClientOrganization.objects.filter(id=client_org_id).first()
        if not client_org:
            logger.error(f"ClientOrganization {client_org_id} not found, cannot send invite for user {user_id}")
            return

        setup_tenant_database(client_org)

        from django.contrib.auth import get_user_model
        from middleware.auth0_management import get_auth0_management_client

        User = get_user_model()
        user = User.objects.get(id=user_id)

        # Idempotency guard: Celery delivers tasks at-least-once.
        # Two success paths exist:
        #   • Normal invite  → auth0_invitation_id is set
        #   • 409 cross-tenant bind → auth0_user_id is set, auth0_invitation_id is None
        # Both are complete; no re-invite needed.
        already_invited = (
            user.invite_status == User.InviteStatus.INVITE_SENT
            and (user.auth0_invitation_id or user.auth0_user_id)
        )
        if already_invited:
            logger.info(
                f"User {user_id} ({user.email}) already INVITE_SENT "
                f"(ticket={user.auth0_invitation_id or '—'}, "
                f"auth0_user={user.auth0_user_id or '—'}) — skipping duplicate task."
            )
            return

        from apps.core.infrastructure.utils import is_onprem
        if is_onprem():
            # On-prem: use Authentik invitation API → creates enrollment token and emails it.
            try:
                from apps.core.infrastructure.registry import get_management_client
                idp_client = get_management_client()
                name = f"{user.first_name} {user.last_name}".strip() or user.email
                idp_client._send_authentik_invitation(
                    local_user=user,
                    email=user.email,
                    name=name,
                )
                logger.info(
                    "Authentik enrollment invitation sent for user %s (%s)",
                    user_id, user.email,
                )
            except Exception as exc:
                logger.error(
                    "Authentik invitation task failed for user %s (%s): %s",
                    user_id, user.email, exc, exc_info=True,
                )
                user.invite_status = User.InviteStatus.INVITE_FAILED
                user.save(update_fields=['invite_status'])
                raise
            return

        try:
            auth0_client = get_auth0_management_client()
            auth0_client._send_auth0_invitation(
                user=user,
                org_id=org_id,
                inviter_email=inviter_email,
                role_name=role_name,
                company_id=company_id,
            )
            logger.info(f"Auth0 invite sent successfully for user {user_id} ({user.email})")
        except Exception as exc:
            logger.warning(f"Auth0 invite failed for user {user_id} ({user.email}): {exc}")
            user.invite_status = User.InviteStatus.INVITE_FAILED
            user.save(update_fields=['invite_status'])
            raise


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def provision_bulk_user_task(self, user_id, password, role_id, client_org_id):
    """
    Activate and provision a single bulk-created user's identity-provider
    account (Auth0 or Authentik) with the given password.

    Used by the bulk direct-creation flow (organizations whose
    user_creation_mode allows direct creation): local User records are
    created — with the password already set and is_active=True — inside a DB
    transaction, then this task is queued per user so IDP calls happen outside
    any transaction boundary. Mirrors send_user_invite_task's two-phase design.

    Auto-retries up to 3 times with exponential backoff. On failure,
    invite_status is set to INVITE_FAILED so the UI can show partial status.
    """
    from apps.core.company_context import company_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database

    with company_context(client_org_id):
        client_org = ClientOrganization.objects.filter(id=client_org_id).first()
        if not client_org:
            logger.error(f"ClientOrganization {client_org_id} not found, cannot provision user {user_id}")
            return

        setup_tenant_database(client_org)

        from django.contrib.auth import get_user_model
        from apps.users.models import Role
        from apps.users.services.invitation_service import provision_idp_account

        User = get_user_model()
        user = User.objects.get(id=user_id)

        # Idempotency guard: Celery delivers tasks at-least-once — if the IDP
        # account was already provisioned, skip re-creating it.
        if user.auth0_user_id:
            logger.info(
                f"User {user_id} ({user.email}) already provisioned in identity "
                f"provider — skipping duplicate task."
            )
            return

        role = Role.objects.filter(id=role_id).first() if role_id else None

        try:
            provisioned = provision_idp_account(user, password, role=role)
            if not provisioned:
                raise Exception("Identity provider provisioning failed")
            logger.info(
                f"Direct-created user provisioned in identity provider: "
                f"{user_id} ({user.email})"
            )
        except Exception as exc:
            logger.warning(
                f"Identity provider provisioning failed for user {user_id} "
                f"({user.email}): {exc}"
            )
            user.invite_status = User.InviteStatus.INVITE_FAILED
            user.save(update_fields=['invite_status'])
            raise
