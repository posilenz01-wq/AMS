"""
Services for handling user invitations.
"""

import json
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from django.contrib.auth import get_user_model
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from apps.company.models import Company
from apps.core.infrastructure.registry import get_management_client

logger = logging.getLogger('apps')
User = get_user_model()

def is_invitation_valid(user):
    """
    Check if invitation exists and hasn't been accepted.
    
    Args:
        user: The user to check.
        
    Returns:
        bool: True if the invitation is valid, False otherwise.
    """
    return (
        user.auth0_invitation_id is not None and 
        user.invitation_sent_at is not None and
        user.invitation_accepted_at is None
    )

def is_invitation_expired(user, expiration_days=7):
    """
    Check if invitation has expired.
    
    Args:
        user: The user to check.
        expiration_days: The number of days after which an invitation expires.
        
    Returns:
        bool: True if the invitation has expired, False otherwise.
    """
    if not user.invitation_sent_at:
        return True
        
    expiration_date = user.invitation_sent_at + timezone.timedelta(days=expiration_days)
    return timezone.now() > expiration_date

def generate_temporary_token(user):
    """
    Generate a secure random token for password setup.
    
    Args:
        user: The user to generate a token for.
        
    Returns:
        str: The generated token.
    """
    # Generate a secure random token
    token = secrets.token_urlsafe(32)
    
    # Store in cache with 15-minute expiration
    cache_key = f"temp_token:{token}"
    cache_data = {
        'user_id': str(user.id),
        'company_id': str(user.company.id) if user.company else None,
        'email': user.email,
        'created_at': timezone.now().isoformat()
    }
    cache.set(cache_key, json.dumps(cache_data), timeout=900)  # 15 minutes
    
    return token

def validate_temporary_token(token):
    """
    Validate a temporary token and return the associated user.
    
    Args:
        token: The token to validate.
        
    Returns:
        User or None: The user associated with the token, or None if invalid.
    """
    cache_key = f"temp_token:{token}"
    cached_data = cache.get(cache_key)
    
    if not cached_data:
        return None
    
    data = json.loads(cached_data)

    #----------------------------------------------------
    #  Fetch the tenant id saved in the cache along with the token
    #  and set it in the current context
    #----------------------------------------------------
    from apps.core.company_context import company_context, set_current_company_id
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    
    company_id = data.get('company_id')
    client_org = ClientOrganization.objects.filter(id=company_id).first()
    
    set_current_company_id(company_id)  # Possible Bug - Below company context not working as expected

    with company_context(client_org.id):

        #  setup database
        setup_tenant_database(client_org)

        try:
            user = User.objects.get(id=data['user_id'])
            if is_invitation_valid(user) and not is_invitation_expired(user):
                return user
        except User.DoesNotExist:
            pass
        
        return None

def validate_invitation_token(token, auth0_organization_id):
    """
    Validate an invitation token for a specific organization.
    
    Args:
        token: The invitation token to validate.
        auth0_organization_id: The Auth0 ID of the organization (e.g., "org_D1sIYRiLbBD0C52Y").
        
    Returns:
        tuple: (user, error) where user is the User object if valid, None otherwise,
               and error is an error message if invalid, None otherwise.
    """
    try:
        # Find user with matching invitation token
        user = User.objects.get(auth0_invitation_id=token)
        
        # Check if user belongs to the specified organization
        # First, find the company by Auth0 organization ID
        try:
            organization = Company.objects.get(organization_id=auth0_organization_id)
            
            # Check if user's company matches the organization
            if user.company and user.company.id != organization.id:
                return None, "User not associated with this organization"
                
        except Company.DoesNotExist:
            return None, f"Organization not found for Auth0 ID: {auth0_organization_id}"
            
    except User.DoesNotExist:
        return None, "Invitation not found"
    
    # Check if invitation has been accepted
    if user.invitation_accepted_at:
        return None, "Invitation has already been used"
    
    # Check if invitation has expired
    if is_invitation_expired(user):
        return None, "Invitation has expired"
    
    return user, None

def validate_password(password):
    """
    Validate password against security requirements.
    
    Args:
        password: The password to validate.
        
    Returns:
        list: A list of error messages, empty if password is valid.
    """
    errors = []
    
    if len(password) < 8:
        errors.append("Password must be at least 8 characters")
    
    if not any(c.isupper() for c in password):
        errors.append("Password must contain at least one uppercase letter")
    
    if not any(c.islower() for c in password):
        errors.append("Password must contain at least one lowercase letter")
    
    if not any(c.isdigit() for c in password):
        errors.append("Password must contain at least one number")
    
    if not any(c in "!@#$%^&*()-_=+[]{}|;:,.<>?/" for c in password):
        errors.append("Password must contain at least one special character")
    
    return errors

def generate_secure_password(length: int = 14) -> str:
    """
    Generate a random password guaranteed to satisfy validate_password()'s
    complexity rules (upper/lower/digit/special, 8+ chars).

    Used for admin-triggered password resets, where the new password is
    system-generated rather than typed by the admin — it is handed back to
    the caller exactly once (for the downloaded credentials spreadsheet) and
    is never stored or logged in plaintext.
    """
    import string

    uppers = string.ascii_uppercase
    lowers = string.ascii_lowercase
    digits = string.digits
    specials = "!@#$%^&*()-_=+[]{}|;:,.<>?/"
    all_chars = uppers + lowers + digits + specials

    # Guarantee at least one of each required character class, then fill the
    # rest randomly, then shuffle so the fixed classes aren't always leading.
    required = [
        secrets.choice(uppers),
        secrets.choice(lowers),
        secrets.choice(digits),
        secrets.choice(specials),
    ]
    remaining = [secrets.choice(all_chars) for _ in range(max(length - len(required), 0))]
    password_chars = required + remaining

    # Fisher-Yates shuffle using secrets for cryptographic randomness
    # (random.shuffle is not suitable for security-sensitive values).
    for i in range(len(password_chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        password_chars[i], password_chars[j] = password_chars[j], password_chars[i]

    return "".join(password_chars)


def provision_idp_account(user, password, role=None):
    """
    Create the user's account in the identity provider (Auth0 on cloud,
    Authentik on-prem) with the given password, link the resulting IDP
    identifiers back onto the local User row, and assign the user to their
    company's IDP organization/group under ``role`` (if given).

    Shared by the invite-acceptance flow (complete_user_invitation) and the
    direct-user-creation flow — both need identical Auth0-vs-Authentik
    branching, so it lives in one place. Errors are logged and swallowed
    (returns False) rather than raised, matching the original invite-acceptance
    behavior of not failing the whole request over an IDP hiccup.
    """
    if not (user.company and user.company.organization_id):
        return False

    try:
        from apps.core.infrastructure.utils import is_onprem

        # Identity provider management client (Auth0 on cloud, Authentik on on-prem)
        idp_client = get_management_client()

        idp_reference = None
        if is_onprem():
            # Authentik exposes two identifiers (uuid + integer pk); go
            # through create_user() directly (not the Auth0-shaped
            # create_auth0_user() shim) so both are available, then
            # split them the same way create_superadmin.py does.
            from apps.core.utils.helper import split_authentik_identifiers
            name = f"{user.first_name} {user.last_name}".strip()
            authentik_user = idp_client.create_user(
                email=user.email, password=password, name=name,
            )
            provider_user_id, idp_reference = split_authentik_identifiers(authentik_user)
            # Group-membership calls need the integer pk, not the uuid.
            group_assignment_user_id = idp_reference
        else:
            auth0_user = idp_client.create_auth0_user(
                email=user.email,
                password=password,
                first_name=user.first_name,
                last_name=user.last_name
            )
            provider_user_id = auth0_user['user_id']
            group_assignment_user_id = auth0_user['user_id']

        user.auth0_user_id = provider_user_id
        user.idp_reference = idp_reference
        user.save(update_fields=['auth0_user_id', 'idp_reference'])

        # Assign user to organization in identity provider
        if provider_user_id and role:
            idp_client.assign_user_to_organization(
                auth0_user_id=group_assignment_user_id,
                auth0_org_id=user.company.organization_id,
                role_id=role.id
            )

            logger.info(
                f"Created user in identity provider and assigned to organization: {user.email}",
                extra={
                    "action": "idp_user_creation",
                    "user_id": str(user.id),
                    "email": user.email,
                    "auth0_user_id": provider_user_id,
                    "auth0_org_id": user.company.organization_id
                }
            )

            # On-prem: also bind the user to the common ams-tenant-users
            # group — Authentik group membership is never automatic, and
            # tenant users need BOTH their org-specific group (above) AND
            # this common group to log in. Best-effort/logged separately so
            # a missing/failed tenant-group binding doesn't get reported as
            # a full IDP-account-creation failure by the outer except below.
            if is_onprem():
                from middleware.authentik_management import TENANT_GROUP_NAME
                try:
                    tenant_group = idp_client.get_group_by_name(TENANT_GROUP_NAME)
                    if tenant_group:
                        idp_client.assign_user_to_organization(
                            auth0_user_id=group_assignment_user_id,
                            auth0_org_id=tenant_group['id'],
                        )
                    else:
                        logger.warning(
                            "Authentik group '%s' not found — user %s was not added to "
                            "the common tenant-users group. Create it per "
                            "docs/onprem/authentik_initial_setup.md, Step 5.",
                            TENANT_GROUP_NAME, user.email,
                        )
                except Exception as e:
                    logger.error(
                        "Failed to bind user %s to Authentik tenant group: %s",
                        user.email, e, exc_info=True,
                    )
        return True
    except Exception as e:
        # Log the error but don't fail the caller's whole flow
        logger.error(
            f"Failed to create user in identity provider: {str(e)}",
            extra={
                "action": "idp_user_creation_error",
                "user_id": str(user.id),
                "email": user.email,
                "error": str(e)
            }
        )
        return False


def complete_user_invitation(user, password):
    """
    Complete the user invitation process by setting password and activating account.
    Also creates the user in Auth0 if needed.

    Args:
        user: The user to complete the invitation for.
        password: The password to set.

    Returns:
        tuple: (user, error) where user is the updated User object if successful,
               None otherwise, and error is an error message if failed, None otherwise.
    """
    try:
        # Start a transaction
        with transaction.atomic():
            # Set password securely
            user.set_password(password)

            # Mark invitation as accepted
            user.invitation_accepted_at = timezone.now()

            # Activate user account if needed
            user.is_active = True

            # Save changes
            user.save()

            # No default role here: the role is selected when the user is
            # invited (mandatory in the form) and assigned at that point.
            provision_idp_account(user, password)

            # Invalidate any temporary tokens for this user
            # This is handled automatically by the validation process
            # since we check if invitation_accepted_at is None

        return user, None
    except Exception as e:
        return None, f"Error setting up user account: {str(e)}"

def generate_access_token(user):
    """
    Generate an access token for the user.
    
    Args:
        user: The user to generate a token for.
        
    Returns:
        str: The generated access token.
    """
    # Get current time
    now = timezone.now()
    
    # Set expiration time (1 hour)
    exp = now + timedelta(hours=1)
    
    # Create payload
    payload = {
        "id": str(user.id),
        "email": user.email,
        "exp": int(exp.timestamp()),
        "iat": int(now.timestamp()),
        "token_type": "custom_application_token"
    }
    
    # Add company if available
    if user.company:
        payload["company"] = str(user.company.id)
        payload["org_id"] = user.company.organization_id
    
    # Generate JWT token
    import jwt
    secret_key = settings.SECRET_KEY
    return jwt.encode(payload, secret_key, algorithm='HS256')
