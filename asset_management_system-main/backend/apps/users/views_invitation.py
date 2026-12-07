"""
API views for handling user invitations.
"""

import logging
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view, throttle_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle
from django.contrib.auth import get_user_model

from apps.company.models import Company
from apps.users.services.invitation_service import (
    validate_invitation_token,
    generate_temporary_token,
    validate_temporary_token,
    validate_password,
    complete_user_invitation,
    generate_access_token
)

logger = logging.getLogger('apps')
User = get_user_model()

class InvitationValidationThrottle(AnonRateThrottle):
    """
    Rate throttle for invitation validation.
    Limits to 10 validation attempts per hour per IP.
    """
    rate = '1000000000/hour'

class PasswordSetupThrottle(AnonRateThrottle):
    """
    Rate throttle for password setup.
    Limits to 5 password setup attempts per hour per IP.
    """
    rate = '5000000/hour'

@api_view(['POST'])
@throttle_classes([InvitationValidationThrottle])
@permission_classes([AllowAny])
def validate_invitation(request):
    """
    Validate an invitation token and generate a temporary token for password setup.
    
    Args:
        request: The request object containing invitation token and organization ID.
        
    Returns:
        Response: A DRF Response object with validation result or error details.
    """
    invitation_token = request.data.get('invitation')
    organization_id = request.data.get('organization')
    
    # Log the validation attempt
    logger.info(
        f"Invitation validation attempt for token {invitation_token[:8] if invitation_token else 'None'}...",
        extra={
            "action": "invitation_validation_attempt",
            "organization_id": organization_id
        }
    )
    
    # Validate inputs
    if not all([invitation_token, organization_id]):
        logger.warning(
            "Missing required fields for invitation validation",
            extra={
                "action": "invitation_validation_error",
                "error": "Missing required fields"
            }
        )
        return Response(
            {'success': False, 'message': 'Missing required fields'},
            status=status.HTTP_400_BAD_REQUEST
        )

    #----------------------------------------------------
    # Using the Auth0 organization ID setting the Tenant Context
    #----------------------------------------------------
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database
    from apps.core.company_context import company_context

    client_org = ClientOrganization.objects.filter(organization_id=organization_id).first()
    if not client_org:
        raise Exception(f"ClientOrganization not found for organization_id: {organization_id}")
    
    with company_context(client_org.id):

        #  setup database
        setup_tenant_database(client_org)

        # Validate invitation
        user, error = validate_invitation_token(invitation_token, organization_id)
        
        # Log the organization ID for debugging
        logger.info(
            f"Validating invitation with Auth0 organization ID: {organization_id}",
            extra={
                "action": "invitation_validation_attempt",
                "auth0_organization_id": organization_id
            }
        )
        if error:
            logger.warning(
                f"Failed invitation validation: {error}",
                extra={
                    "action": "invitation_validation_error",
                    "error": error,
                    "invitation_token": invitation_token[:8] if invitation_token else 'None',
                    "organization_id": organization_id
                }
            )
            return Response(
                {'success': False, 'message': error},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Generate temporary token for password setup
        temp_token = generate_temporary_token(user)
        
        # Get organization name
        try:
            organization = Company.objects.get(organization_id=organization_id)
            organization_name = organization.name
        except Company.DoesNotExist:
            logger.warning(
                f"Company not found for Auth0 organization ID: {organization_id}",
                extra={
                    "action": "invitation_validation_error",
                    "error": "Company not found",
                    "auth0_organization_id": organization_id
                }
            )
            return Response(
                {'success': False, 'message': f'Organization not found for ID: {organization_id}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Log successful validation
        logger.info(
            f"Successful invitation validation for user {user.email}",
            extra={
                "action": "invitation_validation_success",
                "user_id": str(user.id),
                "email": user.email,
                "organization_id": organization_id
            }
        )
        
        return Response({
            'success': True,
            'tempToken': temp_token,
            'userEmail': user.email,
            'orgName': organization_name,
            'expiresIn': 900  # 15 minutes in seconds
        })

@api_view(['POST'])
@throttle_classes([PasswordSetupThrottle])
@permission_classes([AllowAny])
def setup_password(request):
    """
    Set up a user's password using a temporary token.
    
    Args:
        request: The request object containing the temporary token and password.
        
    Returns:
        Response: A DRF Response object with setup result or error details.
    """
    # Extract token from Authorization header
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        logger.warning(
            "Invalid authorization header for password setup",
            extra={"action": "password_setup_error", "error": "Invalid authorization header"}
        )
        return Response(
            {'success': False, 'message': 'Invalid authorization header'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    temp_token = auth_header[7:]  # Remove 'Bearer ' prefix
    password = request.data.get('password')
    
    # Validate inputs
    if not password:
        logger.warning(
            "Missing password for password setup",
            extra={"action": "password_setup_error", "error": "Missing password"}
        )
        return Response(
            {'success': False, 'message': 'Missing password'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate temporary token
    user = validate_temporary_token(temp_token)
    if not user:
        logger.warning(
            "Invalid or expired token for password setup",
            extra={"action": "password_setup_error", "error": "Invalid or expired token"}
        )
        return Response(
            {'success': False, 'message': 'Invalid or expired token'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    # Log the password setup attempt
    logger.info(
        f"Password setup attempt for user {user.email}",
        extra={
            "action": "password_setup_attempt",
            "user_id": str(user.id),
            "email": user.email,
            "company_id": str(user.company.id) if user.company else None
        }
    )

    # -----------------------------------------------------
    #  Fetch the tenant id saved in the cache along with the token
    #  and set it in the current context
    #-----------------------------------------------------
    from apps.core.company_context import company_context
    from apps.multi_tenancy.models import ClientOrganization
    from apps.multi_tenancy.service import setup_tenant_database

    with company_context(str(user.company.id)):

        client_org = ClientOrganization.objects.filter(id=user.company.id).first()

        #  setup database
        setup_tenant_database(client_org)

        # Validate password
        password_errors = validate_password(password)
        if password_errors:
            logger.warning(
                f"Invalid password format for user {user.email}",
                extra={
                    "action": "password_setup_error",
                    "error": "Invalid password format",
                    "user_id": str(user.id),
                    "email": user.email
                }
            )
            return Response({
                'success': False,
                'message': 'Invalid password format',
                'errors': {'password': password_errors}
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Set user password and activate account
        user, error = complete_user_invitation(user, password)
        if error:
            logger.error(
                f"Failed password setup for user {user.email}: {error}",
                extra={
                    "action": "password_setup_error",
                    "error": error,
                    "user_id": str(user.id),
                    "email": user.email
                }
            )
            return Response(
                {'success': False, 'message': error},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Generate access token for the new user
        access_token = generate_access_token(user)
        
        # Log successful password setup
        logger.info(
            f"Successful password setup for user {user.email}",
            extra={
                "action": "password_setup_success",
                "user_id": str(user.id),
                "email": user.email
            }
        )
        
        return Response({
            'success': True,
            'message': 'Password setup successful',
            'accessToken': access_token,
            'user': {
                'id': str(user.id),
                'email': user.email,
                'firstName': user.first_name,
                'lastName': user.last_name
            },
            'redirect': '/login'
        })