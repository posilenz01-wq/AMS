"""
Authentication views for the users app.
"""

import logging
import datetime
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from apps.core.permissions.role_permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken

from middleware.auth0 import validate_jwt, get_auth0_user_from_request
from apps.users.serializers import UserSerializer
from apps.users.models import UserRoleAssignment, RolePermission, Permission

User = get_user_model()
logger = logging.getLogger('apps')

class Auth0UserTokenView(APIView):
    """
    Validate and get user information, roles, and permissions from the database.
    Return this information along with access and refresh tokens.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """
        Get the current user's information, roles, and permissions.
        Generate and return access and refresh tokens.
        
        Args:
            request: The request object.
            
        Returns:
            Response: A DRF Response object with the user's profile data, roles, permissions,
                     and tokens, or error details.
        """
        try:
            # Log the request headers for debugging
            auth_header = request.META.get('HTTP_AUTHORIZATION', '')
            logger.info(
                "Auth0 user token request headers",
                extra={
                    "auth_header": auth_header[:20] + "..." if auth_header else "None",  # Truncate for security
                    "has_auth_header": bool(auth_header),
                    "request_auth": str(request.auth) if hasattr(request, 'auth') else "None",
                    "request_user": str(request.user) if hasattr(request, 'user') else "None"
                }
            )
            
            # Check if request.auth exists
            if not request.auth:
                # Try to manually validate the token if it's in the headers
                if auth_header.startswith('Bearer '):
                    try:
                        payload = getattr(request, 'jwt_payload', None)
                        if not payload:
                            return Response({"error": "Invalid or missing JWT"}, status=401)
                        # Try to get the user from the token
                        user = get_auth0_user_from_request(request)
                        if user:
                            # If we got a user, use it for the request
                            request.user = user
                            # Create a simple object to hold the payload
                            class Auth:
                                def __init__(self, payload):
                                    self.payload = payload
                            request.auth = Auth(payload)
                            logger.info(
                                "Manually validated token and got user",
                                extra={
                                    "user_id": user.id,
                                    "email": user.email,
                                    "auth0_user_id": payload.get('sub')
                                }
                            )
                        else:
                            return Response(
                                {"error": "No user found for the provided token"},
                                status=status.HTTP_401_UNAUTHORIZED
                            )
                    except Exception as e:
                        logger.error(
                            f"Failed to manually validate token: {str(e)}",
                            extra={
                                "error": str(e),
                                "error_type": type(e).__name__
                            }
                        )
                        return Response(
                            {"error": f"Invalid authentication token: {str(e)}"},
                            status=status.HTTP_401_UNAUTHORIZED
                        )
                else:
                    return Response(
                        {"error": "No authentication token provided"},
                        status=status.HTTP_401_UNAUTHORIZED
                    )
                
            # Extract Auth0 user ID from token (in the 'sub' field)
            auth0_user_id = request.auth.payload.get('sub')
            org_id = request.auth.payload.get('org_id')  # Auth0's org_id maps to company_id in our system
            
            if not auth0_user_id:
                return Response(
                    {"error": "Auth0 user ID not found in token"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Log the user profile request
            logger.info(
                "Auth0 user token request",
                extra={
                    "auth0_user_id": auth0_user_id,
                    "org_id": org_id,
                    "action": "auth0_user_token_request"
                }
            )
            
            # Get email from token
            email = request.auth.payload.get('email')
            
            try:
                # First try to find user by Auth0 ID
                try:
                    user = User.objects.get(auth0_user_id=auth0_user_id)
                except User.DoesNotExist:
                    # If not found by Auth0 ID, try to find by email
                    if email:
                        user = User.objects.get(email=email)
                        # Update the user's Auth0 ID
                        user.auth0_user_id = auth0_user_id
                    else:
                        # If no email in token, raise DoesNotExist to trigger the exception handler
                        raise User.DoesNotExist("User not found by Auth0 ID and no email in token")
                
                # Check if user status is "Invite Sent" (is_active=False)
                if not user.is_active:
                    # Only the invite-acceptance login (the user's very first
                    # login, before any prior successful login) is allowed
                    # through while inactive. Once that first login has
                    # happened, an inactive user is deactivated for a normal
                    # reason (e.g. disabled by an admin) and must be blocked.
                    if user.last_login is not None:
                        logger.warning(
                            f"Blocked login for inactive user {user.email}",
                            extra={
                                "auth0_user_id": auth0_user_id,
                                "org_id": org_id,
                                "email": user.email,
                                "action": "auth0_user_inactive_blocked"
                            }
                        )
                        return Response(
                            {
                                "error": "This account is inactive. Please contact your administrator.",
                                "error_type": "account_inactive"
                            },
                            status=status.HTTP_403_FORBIDDEN
                        )

                    # Update user status to "Invite Accepted"
                    user.is_active = True
                    user.last_login = timezone.now()
                    user.invitation_accepted_at = timezone.now()
                    user.save()
                    
                    logger.info(
                        f"User {user.email} activated after accepting invitation",
                        extra={
                            "auth0_user_id": auth0_user_id,
                            "org_id": org_id,
                            "email": user.email,
                            "action": "auth0_user_activation"
                        }
                    )
                else:
                    # Just save the user to update the Auth0 ID if it was found by email
                    user.last_login = timezone.now()
                    user.save()
                
                # Get user roles
                company_id = user.company_id if user.company_id else org_id
                user_roles = UserRoleAssignment.objects.filter(
                    user=user,
                    role__company_id=company_id
                ).select_related('role')
                
                # Get role names
                role_names = [assignment.role.name for assignment in user_roles]
                
                # Get permissions for these roles
                permissions = []
                for assignment in user_roles:
                    role = assignment.role
                    
                    # For system roles with type 'owner', add all permissions
                    if role.is_system_role and role.role_type == 'owner':
                        all_permissions = Permission.objects.all()
                        for perm in all_permissions:
                            permissions.append({
                                'action': perm.action,
                                'entity_type': perm.entity_type,
                                'name': perm.name
                            })
                    else:
                        # For other roles, get specific permissions
                        role_permissions = RolePermission.objects.filter(
                            role=role
                        ).select_related('permission')
                        
                        for rp in role_permissions:
                            perm = rp.permission
                            permissions.append({
                                'action': perm.action,
                                'entity_type': perm.entity_type,
                                'name': perm.name
                            })
                
                # Remove duplicate permissions
                unique_permissions = []
                perm_keys = set()
                for perm in permissions:
                    key = f"{perm['action']}_{perm['entity_type']}"
                    if key not in perm_keys:
                        perm_keys.add(key)
                        unique_permissions.append(perm)
                
                # Generate tokens
                refresh = RefreshToken.for_user(user)
                
                # Add custom claims to the token
                refresh['auth0_user_id'] = auth0_user_id
                refresh['email'] = user.email
                refresh['roles'] = role_names
                refresh['company_id'] = str(company_id) if company_id else None
                
                # Serialize user data
                serializer = UserSerializer(user)
                
                # Return user data, roles, permissions, and tokens
                response_data = {
                    'user': serializer.data,
                    'roles': role_names,
                    'permissions': unique_permissions,
                    'access_token': str(refresh.access_token),
                    'refresh_token': str(refresh),
                    'token_type': 'Bearer'
                }
                
                return Response(response_data)
                
            except User.DoesNotExist:
                # Handle case where user exists in Auth0 but not in local DB
                logger.warning(
                    f"User with Auth0 ID {auth0_user_id} not found in local database",
                    extra={
                        "auth0_user_id": auth0_user_id,
                        "org_id": org_id,
                        "email": email,
                        "action": "auth0_user_token_not_found"
                    }
                )
                
                # Return error response
                return Response(
                    {"error": "User not found in local database"},
                    status=status.HTTP_404_NOT_FOUND
                )
                
        except Exception as e:
            # Handle other errors
            error_message = str(e)
            error_type = type(e).__name__
            
            # Log the error with detailed information
            logger.error(
                f"Auth0 user token request failed: {error_message} (Type: {error_type})",
                extra={
                    "auth0_user_id": auth0_user_id if 'auth0_user_id' in locals() else None,
                    "org_id": org_id if 'org_id' in locals() else None,
                    "action": "auth0_user_token_error",
                    "error": error_message,
                    "error_type": error_type,
                    "request_auth": str(request.auth) if hasattr(request, 'auth') else "None",
                    "request_user": str(request.user) if hasattr(request, 'user') else "None"
                }
            )
            
            # Return a more detailed error response
            return Response(
                {
                    "error": f"Failed to get user token: {error_message}",
                    "error_type": error_type,
                    "details": "Please ensure you are properly authenticated with a valid Auth0 token."
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
