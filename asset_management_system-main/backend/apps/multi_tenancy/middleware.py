import logging
from django.conf import settings
from django.utils.functional import SimpleLazyObject
from django.db import connections
from .models import ClientOrganization, ConnectionConfiguration
from .tenant_context import set_current_tenant_id, clear_current_tenant_id
from middleware.log_filters import set_log_context, clear_log_context

from django.contrib.auth.models import AnonymousUser
from django.utils.functional import SimpleLazyObject
from apps.multi_tenancy.helper import get_auth_user_from_request
from apps.multi_tenancy.managers import TenantConnectionManager

from apps.multi_tenancy.helper import get_token_payload, resolve_org_id_from_payload
from apps.multi_tenancy.models import AdminUser
from apps.multi_tenancy.service import setup_tenant_database
from apps.users.models import User

logger = logging.getLogger(__name__)


class TenantMiddleware:
    """
    Middleware for setting up tenant context based on the authenticated user.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        """
        Process the request and set up tenant context.
        """

        # Cleanup the tenant connections on entry
        TenantConnectionManager.cleanup()

        setattr(request, 'client_organization', None)

        if not request.is_admin_portal:

            # Special Exclusion for Tenant's Setup Password End point /api/v1/users/auth0/setup-password/
            if not request.path.endswith('/api/v1/users/auth0/setup-password/'):
                
                # Always try to set up tenant context based on the token
                self.setup_tenant_context(request)
            
        # Process the request without tenant context
        response = self.get_response(request)
        
        # Clean up tenant context even if there's an error
        self.cleanup_tenant_context()

        # Cleanup the tenant connections on exit
        TenantConnectionManager.cleanup()
        
        return response
    
    def setup_tenant_context(self, request):
        """
        Set up tenant context based on the authenticated user.
        
        Args:
            request: The HTTP request.
        """
        # Check if the request has a token payload with org_id
        logger.info(f"TenantMiddleware: Checking for token payload in request")
        
        try:
            # Import here to avoid circular imports
            
            # Validate the token
            payload = get_token_payload(request)

            if payload is None:
                # bypassing the api request if no bearer[consider normal api]
                return
            
            # Our own extended token always carries the org under 'org_id'
            # (regardless of provider); only a raw, un-exchanged Authentik
            # token carries it under 'current_org_pk' instead.
            org_id = resolve_org_id_from_payload(payload)
            logger.info(f"TenantMiddleware: Extracted org_id from token: {org_id}")
            
            if org_id:
                # Try to find a client organization with matching organization_id
                try:
                    logger.info(f"TenantMiddleware: Looking for client organization with organization_id: {org_id}")
                    client_org = ClientOrganization.objects.select_related(
                        'connection_configuration'
                    ).filter(
                        organization_id=org_id,
                        is_active=True
                    ).first()

                    request.client_organization = client_org
                    
                    if client_org:
                        logger.info(f"TenantMiddleware: Found client organization by organization_id: {client_org.name} (ID: {client_org.id})")
                        # Set the tenant ID in the thread-local storage
                        set_current_tenant_id(str(client_org.id))
                        # Set tenant_id in log context so every log line carries it
                        set_log_context(tenant_id=str(client_org.id))
                        
                        # Set up the tenant database connection if needed
                        self.setup_tenant_database(client_org)
                        
                        logger.info(f"TenantMiddleware: Set up tenant context for client organization: {client_org.name} (ID: {client_org.id})")
                    else:
                        logger.warning(f"TenantMiddleware: No client organization found with organization_id: {org_id}")
                except Exception as e:
                    logger.error(f"TenantMiddleware: Error setting up tenant context: {str(e)}")
                    logger.exception(e)
        except Exception as e:
            logger.error(f"TenantMiddleware: Error extracting org_id from token: {str(e)}")
            logger.exception(e)
    
    def cleanup_tenant_context(self):
        """
        Clean up tenant context after the request is processed.
        """
        clear_current_tenant_id()
        clear_log_context()  # Prevent tenant_id leaking to next request on same thread
    
    def setup_tenant_database(self, client_org):
        """
        Set up the tenant database connection using the connection string cache.
        
        Args:
            client_org (ClientOrganization): The client organization.
        """
        try:

            setup_tenant_database(client_org)

        except Exception as e:
            logger.error(f"TenantMiddleware: Error setting up tenant database: {str(e)}")
            logger.exception(e)


class TenantAwareAuthenticationMiddleware:
    """
    Custom AuthenticationMiddleware that:
    - Uses Django auth for tenant routes.
    - Uses AdminUser model for Admin routes.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        # below get_user_from_request need to trigger only if request.user is None or anonymous
        existing_user = getattr(request, 'user', None)
        user = None if (existing_user is None) else request.user

        request.user = SimpleLazyObject(lambda: user or get_auth_user_from_request(request) or AnonymousUser())

        response = self.get_response(request)

        # Cleanup Logic

        # PLACEHOLDER        

        return response
    

class AdminPortalAuthentication:
    """
    Authentication class for DRF to use Auth0 JWT tokens.
    """
    def authenticate(self, request):


        logger.info("AdminPortalAuthentication: Entry")

        user = get_auth_user_from_request(request, detailed_qs=True)
        if user and isinstance(user, AdminUser):
            logger.info(f"AdminPortalAuthentication: User {user.email} authenticated successfully.")
            return (user, None)
        elif user and isinstance(user, User):
            logger.warning(f"AdminPortalAuthentication: Tenant User {user.email} authenticated successfully.")
            return (user, None)

        logger.info("AdminPortalAuthentication: No valid user found for admin/tenant.")

        return None

    def authenticate_header(self, request):
        return 'Bearer'
