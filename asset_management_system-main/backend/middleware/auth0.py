import json
import logging
from urllib.request import urlopen

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.functional import SimpleLazyObject
from jose import jwt
from rest_framework.exceptions import AuthenticationFailed

from apps.users.services.sso_service import SSOService
from apps.multi_tenancy.connection_cache import connection_string_cache


logger = logging.getLogger(__name__)

User = get_user_model()


def get_auth0_user_from_request(request, **kwargs):
    """
    Get or create a user based on the Auth0 JWT token in the request.
    Also extracts org_id from the token, uses it as company_id, and stores it in the request.
    """
    from apps.users.services.user_service import get_detailed_user_qs_for_request

    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    if not auth_header.startswith('Bearer '):
        return None

    token = auth_header.split(' ')[1]
    logger.debug(f"Received token: {token[:10]}...")  # Log first 10 chars for debugging
    try:
        # Validate the token
        payload = validate_jwt(token)
        
        # Get or create user based on Auth0 user_id
        auth0_user_id = payload.get('sub')
        if not auth0_user_id:
            return None
        
        # Extract org_id from the token and use it to find the company
        org_id = payload.get('org_id')
        company_id = None
        
        if org_id:
            # Import here to avoid circular imports
            from apps.company.models import Company
            
            # Try to find a company with matching Auth0 organization_id
            try:
                company = Company.objects.filter(organization_id=org_id, is_active=True).first()
                if company:
                    company_id = str(company.id)
            except Exception as e:
                # Log the error but continue with default company_id
                logger.error(f"Error finding company for org_id {org_id}: {e}")
            
        # Store company_id in request for use in views and middleware
        request.company_id = company_id
        logger.debug(f"Using company_id: {company_id} for user {auth0_user_id}")

        # Check if this is an SSO user
        is_sso_user = SSOService.is_sso_user(auth0_user_id)

        email = payload.get('email')

        # Try to find user by Auth0 ID first
        try:
            user = get_detailed_user_qs_for_request(**kwargs).get(auth0_user_id=auth0_user_id)

            logger.debug(f"User {user.email} (ID: {user.id}) found with company_id {user.company_id}")
            return user

        except User.DoesNotExist:
            # Check if this is an SSO user first
            if is_sso_user:
                # Handle SSO user creation
                user = SSOService.handle_sso_user(auth0_user_id, payload)
                
            # If not an SSO user and email is available, try to find by email
            elif email:

                user = get_detailed_user_qs_for_request(**kwargs).filter(email=email).first()
                if user:
                    # Update the user's Auth0 ID
                    user.auth0_user_id = auth0_user_id
                    user.save()
                    logger.debug("Auth0 Middleware: User found by email and auth0_user_id updated")

            else:
                logger.debug(f"User with auth0_user_id {auth0_user_id} not found")
                return None

        # Update company if org_id is available
        if org_id and not user.company:
            from apps.company.models import Company
            company = Company.objects.filter(organization_id=org_id).first()
            if company:
                user.company = company
                user.save()

        return user
    except Exception as e:
        logger.error(f"Error getting Auth0 user from request: 122{e}", exc_info=True)
        return None


def validate_jwt(token):
    """
    Validate a JWT token.
    Supports both Auth0 RS256 tokens and custom HS256 tokens.
    """
    try:
        # First, try to get the header without verification
        unverified_header = jwt.get_unverified_header(token)
        
        # Check if it's a custom HS256 token (created by our application)
        if unverified_header.get('alg') == 'HS256':
            logger.info("Validating custom HS256 token")
            try:
                # Decode with our secret key - skip audience and issuer validation for custom tokens
                payload = jwt.decode(
                    token,
                    settings.SECRET_KEY,
                    algorithms=["HS256"],
                    options={
                        'verify_aud': False,  # Skip audience validation
                        'verify_iss': False   # Skip issuer validation
                    }
                )
                return payload
            except jwt.ExpiredSignatureError:
                raise AuthenticationFailed("Token has expired")
            except Exception as e:
                logger.error(f"Error validating custom token: {str(e)}")
                raise AuthenticationFailed(f"Unable to validate custom token: {str(e)}")
        
        # If not HS256, assume it's an Auth0 RS256 token
        auth0_domain = settings.AUTH0_DOMAIN
        api_identifier = settings.AUTH0_API_IDENTIFIER
        
        def get_auth0_rsa_key(*args, **kwargs)->dict:

            auth0_domain = settings.AUTH0_DOMAIN

            jwks_url = f"https://{auth0_domain}/.well-known/jwks.json"
            jwks = json.loads(urlopen(jwks_url).read())

            rsa_key = {}
            for key in jwks.get('keys', []):
                if key['kid'] == unverified_header.get('kid'):
                    rsa_key = {k: key[k] for k in ['kty', 'kid', 'use', 'n', 'e']}
                    break

            if not rsa_key:
                raise AuthenticationFailed("Unable to find appropriate key for Auth0 token")

            return rsa_key

        rsa_key = connection_string_cache.get_or_fetch(
            f"auth0_jwks:{auth0_domain}",
            get_auth0_rsa_key,
            expiration=3600
        )
        
        if rsa_key:
            try:
                # Validate the token
                payload = jwt.decode(
                    token,
                    rsa_key,
                    algorithms=["RS256"],
                    audience=api_identifier,
                    issuer=f"https://{auth0_domain}/"
                )
                return payload
            except jwt.ExpiredSignatureError:
                raise AuthenticationFailed("Token has expired")
            except jwt.JWTClaimsError:
                raise AuthenticationFailed("Invalid claims. Please check the audience and issuer")
            except Exception as e:
                logger.error(f"Error validating Auth0 token: {str(e)}")
                raise AuthenticationFailed(f"Unable to parse Auth0 token: {str(e)}")
        
        raise AuthenticationFailed("Unable to find appropriate key")
    except Exception as e:
        logger.error(f"Token validation error: {str(e)}")
        raise AuthenticationFailed(f"Token validation failed: {str(e)}")


class Auth0Middleware:
    """
    Middleware to authenticate users using Auth0 JWT tokens.
    Also extracts org_id from the token, uses it as company_id, and stores it in the request.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        # if it is not admin portal request, set the user from auth0 token
        if not request.is_admin_portal:
            request.user = SimpleLazyObject(lambda: get_auth0_user_from_request(request) or request.user)
        
        # Set up company context if company_id is available
        if hasattr(request, 'company_id') and request.company_id:
            from apps.core.company_context import set_current_company_id
            set_current_company_id(request.company_id)
        
        response = self.get_response(request)
        
        # Clear company context after the request is processed
        if hasattr(request, 'company_id') and request.company_id:
            from apps.core.company_context import clear_current_company_id
            clear_current_company_id()

        # Clear permission context after the request is processed
        from apps.core.context import clear_permission_context
        clear_permission_context()
        
        return response


class Auth0Authentication:
    """
    Authentication class for DRF to use Auth0 JWT tokens.
    """
    def authenticate(self, request):
        
        logger.info("Auth0Authentication: Entry")

        user = get_auth0_user_from_request(request, detailed_qs=True)
        if user:
            logger.info(f"Auth0Authentication: User {user.email} authenticated successfully.")
            return (user, None)
        
        logger.info("Auth0Authentication: No valid user found.")
        return None

    def authenticate_header(self, request):
        return 'Bearer'