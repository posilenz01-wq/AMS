# Standard library
import base64
import datetime
import logging
import json
from datetime import datetime, time, timedelta

# Third-party
import jwt
from django.conf import settings
from django.core.exceptions import BadRequest
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_yasg.utils import swagger_auto_schema
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework_simplejwt.tokens import RefreshToken

from drf_yasg import openapi

from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from celery.result import AsyncResult

# Local apps
from apps.core.filters import IsActiveFilterBackend
from apps.core.pagination import StandardResultsSetPagination
from apps.core.permissions.role_permissions import (
    IsSuperAdminUser,
    IsAuthenticated
)
from apps.core.throttling import(
    Auth0OrganizationRateThrottle,
)


from apps.multi_tenancy.serializers import Auth0OrganizationWithAdminSerializer
from apps.users.services.sso_service import SSOService
from middleware.auth0 import get_auth0_user_from_request, validate_jwt
from apps.core.infrastructure.registry import get_management_client


from apps.multi_tenancy.tenant_context import get_current_tenant_id
from apps.multi_tenancy.models import (
    ClientOrganization,
    ConnectionConfiguration,
    InfraProvider,
    ProvisioningStep,
    ClientAdminUser,
    AuditLog,
    AdminUser,
)
from apps.multi_tenancy.serializers import (
    ClientOrganizationSerializer,
    ClientOrganizationDetailedSerializer,
    ClientOrganizationCreateSerializer,
    ConnectionConfigurationSerializer,
    ProvisioningStepSerializer,
    ProvisioningStepUpdateSerializer,
    ClientAdminUserSerializer,
    AuditLogSerializer,
    DashboardMetricsSerializer,
    RecentActivitySerializer,
    ConnectionCacheMetricsSerializer,
    Auth0OrganizationWithAdminEditSerializer
)
from apps.multi_tenancy.serializers import (
    AdminUserSerializer,
)

from apps.multi_tenancy.service import (
    ConnectionService,
    ClientOrganizationService,
    ProvisioningError
)

from apps.multi_tenancy.services.webhook import WebhookService

from apps.multi_tenancy.filters import ClientOrganizationFilter, ClientAdminUserFilter


logger = logging.getLogger(__name__)


class ClientOrganizationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing client organizations.
    """
    queryset = ClientOrganization.objects.all().order_by('name')
    filter_backends = [
        DjangoFilterBackend, 
        filters.SearchFilter, 
        filters.OrderingFilter
        ]
    pagination_class = StandardResultsSetPagination
    filterset_class = ClientOrganizationFilter
    search_fields = ['name', 'contact_name', 'contact_email']
    ordering_fields = ['name', 'created_at', 'updated_at']

    def get_serializer_class(self):
        if self.action == 'create':
            return ClientOrganizationCreateSerializer
        return ClientOrganizationSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

    @swagger_auto_schema(
        method='post',
        operation_description="""
        Perform various actions on a client organization:
        - disable_organization: Disable the organization
        - run_migration: Run database migration
        - run_provisioning: Run infrastructure provisioning
        """,
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=['action'],
            properties={
                'action': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    enum=['disable_organization', 'enable_organization', 'run_migration', 'run_provisioning'],
                    description='Action to perform'
                )
            }
        ),
        responses={
            200: openapi.Response(
                description="Action performed successfully",
                examples={
                    "application/json": {
                        "message": "Organization disabled successfully"
                    }
                }
            ),
            500: openapi.Response(
                description="Internal server error",
                examples={
                    "application/json": {
                        "error": "Failed to perform action"
                    }
                }
            )
        }
    )
    @action(detail=True, methods=['post'])
    def actions(self, request, pk=None):
        """
        Perform various actions on a client organization:
        - disable_organization
        - run_migration
        - run_provisioning
        
        POST data should include:
        {
            "action": "disable_organization|enable_organization|run_migration|run_provisioning|specific_action",
            "params": {} # Optional parameters for the action
        }
        """
        organization = self.get_object()
        action_type = request.data.get('action')
        params = request.data.get('params', {})

        # fetch the request domain for logging
        # Get the full origin for CORS configuration
        request_origin = f"{request.scheme}://{request.get_host()}"
        params['request_origin'] = request_origin

        if action_type == 'disable_organization':
            return self._disable_organization(organization)
        elif action_type == 'enable_organization':
            return self._enable_organization(organization)
        elif action_type == 'run_migration':
            return self._run_migration(organization)
        elif action_type == 'run_provisioning':
            return self._run_provisioning(organization)
        elif action_type == 'specific_action':
            return self._specific_action(organization, **params)
        else:
            return Response(
                {"error": f"Unknown action: {action_type}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['get'])
    def specific_actions(self, request, pk=None):
        """
        Lists of specific actions that can be performed on the organization.
        """
        actions = [
            {
                "name": "Run Tenant Permission Sync",
                "value": "rt_tenant_permission_sync",
            },
            {
                "name": "Sync Organization to Tenant",
                "value": "rt_sync_organization",
            },
            {
                "name": "Sync Admin User to Tenant",
                "value": "rt_sync_admin_to_tenant",
            },
            {
                "name": "Run Post Tenant Setup Jobs",
                "value": "rp_post_tenant_setup_jobs",
            },
            {
                "name": "Reset Storage Provisioning Step",
                "value": "reset_storage_provisioning_step",
            },
            {
                "name": "Adjust Inconsistency",
                "value": "adjust_inconsistency",
            },
            {
                "name": "Setup Cors for Current Domain",
                "value": "setup_cors_current_domain",
            }
        ]

        return Response(
            actions, status=status.HTTP_200_OK
        )

    def _disable_organization(self, organization):
        """Disable a client organization"""
        try:
            ClientOrganizationService.disable_client_organization(organization)
            return Response({
                "message": f"Organization {organization.name} disabled successfully"
            })
        except Exception as e:
            return Response(
                {"error": f"Failed to disable organization: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    def _enable_organization(self, organization):
        """Enable a client Organization"""
        try:
            ClientOrganizationService.enable_client_organization(organization)
            return Response({
                "message": f"Organization {organization.name} enabled successfully"
            })
        except ProvisioningError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {"error": f"Failed to enable organization: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _run_migration(self, organization, **kwargs):
        """Run database migration for organization"""
        try:
            from apps.multi_tenancy.enums import ProvisioningStepName, ProvisioningStepStatus
            from apps.multi_tenancy.tasks import database_migration
            # TODO: Implement migration logic

            STEP_NAME = ProvisioningStepName.DB_MIGRATION
            
            # Get or create the provisioning step
            step = ProvisioningStep.objects.get(
                client_organization=organization,
                step_name=STEP_NAME
            )

            step.status = ProvisioningStepStatus.PENDING
            step.save()

            task = database_migration.delay(str(organization.id), str(self.request.user.id))

            logger.info(f"Running migration for organization {organization.name}")
            return Response({
                "message": f"Migration started for {organization.name}",
                "status": "in-progress",
                "task_id": str(task.id)
            })
        except Exception as e:
            return Response(
                {"error": f"Failed to start migration: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _run_provisioning(self, organization, **kwargs):
        """Run infrastructure provisioning for organization"""
        try:
            from apps.multi_tenancy.tasks import manual_tenant_provisioning
            # TODO: Implement provisioning logic
            task = manual_tenant_provisioning.delay(str(organization.id), str(self.request.user.id))
            logger.info(f"Starting provisioning for organization {organization.name}")
            return Response({
                "message": f"Provisioning started for {organization.name}",
                "status": "in-progress",
                "task_id": str(task.id)
            })
        except Exception as e:
            return Response(
                {"error": f"Failed to start provisioning: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _specific_action(self, organization, **kwargs):
        """
        Run specific action for organization
        
        action:

        tenant_permission_sync - Sync tenant permissions


        """
        try:
            from apps.multi_tenancy.tasks import (
                tenant_permission_sync,
                sync_organization_to_tenant,
                sync_admin_to_tenant,
                post_tenant_setup_jobs
                )
            
            action = kwargs.get('action')
            if not action:
                raise BadRequest("Action parameter is required in payload for specific_action")
            
            if action == 'rt_tenant_permission_sync':
                task = tenant_permission_sync.delay(str(organization.id))
            elif action == 'rt_sync_organization':
                task = sync_organization_to_tenant.delay(str(organization.id))
            elif action == 'rt_sync_admin_to_tenant':
                task = sync_admin_to_tenant.delay(str(organization.id))
            elif action == 'rp_post_tenant_setup_jobs':
                task = post_tenant_setup_jobs.delay(str(organization.id), str(self.request.user.id))
            elif action == 'reset_storage_provisioning_step':
                from apps.multi_tenancy.service import ProvisioningService
                from apps.multi_tenancy.services.auditlog import AuditLogService

                #  1.3 Change the Storage creation Provisioning from skipped to pending (so manual provisoning can trigger the run)
                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_RESET_STORAGE_STEP,
                    f"API: Resetting storage provisioning step for organization {organization.name} ({organization.id})",
                    async_log=False
                )
                ProvisioningService.reset_storage_provisioning_step(organization)

                AuditLogService.log_adjust_inconsistency(
                    organization,
                    AuditLogService.ActionTypes.AI_RESET_STORAGE_STEP,
                    f"API: Reset storage provisioning step for organization {organization.name} ({organization.id})", 
                    async_log=False
                )
                return Response({
                    "message": f"Reset storage provisioning step for {organization.name}",
                    "status": "completed"}
                    )
            elif action == 'adjust_inconsistency':
                from django.core.management import call_command

                call_command('adjust_inconsistency')

                return Response({
                    "message": f"Adjusting inconsistencies for {organization.name} in background. Check audit logs for details.",
                    "status": "processing"
                    })   
            
            elif action == 'setup_cors_current_domain':

                request_origin = kwargs.get('request_origin')
                if not request_origin:
                    raise BadRequest("request_origin parameter is required to setup CORS for current domain")
                
                from apps.core.storage.manager import get_storage_manager

                manager = get_storage_manager(str(organization.id))

                manager.backend.setup_cors(allowed_origins=[request_origin])

                return Response({
                    "message": f"Setup CORS for domain {request_origin} for organization {organization.name}",
                    "status": "completed"
                    })

            else:
                raise BadRequest(f"Unknown specific action: {action}")

            logger.info(f"Starting specific action {action} for organization {organization.name}")
            
            return Response({
                "message": f"Provisioning started for {organization.name}",
                "status": "in-progress",
                "task_id": str(task.id)
            })
        except Exception as e:
            return Response(
                {"error": f"Failed to start provisioning: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @swagger_auto_schema(
        method='get',
        operation_description="""
        Get infrastructure configuration schema for provisioning based on cloud provider.
        
        This endpoint returns a form schema based on the selected cloud provider (Azure, AWS, GCP).
        The schema includes available regions, compute SKUs, and other provider-specific options.
        """,
        manual_parameters=[
            openapi.Parameter(
                'provider',
                openapi.IN_QUERY,
                description="Cloud provider (azure, aws, gcp, onpremise)",
                type=openapi.TYPE_STRING,
                required=True,
                enum=['azure', 'aws', 'gcp', 'onpremise']
            )
        ],
        tags=['Infrastructure']
    )    
    @action(detail=False, methods=['get'])
    def infra_config(self, request):
        """
        Get the infrastructure configuration schema for provisioning.
        """
        from apps.multi_tenancy.enums import CloudProvider
        from apps.multi_tenancy.service import InfraProviderService

        provider = request.query_params.get('provider')
        if not provider or not CloudProvider.is_valid_provider(provider):
            return Response(
                {"error": "Provider query parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        schema = InfraProviderService.form_builder_schema_for(provider)

        return Response(schema)

    @swagger_auto_schema(
        method='get',
        operation_description="""
        Get the feature-flags form schema for an organization based on cloud provider.

        Returns a form schema (currently: user_creation_mode) reflecting what an
        organization on this provider is allowed to configure — e.g. on-prem is
        locked to direct user-creation only.
        """,
        manual_parameters=[
            openapi.Parameter(
                'provider',
                openapi.IN_QUERY,
                description="Cloud provider (azure, aws, gcp, onpremise)",
                type=openapi.TYPE_STRING,
                required=True,
                enum=['azure', 'aws', 'gcp', 'onpremise']
            )
        ],
        tags=['Feature Flags']
    )
    @action(detail=False, methods=['get'])
    def feature_flags_schema(self, request):
        """
        Get the feature-flags form schema for organization creation (CREATE flow —
        every field editable). For an existing organization, the schema is already
        embedded in the detail response as `feature_flags_schema`.
        """
        from apps.multi_tenancy.enums import CloudProvider
        from apps.multi_tenancy.service import FeatureFlagService

        provider = request.query_params.get('provider')
        if not provider or not CloudProvider.is_valid_provider(provider):
            return Response(
                {"error": "Provider query parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        schema = FeatureFlagService.feature_flags_schema_for(provider)

        return Response(schema)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def get_currencies(self, request):
        """
        Get the list of supported currencies.
        """
        from apps.multi_tenancy.service import ClientOrganizationService

        currencies = ClientOrganizationService.get_supported_currencies()
        return Response(currencies)


    @action(detail=True, methods=['get'])
    def provisioning_details(self, request, pk=None):
        """
        Get detailed provisioning information for a client organization.
        """
        organization = self.get_object()
        # Get provisioning steps queryset
        steps_queryset = ProvisioningStep.objects.filter(
            client_organization=organization
        ).order_by('step_name')

        # Use the standard pagination
        page = self.paginate_queryset(steps_queryset)
        if page is not None:
            serializer = ProvisioningStepSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        # Fallback if pagination is disabled
        serializer = ProvisioningStepSerializer(steps_queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def audit_logs(self, request, pk=None):
        """
        Get audit logs for a client organization.
        """
        organization = self.get_object()
        logs_queryset = AuditLog.objects.filter(
            client_organization=organization
        ).order_by('-timestamp')

        # Use the standard pagination
        page = self.paginate_queryset(logs_queryset)
        if page is not None:
            serializer = AuditLogSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        # Fallback if pagination is disabled
        serializer = AuditLogSerializer(logs_queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def migration_history(self, request, pk=None):
        """
        Get migration history for a client organization.
        """
        organization = self.get_object()
        
        from apps.multi_tenancy.tenant_context import tenant_context
        from apps.multi_tenancy.services.migration import TenantMigrationChecker
        from apps.multi_tenancy.service import setup_tenant_database

        try:
            # Ensure the tenant_database_setup is complete
            setup_tenant_database(organization)

            with tenant_context(organization.id):
                checker = TenantMigrationChecker()
                migrations = checker.get_migration_state(organization)

                return Response({
                    "results": migrations
                })
        except Exception as e:
            logger.error(f"Failed to get migration history for {organization.name}: {str(e)}")
            return Response(
                {"error": f"Failed to get migration history: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ConnectionConfigurationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing connection configurations.
    """
    queryset = ConnectionConfiguration.objects.all().order_by('client_organization__name')
    serializer_class = ConnectionConfigurationSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    pagination_class = StandardResultsSetPagination
    filterset_fields = ['is_active', 'client_organization']
    search_fields = ['client_organization__name']
    ordering_fields = ['client_organization__name', 'created_at', 'updated_at']

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


class ProvisioningStepViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing provisioning steps.
    """
    queryset = ProvisioningStep.objects.all().order_by('client_organization__name', 'step_name')
    filter_backends = [
        DjangoFilterBackend, 
        filters.SearchFilter, 
        filters.OrderingFilter
        ]
    pagination_class = StandardResultsSetPagination
    filterset_fields = ['status', 'client_organization', 'step_name']
    search_fields = ['client_organization__name', 'step_name']
    ordering_fields = ['client_organization__name', 'created_at', 'updated_at']

    def get_serializer_class(self):
        if self.action in ['update', 'partial_update']:
            return ProvisioningStepUpdateSerializer
        return ProvisioningStepSerializer


class ClientAdminUserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing client admin users.
    """
    queryset = ClientAdminUser.objects.all()
    serializer_class = ClientAdminUserSerializer
    filter_backends = [
        DjangoFilterBackend, 
        filters.SearchFilter, 
        filters.OrderingFilter
        ]
    filterset_class = ClientAdminUserFilter
    pagination_class = StandardResultsSetPagination
    search_fields = [
        'client_organization__name', 
        'user__email', 
        ]
    ordering_fields = [
        'client_organization__name', 
        'user__email', 
        'created_at', 
        'updated_at'
        ]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing audit logs.
    """
    queryset = AuditLog.objects.all().order_by('-timestamp')
    serializer_class = AuditLogSerializer
    filter_backends = [
        DjangoFilterBackend, 
        filters.SearchFilter, 
        filters.OrderingFilter
        ]
    pagination_class = StandardResultsSetPagination
    filterset_fields = ['client_organization', 'action_type', 'resource_type', 'user_email']
    search_fields = ['client_organization__name', 'action', 'user_email']
    ordering_fields = ['timestamp', 'client_organization__name', 'action_type']


@api_view(['GET'])
@permission_classes([IsSuperAdminUser])
def dashboard_metrics(request):
    """
    Get dashboard metrics.
    """
    metrics = DashboardMetricsSerializer.get_metrics()
    serializer = DashboardMetricsSerializer(metrics)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsSuperAdminUser])
def recent_activities(request):
    """
    Get recent activities.
    """
    # Get activities from the last 30 days
    thirty_days_ago = timezone.now() - timedelta(days=30)
    activities = AuditLog.objects.filter(timestamp__gte=thirty_days_ago).order_by('-timestamp')[:20]
    serializer = RecentActivitySerializer(activities, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsSuperAdminUser])
def test_tenant_context(request):
    """
    Test endpoint to verify tenant context resolution in middleware.        
    Returns information about the current tenant context.
    """
    tenant_id = get_current_tenant_id()
    tenant_name = None

    if tenant_id:
        try:
            tenant = ClientOrganization.objects.get(id=tenant_id)
            tenant_name = tenant.name
        except ClientOrganization.DoesNotExist:
            pass

    # Get relevant headers for debugging
    tenant_headers = {}
    for key, value in request.META.items():
        if key.startswith('HTTP_X_TENANT') or key.startswith('HTTP_AUTHORIZATION'):
            tenant_headers[key] = value

    return Response({
        'user': request.user.username,
        'user_id': str(request.user.id),
        'tenant_id': tenant_id,
        'tenant_name': tenant_name,
        'tenant_headers': tenant_headers,
        'session_data': {k: v for k, v in request.session.items() if k.startswith('tenant_')}
    })


@api_view(['GET'])
@permission_classes([IsSuperAdminUser])
def connection_cache_metrics(request):
    """
    Get connection string cache metrics.
    
    Returns metrics about the connection string cache performance, including:
    - Cache hits and misses
    - Hit rate percentage
    - Number of Key Vault calls
    - Current cache size
    - Cache uptime
    """
    metrics = ConnectionService.get_connection_cache_metrics()
    serializer = ConnectionCacheMetricsSerializer(metrics)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsSuperAdminUser])
def reset_connection_cache_metrics(request):
    """
    Reset connection string cache metrics.
    
    Resets all cache metrics counters to zero.
    """
    from .connection_cache import connection_string_cache
    connection_string_cache.reset_metrics()
    return Response({"status": "success", "message": "Cache metrics reset successfully"})


@api_view(['POST'])
@permission_classes([IsSuperAdminUser])
def invalidate_connection_cache(request):
    """
    Invalidate the connection string cache.
    
    Clears all cached connection strings, forcing them to be retrieved from Key Vault on next access.
    """
    from .connection_cache import connection_string_cache
    connection_string_cache.invalidate_all()
    return Response({"status": "success", "message": "Connection string cache invalidated successfully"})


#=================================================


# These are skeleton views that will be implemented when models are created
class AdminUserView(ModelViewSet):
    """
    List all users or create a new one.
    """
    permission_classes = [IsSuperAdminUser]
    serializer_class = AdminUserSerializer
    queryset = AdminUser.objects.all()
    filter_backends = [
        IsActiveFilterBackend,
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    search_fields = ['username', 'first_name', 'last_name', 'email']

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
        
        serializer = AdminUserSerializer(user)
        
        return Response(serializer.data)

    def update(self, request, user_id):
        """
        Update a user.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        user = get_object_or_404(filter_queryset, id=user_id)

        serializer = AdminUserSerializer(
            user,
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()
            
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, user_id):
        """
        Update a user.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        user = get_object_or_404(filter_queryset, id=user_id)

        serializer = AdminUserSerializer(
            user,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    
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


class AdminUserProfileView(ModelViewSet):
    """
    Retrieve the current user's profile.
    """
    permission_classes = [IsSuperAdminUser]
    serializer_class = AdminUserSerializer
    
    def get_object(self):
        """
        Get the current user.
        
        Returns:
            User: The current user.
        """
        return self.request.user


class Auth0UserTokenView(APIView):
    """
    Validate and get user information, roles, and permissions from the database.
    Return this information along with access and refresh tokens.
    """
    permission_classes = [IsSuperAdminUser]
    
    def get(self, request):
        """
        Get the current user's information,
        Generate and return access and refresh tokens.
        
        Args:
            request: The request object.
            
        Returns:
            Response: A DRF Response object with the user's profile data,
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
                    user = AdminUser.objects.get(auth0_user_id=auth0_user_id)
                except AdminUser.DoesNotExist:
                    # If not found by Auth0 ID, try to find by email
                    if email:
                        user = AdminUser.objects.get(email=email)
                        # Update the user's Auth0 ID
                        user.auth0_user_id = auth0_user_id
                    else:
                        # If no email in token, raise DoesNotExist to trigger the exception handler
                        raise AdminUser.DoesNotExist("AdminUser not found by Auth0 ID and no email in token")
                
                # Check if user status is "Invite Sent" (is_active=False)
                if not user.is_active:
                    # Update user status to "Invite Accepted"
                    user.is_active = True
                    user.last_login = timezone.now()
                    user.invitation_accepted_at = timezone.now()
                    user.save()
                    
                    logger.info(
                        f"AdminUser {user.email} activated after accepting invitation",
                        extra={
                            "auth0_user_id": auth0_user_id,
                            "org_id": org_id,
                            "email": user.email,
                            "action": "auth0_user_activation"
                        }
                    )
                else:
                    # Just save the user to update the Auth0 ID if it was found by email
                    user.save()
                
                # Generate tokens
                refresh = RefreshToken.for_user(user)
                
                # Add custom claims to the token
                refresh['auth0_user_id'] = auth0_user_id
                refresh['email'] = user.email
                
                # Serialize user data
                serializer = UserSerializer(user)
                
                # Return user data, roles, permissions, and tokens
                response_data = {
                    'user': serializer.data,
                    'access_token': str(refresh.access_token),
                    'refresh_token': str(refresh),
                    'token_type': 'Bearer'
                }
                
                return Response(response_data)
                
            except AdminUser.DoesNotExist:
                # Handle case where user exists in Auth0 but not in local DB
                logger.warning(
                    f"AdminUser with Auth0 ID {auth0_user_id} not found in local database",
                    extra={
                        "auth0_user_id": auth0_user_id,
                        "org_id": org_id,
                        "email": email,
                        "action": "auth0_user_token_not_found"
                    }
                )
                
                # Return error response
                return Response(
                    {"error": "AdminUser not found in local database"},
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


class Auth0OrganizationListView(ModelViewSet):
    """
    List organizations from the local database with pagination.
    
    This endpoint is restricted to authenticated users.
    It retrieves a paginated list of organizations from the local Company model.
    
    - List action uses ClientOrganizationSerializer
    - Retrieve action uses ClientOrganizationDetailedSerializer
    """
    permission_classes = [IsSuperAdminUser]
    queryset = ClientOrganization.objects.all()
    pagination_class = StandardResultsSetPagination
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
    ]
    filterset_class = ClientOrganizationFilter
    search_fields = ['name', 'slug', 'organization_id', 'description']
    ordering_fields = ['name', 'created_at', 'updated_at']

    def get_serializer_class(self):
        """
        Return different serializers based on the action:
        - list: ClientOrganizationSerializer (basic fields)
        - retrieve: ClientOrganizationDetailedSerializer (detailed fields)
        """
        if self.action == 'retrieve':
            return ClientOrganizationDetailedSerializer
        return ClientOrganizationSerializer


   
class Auth0AdminUsersListView(ModelViewSet):
    """
    List admin users from the local database with pagination.
    
    This endpoint is restricted to authenticated users.
    It retrieves a paginated list of users with the Admin role from the local database
    across all companies.
    """
    permission_classes = [IsSuperAdminUser]
    queryset = ClientAdminUser.objects.all()
    serializer_class = ClientAdminUserSerializer
    pagination_class = StandardResultsSetPagination

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
    ]
    filterset_class = ClientAdminUserFilter
    search_fields = ['user__email', 'user__first_name', 'user__last_name', 'client_organization__name']
    ordering_fields = ['user__email', 'client_organization__name', 'created_at', 'updated_at']


class Auth0OrganizationWithAdminView(APIView):
    """
    Create a new organization in Auth0 and a new admin user with direct password setup.
    
    This endpoint is restricted to superadmins only.
    It creates a new organization in Auth0 and a new admin user with direct password setup,
    then assigns the admin user to the organization with the specified role.
    """
    permission_classes = [IsSuperAdminUser]
    throttle_classes = [Auth0OrganizationRateThrottle]
    
    def post(self, request):
        """
        Create a new organization in Auth0 and a new admin user with direct password setup.
        
        Args:
            request: The request object containing organization and admin data.
            
        Returns:
            Response: A DRF Response object with the created organization and admin data or error details.
        """
        import json
        from apps.core.infrastructure.utils import is_onprem

        # Parse JSON strings from multipart form data
        try:
            organization_data = json.loads(request.data.get('organization', '{}'))
            admin_data = json.loads(request.data.get('admin', '{}'))

            # Construct the data in the format expected by the serializer
            parsed_data = {
                'organization': organization_data,
                'admin': admin_data
            }
        except (json.JSONDecodeError, TypeError) as e:
            return Response({
                'error': f'Invalid JSON data: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Upload the logo if it is available or else None.
        logo_file = request.FILES.get('logo', None)
        logo_data = None
        if logo_file:
            # Validate logo file
            if not logo_file.content_type.startswith('image/'):
                raise BadRequest("Logo must be an image file")
                
            # Check file size (max 1MB)
            max_size = 1 * 1024 * 1024  # 1MB
            if logo_file.size > max_size:
                raise BadRequest(f"Logo file size must be less than {max_size // (1024*1024)}MB")

            import base64
            
            # Read file content and encode as base64
            logo_file.seek(0)  # Reset file pointer
            file_content = logo_file.read()
            encoded_content = base64.b64encode(file_content).decode('utf-8')
            
            # Store logo metadata and base64 data
            logo_data = {
                'filename': logo_file.name,
                'content_type': logo_file.content_type,
                'size': logo_file.size,
                'data': encoded_content,  # Base64 encoded file content
                'upload_timestamp': timezone.now().isoformat(),
                'status': 'pending'  # Will be updated after cloud upload
            }
            
            logger.info(f"Logo processed for JSON storage: {logo_file.name} ({logo_file.size} bytes)")

        serializer = Auth0OrganizationWithAdminSerializer(data=parsed_data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        auth0_org_id = None
        sso_connection_id = None
        auth0_user_id = None
        organization = None
        user = None
        
        try:
            # Extract validated data
            org_data = serializer.validated_data['organization']
            admin_data = serializer.validated_data['admin']
            
            # Log the organization and admin creation attempt
            logger.info("Organization and admin user creation attempt")

            # Identity provider management client (Auth0 on cloud, Authentik on on-prem)
            idp_client = get_management_client()

            # Create organization in identity provider (Auth0 org / Authentik group)
            auth0_org = idp_client.create_auth0_organization(
                org_data["slug"],
                org_data["name"]
            )
            auth0_org_id = auth0_org["id"]
            
            # SSO is a cloud-only feature (per-org Auth0 WAAD connection). On-prem
            # authenticates via global Authentik OIDC and does NOT use per-org SSO,
            # so it is force-disabled here regardless of what the client sent.
            sso_enabled = org_data.get('sso_enabled', False)
            # Convert string 'true'/'false' to boolean if needed
            if isinstance(sso_enabled, str):
                sso_enabled = sso_enabled.lower() == 'true'
            if is_onprem():
                sso_enabled = False

            sso_connection_id = None

            if sso_enabled:
                sso_settings = org_data.get('sso_settings', None)
                if sso_settings:
                    # Ensure sso_settings is a dictionary
                    if isinstance(sso_settings, str):
                        try:
                            sso_settings = json.loads(sso_settings)
                        except json.JSONDecodeError:
                            raise ValueError("SSO settings must be a valid JSON object")

                    # Create WAAD connection in Auth0
                    connection_data = {
                        "name": sso_settings["connection_name"],
                        "strategy": "waad",
                        "display_name": sso_settings["display_name"],
                        "tenant_domain": sso_settings["tenant_domain"],
                        "client_id": sso_settings["client_id"],
                        "client_secret": sso_settings["client_secret"],
                        "use_common_endpoint": sso_settings.get("use_common_endpoint", False),
                        "identity_api_version": sso_settings.get("identity_api_version", "microsoft-identity-platform-v2.0"),
                    }

                    # Create WAAD connection (cloud / Auth0 only)
                    logger.info("Creating WAAD connection")

                    connection = idp_client.create_waad_connection(connection_data, auth0_org_id)
                    sso_connection_id = connection["id"]

                    logger.info("WAAD connection created successfully")
            
            # Create admin user in identity provider (Auth0 on cloud, Authentik on on-prem)
            idp_reference = None
            if is_onprem():
                # Authentik exposes two identifiers (uuid + integer pk); go
                # through create_user() directly (not the Auth0-shaped
                # create_auth0_user() shim) so both are available, then split
                # them the same way create_superadmin.py does.
                from apps.core.utils.helper import split_authentik_identifiers
                name = f'{admin_data["first_name"]} {admin_data["last_name"]}'.strip()
                authentik_user = idp_client.create_user(
                    email=admin_data["email"],
                    password=admin_data["password"],
                    name=name,
                )
                auth0_user_id, idp_reference = split_authentik_identifiers(authentik_user)
            else:
                auth0_user = idp_client.create_auth0_user(
                    admin_data["email"],
                    admin_data["password"],
                    admin_data["first_name"],
                    admin_data["last_name"]
                )
                auth0_user_id = auth0_user["user_id"]
            logger.info("Identity provider admin user created successfully")

            with transaction.atomic():

                # Create user in local database
                user = AdminUser.objects.create(
                    email=admin_data["email"],
                    first_name=admin_data["first_name"],
                    last_name=admin_data["last_name"],
                    username=admin_data["email"],
                    phone_number=admin_data.get("phone_number", ""),
                    auth0_user_id=auth0_user_id,
                    idp_reference=idp_reference,
                    is_active=True,
                )
                logger.info("Local admin user created successfully")
                
                # Create organization in local database with only the fields that exist in the model
                company_data = {
                    'name': org_data["name"],
                    'description': org_data.get("description", ""),
                    'slug': org_data.get("slug"),
                    'is_active': False, # New orgs are inactive by default
                    'organization_id': auth0_org_id,
                    'feature_flags': org_data.get('feature_flags') or {},
                    'created_at': timezone.now(),
                    'updated_at': timezone.now(),
                    'created_by': request.user,
                    'updated_by': request.user
                }
                
                # Add SSO fields if SSO is enabled
                if sso_enabled and sso_connection_id:
                    company_data['sso_enabled'] = True
                    company_data['sso_provider'] = 'waad'
                    company_data['sso_connection_id'] = sso_connection_id
                    company_data['sso_settings'] = org_data.get('sso_settings')
                
                # Create the company
                organization = ClientOrganization.objects.create(**company_data)
                logger.info("Client Organization created successfully")

                # Company profile settings
                profile_settings = org_data.get('profile', {})
                for k, v in profile_settings.items():
                    organization.set_profile_field(k, v)

                # Handle the logo in custom metadata
                if logo_data:
                    organization.set_custom_metadata_field('logo_handling_data', logo_data)

                organization.save(update_fields=['custom_metadata', 'profile'])

                # create 1-to-1 relationship models
                # 1. Create InfraProvider
                provider_name = org_data.get("infra_provider")
                infra_provider = InfraProvider.objects.create(
                    client_organization= organization,
                    provider= provider_name,  # Default provider, can be made dynamic
                    display_name= f"{(provider_name or '').capitalize()} Provider",
                    region= org_data.get("infra_region"),  # From settings
                    is_active= True
                )

                infra_resources = org_data.get("infra_config", {}).get("resources", {}) or {}

                if is_onprem():
                    # On-prem connection details carry secrets (DB password,
                    # storage keys). Persist ONLY non-secret metadata to the DB;
                    # the full input (incl. secrets) is stashed in the vault after
                    # commit so provisioning can read it.
                    from apps.multi_tenancy.services.onprem import onprem_metadata_resource
                    for resource_name, resource_config in infra_resources.items():
                        infra_provider.set_resource(
                            resource_name,
                            onprem_metadata_resource(resource_name, resource_config),
                        )
                else:
                    for resource_name, resource_config in infra_resources.items():
                        infra_provider.set_resource(resource_name, resource_config)

                infra_provider.save()
                logger.info("InfraProvider created successfully")

                # 2. Create ConnectionConfiguration
                connection_config = ConnectionConfiguration.objects.create(
                    client_organization=organization,
                    is_active=True,
                    created_at= timezone.now(),
                    updated_at= timezone.now(),
                    created_by=request.user,
                    updated_by=request.user
                )
                logger.info("ConnectionConfiguration created successfully")

                # Assigning Admin relationship to the user and organization
                ClientAdminUser.objects.create(
                    user=user,
                    client_organization=organization,
                    is_active=True,
                    created_by=request.user,
                    updated_by=request.user
                )
                logger.info("ClientAdminUser relationship created successfully")

            # On-prem: bind the new tenant admin to their org-specific Authentik
            # group and to the common ams-tenant-users group (per
            # docs/onprem/authentik_initial_setup.md: "Tenant users go into
            # ams-tenant-users and their organization group"). Best-effort:
            # log rather than fail the whole request, since the org/admin/DB
            # records are already committed above.
            if is_onprem():
                from middleware.authentik_management import TENANT_GROUP_NAME
                try:
                    idp_client.assign_user_to_organization(
                        auth0_user_id=idp_reference,
                        auth0_org_id=auth0_org_id,
                    )
                    tenant_group = idp_client.get_group_by_name(TENANT_GROUP_NAME)
                    if tenant_group:
                        idp_client.assign_user_to_organization(
                            auth0_user_id=idp_reference,
                            auth0_org_id=tenant_group['id'],
                        )
                    else:
                        logger.warning(
                            "Authentik group '%s' not found — new admin %s was not "
                            "added to the common tenant-users group. Create it per "
                            "docs/onprem/authentik_initial_setup.md, Step 5.",
                            TENANT_GROUP_NAME, user.email,
                        )
                except Exception as e:
                    logger.error(
                        "Failed to bind new admin %s to Authentik group(s): %s",
                        user.email, e, exc_info=True,
                    )

            # On-prem: stash the raw connection input (incl. secrets) in the vault
            # so provisioning can read and test it. Nothing sensitive is stored in
            # the admin database — only non-secret metadata (persisted above).
            if is_onprem():
                from apps.multi_tenancy.services.onprem import store_provisioning_input
                store_provisioning_input(str(organization.id), infra_resources)

            # Trigger the celery task to provision default resources
            # PLACEHOLDER

            # Queue the provisioning task
            from apps.multi_tenancy.tasks import auto_tenant_provisioning
            task = auto_tenant_provisioning.delay(str(organization.id), str(request.user.id))
            
            # Log successful organization and admin creation
            logger.info("Auth0 organization and admin created successfully")
            
            # Return response
            response_data = {
                "organization": ClientOrganizationSerializer(organization).data,
                "message": "Organization and admin user created successfully",
                "task_id": str(task.id)
            }
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            # Handle errors
            error_message = str(e)

            logger.error(f"Auth0 organization and admin creation failed: {error_message}", exc_info=True)
            
            return Response({
                "error": error_message
            }, status=status.HTTP_400_BAD_REQUEST)


class Auth0OrganizationEditView(ModelViewSet):
    queryset = ClientOrganization.objects.all()
    permission_classes = [IsSuperAdminUser]
    throttle_classes = [Auth0OrganizationRateThrottle]
    
    def partial_update(self, request, pk):
        """
        Partially update an existing organization in Auth0 and the local database.
        
        Args:
            request: The request object containing updated organization data.
            pk: The primary key of the organization to update.
        """

        from apps.core.infrastructure.utils import is_onprem

        organization = self.get_object()

        # Parse JSON strings from multipart form data
        try:
            organization_data = json.loads(request.data.get('organization', '{}'))
            admin_data = json.loads(request.data.get('admin', '{}'))

            # Construct the data in the format expected by the serializer
            parsed_data = {
                'organization': organization_data,
                'admin': admin_data
            }
        except (json.JSONDecodeError, TypeError) as e:
            return Response({
                'error': f'Invalid JSON data: {str(e)}'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Store the logo as base64 in custom_metadata — upload handled by post_save signal.
        logo_file = request.FILES.get('logo', None)
        logo_data = None
        if logo_file:
            # Validate logo file
            if not logo_file.content_type.startswith('image/'):
                raise BadRequest("Logo must be an image file")

            # Check file size (max 1MB)
            max_size = 1 * 1024 * 1024  # 1MB
            if logo_file.size > max_size:
                raise BadRequest(f"Logo file size must be less than {max_size // (1024*1024)}MB")

            # Read file content and encode as base64
            logo_file.seek(0)
            file_content = logo_file.read()
            encoded_content = base64.b64encode(file_content).decode('utf-8')

            logo_data = {
                'filename': logo_file.name,
                'content_type': logo_file.content_type,
                'size': logo_file.size,
                'data': encoded_content,
                'upload_timestamp': timezone.now().isoformat(),
                'status': 'pending',  # Uploaded asynchronously via post_save signal
            }

            logger.info(f"Logo stored for pending upload: {logo_file.name} ({logo_file.size} bytes)")

        serializer = Auth0OrganizationWithAdminEditSerializer(
            data=parsed_data,
            context={'client_organization': organization}
            )
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            org_data = serializer.validated_data['organization']
            admin_data = serializer.validated_data['admin']

            infra_resources = org_data.get("infra_config", {}).get("resources", {}) or {}

            # Point 3: on-prem infra resources can only be edited while the org is
            # DISABLED (editing + re-provisioning would otherwise disrupt a live tenant).
            if is_onprem() and infra_resources and organization.is_active:
                return Response(
                    {"error": "Disable the organization before editing its infrastructure configuration."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            old_admin_state = organization.admin_user.user

            with transaction.atomic():

                old_admin_state.first_name = admin_data.get('first_name', old_admin_state.first_name)
                old_admin_state.last_name = admin_data.get('last_name', old_admin_state.last_name)
                old_admin_state.phone_number = admin_data.get('phone_number', old_admin_state.phone_number)

                old_admin_state.save()

                organization.name = org_data.get('name', organization.name)
                organization.description = org_data.get('description', organization.description)
                if org_data.get('feature_flags') is not None:
                    organization.feature_flags = org_data['feature_flags']
                organization.updated_at = timezone.now()
                organization.updated_by = request.user

                # Update the profile settings
                profile_settings = org_data.get('profile', {})
                for k, v in profile_settings.items():
                    organization.set_profile_field(k, v)

                # Store pending logo in custom_metadata for upload via post_save signal
                if logo_data:
                    organization.set_custom_metadata_field('logo_handling_data', logo_data)

                organization.save()

                infra_provider = InfraProvider.objects.get(client_organization=organization)

                onprem_input_to_store = None

                if is_onprem():
                    # Keep secrets out of the admin DB (see create flow). Persist
                    # only non-secret metadata to the DB; the full input (incl.
                    # secrets) is written to the vault AFTER commit below.
                    from apps.multi_tenancy.services.onprem import onprem_metadata_resource
                    for resource_name, resource_config in infra_resources.items():
                        infra_provider.set_resource(
                            resource_name,
                            onprem_metadata_resource(resource_name, resource_config),
                        )
                    if infra_resources:
                        onprem_input_to_store = infra_resources
                else:
                    for resource_name, resource_config in infra_resources.items():
                        infra_provider.set_resource(resource_name, resource_config)

                infra_provider.save()

            # After commit: refresh the vault-stored provisioning input so a
            # subsequent re-provision picks up the edited connection details.
            # (Kept outside the transaction so a rollback can't leave the DB and
            # the vault out of sync.)
            if onprem_input_to_store is not None:
                from apps.multi_tenancy.services.onprem import store_provisioning_input
                store_provisioning_input(str(organization.id), onprem_input_to_store)

                # Auto-reset ONLY the step(s) for the changed resource(s) so the
                # admin's next "Run Provisioning" re-binds them. Downstream steps
                # (schema-setup/migration/tenant-setup) are intentionally NOT reset —
                # cross-step compatibility is the devops admin's manual responsibility.
                from apps.multi_tenancy.service import ProvisioningService
                from apps.multi_tenancy.enums import ProvisioningStepName
                steps_to_reset = []
                if "database" in onprem_input_to_store:
                    steps_to_reset.append(ProvisioningStepName.DB_CREATION)
                if "storage" in onprem_input_to_store:
                    steps_to_reset.append(ProvisioningStepName.STORAGE_CREATION)
                if steps_to_reset:
                    ProvisioningService.reset_steps_for_reprovision(organization, steps_to_reset)

            logger.info("Auth0 organization and admin updated successfully")

            return Response({
                "organization": ClientOrganizationSerializer(organization).data,
                "message": "Auth0 organization and admin updated successfully"
            }, status=status.HTTP_200_OK)

        except Exception as e:

            error_message = str(e)
            logger.error(f"Auth0 organization and admin update failed: {error_message}", exc_info=True)
            
            return Response({
                "error": error_message,
            }, status=status.HTTP_400_BAD_REQUEST)


class Auth0UserMeView(APIView):
    """
    Get the current user's profile from Auth0.
    
    This endpoint is used after Auth0 authentication to retrieve
    the user's profile and update their status if needed.
    
    Returns an access token with user information including roles and permissions.
    """
    permission_classes = [IsAuthenticated]
    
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
            
            # Check if this is an SSO user
            is_sso_user = SSOService.is_sso_user(auth0_user_id)
            
            # Try to find user by Auth0 ID first
            try:
                user = AdminUser.objects.get(auth0_user_id=auth0_user_id)
            except AdminUser.DoesNotExist:
                return Response(
                        {"error": "No user found for the provided token"},
                        status=status.HTTP_404_NOT_FOUND
                    )
            
            # Check if user status is "Invite Sent" (is_active=False)
            if not user.is_active:
                # Update user status to "Invite Accepted"
                user.is_active = True
                user.last_login = timezone.now()
                user.invitation_accepted_at = timezone.now()
                user.save()
            
            # Serialize user data
            user_data = AdminUserSerializer(user).data
            
            # Get current time
            now = datetime.utcnow()
            
            # Set expiration time
            access_token_exp = now + timedelta(hours=1)  # Access token expires in 1 hour

            # Get Auth0 domain from settings
            auth0_domain = settings.AUTH0_DOMAIN
            
            # Extract additional fields from the original Auth0 token
            original_token_payload = request.auth.payload
            
            # Create payload for access token with all required fields
            access_payload = {
                # Required fields from the task
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "is_superuser": user.is_superuser,
                #"permissions": permissions,
                
                # Standard JWT fields
                "exp": int(access_token_exp.timestamp()),
                "iat": int(now.timestamp()),
                
                # Include org_id for company context.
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
            
            # Log token creation for debugging
            if is_sso_user:
                logger.info(f"Created custom HS256 token for SSO user {user.email}")
            else:
                logger.info(f"Created custom HS256 token for user {user.email}")
            
            # Return response with user data, token and expiration times
            return Response({
                "user": user_data,
                "access_token": access_token,
                "expires_in": 3600,  # 1 hour in seconds
                "expires_at": int(access_token_exp.timestamp()),
                "issued_at": int(now.timestamp()),
                "token_type": "Bearer"
            })

        except AdminUser.DoesNotExist:
            return Response(
                {"error": "No user found for the provided token"},
                status=status.HTTP_404_NOT_FOUND
            )
            
        except Exception as e:
            return Response(
                {"error": f"Not a valid auth0 token: {e}"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
class Auth0OrganizationDeleteView(APIView):
    """
    Delete an organization in both Auth0 and the local database.
    Only accessible by admins/superadmins.
    """
    permission_classes = [IsSuperAdminUser]

    def delete(self, request, org_id):
        """
        Delete an organization by org_id.
        """
        from apps.company.models import Company
        organization = get_object_or_404(Company, organization_id=org_id)
        # Delete from identity provider (Auth0 on cloud, Authentik group on on-prem)
        if organization.organization_id:
            idp_client = get_management_client()  # Auth0 (cloud) or Authentik (INFRA_PROVIDER=onpremise)
            try:
                idp_client.delete_organization(organization.organization_id)
            except Exception as e:
                logger.error(f"Failed to delete organization in identity provider: {e}")
                return Response(
                    {"error": f"Failed to delete organization in identity provider: {e}"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        # Delete from local DB
        organization.delete()
        logger.info(f"Organization {organization.name} deleted from identity provider and local DB.")
        return Response({"message": "Organization deleted successfully."}, status=status.HTTP_204_NO_CONTENT)


#=================================================
# Webhooks
#=================================================


@method_decorator(csrf_exempt, name='dispatch')
class GenericWebhookView(View):
    """
    Generic webhook endpoint that supports two types:
    Type 1: Query param based - /webhook?handler=xxxxx
    Type 2: Payload based - /webhook with handler in body
    """
    
    @swagger_auto_schema(
        operation_description="""
        Generic webhook endpoint supporting two formats:
        
        **Type 1 (Query Param):**
        - URL: /webhook?event=user_registration
        - Body: { "email": "user@example.com", "name": "John" }
        
        **Type 2 (Payload):**
        - URL: /webhook
        - Body: { "handler": "payment_notification", "data": {...}, "args": [], "kwargs": {} }
        """,
        manual_parameters=[
            openapi.Parameter(
                'handler',
                openapi.IN_QUERY,
                description="Event/action identifier (Type 1 webhooks only). Examples: user_registration, payment_notification, email_webhook",
                type=openapi.TYPE_STRING,
                required=False,
                example="user_registration"
            ),
        ],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            description="Request body format depends on webhook type",
            properties={
                'handler': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description='Event/action identifier (Type 2 webhooks only)',
                    example='payment_notification'
                ),
                'data': openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description='Main webhook data payload',
                    example={'transaction_id': 'TXN123', 'amount': 100.00}
                ),
                'args': openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(type=openapi.TYPE_STRING),
                    description='Positional arguments (optional)',
                    example=['arg1', 'arg2']
                ),
                'kwargs': openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description='Keyword arguments (optional)',
                    example={'priority': 'high', 'retry': True}
                ),
            },
            example={
                "handler": "payment_notification",
                "data": {
                    "transaction_id": "TXN123456",
                    "amount": 100.00,
                    "currency": "USD"
                },
                "kwargs": {
                    "priority": "high"
                }
            }
        ),
        responses={
            # 200: openapi.Response(
            #     description="Webhook processed successfully",
            #     examples={
            #         "application/json": {
            #             "status": "success",
            #             "message": "Webhook processed successfully",
            #             "task_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            #             "result": {"status": "registered", "user_id": 123}
            #         }
            #     }
            # ),
            400: openapi.Response(
                description="Bad request - Invalid JSON or missing event",
                examples={
                    "application/json": {
                        "error": "event is required either in query param or payload"
                    }
                }
            ),
            500: openapi.Response(
                description="Internal server error",
                examples={
                    "application/json": {
                        "error": "Internal server error",
                        "detail": "Error details"
                    }
                }
            )
        },
        tags=['Webhooks']
    )
    def post(self, request, *args, **kwargs):
        try:
            # Parse request body
            try:
                body = json.loads(request.body.decode('utf-8'))
            except json.JSONDecodeError:
                return JsonResponse({
                    'error': 'Invalid JSON payload'
                }, status=400)
            
            # Type 1: Query param based
            handler = request.GET.get('handler')
            
            if handler:
                # Type 1: Entire body is data
                webhook_data = {
                    'method': handler,
                    'data': body,
                    'args': [],
                    'kwargs': {}
                }
            else:
                # Type 2: Method in payload
                handler = body.get('handler')
                
                if not handler:
                    return JsonResponse({
                        'error': 'handler is required either in query param or payload'
                    }, status=400)
                
                webhook_data = {
                    'method': handler,
                    'data': body.get('data', {}),
                    'args': body.get('args', []),
                    'kwargs': body.get('kwargs', {})
                }
            
            # Process webhook through service
            result = WebhookService.process_webhook(webhook_data)
            
            return JsonResponse({
                'status': 'success',
                'message': result.get('message', 'Webhook processed successfully'),
                'task_id': result.get('task_id'),
                'result': result.get('result')
            }, status=200)
            
        except Exception as e:
            logger.error(f"Webhook processing error: {str(e)}", exc_info=True)
            return JsonResponse({
                'error': 'Internal server error',
                'detail': str(e)
            }, status=500)


class WebhookTaskStatusAPIView(APIView):
    """
    Check the status of an async webhook task
    """
    
    def get(self, request, task_id):
        """Get task status by task_id"""
        try:
            task_result = AsyncResult(task_id)
            
            response_data = {
                'task_id': task_id,
                'status': task_result.status,
                'result': task_result.result if task_result.successful() else None,
            }
            
            # Add additional info based on status
            if task_result.status == 'PENDING':
                response_data['info'] = 'Task is waiting to be executed'
            elif task_result.status == 'STARTED':
                response_data['info'] = 'Task has started'
            elif task_result.status == 'RETRY':
                response_data['info'] = 'Task is being retried'
            elif task_result.status == 'FAILURE':
                response_data['error'] = str(task_result.result)
                response_data['traceback'] = task_result.traceback
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error retrieving task status: {str(e)}")
            return Response({
                'error': 'Failed to retrieve task status',
                'detail': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
