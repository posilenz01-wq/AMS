"""
Views for the comprehensive role management API.
"""

from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, filters
from apps.core.permissions.role_permissions import HasRolePermission
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.core.company_context import get_current_company_id

from apps.users.models import (
    Role,
    RolePermission,
    RoleCategoryAccess,
    RoleLocationAccess,
    RoleStatusVisibility,
    RoleDepartmentAccess,
)
from apps.users.serializers_combined import (
    RoleManagementSerializer,
    RoleManagementResponseSerializer
)
from apps.users.serializers import (
    RoleSerializer,
    RoleCategoryAccessSerializer,
    RoleLocationAccessSerializer,
    RoleStatusVisibilitySerializer,
    RoleDepartmentAccessSerializer,
    RolePermissionSerializer,
    RoleMobileListSerializer,
)
from apps.company.models import Company
from apps.company.serializers import CompanyBasicInfoSerializer
from apps.core.pagination import StandardResultsSetPagination
from django_filters.rest_framework import DjangoFilterBackend
from apps.users.filters import RoleFilter
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)

class RoleManagementView(APIView):
    """
    Create, retrieve, or update a role with all its associated data in a single request.
    This includes permissions, category access, location access, and status visibility.
    """
    table_config_name = "role"
    permission_classes = [HasRolePermission]
    serializer_class = RoleSerializer
    queryset = Role.objects.all().order_by("-created_at")
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    filterset_class = RoleFilter

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    @swagger_auto_schema(
        operation_description="Get comprehensive details of a role or list all roles",
        responses={
            200: openapi.Response(
                "Comprehensive role details or list of roles", 
                RoleManagementResponseSerializer
            ),
            404: "Not Found - Role or company not found"
        },
        tags=['Users - Role Management']
    )
    def get(self, request, role_id=None):
        """
        Get comprehensive details of a role or list all roles for a company.
        
        Args:
            request: The request object.
            company_id: The ID of the company.
            role_id: The ID of the role (optional).
            
        Returns:
            Response: The response object with the role details or list of roles.
        """
        client = request.headers.get('requesting-client', None)
        
        # Get the current company
        company_id = get_current_company_id()
        
        # Get the company
        company = get_object_or_404(Company, id=company_id)
        
        # If role_id is provided, get details for that specific role
        if role_id:
            # Get the role
            role = get_object_or_404(Role, id=role_id, company=company)
            
            # Get all associated data
            permissions = RolePermission.objects.filter(role=role)
            categories = RoleCategoryAccess.objects.filter(role=role)
            locations = RoleLocationAccess.objects.filter(role=role)
            statuses = RoleStatusVisibility.objects.filter(role=role)
            departments = RoleDepartmentAccess.objects.filter(role=role)

            # Create the response data
            response_data = {
                'company': company.id,
                'company_details': CompanyBasicInfoSerializer(company).data,
                'role': RoleSerializer(role).data,
                'permissions': RolePermissionSerializer(permissions, many=True).data,
                'categories': RoleCategoryAccessSerializer(categories, many=True).data,
                'locations': RoleLocationAccessSerializer(locations, many=True).data,
                'statuses': RoleStatusVisibilitySerializer(statuses, many=True).data,
                'departments': RoleDepartmentAccessSerializer(departments, many=True).data,
            }
            
            return Response(response_data)
        
        # If no role_id is provided, list all roles for the company
        else:
            # Get all roles for the company
            queryset = Role.objects.all().order_by("-created_at")

            if request.query_params.get("cf") == "true":
                # Runtime GC filter path
                for backend in self.get_filter_backends():
                    queryset = backend().filter_queryset(request, queryset, self)
                roles = queryset
            else:
                # Apply all filters
                for backend in self.filter_backends:
                    queryset = backend().filter_queryset(request, queryset, self)

                # Apply the Role Filter class
                roles = RoleFilter(
                    request.GET,
                    queryset=queryset,
                    request=request
                ).qs.distinct()

            # use pagination
            paginator = StandardResultsSetPagination()
            paginated_roles = paginator.paginate_queryset(roles, request)
            if client == 'mobile':
                serializer = RoleMobileListSerializer(roles, many=True)
            else:
                # Serialize the roles
                serializer = RoleSerializer(paginated_roles, many=True)

            return paginator.get_paginated_response(serializer.data)
    
    @swagger_auto_schema(
        operation_description="Create a new role with all its associated data",
        request_body=RoleManagementSerializer,
        responses={
            201: openapi.Response(
                "Created role with all its associated data", 
                RoleManagementResponseSerializer
            ),
            400: "Bad Request - Validation error"
        },
        tags=['Users - Role Management']
    )
    def post(self, request):
        """
        Create a new role with all its associated data.
        
        Required fields in request body:
        - name: The name of the role (string)
        
        Optional fields:
        - description: Description of the role (string)
        - permission_ids: List of permission UUIDs to assign to the role
        - category_ids: List of category UUIDs to assign to the role
        - location_ids: List of location UUIDs to assign to the role
        - status_ids: List of status UUIDs to assign to the role
        
        Args:
            request: The request object.
            company_id: The ID of the company.
            
        Returns:
            Response: The response object with the created role data.
            
        Raises:
            400 Bad Request: If validation fails.
        """
        # Get the current company
        company_id = get_current_company_id()
        
        # Get the company
        company = get_object_or_404(Company, id=company_id)
        
        # Create a serializer with the request data
        serializer = RoleManagementSerializer(
            data=request.data,
            context={'request': request, 'company_id': company_id}
        )
        
        # Validate the serializer
        if serializer.is_valid():
            # Save the role and its associated data
            role = serializer.save()
            
            # Get all associated data
            permissions = RolePermission.objects.filter(role=role)
            categories = RoleCategoryAccess.objects.filter(role=role)
            locations = RoleLocationAccess.objects.filter(role=role)
            statuses = RoleStatusVisibility.objects.filter(role=role)
            departments = RoleDepartmentAccess.objects.filter(role=role)

            # Create the response data
            response_data = {
                'role': RoleSerializer(role).data,
                'permissions': RolePermissionSerializer(permissions, many=True).data,
                'categories': RoleCategoryAccessSerializer(categories, many=True).data,
                'locations': RoleLocationAccessSerializer(locations, many=True).data,
                'statuses': RoleStatusVisibilitySerializer(statuses, many=True).data,
                'departments': RoleDepartmentAccessSerializer(departments, many=True).data,
            }

            return Response(
                response_data,
                status=status.HTTP_201_CREATED
            )
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    
    @swagger_auto_schema(
        operation_description="Update a role with all its associated data",
        request_body=RoleManagementSerializer,
        responses={
            200: openapi.Response(
                "Updated role with all its associated data", 
                RoleManagementResponseSerializer
            ),
            400: "Bad Request - Validation error",
            404: "Not Found - Role not found"
        },
        tags=['Users - Role Management']
    )
    def put(self, request, role_id):
        """
        Update a role with all its associated data.
        
        Optional fields in request body:
        - name: The name of the role (string)
        - description: Description of the role (string)
        - permission_ids: List of permission UUIDs to assign to the role
        - category_ids: List of category UUIDs to assign to the role
        - location_ids: List of location UUIDs to assign to the role
        - status_ids: List of status UUIDs to assign to the role
        
        Args:
            request: The request object.
            company_id: The ID of the company.
            role_id: The ID of the role.
            
        Returns:
            Response: The response object with the updated role data.
            
        Raises:
            400 Bad Request: If validation fails.
            404 Not Found: If the role is not found.
        """
        # Get the current company
        company_id = get_current_company_id()

        company = get_object_or_404(Company, id=company_id)
        
        # Get the role
        role = get_object_or_404(Role, id=role_id, company=company)
        
        # Create a serializer with the request data
        serializer = RoleManagementSerializer(
            data=request.data,
            context={'request': request, 'company_id': company_id, 'instance': role}
        )
        
        # Validate the serializer
        if serializer.is_valid():
            # Update the role and its associated data
            role = serializer.update(role, serializer.validated_data)
            
            # Get all associated data
            permissions = RolePermission.objects.filter(role=role)
            categories = RoleCategoryAccess.objects.filter(role=role)
            locations = RoleLocationAccess.objects.filter(role=role)
            statuses = RoleStatusVisibility.objects.filter(role=role)
            departments = RoleDepartmentAccess.objects.filter(role=role)

            # Create the response data
            response_data = {
                'role': RoleSerializer(role).data,
                'permissions': RolePermissionSerializer(permissions, many=True).data,
                'categories': RoleCategoryAccessSerializer(categories, many=True).data,
                'locations': RoleLocationAccessSerializer(locations, many=True).data,
                'statuses': RoleStatusVisibilitySerializer(statuses, many=True).data,
                'departments': RoleDepartmentAccessSerializer(departments, many=True).data,
            }

            return Response(response_data)
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )