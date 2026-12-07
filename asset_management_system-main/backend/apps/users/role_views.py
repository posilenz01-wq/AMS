"""
API views for role management.
"""

import logging
from rest_framework import status, filters
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from apps.core.permissions.role_permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from django.utils.translation import gettext_lazy as _
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework.viewsets import ModelViewSet

from apps.core.company_context import get_current_company_id
from apps.core.permissions.role_permissions import IsAuthenticated, HasRolePermission
from apps.assets.categories.models import AssetCategory 
from apps.company.models import Company
from apps.master.models import Location, AssetStatus
from apps.users.models import (
    Role,
    Permission,
    RolePermission,
    RoleCategoryAccess,
    RoleLocationAccess,
    RoleStatusVisibility,
    RoleDepartmentAccess,
    UserRoleAssignment,
    User
)
from apps.users.serializers import (
    RoleSerializer,
    PermissionSerializer,
    RolePermissionSerializer,
    RolePermissionAssignSerializer,
    RoleCategoryAccessSerializer,
    RoleCategoryAssignSerializer,
    RoleLocationAccessSerializer,
    RoleLocationAssignSerializer,
    RoleStatusVisibilitySerializer,
    RoleStatusAssignSerializer,
    RoleDepartmentAccessSerializer,
    RoleDepartmentAssignSerializer,
    UserRoleAssignmentSerializer,
    UserRoleAssignRequestSerializer,
)
from apps.company.models import Department
from apps.users.filters import RoleFilter
from apps.core.pagination import StandardResultsSetPagination
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)

logger = logging.getLogger('apps')


class RoleView(ModelViewSet):
    """
    List all roles or create a new role.
    """
    table_config_name = "role"
    permission_classes = [IsAuthenticated, HasRolePermission]
    serializer_class = RoleSerializer
    queryset = Role.objects.all()
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = RoleFilter
    pagination_class = StandardResultsSetPagination

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset
        
    def create(self, request):
        """
        Create a new role.
        
        Required fields in request body:
        - name: The name of the role (string)
        
        Optional fields:
        - description: Description of the role (string)
        
        Args:
            request: The request object.
            company_id: The ID of the company.
            
        Returns:
            Response: The response object with the created role data.
            
        Raises:
            400 Bad Request: If validation fails.
        """

        data = request.data

        # Get the current company
        company_id = get_current_company_id()

        # force the current company context from the token on create
        data['company'] = company_id

        serializer = RoleSerializer(
            data=request.data,
            context={'request': request, 'company_id': company_id}
        )
        
        if serializer.is_valid():
            serializer.save()
            
            # Return the role data
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def retrieve(self, request, role_id):
        """
        Retrieve a role.
        
        Args:
            request: The request object.
            role_id: The ID of the role.
            
        Returns:
            Response: The response object.
        """
        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        role = get_object_or_404(filter_queryset, id=role_id)
        
        serializer = RoleSerializer(role)
        
        return Response(serializer.data)

    def update(self, request, role_id):
        """
        Update a role.
        """
        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        role = get_object_or_404(filter_queryset, id=role_id)

        serializer = RoleSerializer(
            role,
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, role_id):
        """
        Update a role.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        role = get_object_or_404(filter_queryset, id=role_id)

        serializer = RoleSerializer(
            role,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, role_id):
        """
        Delete a role.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        role = get_object_or_404(filter_queryset, id=role_id)

        role.delete()

        return Response(message="Role deleted successfully",status=status.HTTP_204_NO_CONTENT)


class PermissionView(ModelViewSet):
    
    permission_classes = [IsAuthenticated]
    serializer_class = PermissionSerializer
    pagination_class = StandardResultsSetPagination
    queryset = Permission.objects.all()
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ['name']
    lookup_url_kwarg = "permission_id"

    def create(self, request):
        """
        Create a new permission.
        """

        data = request.data

        serializer = PermissionSerializer(
            data=request.data,
            context={'request': request, 'company_id': company_id}
        )
        
        if serializer.is_valid():
            serializer.save()
            
            # Return the role data
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def update(self, request, permission_id):
        """
        Update a permission.
        """
        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        permission = get_object_or_404(filter_queryset, id=permission_id)

        serializer = PermissionSerializer(
            permission,
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, permission_id):
        """
        Update a permission.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        permission = get_object_or_404(filter_queryset, id=permission_id)

        serializer = PermissionSerializer(
            permission,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, permission_id):
        """
        Delete a permission.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        permission = get_object_or_404(filter_queryset, id=permission_id)

        permission.delete()

        return Response(message="Permission deleted successfully",status=status.HTTP_204_NO_CONTENT)


class RolePermissionView(ModelViewSet):
    """
    List all role permissions or create a new role permission.
    """

    permission_classes = [IsAuthenticated, HasRolePermission]
    serializer_class = RolePermissionSerializer
    queryset = RolePermission.objects.all()
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, role_id, permission_id=None):
        """
        Retrieve a role permission.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())

        if role_id and permission_id:
            role_permission = get_object_or_404(filter_queryset, role_id=role_id, permission_id=permission_id)
            serializer = RolePermissionSerializer(role_permission)
        else:
            role_permissions = filter_queryset.filter(role_id=role_id)
            serializer = RolePermissionSerializer(role_permissions, many=True)

        return Response(serializer.data)


    def create(self, request, role_id):
        """
        Create a new role permission.
        """

        company_id = get_current_company_id()

        # Get the role
        role = get_object_or_404(Role, id=role_id, company_id=company_id)
        
        # Create a serializer with the request data
        serializer = RolePermissionAssignSerializer(data=request.data)
        
        # Validate the serializer
        if serializer.is_valid():
            # Get the permission IDs
            permission_ids = serializer.validated_data['permission_ids']
            
            # Get the permissions
            permissions = Permission.objects.filter(id__in=permission_ids, company_id=company_id)
            
            # Create the role permissions
            with transaction.atomic():
                for permission in permissions:
                    RolePermission.objects.get_or_create(
                        role=role,
                        permission=permission,
                        company_id=company_id
                    )
            
            # Get all role permissions
            role_permissions = RolePermission.objects.filter(role=role)
            
            # Serialize the role permissions
            serializer = RolePermissionSerializer(role_permissions, many=True)
            
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def destroy(self, request, role_id, permission_id):
        """
        Delete a role permission.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        role_permission = get_object_or_404(filter_queryset, role_id=role_id, permission_id=permission_id)

        role_permission.delete()

        return Response(message="Role Permission deleted successfully",status=status.HTTP_204_NO_CONTENT)
    

class RoleCategoryAccessView(ModelViewSet):
    """
    List all role categories or create a new role category.
    """

    permission_classes = [IsAuthenticated, HasRolePermission]
    serializer_class = RoleCategoryAccessSerializer
    queryset = RoleCategoryAccess.objects.all()
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, role_id, category_id=None):
        """
        Retrieve a role category access.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())

        if role_id and category_id:
            role_category = get_object_or_404(filter_queryset, role_id=role_id, category_id=category_id)
            serializer = RoleCategoryAccessSerializer(role_category)
        else:
            role_categories = filter_queryset.filter(role_id=role_id)
            serializer = RoleCategoryAccessnSerializer(role_categories, many=True)

        return Response(serializer.data)

    def create(self, request, role_id):
        """
        Create a new role category.
        """

        company_id = get_current_company_id()

        # Get the role
        role = get_object_or_404(Role, id=role_id, company_id=company_id)
        
        # Create a serializer with the request data
        serializer = RoleCategoryAssignSerializer(data=request.data)
        
        # Validate the serializer
        if serializer.is_valid():
            # Get the category IDs
            category_ids = serializer.validated_data['category_ids']
            
            # Get the categories
            categories = AssetCategory.objects.filter(id__in=category_ids, company_id=company_id)
            
            # Create the role categories
            with transaction.atomic():
                for category in categories:
                    RoleCategoryAccess.objects.get_or_create(
                        role=role,
                        permission=permission,
                        company_id=company_id
                    )
            
            # Get all role categories
            role_category_access = RoleCategoryAccess.objects.filter(role=role)
            
            # Serialize the role categories
            serializer = RoleCategoryAccessSerializer(role_category_access, many=True)
            
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def destroy(self, request, role_id, category_id):
        """
        Delete a role category.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        role_category = get_object_or_404(filter_queryset, role_id=role_id, category_id=category_id)

        role_category.delete()

        return Response(message="Role Category deleted successfully",status=status.HTTP_204_NO_CONTENT)


class RoleLocationAccessView(ModelViewSet):
    """
    List all role location or create a new role location.
    """

    permission_classes = [IsAuthenticated, HasRolePermission]
    serializer_class = RoleLocationAccessSerializer
    queryset = RoleLocationAccess.objects.all()
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, role_id, location_id=None):
        """
        Retrieve a role location access.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())

        if role_id and location_id:
            role_location = get_object_or_404(filter_queryset, role_id=role_id, location_id=location_id)
            serializer = RoleLocationAccessSerializer(role_location)
        else:
            role_locations = filter_queryset.filter(role_id=role_id)
            serializer = RoleLocationAccessSerializer(role_locations, many=True)

        return Response(serializer.data)

    def create(self, request, role_id):
        """
        Create a new role location.
        """

        company_id = get_current_company_id()

        # Get the role
        role = get_object_or_404(Role, id=role_id, company_id=company_id)
        
        # Create a serializer with the request data
        serializer = RoleLocationAssignSerializer(data=request.data)
        
        # Validate the serializer
        if serializer.is_valid():
            # Get the location IDs
            location_ids = serializer.validated_data['location_ids']
            
            # Get the locations
            locations = Location.objects.filter(id__in=location_ids, company_id=company_id)
            
            # Create the role location access
            with transaction.atomic():
                for location in locations:
                    RoleLocationAccess.objects.get_or_create(
                        role=role,
                        location=location,
                        company_id=company_id
                    )
            
            # Get all role location access
            role_location_access = RoleLocationAccess.objects.filter(role=role)
            
            # Serialize the role location access
            serializer = RoleLocationAccessSerializer(role_location_access, many=True)
            
            return Response(serializer.data)
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def destroy(self, request, role_id, location_id):
        """
        Delete a role location.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        role_location = get_object_or_404(filter_queryset, role_id=role_id, location_id=location_id)

        role_location.delete()

        return Response(message="Role Location deleted successfully",status=status.HTTP_204_NO_CONTENT)


class RoleStatusVisibilityView(ModelViewSet):
    """
    List all role status visibility or create a new role status Visibility.
    """

    permission_classes = [IsAuthenticated, HasRolePermission]
    serializer_class = RoleStatusVisibilitySerializer
    queryset = RoleStatusVisibility.objects.all()
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, role_id, status_id=None):
        """
        Retrieve a role status visibility access.
        """

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())

        if role_id and status_id:
            role_status = get_object_or_404(filter_queryset, role_id=role_id, status_id=status_id)
            serializer = RoleStatusVisibilitySerializer(role_status)
        else:
            role_statuses = filter_queryset.filter(role_id=role_id)
            serializer = RoleStatusVisibilitySerializer(role_statuses, many=True)

        return Response(serializer.data)

    def create(self, request, role_id):
        """
        Create a new role status visibility access.
        """

        company_id = get_current_company_id()

        # Get the role
        role = get_object_or_404(Role, id=role_id, company_id=company_id)
        
        # Create a serializer with the request data
        serializer = RoleStatusAssignSerializer(data=request.data)
        
        # Validate the serializer
        if serializer.is_valid():
            # Get the status IDs
            status_ids = serializer.validated_data['status_ids']
            
            # Get the statuses
            statuses = AssetStatus.objects.filter(id__in=status_ids, company_id=company_id)
            
            # Create the role status visibility
            with transaction.atomic():
                for status in statuses:
                    RoleStatusVisibility.objects.get_or_create(
                        role=role,
                        status=status,
                        company=company_id
                    )
            
            # Get all role status visibility
            role_status_visibility = RoleStatusVisibility.objects.filter(role=role)
            
            # Serialize the role status visibility
            serializer = RoleStatusVisibilitySerializer(role_status_visibility, many=True)
            
            return Response(serializer.data)
        
        # Return the errors
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def destroy(self, request, role_id, status_id):
        """
        Delete a role status visibility access.
        """

        company_id = get_current_company_id()

        # Get the role (scoped to the current company); also used in the log below
        role = get_object_or_404(Role, id=role_id, company_id=company_id)

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())
        
        role_status = get_object_or_404(filter_queryset, role_id=role_id, status_id=status_id)

        # Check if this is the last visible status
        if RoleStatusVisibility.objects.filter(role_id=role_id, company_id=company_id).count() <= 1:
            return Response(
                {"detail": _("Cannot remove the last visible status. At least one status must be visible.")},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Log status removal
        logger.info(
            f"Status removed from role: {role.name}",
            extra={
                'role_id': str(role_id),
                'company_id': str(company_id),
                'status_id': str(status_id),
                'removed_by': request.user.email,
                'action': 'role_status_remove'
            }
        )

        role_status.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)


class RoleDepartmentAccessView(ModelViewSet):
    """
    List all role departments or bulk-assign departments to a role.
    """

    permission_classes = [IsAuthenticated, HasRolePermission]
    serializer_class = RoleDepartmentAccessSerializer
    queryset = RoleDepartmentAccess.objects.all()
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination

    def retrieve(self, request, role_id, department_id=None):
        """
        Retrieve department access for a role (list or single).
        """
        filter_queryset = self.filter_queryset(self.get_queryset())

        if role_id and department_id:
            role_department = get_object_or_404(filter_queryset, role_id=role_id, department_id=department_id)
            serializer = RoleDepartmentAccessSerializer(role_department)
        else:
            role_departments = filter_queryset.filter(role_id=role_id)
            serializer = RoleDepartmentAccessSerializer(role_departments, many=True)

        return Response(serializer.data)

    def create(self, request, role_id):
        """
        Bulk-assign departments to a role.
        """
        company_id = get_current_company_id()
        role = get_object_or_404(Role, id=role_id, company_id=company_id)

        serializer = RoleDepartmentAssignSerializer(data=request.data)

        if serializer.is_valid():
            department_ids = serializer.validated_data['department_ids']
            departments = Department.objects.filter(id__in=department_ids, company_id=company_id)

            with transaction.atomic():
                for department in departments:
                    RoleDepartmentAccess.objects.get_or_create(
                        role=role,
                        department=department,
                        company_id=company_id,
                    )

            role_department_access = RoleDepartmentAccess.objects.filter(role=role)
            serializer = RoleDepartmentAccessSerializer(role_department_access, many=True)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, role_id, department_id):
        """
        Remove a department from a role.
        """
        filter_queryset = self.filter_queryset(self.get_queryset())
        role_department = get_object_or_404(filter_queryset, role_id=role_id, department_id=department_id)
        role_department.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SystemRoleListView(ModelViewSet):
    """
    List all system-defined roles.
    """
    permission_classes = [IsAuthenticated, HasRolePermission]
    serializer_class = RoleSerializer
    queryset = Role.objects.all()
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    pagination_class = StandardResultsSetPagination
    
    def list(self, request):
        """
        List all system-defined roles with their permissions.
        
        Args:
            request: The request object.
            
        Returns:
            Response: The response object.
        """

        # Get Current Company Context 

        # Get the filtered queryset
        filter_queryset = self.filter_queryset(self.get_queryset())

        # Get all system roles
        system_roles = filter_queryset.filter(is_system_role=True)
        
        # Prepare response data
        response_data = {
            'roles': []
        }
        
        for role in system_roles:
            # Get permissions for this role
            role_permissions = RolePermission.objects.filter(role=role).select_related('permission')
            
            # Serialize role
            role_data = RoleSerializer(role).data
            
            # Add permissions to role data
            role_data['permissions'] = [
                {
                    'action': rp.permission.action,
                    'entity_type': rp.permission.entity_type
                }
                for rp in role_permissions
            ]
            
            response_data['roles'].append(role_data)
        
        return Response(response_data)


class RoleUserListView(ModelViewSet):
    """
    List all users assigned to a role.
    """
    permission_classes = [IsAuthenticated, HasRolePermission]
    serializer_class = UserRoleAssignmentSerializer
    pagination_class = StandardResultsSetPagination
    queryset = UserRoleAssignment.objects.all()
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    def list(self, request, role_id):
        """
        List all users assigned to a role.
        
        Args:
            request: The request object.
            company_id: The ID of the company.
            role_id: The ID of the role.
            
        Returns:
            Response: A DRF Response object with the list of users.
        """
        
        # Get current company
        company_id = get_current_company_id()
        
        # Get company and role
        role = get_object_or_404(Role, id=role_id, company=company_id)
        
        # Get role user assignments
        assignments_query = UserRoleAssignment.objects.filter(
            role=role
        ).select_related('user')

        assignments = assignments_query.order_by('user__email')
        
        # Serialize the users
        serializer = UserRoleAssignmentSerializer(assignments, many=True)
        
        # Return paginated response
        return Response(serializer.data)


class UserRoleAssignmentView(ModelViewSet):
    """
    Assign a role to a user.
    """
    permission_classes = [IsAuthenticated, HasRolePermission]
    pagination_class = StandardResultsSetPagination
    
    @swagger_auto_schema(
        operation_description="Assign a role to a user",
        request_body=UserRoleAssignRequestSerializer,
        responses={
            201: openapi.Response("Role assigned to user", UserRoleAssignmentSerializer),
            400: "Bad Request - Validation error",
            404: "Not Found - Company, user, or role not found"
        },
        tags=['Users - Role Assignments']
    )
    def create(self, request, user_id):
        """
        Assign a role to a user.
        
        Required fields in request body:
        - role_id: UUID of the role to assign to the user
        
        Args:
            request: The request object.
            company_id: The ID of the company.
            user_id: The ID of the user.
            
        Returns:
            Response: The response object with the created role assignment.
            
        Raises:
            400 Bad Request: If validation fails.
            404 Not Found: If the company, user, or role is not found.
        """
        
        # Get the current company
        company_id = get_current_company_id()
        
        # Get the user from the same company as request raises
        user = get_object_or_404(User, id=user_id, company_id=company_id)
        role = get_object_or_404(Role, id=role_id, company_id=company_id)
        
        role_id = serializer.validated_data['role_id']
        
        # Check if the user already has this role
        if UserRoleAssignment.objects.filter(user=user, role=role).exists():
            return Response(
                {'role_id': [_('User already has this role.')]},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create the role assignment
        with transaction.atomic():
            
            serializer = UserRoleAssignmentSerializer({
                'user': user.id,
                'role': role.id,
                'created_by': request.user.id if request.user.is_authenticated else None
            })
            
            if not serializer.is_valid():
                return Response(
                    serializer.errors,
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            serializer.save()
        
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )