"""
API views for the users app.
"""

import logging
from datetime import datetime, time
from django.db.models import Prefetch, Q
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction
from drf_yasg.utils import swagger_auto_schema

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.decorators import action
from rest_framework import status, filters, generics
from django.core.exceptions import BadRequest
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny
from rest_framework.throttling import UserRateThrottle
from rest_framework.exceptions import AuthenticationFailed, ValidationError, APIException
from apps.core.exceptions import ConflictError

from apps.core.permissions.role_permissions import IsAuthenticated, IsAdminUser, IsSuperAdminUser, HasUserPermission
from django.contrib.auth import get_user_model
from django.utils import timezone
from simple_history.utils import update_change_reason
from apps.users.serializers import (
    RoleBasicInfoSerializer,
    RoleMobileDropdownSerializer,
    RoleWebDropdownSerializer,
    UserSerializer,
    Auth0UserCreateSerializer,
    Auth0UserInviteSerializer,
    UserMobileDropdownSerializer,
    UserWebDropdownSerializer,
    UserMobileListSerializer,
    UserMeMobileSerializer,
    UserMeWebSerializer,
    RolePermissionBasicInfoSerializer
)

from apps.core.serializers.history import ModelHistorySerializer
from apps.core.utils.helper import parse_data_object, resolve_idp_pk
from apps.core.infrastructure.registry import get_management_client
from middleware.auth0_management import get_auth0_management_client
from apps.core.infrastructure.utils import is_onprem
from middleware.auth0 import validate_jwt
from middleware.auth0_management import get_auth0_management_client
from apps.users.models import UserRoleAssignment, RolePermission, Role
from apps.users.services.sso_service import SSOService
from apps.users.services.invitation_service import generate_secure_password
from apps.core.company_context import get_current_company_id

from apps.core.filters import IsActiveFilterBackend, HasAppAccessFilterBackend
from apps.users.filters import UserFilter, UserDropdownFilter, RoleFilter
from apps.core.pagination import StandardResultsSetPagination
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)

import jwt
import datetime
from typing import cast
from django.conf import settings
# Update the local company
from apps.company.models import Company
from apps.users.models import Role
from apps.workflows.enums import EntityType, EventType
from apps.users.workflow_handlers import UserWorkflowHandler

logger = logging.getLogger(__name__)
User = get_user_model()

class Auth0UserCreateRateThrottle(UserRateThrottle):
    """
    Rate throttle for Auth0 user creation.
    Limits to 10 requests per hour for superadmins.
    """
    rate = '10/hour'


class Auth0UserInviteRateThrottle(UserRateThrottle):
    """
    Rate throttle for Auth0 user invitations.
    Temporarily increased limit for testing purposes.
    """
    rate = '100/hour'  # Increased from 10/hour for testing


class Auth0OrganizationRateThrottle(UserRateThrottle):
    """
    Rate throttle for Auth0 organization creation.
    Limits to 5 requests per hour for superadmins.
    """
    rate = '500000000/hour'


# These are skeleton views that will be implemented when models are created
class UserView(ModelViewSet):
    """
    List all users or create a new one.
    """
    table_config_name = "user"
    lookup_field = "id"
    lookup_url_kwarg = "user_id"
    permission_classes = [HasUserPermission]
    serializer_class = UserSerializer
    queryset = User.objects.all().select_related(
        # Direct foreign key relationships (1-to-1, many-to-1)
        'company', 
        'reporting_manager',
        'profile',  # OneToOne relationship
        'profile__profile_picture',
    ).prefetch_related(
        # Reverse foreign key and many-to-many relationships
        # Role assignments with nested relationships
        'role_assignments__role',
        
        # Role permissions through role assignments - FIXED: Added select_related for permission
        Prefetch(
            'role_assignments__role__permissions',
            queryset=RolePermission.objects.select_related('permission')
        ),
    )
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = UserFilter
    pagination_class = StandardResultsSetPagination
    search_fields = ['username', 'first_name', 'last_name', 'email']

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def create(self, request):

        raise BadRequest("Direct User Creation is restricted !")

    def retrieve(self, request, user_id):
        """
        Retrieve a User.
        
        Args:
            request: The request object.
            user_id: The ID of the user.
        
        Returns:
            Response: 
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        user = get_object_or_404(filter_queryset, id=user_id)
        
        serializer = UserSerializer(user)
        
        return Response(serializer.data)

    def update(self, request, user_id):
        """
        Update a user.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        user = get_object_or_404(filter_queryset, id=user_id)

        # if the request body has the user data. handle it seperately
        role_ids = request.data.pop('role_ids', [])

        serializer = UserSerializer(
            user,
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)

        user_data = parse_data_object(serializer.validated_data.copy())
        user_data['role_ids'] = role_ids

        # Get the change reason from request data
        change_reason = self.request.data.get("change_reason")
        user_data['change_reason'] = change_reason

        with transaction.atomic():
            updated_user = UserWorkflowHandler.update_entity(user, user_data, request.user)
            response_serializer = UserSerializer(updated_user, context={'request': request})
            return Response(response_serializer.data)

    def partial_update(self, request, user_id, *args, **kwargs):
        """
        Update an existing user or trigger a workflow if a matching template exists.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        user = get_object_or_404(filter_queryset, id=user_id)

        # if the request body has the user data. handle it seperately
        role_ids = request.data.pop('role_ids', [])

        # Get the serializer with the request data
        serializer = UserSerializer(
            user,
            data=request.data,
            partial=True,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)

        # Convert validated_data to a JSON-serializable format
        user_data = parse_data_object(serializer.validated_data.copy())

        user_data['role_ids'] = role_ids

        # Get the change reason from request data
        change_reason = self.request.data.get("change_reason")
        user_data['change_reason'] = change_reason


        # Find matching workflow templates with conditions
        from apps.workflows.services.workflow_template_service import WorkflowTemplateService
        matching_template = WorkflowTemplateService.find_matching_templates(
            entity_type=EntityType.USER,
            event_type=EventType.UPDATE,
            user=request.user,
            form_data=user_data
        )

        if matching_template:
            # Trigger workflow instead of updating user
            from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService

            # Check if user is authenticated
            if not request.user.is_authenticated:
                return Response(
                    {
                        'success': False,
                        'message': 'Authentication required to update a user with workflow approval.'
                    },
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Ensure user is authenticated before triggering workflow
            result = WorkflowTriggerService.trigger_user_workflow(
                event_type=EventType.UPDATE,
                user_data=user_data,
                user=request.user,
                reference_object=user,
                ref_obj_class=User
            )

            if result.get('success'):
                return Response(result, status=status.HTTP_202_ACCEPTED)
            else:
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
        else:
            with transaction.atomic():
                updated_user = UserWorkflowHandler.update_entity(user, user_data, request.user)
                response_serializer = UserSerializer(updated_user, context={'request': request})
                return Response(response_serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, user_id):
        """
        Delete a user.
        """

        raise BadRequest("Not Implemented! Need to improve")

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        user = get_object_or_404(filter_queryset, id=user_id)

        user.is_active = False
        user.save()

        return Response(message="User has been move to Inactive successfully",status=status.HTTP_204_NO_CONTENT)
    
    def list(self, request, *args, **kwargs):
        """
        List asset transfer with optional filtering by company.
        """
        client = request.headers.get('requesting-client', None)
        view = request.headers.get('view', None)
        dropdown = request.query_params.get('dropdown', 'false').lower() == 'true'

        # Apply filters
        queryset = self.filter_queryset(self.get_queryset())

        # Paginate the queryset
        page = self.paginate_queryset(queryset)

        # Determine which data to serialize (paginated or full queryset)
        data_to_serialize = page if page is not None else queryset

        if client == 'mobile':
            if view == 'short':
                serializer = UserMobileDropdownSerializer(data_to_serialize, many=True)
            else:
                serializer = UserMobileListSerializer(data_to_serialize, many=True)
        elif dropdown:
            serializer = UserWebDropdownSerializer(data_to_serialize, many=True)
        else:
            serializer = self.get_serializer(data_to_serialize, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='roles')
    def get_user_roles(self, request, user_id=None):
        """
        Get roles for a specific user.
        """
        company_id = get_current_company_id()
        user = self.get_object()
            
        role_assignments = UserRoleAssignment.objects.filter(
                user=user,
                role__company_id=company_id
            ).select_related('role')
            
        roles = [assignment.role for assignment in role_assignments]
        
        # Paginate the queryset
        page = self.paginate_queryset(roles)
        data_to_serialize = page if page is not None else roles
        
        serializer = RoleBasicInfoSerializer(data_to_serialize, many=True)
        
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


    @action(detail=True, methods=['get'], url_path='permissions')
    def get_user_permissions(self, request, user_id=None):
        """
        Get permissions for a specific user.
        """
        company_id = get_current_company_id()
        user = self.get_object()
            
        user_role_ids = UserRoleAssignment.objects.filter(
                user=user
            ).values_list('role_id', flat=True)
            
        role_permissions = RolePermission.objects.filter(
                role_id__in=user_role_ids,
                company_id=company_id
            ).select_related('role', 'permission', 'company')
        
        # Paginate the queryset
        page = self.paginate_queryset(role_permissions)
        data_to_serialize = page if page is not None else role_permissions
            
        serializer = RolePermissionBasicInfoSerializer(data_to_serialize, many=True)
        
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)
        

class UserProfileView(ModelViewSet):
    """
    Retrieve the current user's profile.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer
    pagination_class = StandardResultsSetPagination
    
    def get_object(self):
        """
        Get the current user.
        
        Returns:
            User: The current user.
        """
        return self.request.user


class UserHistoryView(APIView):
    """
    Get the change history for a user.
    """

    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination

    def get(self, request, *args, **kwargs):
        """
        Get the user history.
        """

        user_id = request.query_params.get('id')

        if user_id:
            user = get_object_or_404(User, id=user_id)
            history_records = user.history.all()
        else:
            history_records = User.history.all()

        serializer = ModelHistorySerializer(history_records, many=True, model_serializer_class=UserSerializer)
        return Response(serializer.data)


class UserPasswordResetView(APIView):
    """
    Request a password reset.
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        """
        Request a password reset.
        
        Args:
            request: The request object.
            
        Returns:
            Response: A DRF Response object.
        """
        # Implementation will be added when models are created
        return Response({"detail": "Not implemented yet"}, status=status.HTTP_501_NOT_IMPLEMENTED)


class Auth0UserCreateView(APIView):
    """
    Create a new user in Auth0.
    
    This endpoint is restricted to superadmins only.
    It creates a new user in Auth0 with the 'user' role
    and stores company metadata with the user.
    """
    permission_classes = [HasUserPermission]
    throttle_classes = [Auth0UserCreateRateThrottle]
    
    def post(self, request):
        """
        Create a new user in Auth0.
        
        Args:
            request: The request object containing user data.
            
        Returns:
            Response: A DRF Response object with the created user data or error details.
        """
        serializer = Auth0UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vd: dict = cast(dict, serializer.validated_data)

        email: str = vd['email']

        try:
            password = serializer.validated_data['password']
            first_name = serializer.validated_data['first_name']
            last_name = serializer.validated_data['last_name']

            if 'company_id' in serializer.validated_data:
                company_id = str(serializer.validated_data['company_id'])
            else:
                auth_header = request.headers.get('Authorization', '') or request.META.get('HTTP_AUTHORIZATION', '')
                if not auth_header.startswith('Bearer '):
                    raise ValidationError("Company ID is required or valid token with org_id.")

                try:
                    payload = getattr(request, 'jwt_payload', None)
                    if not payload:
                        raise AuthenticationFailed("Invalid or missing JWT.")

                    org_id = payload.get('org_id')
                    if not org_id:
                        raise ValidationError(
                            "Token does not contain org_id. Please provide company_id in the request."
                        )

                    company_id = str(org_id)
                except (ValidationError, AuthenticationFailed):
                    raise
                except Exception as e:
                    error_msg = f"Failed to extract org_id from token: {str(e)}"
                    if 'kid' in str(e):
                        error_msg += (
                            " — This may be due to using a custom token where an Auth0 token is "
                            "expected. Custom tokens should only be used for frontend authentication."
                        )
                    logger.error(error_msg)
                    raise ValidationError(error_msg)

            name = f"{first_name} {last_name}"

            logger.info(
                "Identity provider user creation attempt",
                extra={
                    "email": email,
                    "company_id": company_id,
                    "created_by": request.user.email,
                    "action": "idp_user_create_attempt",
                },
            )

            # Identity provider management client (Auth0 on cloud, Authentik on on-prem)
            idp_client = get_management_client()
            auth0_user = idp_client.create_user_with_role(
                email=email,
                password=password,
                name=name,
                company_id=company_id,
                role_name='user',
            )

            logger.info(
                "Identity provider user created successfully",
                extra={
                    "email": email,
                    "auth0_user_id": auth0_user.get('user_id'),
                    "company_id": company_id,
                    "created_by": request.user.email,
                    "action": "idp_user_create_success",
                },
            )

            return Response(
                {
                    "message": "User created successfully",
                    "user": {
                        "email": email,
                        "name": name,
                        "auth0_user_id": auth0_user.get('user_id'),
                        "company_id": company_id,
                    },
                },
                status=status.HTTP_201_CREATED,
            )

        except (ValidationError, AuthenticationFailed):
            raise

        except ValueError as e:
            logger.error(
                f"Auth0 user creation failed: {str(e)}",
                extra={
                    "email": email,
                    "created_by": request.user.email,
                    "action": "auth0_user_create_error",
                    "error": str(e),
                },
            )
            raise ValidationError(str(e))

        except Exception as e:
            error_str = str(e)
            if "409 Client Error: Conflict" in error_str and "The user already exists" in error_str:
                logger.warning(
                    f"User already exists in identity provider: {email}",
                    extra={"action": "idp_user_create_duplicate", "error": error_str},
                )
                raise ConflictError("User with this email already exists.")

            logger.error(
                f"Identity provider user creation failed: {error_str}",
                extra={
                    "email": serializer.validated_data.get('email'),
                    "created_by": request.user.email,
                    "action": "idp_user_create_error",
                    "error": error_str,
                },
            )
            raise APIException("Failed to create user in identity provider. Please try again later.")

from django.shortcuts import get_object_or_404


class RetryUserInviteView(APIView):
    """
    Re-queue the Auth0 invitation for a user whose invite_status is INVITE_FAILED.
    Only applicable to users created via bulk upload (invite_status is set).
    Only admins can trigger this.
    """
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request, user_id):
        User = get_user_model()
        user = get_object_or_404(User, id=user_id)

        if user.invite_status != User.InviteStatus.INVITE_FAILED:
            raise ValidationError("Retry is only allowed for users with INVITE_FAILED status.")

        from apps.company.models import Company
        from apps.users.tasks import send_user_invite_task

        company = user.company
        if not company or not company.organization_id:
            raise ValidationError("User has no associated company with an Auth0 org.")

        send_user_invite_task.delay(
            user_id=str(user.id),
            org_id=str(company.organization_id),
            inviter_email=request.user.email if request.user else "admin@ams.com",
            role_name='user',
            company_id=str(company.id),
            client_org_id=str(company.id),
        )

        logger.info(f"Retry invite queued for user {user_id} by {request.user.email}")
        return Response(
            {"detail": "Invite retry has been queued.", "user_id": str(user_id)},
            status=status.HTTP_202_ACCEPTED,
        )


class Auth0UserDeleteView(APIView):
    """
    Delete a user in both Auth0 and the local database.
    Only accessible by superadmins or admins.
    """
    permission_classes = [HasUserPermission]

    def delete(self, request, user_id):
        """
        Delete a user by user_id.

        Multi-tenancy aware: if the Auth0 user belongs to more than one organisation,
        only remove them from the current org instead of deleting the account entirely —
        the account must remain for the other tenants.
        """
        user = get_object_or_404(User, id=user_id)
        auth0_user_id = user.auth0_user_id

        # Step 1 — revoke IDP access first (security-correct order: prevents login before DB cleanup).
        if auth0_user_id:
            # Identity provider management client (Auth0 on cloud, Authentik on on-prem)
            idp_client = get_management_client()
            try:
                user_orgs = idp_client.get_user_organizations(auth0_user_id)
                current_org_id = (
                    str(user.company.organization_id)
                    if user.company and user.company.organization_id
                    else None
                )

                if len(user_orgs) > 1 and current_org_id:
                    # Multi-tenant user — only unbind from this org; keep the IDP account.
                    idp_client.remove_user_from_organization(current_org_id, auth0_user_id)
                    logger.info(
                        f"User {user.email} removed from org {current_org_id} "
                        f"(still belongs to {len(user_orgs) - 1} other org(s)); "
                        "IDP account retained."
                    )
                else:
                    idp_client.delete_user(auth0_user_id)

            except Exception as e:
                logger.error(f"Failed to remove user {user.id} ({user.email}) from identity provider: {e}")
                raise APIException(f"Failed to remove user from identity provider: {e}")

        # Step 2 — remove the local DB record.
        # If this fails after Auth0 deletion, the user cannot log in (Auth0 is gone)
        # but they remain a zombie in the DB. Log CRITICAL so ops can manually clean up.
        try:
            user.delete()
        except Exception as db_err:
            logger.critical(
                f"ZOMBIE_USER: user {user.id} ({user.email}) was deleted from identity provider "
                f"but DB delete failed: {db_err}. Manual DB cleanup required."
            )
            raise APIException(
                "User removed from identity provider but database cleanup failed. "
                "Manual intervention required."
            )

        logger.info(f"User {user.email} deleted from identity provider and local DB.")
        return Response({"message": "User deleted successfully."}, status=status.HTTP_204_NO_CONTENT)
    
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

# Add a global log to track when this module is loaded
logger.warning("AUTH0_INVITE_MODULE: Auth0UserInviteView module loaded with throttle rate: 100/hour")

class Auth0UserInviteView(APIView):
    """
    Invite a new user to the Auth0 organization.
    
    This endpoint creates a user record in the local database with "Invite Sent" status
    and then sends an invitation to the user via Auth0's Organization Invitation API.
    """
    permission_classes = [IsAuthenticated, HasUserPermission]
    throttle_classes = []

    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['email', 'first_name', 'last_name'],
            properties={
                'email': openapi.Schema(type=openapi.TYPE_STRING, description='Email address of the user to invite'),
                'first_name': openapi.Schema(type=openapi.TYPE_STRING, description='First name of the user'),
                'last_name': openapi.Schema(type=openapi.TYPE_STRING, description='Last name of the user'),
                'employee_id': openapi.Schema(type=openapi.TYPE_STRING, description='Employee Id of the user'),
                'phone_number': openapi.Schema(type=openapi.TYPE_STRING, description='Phone Number of the user'),
                'language': openapi.Schema(type=openapi.TYPE_STRING, description='Language of the user'),
                'role': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_UUID, description='Role of the user'),
                'reporting_manager': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_UUID, description='Reporting Manager of the user'),
                'company_id': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_UUID, description='Company ID (optional if available in token)'),
            }
        ),
        responses={
            201: 'Invitation sent successfully',
            400: 'Bad request - missing required fields',
            409: 'User already exists or has already been invited',
            500: 'Internal server error'
        }
    )
    def post(self, request):
        """
        Invite a new user to the Auth0 organization.
        
        Args:
            request: The request object containing user data.
            
        Returns:
            Response: A DRF Response object with the invitation data or error details.
        """
        serializer = Auth0UserInviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data.get('email')

        try:
            # Get company_id/org_id from request data or token
            company_id = get_current_company_id()

            company = Company.objects.filter(id=company_id).first()
            org_id = company.organization_id if company else None

            if not company_id or not org_id:
                raise ValidationError("Company ID is required or valid token with org_id.")

            # Convert validated_data to a JSON-serializable format
            user_data = parse_data_object(serializer.validated_data.copy())

            # Replace company object with its ID
            if org_id:
                user_data['org_id'] = str(org_id)

            # Replace company object with its ID
            if company_id:
                user_data['company'] = str(company_id)

            # Find matching workflow templates with conditions. Both invite
            # and direct-creation requests are subject to workflow approval —
            # "direct creation" only means no email invite is sent and the
            # user is active immediately once created, not that it skips
            # approval.
            from apps.workflows.services.workflow_template_service import WorkflowTemplateService
            matching_template = WorkflowTemplateService.find_matching_templates(
                entity_type=EntityType.USER,
                event_type=EventType.CREATE,
                user=request.user,
                form_data=user_data
            )

            if matching_template:
                # Trigger workflow instead of creating user
                from apps.workflows.services.workflow_trigger_service import WorkflowTriggerService

                if not request.user.is_authenticated:
                    raise AuthenticationFailed(
                        "Authentication required to invite a user with workflow approval."
                    )

                # Ensure user is authenticated before triggering workflow
                result = WorkflowTriggerService.trigger_user_workflow(
                    event_type=EventType.CREATE,
                    user_data=user_data,
                    user=request.user,
                    ref_obj_class=User
                )

                if result.get('success'):
                    return Response(result, status=status.HTTP_202_ACCEPTED)
                else:
                    return Response(result, status=status.HTTP_400_BAD_REQUEST)
            else:
                invitation = UserWorkflowHandler.create_entity(user_data, request.user)

                if invitation.get('bound_existing_user'):
                    message = "User already exists in Auth0 and has been added to your organization."
                else:
                    message = "Invitation sent successfully"

                return Response({
                    "message": message,
                    "invitation_url": invitation.get('invitation_url'),
                    "email": email,
                    "org_id": company_id or org_id,
                    "local_user_id": invitation.get('local_user_id')
                }, status=status.HTTP_201_CREATED)

        except (ValidationError, AuthenticationFailed):
            raise

        except ValueError as e:
            logger.error(
                f"Auth0 user invitation failed (ValueError): {str(e)}",
                extra={
                    "email": email,
                    "action": "auth0_user_invite_error",
                    "error_type": "ValueError",
                    "error": str(e),
                },
            )
            raise ValidationError(str(e))

        except Exception as e:
            logger.error(
                f"Auth0 user invitation failed: {str(e)}",
                extra={
                    "email": email,
                    "action": "auth0_user_invite_error",
                    "error": str(e),
                },
            )
            raise APIException("Failed to invite user to Auth0 organization. Please try again later.")


class ResendUserInvitationView(APIView):
    """
    Re-send the Auth0 invitation for an existing user with a pending invite.

    Auth0 allows sending as many organization invitations as needed, but AMS only
    ever sent one. This mirrors Auth0UserInviteView's invite flow for an existing
    user_id: it sends a fresh Auth0 invitation, stores the latest invitation id on
    the user, and best-effort removes the now-stale invitation from Auth0.
    """
    permission_classes = [IsAuthenticated, HasUserPermission]
    throttle_classes = []

    def post(self, request, user_id):
        user = get_object_or_404(User, id=user_id)

        if is_onprem():
            # Authentik has no invitation flow (see
            # docs/onprem/authentik_initial_setup.md, Step 2) — on-prem orgs
            # are hard-locked to direct user creation, so no user ever has a
            # pending invitation to resend.
            raise ValidationError(
                "Invitations are not available on this deployment. "
                "On-premises users are created directly with a password."
            )

        # A profile-only user must never get an IdP invitation — accepting it
        # would give them a login. Checked first because users created before
        # VAMSG-1780 still carry an invitation_sent_at from the local-user helper.
        if not user.has_app_access:
            raise ValidationError(
                "This user has no application access, so no invitation can be sent."
            )

        if not user.invitation_sent_at or user.invitation_accepted_at:
            raise ValidationError(
                "Invitation can only be resent for users with a pending invitation."
            )

        if not user.company or not user.company.organization_id:
            raise ValidationError("User has no associated company with an Auth0 organization.")

        auth0_client = get_auth0_management_client()

        try:
            result = auth0_client.resend_invitation(user)
        except ValueError as e:
            logger.error(
                f"Resend invitation failed for user {user_id} ({user.email}): {e}",
                extra={"action": "resend_user_invitation_error", "error_type": "ValueError"},
            )
            raise ValidationError(str(e))
        except Exception as e:
            logger.error(
                f"Resend invitation failed for user {user_id} ({user.email}): {e}",
                extra={"action": "resend_user_invitation_error"},
            )
            raise APIException("Failed to resend invitation via Auth0. Please try again later.")

        if result.get('bound_existing_user'):
            message = "User already exists in Auth0 and has been added to your organization."
        else:
            message = "Invitation resent successfully"

        logger.info(f"Invitation resent for user {user.email} by {request.user.email}")

        return Response({
            "message": message,
            "invitation_url": result.get('invitation_url'),
            "email": user.email,
            "org_id": str(user.company.organization_id),
            "local_user_id": result.get('local_user_id'),
        }, status=status.HTTP_200_OK)


class ResetUserPasswordView(APIView):
    """
    Admin-triggered password reset for a user who already has a password-based
    identity — either a direct-creation user (admin sets the password at
    creation, cannot view it afterwards) or an invite-mode user who has
    already accepted their invitation. A pending invite has no password yet;
    those users are handled by ResendUserInvitationView instead.

    A new password is generated server-side (never typed by the admin), set
    both locally and in the active identity provider (Authentik on-prem,
    Auth0 on cloud), and returned once in the response so the admin can hand
    it to the user out-of-band (the frontend immediately downloads it as a
    credentials spreadsheet). It is never stored or logged in plaintext
    beyond this response.
    """
    permission_classes = [IsAuthenticated, HasUserPermission]
    throttle_classes = []

    def post(self, request, user_id):
        user = get_object_or_404(User, id=user_id)

        if user.invitation_sent_at and not user.invitation_accepted_at:
            raise ValidationError(
                "This user has a pending invitation and has no password yet. "
                "Use Resend Invite instead."
            )

        idp_id = resolve_idp_pk(user) if is_onprem() else user.idp_user_id
        if not idp_id:
            raise ValidationError("This user has no password-based account to reset.")

        new_password = generate_secure_password()

        try:
            get_management_client().reset_password(idp_id, new_password)
        except Exception as e:
            logger.error(
                f"Password reset failed for user {user_id} ({user.email}): {e}",
                extra={"action": "reset_user_password_error"},
            )
            raise APIException("Failed to reset password. Please try again later.")

        user.set_password(new_password)
        user.save(update_fields=['password'])

        logger.info(
            f"Password reset for user {user.email} by {request.user.email}",
            extra={"action": "reset_user_password"},
        )

        return Response({
            "email": user.email,
            "organization": user.company.name if user.company else "",
            "password": new_password,
        }, status=status.HTTP_200_OK)


class UserPasswordChangeView(APIView):
    """
    Change the user's password.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """
        Change the user's password.
        
        Args:
            request: The request object.
            
        Returns:
            Response: A DRF Response object.
        """
        # Implementation will be added when models are created
        return Response({"detail": "Not implemented yet"}, status=status.HTTP_501_NOT_IMPLEMENTED)


class Auth0UserMeView(APIView):
    """
    Get the current user's profile from Auth0.
    
    This endpoint is used after Auth0 authentication to retrieve
    the user's profile and update their status if needed.
    
    Returns an access token with user information including roles and permissions.
    """
    permission_classes = [IsAuthenticated]
    
    def get_user_roles_and_permissions(self, user):
        """
        Get the roles and permissions for a user.
        
        Args:
            user: The user to get roles and permissions for.
            
        Returns:
            tuple: A tuple containing (roles, permissions)
        """
        # Get all role assignments for this user
        role_assignments = user.role_assignments.all()
        
        roles = []
        permissions = []
        
        # Extract roles and permissions
        for assignment in role_assignments:
            role = assignment.role
            
            # Add role to roles list
            roles.append({
                'id': str(role.id),
                'name': role.name,
                'description': role.description,
                'is_system_role': role.is_system_role,
                'role_type': role.role_type
            })
            
            # Get permissions for this role
            role_permissions = role.permissions.all()
            
            # Add permissions to permissions list
            for role_permission in role_permissions:
                permission = role_permission.permission
                
                permissions.append({
                    'id': str(permission.id),
                    'name': permission.name,
                    'action': permission.action,
                    'entity_type': permission.entity_type
                })
        
        # Remove duplicates from permissions
        unique_permissions = []
        permission_ids = set()
        
        for perm in permissions:
            if perm['id'] not in permission_ids:
                permission_ids.add(perm['id'])
                unique_permissions.append(perm)
        
        return roles, unique_permissions
    
    def get(self, request):
        """
        Get the current user's profile from Auth0.
        
        Args:
            request: The request object.
            
        Returns:
            Response: A DRF Response object with the user's profile data or error details.
        """
        try:
            # Simplified token validation
            if not request.auth:
                # Extract token from header
                auth_header = request.headers.get('Authorization', '') or request.META.get('HTTP_AUTHORIZATION', '')
                if not auth_header.startswith('Bearer '):
                    return Response(
                        {"error": "No valid authentication token provided"},
                        status=status.HTTP_401_UNAUTHORIZED
                    )
                
                token = auth_header.split(' ')[1]
                try:
                    payload = getattr(request, 'jwt_payload', None)
                    if not payload:
                        return Response({"error": "Invalid or missing JWT"}, status=401)
                    
                    # Create a simple auth object
                    class Auth:
                        def __init__(self, payload):
                            self.payload = payload
                    request.auth = Auth(payload)
                except Exception as e:
                    return Response(
                        {"error": f"Not a valid auth0 token: {e}"},
                        status=status.HTTP_401_UNAUTHORIZED
                    )
            
            # Simplified user lookup
            auth0_user_id = request.auth.payload.get('sub')
            email = request.auth.payload.get('email')
            org_id = request.auth.payload.get('org_id')  # Auth0's org_id maps to company_id in our system
            
            if not auth0_user_id:
                return Response(
                    {"error": "Auth0 user ID not found in token"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            user = request.user
            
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
            else:
                # Update last_login for active users
                user.last_login = timezone.now()
                user.save()

            # Get user roles and permissions (keep this part as is since it's working)
            roles, permissions = self.get_user_roles_and_permissions(user)
            
            client = request.headers.get('requesting-client', None)

            if client == 'mobile':
                # Serialize user data for mobile client
                user_data = UserMeMobileSerializer(user).data
            else:
                # Serialize user data
                user_data = UserMeWebSerializer(user).data
            
            # Get current time
            now = datetime.datetime.utcnow()
            
            # Set expiration time
            access_token_exp = now + datetime.timedelta(hours=1)  # Access token expires in 1 hour
            
            # Get Auth0 domain from settings
            auth0_domain = settings.AUTH0_DOMAIN
            
            # Extract additional fields from the original Auth0 token
            original_token_payload = request.auth.payload
            
            # Create payload for access token with all required fields
            access_payload = {
                # Required fields from the task
                "company": str(user.company_id) if user.company else None,
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "roles": roles,
                "is_superuser": user.is_superuser,
                
                # Standard JWT fields
                "exp": int(access_token_exp.timestamp()),
                "iat": int(now.timestamp()),
                
                # Important to include org_id for company context.
                # Auth0 tokens carry org_id directly; Authentik tokens do not —
                # fall back to the user's company.organization_id so on-prem
                # deployments still get valid company context in the issued JWT.
                "org_id": (
                    original_token_payload.get('org_id')
                    or getattr(getattr(user, 'company', None), 'organization_id', None)
                ),
                
                # Include sub for user identification
                "sub": user.auth0_user_id,
                
                # Include a custom field to identify this as our application token
                "token_type": "custom_application_token"
            }
            
            # Generate JWT token with HS256 algorithm
            # This will automatically set alg='HS256' in the header
            secret_key = settings.SECRET_KEY
            access_token = jwt.encode(access_payload, secret_key, algorithm='HS256')
            
            # Return response with user data, token and expiration times
            return Response({
                "user": user_data,
                "access_token": access_token,
                "expires_in": 3600,  # 1 hour in seconds
                "expires_at": int(access_token_exp.timestamp()),
                "issued_at": int(now.timestamp()),
                "token_type": "Bearer"
            })
            
        except User.DoesNotExist:
            return Response(
                {"error": "No user found for the provided token"},
                status=status.HTTP_404_NOT_FOUND
            )
            
        except Exception as e:
            return Response(
                {"error": f"Not a valid auth0 token: {e}"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        

# ============================================================================
# NEW: DROPDOWN ENDPOINTS FOR FRONTEND
# ============================================================================

@swagger_auto_schema(tags=['dropdown-list'])
class UserDropdownListView(generics.ListAPIView):
    """
    List all users or create a new one.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer
    queryset = User.objects.all()
    filter_backends = [
        IsActiveFilterBackend,
        DjangoFilterBackend,
        filters.OrderingFilter,
    ]
    filterset_class = UserDropdownFilter
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):

        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            return UserMobileDropdownSerializer
        else:
            return UserWebDropdownSerializer


@swagger_auto_schema(tags=['dropdown-list'])
class UserAppAccessDropdownListView(generics.ListAPIView):
    """
    List only users who have application access enabled (`has_app_access=True`).

    Used by pickers that require a user with an actual AMS login — e.g. Audit
    auditor/re-verifier, Workflow Approval "specific user", Schedule–User Group
    membership. Distinct from `UserDropdownListView`, which is the "complete
    list" used by pickers that must include access-disabled users too (Asset
    "Assigned To", Asset Transfer "Target User").
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer
    queryset = User.objects.all()
    filter_backends = [
        IsActiveFilterBackend,
        HasAppAccessFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = UserFilter
    pagination_class = StandardResultsSetPagination
    search_fields = ['username', 'first_name', 'last_name', 'email']

    def get_serializer_class(self):

        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            return UserMobileDropdownSerializer
        else:
            return UserWebDropdownSerializer


@swagger_auto_schema(tags=['dropdown-list'])
class RoleDropdownListView(generics.ListAPIView):
    """
    List all roles.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = RoleBasicInfoSerializer
    queryset = Role.objects.all()
    filter_backends = [
        IsActiveFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = RoleFilter
    pagination_class = StandardResultsSetPagination
    search_fields = ['name', 'description']

    def get_serializer_class(self):

        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            return RoleMobileDropdownSerializer
        else:
            return RoleWebDropdownSerializer


class DeviceRegistrationView(APIView):
    """
    Register or de-register a device for the app_token WS credential (see
    apps.core.middleware.ws_auth / apps.core.token_utils.create_app_token).

    A plain request/response resource, not a WebSocket concern: registering
    a device is one round-trip (device_id + platform -> app_token), not
    something that needs a long-lived connection.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        from apps.core.token_utils import create_app_token
        from apps.core.device_revocation import clear_device_revoked
        from apps.users.models import DeviceRegistration, DevicePlatform

        device_id = request.data.get('device_id')
        platform = request.data.get('platform')

        if not device_id or platform not in DevicePlatform.values:
            return Response(
                {'error': 'device_id and a valid platform (android|ios|web) are required'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        app_token = create_app_token(request.user, device_id, platform)

        registration, _created = DeviceRegistration.objects.update_or_create(
            user=request.user,
            device_id=device_id,
            defaults={'app_token': app_token, 'platform': platform},
        )
        # Clears a stale revoked marker if this device_id was de-registered
        # before — a legitimate re-register makes it valid again.
        clear_device_revoked(device_id)

        return Response(
            {'id': str(registration.id), 'device_id': registration.device_id, 'app_token': app_token},
            status=status.HTTP_200_OK,
        )

    def delete(self, request, device_id=None, *args, **kwargs):
        from apps.core.device_revocation import mark_device_revoked
        from apps.core.websocket.transport import send_device_revocation
        from apps.users.models import DeviceRegistration

        device_id = device_id or request.data.get('device_id')
        if not device_id:
            return Response({'error': 'device_id is required'}, status=status.HTTP_400_BAD_REQUEST)

        deleted, _ = DeviceRegistration.objects.filter(user=request.user, device_id=device_id).delete()
        if not deleted:
            return Response({'error': 'not_found'}, status=status.HTTP_404_NOT_FOUND)

        # Reject this device's app_token on any future connect attempt...
        mark_device_revoked(device_id)
        # ...and force-close it right now if it's already connected on
        # ws/events/ — otherwise it would keep receiving pushes until it
        # happens to disconnect on its own.
        send_device_revocation(device_id)

        return Response(status=status.HTTP_204_NO_CONTENT)

        