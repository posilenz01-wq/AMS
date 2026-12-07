from jose import jwt
import logging
import os
import json
from urllib.request import urlopen
from decimal import Decimal
from datetime import datetime, date, time
from uuid import UUID
from django.conf import settings

from django.core.cache import cache
from rest_framework.exceptions import AuthenticationFailed

from django.core.serializers.json import DjangoJSONEncoder
from django.utils.dateparse import parse_datetime
from django.core.management.base import BaseCommand, CommandError
# import django's timezone
from django.utils import timezone
from apps.multi_tenancy.connection_cache import connection_string_cache


from typing import List, Set, Dict

from apps.multi_tenancy.enums import PROVISIONING_STEPS
from apps.multi_tenancy.models import AdminUser
from apps.multi_tenancy.models import ClientOrganization
from apps.users.services.user_service import get_detailed_user_qs_for_request
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
import uuid

logger = logging.getLogger(__name__)

def get_token_payload(request):
    """
    Extract the JWT token from request and return its payload.
    Supports:
        - Custom HS256 tokens (your own)
        - Authentik OIDC RS256 tokens (when INFRA_PROVIDER=onpremise)
        - Auth0 RS256 tokens
    Raises AuthenticationFailed with meaningful messages.
    """
    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    if not auth_header.startswith('Bearer '):
        return None

    token = auth_header.split(' ')[1]
    try:
        # Inspect header without verifying signature
        unverified_header = jwt.get_unverified_header(token)

        if unverified_header.get('alg') == 'HS256':
            # Custom HS256 token
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=["HS256"],
                options={'verify_aud': False, 'verify_iss': False}
            )

            return payload

        if getattr(settings, 'INFRA_PROVIDER', 'azure') == 'onpremise':
            # Authentik OIDC RS256 — delegate to the same validator used by AuthentikMiddleware.
            # Deferred import avoids circular dependency at module load time.
            from middleware.authentik import _validate_oidc_token
            return _validate_oidc_token(token)

        # Assume Auth0 RS256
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
        
            payload = jwt.decode(
                token,
                rsa_key,
                algorithms=["RS256"],
                audience=api_identifier,
                issuer=f"https://{auth0_domain}/"
            )

            return payload
        
        raise AuthenticationFailed("Unable to find appropriate RSA key for Auth0 token")

    except jwt.ExpiredSignatureError:
        logger.warning("Token has expired")
        raise AuthenticationFailed("Token has expired")
    except jwt.JWTClaimsError:
        logger.warning("Invalid token claims")
        raise AuthenticationFailed("Invalid claims. Please check the audience and issuer")
    except jwt.JWTError as e:
        logger.warning(f"Invalid token: {e}")
        raise AuthenticationFailed(f"Invalid token: {e}")
    except Exception as e:
        logger.error(f"Error decoding token: {e}", exc_info=True)
        raise AuthenticationFailed(f"Token validation failed: {e}")


def resolve_org_id_from_payload(payload):
    """
    Resolve the org/tenant identifier from a token payload already returned
    by get_token_payload(). Our own custom HS256 "extended" token always
    carries the org under the literal key 'org_id' (regardless of provider,
    since the minting view hardcodes that key name), so check that first.
    Only a raw, un-exchanged Authentik RS256 token carries 'current_org_pk'
    instead — fall back to it for on-prem.
    """
    return payload.get('org_id') or (
        payload.get('current_org_pk')
        if getattr(settings, 'INFRA_PROVIDER', 'azure') == 'onpremise'
        else None
    )


def get_auth_user_from_request(request, **kwargs):
    """
    Given a request, extract the user based on the JWT token payload.
    Returns None if no valid token or user not found.
    """

    
    User = get_user_model()
    
    try:
        payload = get_token_payload(request)
        if not payload:
            return None

        auth0_user_id = payload.get('sub')
        org_id = resolve_org_id_from_payload(payload)
        if not auth0_user_id:
            logger.warning("Token payload missing 'sub' field")
            return None
        
        # Handle the Application Flag Middleware context
        is_admin_portal = getattr(request, 'is_admin_portal', False)

        # If admin portal, ensure user is admin
        if is_admin_portal:
            user = AdminUser.objects.filter(auth0_user_id=auth0_user_id, is_superuser=True).first()

            # Fallback: match by the token's email and link the provider subject
            # for future requests (mirrors get_authentik_user_from_request).
            # Heals AdminUsers whose stored subject predates the current IdP
            # provisioning (e.g. Authentik Subject Mode change or a superadmin
            # created before create_superadmin linked IdP identities).
            if not user:
                email = payload.get('email')
                if email:
                    user = AdminUser.objects.filter(
                        email__iexact=email, is_superuser=True
                    ).first()
                    if user:
                        user.auth0_user_id = auth0_user_id
                        user.save(update_fields=['auth0_user_id'])
                        logger.info(
                            "Admin user %s matched by email; provider subject linked.",
                            email,
                        )
        else:
            # user = User.objects.get(
            #     auth0_user_id=auth0_user_id,
            #     company__organization_id=org_id,
            #     is_active=True
            #     )
            user = get_detailed_user_qs_for_request(**kwargs).get(
                auth0_user_id=auth0_user_id,
                company__organization_id=org_id,
                is_active=True
            )
            
        if not user:
            logger.warning(f"User with id {auth0_user_id} does not exist or is inactive")
            raise AuthenticationFailed("User not found")
        
        return user
    
    except AuthenticationFailed as e:
        logger.warning(f"Authentication failed: {e}")
    
    except Exception as e:
        logger.error(f"Error retrieving user from request: {e}")
        
    return AnonymousUser()


def get_org_feature_flags(company) -> dict:
    """
    Look up the feature flags configured on the org's ClientOrganization record.

    feature_flags lives ONLY on ClientOrganization (the control-plane/catalogue
    DB model) — not on the tenant-side Company model — so this always does a
    live lookup rather than reading a synced copy. It's safe to call from
    within a tenant DB context: `multi_tenancy` is an ADMIN_SPECIFIC_APP, so
    TenantDatabaseRouter (see db_router.py) always routes ClientOrganization
    reads to the 'default' DB regardless of the current tenant. Company.id is
    set equal to ClientOrganization.id at provisioning time (see
    services/tenant.py), so this is a same-PK lookup — no organization_id join
    needed.
    """
    if not company or not getattr(company, 'id', None):
        return {}

    client_org = ClientOrganization.objects.filter(id=company.id).first()
    return client_org.feature_flags if client_org else {}


def get_user_creation_mode(company) -> str:
    """
    Resolve the org's user_creation_mode flag, defaulting to 'invite' for
    orgs that haven't set it yet (preserves current behavior).
    """
    from apps.multi_tenancy.enums import UserCreationMode

    flags = get_org_feature_flags(company)
    return flags.get('user_creation_mode') or UserCreationMode.INVITE.value


def is_mcp_enabled(client_org) -> bool:
    """
    Whether MCP access is enabled for this tenant (ClientOrganization.feature_flags['mcp_enabled']).

    Takes the ClientOrganization itself (callers outside the request stack already have it),
    so no extra query. Fails closed: a missing flag, null, or any non-boolean value means OFF —
    only a literal True enables it.
    """
    from apps.multi_tenancy.enums import MCP_ENABLED_FLAG

    flags = getattr(client_org, 'feature_flags', None) or {}
    return flags.get(MCP_ENABLED_FLAG) is True


def get_tenant_db_alias(data) -> str:
    """
    Get a tenant database alias from the provided data.
    """

    if data is None:
        return 'tenant_None'
        

    alias = ''

    if isinstance(data, ClientOrganization):
        alias = data.id
    elif isinstance(data, uuid.UUID):
        alias = str(data)
    elif isinstance(data, str):
        alias = data
          
    if not alias:
        raise ValueError(f"Unable to determine tenant database alias : {data}, type: {type(data)}")

    return f"tenant_{alias}"


class SafeJSONEncoder(DjangoJSONEncoder):
    """
    Extended JSON encoder that gracefully handles non-serializable objects
    by converting them to their string representation.
    """
    
    def default(self, o):
        """
        Convert objects to JSON-serializable format.
        Falls back to string representation for non-serializable objects.
        """
        try:
            # Try Django's default encoding first (handles Model instances, QuerySets, etc.)
            return super().default(o)
        except TypeError:
            # If Django encoder fails, try common Python types
            try:
                # Handle common non-serializable types
                if isinstance(o, (datetime, date, time)):
                    return o.isoformat()
                elif isinstance(o, Decimal):
                    return float(o)
                elif isinstance(o, UUID):
                    return str(o)
                elif isinstance(o, bytes):
                    return o.decode('utf-8', errors='replace')
                elif hasattr(o, '__dict__'):
                    # Object with __dict__ - try to serialize its attributes
                    return str(o)
                elif hasattr(o, '__iter__') and not isinstance(o, (str, bytes)):
                    # Iterable but not string/bytes
                    return list(o)
                else:
                    # Last resort - convert to string
                    return str(o)
            except Exception as e:
                # Even string conversion failed - return a safe representation
                logger.warning(f"Failed to serialize object of type {type(o).__name__}: {e}")
                return f"<Non-serializable: {type(o).__name__}>"


def make_json_serializable(data):
    """
    Recursively convert data structure to JSON-serializable format.
    Handles nested dicts, lists, and complex objects gracefully.
    
    Args:
        data: Any Python object (dict, list, object, etc.)
    
    Returns:
        JSON-serializable version of the data
    """
    if data is None:
        return None
    
    # Handle dictionaries recursively
    if isinstance(data, dict):
        return {
            key: make_json_serializable(value)
            for key, value in data.items()
        }
    
    # Handle lists/tuples recursively
    if isinstance(data, (list, tuple)):
        return [make_json_serializable(item) for item in data]
    
    # Handle sets
    if isinstance(data, set):
        return [make_json_serializable(item) for item in data]
    
    # Try to serialize with SafeJSONEncoder
    try:
        # Test if it can be serialized
        json.dumps(data, cls=SafeJSONEncoder)
        return data
    except (TypeError, ValueError) as e:
        # If serialization fails, convert to string
        logger.debug(f"Converting non-serializable object to string: {type(data).__name__}")
        try:
            return str(data)
        except Exception:
            return f"<{type(data).__name__}>"
        

#-----------------Provisioning Order Helper -----------------#

class CircularDependencyError(Exception):
    """Raised when circular dependencies are detected"""
    pass

class DependencyNotFoundError(Exception):
    """Raised when a dependency step is not found"""
    pass


def topological_sort_with_cycle_detection(
    step_names: List[str],
    provisioning_steps_config: List[Dict]
) -> List[str]:
    """
    Perform topological sort on provisioning steps with cycle detection.
    
    PURPOSE: Order steps so that all dependencies come before the step that needs them.
    Uses Depth-First Search (DFS) with cycle detection.
    
    Args:
        step_names: List of step names to sort
        provisioning_steps_config: PROVISIONING_STEPS configuration
        
    Returns:
        List of step names in dependency order
        
    Raises:
        CircularDependencyError: If circular dependencies detected
        DependencyNotFoundError: If a dependency is not in the step_names list
        
    Example:
        Input: ["tenant_setup", "database_creation", "ap_tenant_creation"]
        Output: ["ap_tenant_creation", "database_creation", "tenant_setup"]
    """
    # Build a mapping of step_name -> dependencies
    step_dependencies = {}
    for step_config in provisioning_steps_config:
        if step_config['name'] in step_names:
            step_dependencies[step_config['name']] = step_config['dependencies']
    
    # Verify all requested steps exist in config
    config_step_names = {step['name'] for step in provisioning_steps_config}
    for step_name in step_names:
        if step_name not in config_step_names:
            raise DependencyNotFoundError(
                f"Step '{step_name}' not found in PROVISIONING_STEPS configuration"
            )
    
    # Verify all dependencies are in the step_names list
    for step_name, deps in step_dependencies.items():
        for dep in deps:
            if dep not in step_names:
                raise DependencyNotFoundError(
                    f"Step '{step_name}' has dependency '{dep}' which is not in the provided step list. "
                    f"All dependencies must be included."
                )
    
    # Topological sort with cycle detection using DFS
    visited = set()  # Permanently marked (fully processed)
    temp_mark = set()  # Temporarily marked (currently in DFS path)
    result = []
    
    def visit(node: str, path: List[str]):
        """
        Visit a node in DFS traversal.
        
        Args:
            node: Current step name
            path: Current DFS path (for cycle detection)
        """
        if node in temp_mark:
            # Found a cycle - construct the cycle path
            cycle_start_idx = path.index(node)
            cycle_path = path[cycle_start_idx:] + [node]
            cycle_str = " -> ".join(cycle_path)
            raise CircularDependencyError(
                f"Circular dependency detected: {cycle_str}"
            )
        
        if node in visited:
            return  # Already processed
        
        temp_mark.add(node)
        
        # Visit all dependencies first
        for dep in step_dependencies.get(node, []):
            visit(dep, path + [node])
        
        temp_mark.remove(node)
        visited.add(node)
        result.append(node)
    
    # Visit all nodes
    for step_name in step_names:
        if step_name not in visited:
            visit(step_name, [])
    
    return result


def order_provisioning_steps(
    step_names,
    provisioning_steps_config: List[Dict] = None
) -> List[str]:
    """
    Order provisioning steps based on dependencies.
    
    PURPOSE: Main entry point for ordering steps. Handles both single step and list input.
    
    Args:
        step_names: Single step name (str) or list of step names (List[str])
        provisioning_steps_config: PROVISIONING_STEPS configuration (optional, imports default)
        
    Returns:
        List of step names in correct dependency order
        
    Raises:
        CircularDependencyError: If circular dependencies detected
        DependencyNotFoundError: If a dependency is missing
        
    Examples:
        # Single step
        order_provisioning_steps("tenant_setup")
        # Returns: ["ap_tenant_creation", "database_creation", "database_schema_setup", 
        #           "database_migration", "tenant_setup"]
        
        # Multiple steps
        order_provisioning_steps(["database_migration", "database_creation"])
        # Returns: ["ap_tenant_creation", "database_creation", "database_schema_setup", 
        #           "database_migration"]
        
        # Out of order input
        order_provisioning_steps(["tenant_setup", "database_creation", "ap_tenant_creation"])
        # Returns: ["ap_tenant_creation", "database_creation", ..., "tenant_setup"]
    """
    # Import default config if not provided
    if provisioning_steps_config is None:
        provisioning_steps_config = PROVISIONING_STEPS
    
    # Convert single step name to list
    if isinstance(step_names, str):
        step_names = [step_names]
    
    # Handle empty list
    if not step_names:
        return []
    
    # Remove duplicates while preserving order
    seen = set()
    unique_step_names = []
    for name in step_names:
        if name not in seen:
            seen.add(name)
            unique_step_names.append(name)
    
    # Collect all dependencies recursively
    all_required_steps = set()
    
    def collect_dependencies(step_name: str):
        """Recursively collect all dependencies for a step"""
        if step_name in all_required_steps:
            return
        
        all_required_steps.add(step_name)
        
        # Find dependencies for this step
        for step_config in provisioning_steps_config:
            if step_config['name'] == step_name:
                for dep in step_config['dependencies']:
                    collect_dependencies(dep)
                break
    
    # Collect all required steps including transitive dependencies
    for step_name in unique_step_names:
        collect_dependencies(step_name)
    
    # Convert to list for topological sort
    all_steps_list = list(all_required_steps)
    
    # Perform topological sort
    ordered_steps = topological_sort_with_cycle_detection(
        all_steps_list,
        provisioning_steps_config
    )
    
    logger.info(
        f"Ordered {len(ordered_steps)} steps (including dependencies): {ordered_steps}"
    )
    
    return ordered_steps


def validate_provisioning_steps_config(provisioning_steps_config: List[Dict]) -> Dict:
    """
    Validate the entire PROVISIONING_STEPS configuration for circular dependencies
    and missing step references.
    
    PURPOSE: One-time validation to ensure the configuration is correct.
    
    Args:
        provisioning_steps_config: PROVISIONING_STEPS configuration
        
    Returns:
        Dict with validation results:
        {
            'valid': bool,
            'errors': List[str],
            'warnings': List[str],
            'step_count': int
        }
        
    Example:
        from apps.multi_tenancy.enums import PROVISIONING_STEPS
        result = validate_provisioning_steps_config(PROVISIONING_STEPS)
        if not result['valid']:
            print("Errors:", result['errors'])
    """
    errors = []
    warnings = []
    
    # Build step name set
    step_names = {step['name'] for step in provisioning_steps_config}
    
    # Check for duplicate step names
    seen_names = set()
    for step_config in provisioning_steps_config:
        name = step_config['name']
        if name in seen_names:
            errors.append(f"Duplicate step name: {name}")
        seen_names.add(name)
    
    # Check all dependencies exist
    for step_config in provisioning_steps_config:
        step_name = step_config['name']
        for dep in step_config['dependencies']:
            if dep not in step_names:
                errors.append(
                    f"Step '{step_name}' has dependency '{dep}' which doesn't exist"
                )
    
    # Check for circular dependencies
    try:
        all_step_names = [step['name'] for step in provisioning_steps_config]
        topological_sort_with_cycle_detection(all_step_names, provisioning_steps_config)
    except CircularDependencyError as e:
        errors.append(str(e))
    except Exception as e:
        errors.append(f"Unexpected error during validation: {str(e)}")
    
    # Check for steps with no path to them (unreachable steps)
    # A step is unreachable if it's not in anyone's dependency list and has dependencies
    referenced_steps = set()
    for step_config in provisioning_steps_config:
        referenced_steps.update(step_config['dependencies'])
    
    root_steps = []
    for step_config in provisioning_steps_config:
        if not step_config['dependencies']:
            root_steps.append(step_config['name'])
    
    if len(root_steps) == 0:
        errors.append("No root steps found (steps with no dependencies)")
    elif len(root_steps) > 1:
        warnings.append(
            f"Multiple root steps found: {root_steps}. "
            "This is valid but unusual - typically there's one starting point."
        )
    
    return {
        'valid': len(errors) == 0,
        'errors': errors,
        'warnings': warnings,
        'step_count': len(provisioning_steps_config)
    }


#-----------------Deletion Token Helper -----------------#

# Create a token-like object for compatibility with existing code
class CacheToken:
    def __init__(self, data, org):
        self.token = data['token']
        self.created_at = datetime.fromtimestamp(data['timestamp'])
        self.expires_at = self.created_at + timezone.timedelta(
            hours=getattr(settings, 'DELETION_TOKEN_EXPIRY_HOURS', 24)
        )
        self.timestamp = data['timestamp']
        self.id = data['id']
        self.organization = org
        self.organization_id = org.id if org else None
        self.metadata = data.get('metadata', {})
        self.status = data.get('status', 'ACTIVE')
    
    def save(self, update_fields=None):
        """Update token data in cache"""
        cache_key = f"deletion_token:{self.token}"
        updated_data = {
            'token': self.token,
            'timestamp': self.timestamp,
            'id': str(self.id),
            'organization_id': str(self.organization_id),
            'metadata': self.metadata,
            'status': self.status
        }
        cache.set(cache_key, json.dumps(updated_data), timeout=86400)  # 24 hours

    def cleanup(self):
        """Remove token from cache"""
        cache_key = f"deletion_token:{self.token}"
        cache.delete(cache_key)

def verify_deletion_token(self, deletion_token:str):
    """Verify and return the deletion token from Redis cache"""
    
    try:
        # Get token data from Redis cache
        cache_key = f"deletion_token:{deletion_token}"
        token_data = cache.get(cache_key)
        
        if not token_data:
            raise CommandError(f'Invalid or expired deletion token: {deletion_token}')
        
        # Parse token data if it's stored as JSON string
        if isinstance(token_data, str):
            try:
                token_data = json.loads(token_data)
            except json.JSONDecodeError:
                raise CommandError('Invalid token data format in cache')
        
        # Validate token structure
        required_fields = ['token', 'timestamp', 'id']
        missing_fields = [field for field in required_fields if field not in token_data]
        if missing_fields:
            raise CommandError(f'Token missing required fields: {", ".join(missing_fields)}')
        
        # Verify token matches
        if token_data['token'] != deletion_token:
            raise CommandError('Token verification failed')
        
        # Check if token has expired (e.g., 24 hours)
        token_timestamp = datetime.fromtimestamp(token_data['timestamp'])
        current_time = timezone.now().replace(tzinfo=None)
        expiry_hours = getattr(settings, 'DELETION_TOKEN_EXPIRY_HOURS', 24)
        
        if (current_time - token_timestamp).total_seconds() > (expiry_hours * 3600):
            # Remove expired token from cache
            cache.delete(cache_key)
            raise CommandError('Deletion token has expired')
        
        # Check if deletion is already completed
        completion_key = f"deletion_completed:{token_data['id']}"
        if cache.get(completion_key):
            raise CommandError('Deletion already completed')
        
        # Get organization using the ID from token
        try:
            organization = ClientOrganization.objects.get(id=token_data['id'])
        except ClientOrganization.DoesNotExist:
            raise CommandError(f'Organization not found for ID: {token_data["id"]}')
        
        return CacheToken(token_data, organization)
        
    except Exception as e:
        if isinstance(e, CommandError):
            raise
        else:
            self.stdout.write(f'Error verifying token: {str(e)}')
            raise CommandError(f'Token verification failed: {str(e)}')

def finalize_deletion_token(self, token: CacheToken):
    """Mark the deletion token as completed in cache"""
    
    # Mark token as completed
    token.status = 'COMPLETED'
    
    # Add completion metadata
    if not hasattr(token, 'metadata') or token.metadata is None:
        token.metadata = {}
        
    token.metadata['deletion_completed'] = {
        'completed_at': timezone.now().isoformat(),
    }
    
    # Save to cache
    token.save()
    
    # Also set a completion flag
    completion_key = f"deletion_completed:{token.organization_id}"
    completion_data = {
        'completed_at': timezone.now().isoformat(),
        'organization_id': str(token.organization_id),
        'token': token.token
    }
    cache.set(completion_key, json.dumps(completion_data), timeout=86400 * 14)  # Keep for 14 days
    
    self.stdout.write('  ✓ Deletion token marked as completed in cache')

def show_token_info(self, token:CacheToken):
        """Show token information"""
        self.stdout.write('Token Information:')
        self.stdout.write(f'  Token: {token.token[:16]}...')
        self.stdout.write(f'  Status: {token.status}')
        self.stdout.write(f'  Created: {token.created_at}')
        self.stdout.write(f'  Expires: {token.expires_at}')
        
        if token.status == 'PENDING':
            if token.organization:
                org_name = token.organization.name
                self.stdout.write(f'  Organization: {org_name}')
            else:
                self.stdout.write(f'  Organization: (deleted)')
        
        self.stdout.write('')


#----------------- End of Deletion Token Helper -----------------#

def get_storage_secret_key(identifier: str) -> str:
    """
    Generate a storage secret key for the given identifier.
    
    Args:
        identifier: Unique identifier (e.g., company ID)
    Returns:
        Storage secret key string
    """
    return f"tenant_storage_config:{identifier}"