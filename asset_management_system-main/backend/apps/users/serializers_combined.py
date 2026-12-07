from rest_framework import serializers
from django.utils.translation import gettext_lazy as _
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction

from typing import List

from .models import (
    Role,
    Permission,
    RolePermission,
    RoleCategoryAccess,
    RoleLocationAccess,
    RoleStatusVisibility,
    RoleDepartmentAccess,
    UserRoleAssignment
)
from .serializers import (
    RoleSerializer,
    PermissionSerializer,
    RolePermissionSerializer,
    RoleCategoryAccessSerializer,
    RoleLocationAccessSerializer,
    RoleStatusVisibilitySerializer,
    RoleDepartmentAccessSerializer,
)
from apps.assets.categories.models import AssetCategory
from apps.master.models import Location, AssetStatus
from apps.company.models import Company, Department

class EntitlementService:

    @staticmethod
    def get_supporting_permissions(permissions:List[Permission]):

        from apps.core.enums import get_supporting_entitlements
        
        supporting_permission_tuples = []

        for permission in permissions:

            supporting_entitlements = get_supporting_entitlements(permission.entity_type, permission.action)

            if supporting_entitlements:
                supporting_permission_tuples.extend(supporting_entitlements)

        # Convert tuples to Permission objects
        supporting_permissions = []
        
        for entity_type, action in list(set(supporting_permission_tuples)):
            try:
                permission = Permission.objects.get(entity_type=entity_type.value, action=action.value)
                supporting_permissions.append(permission)
            except Permission.DoesNotExist:
                continue

        # get the list of permission objects
        return supporting_permissions
         

class RoleManagementSerializer(serializers.Serializer):
    """
    Serializer for creating or updating a role with all its associated data in a single request.
    This includes permissions, category access, location access, and status visibility.
    """
    # Role data
    name = serializers.CharField(max_length=100)
    description = serializers.CharField(required=False, allow_blank=True)
    
    # Associated data
    permission_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    category_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    location_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    status_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    department_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )

    def validate(self, data):
        """
        Validate that the role name is unique within the company.
        """
        name = data.get('name')
        company_id = self.context.get('company_id')
        instance = self.context.get('instance')
        
        if name and company_id:
            # Check if a role with this name already exists in this company
            if instance:
                # Update case - exclude current instance
                exists = Role.objects.filter(
                    name=name, 
                    company_id=company_id
                ).exclude(id=instance.id).exists()
            else:
                # Create case
                exists = Role.objects.filter(
                    name=name, 
                    company_id=company_id
                ).exists()
            
            if exists:
                raise serializers.ValidationError(
                    _("A role with this name already exists in this company.")
                )
        
        return data
    
    @transaction.atomic
    def create(self, validated_data):
        """
        Create a new role with all its associated data.
        """
        # Extract data
        name = validated_data.get('name')
        description = validated_data.get('description', '')
        permission_ids = validated_data.get('permission_ids', [])
        category_ids = validated_data.get('category_ids', [])
        location_ids = validated_data.get('location_ids', [])
        status_ids = validated_data.get('status_ids', [])
        department_ids = validated_data.get('department_ids', [])
        
        # Get context data
        company_id = self.context.get('company_id')
        request = self.context.get('request')
        user = request.user
        company = Company.objects.get(id=company_id)
        
        # Create the role
        role_data = {
            'name': name,
            'description': description,
            'company_id': company_id,
            'is_system_role': False,
            'role_type': 'custom'
        }
        
        # Add user information if we have an authenticated user
        if user.is_authenticated:
            role_data['created_by'] = user
            role_data['updated_by'] = user
        
        # Create the role
        role = Role.objects.create(**role_data)
        
        # Assign permissions
        if permission_ids:
            permissions = list(Permission.objects.filter(id__in=permission_ids))
            
            # Get supporting entitlements
            permissions = EntitlementService.get_supporting_permissions(permissions)
            for permission in permissions:
                RolePermission.objects.create(
                    role=role,
                    permission=permission,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )
        
        # Assign categories
        if category_ids:
            categories = AssetCategory.objects.filter(id__in=category_ids, company_id=company_id)
            for category in categories:
                RoleCategoryAccess.objects.create(
                    role=role,
                    category=category,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )
        
        # Assign locations
        if location_ids:
            locations = Location.objects.filter(id__in=location_ids, site__company_id=company_id)
            for location in locations:
                RoleLocationAccess.objects.create(
                    role=role,
                    location=location,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )
        
        # Assign statuses
        if status_ids:
            statuses = AssetStatus.objects.filter(id__in=status_ids, company_id=company_id)
            for status in statuses:
                RoleStatusVisibility.objects.create(
                    role=role,
                    status=status,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )

        # Assign departments
        if department_ids:
            departments = Department.objects.filter(id__in=department_ids, company_id=company_id)
            for department in departments:
                RoleDepartmentAccess.objects.create(
                    role=role,
                    department=department,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )

        return role

    @transaction.atomic
    def update(self, instance, validated_data):
        """
        Update an existing role with all its associated data.
        """
        # Extract data
        name = validated_data.get('name')
        description = validated_data.get('description')
        permission_ids = validated_data.get('permission_ids', [])
        category_ids = validated_data.get('category_ids', [])
        location_ids = validated_data.get('location_ids', [])
        status_ids = validated_data.get('status_ids', [])
        department_ids = validated_data.get('department_ids', [])
        
        # Get context data
        company_id = self.context.get('company_id')
        request = self.context.get('request')
        user = request.user
        company = Company.objects.get(id=company_id)
        
        # Update the role
        if name:
            instance.name = name
        if description is not None:
            instance.description = description
        if user.is_authenticated:
            instance.updated_by = user
        instance.save()
        
        # Update permissions if provided
        if 'permission_ids' in validated_data:
            # Clear existing permissions
            RolePermission.objects.filter(role=instance).delete()
            
            # Add new permissions
            permissions = list(Permission.objects.filter(id__in=permission_ids))

            # Get supporting entitlements
            permissions = EntitlementService.get_supporting_permissions(permissions)
            for permission in permissions:
                RolePermission.objects.create(
                    role=instance,
                    permission=permission,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )
        
        # Update categories if provided
        if 'category_ids' in validated_data:
            # Clear existing categories
            RoleCategoryAccess.objects.filter(role=instance).delete()
            
            # Add new categories
            categories = AssetCategory.objects.filter(id__in=category_ids, company_id=company_id)
            for category in categories:
                RoleCategoryAccess.objects.create(
                    role=instance,
                    category=category,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )
        
        # Update locations if provided
        if 'location_ids' in validated_data:
            # Clear existing locations
            RoleLocationAccess.objects.filter(role=instance).delete()
            
            # Add new locations
            locations = Location.objects.filter(id__in=location_ids, site__company_id=company_id)
            for location in locations:
                RoleLocationAccess.objects.create(
                    role=instance,
                    location=location,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )
        
        # Update statuses if provided
        if 'status_ids' in validated_data:
            # Clear existing statuses
            RoleStatusVisibility.objects.filter(role=instance).delete()

            # Add new statuses
            statuses = AssetStatus.objects.filter(id__in=status_ids, company_id=company_id)
            for status in statuses:
                RoleStatusVisibility.objects.create(
                    role=instance,
                    status=status,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )

        # Update departments if provided
        if 'department_ids' in validated_data:
            # Clear existing department access
            RoleDepartmentAccess.objects.filter(role=instance).delete()

            # Add new departments
            departments = Department.objects.filter(id__in=department_ids, company_id=company_id)
            for department in departments:
                RoleDepartmentAccess.objects.create(
                    role=instance,
                    department=department,
                    company=company,
                    created_by=user if user.is_authenticated else None
                )

        return instance


class RoleManagementResponseSerializer(serializers.Serializer):
    """
    Serializer for returning a comprehensive view of a role with all its associated data.
    """
    role = RoleSerializer()
    permissions = RolePermissionSerializer(many=True)
    categories = RoleCategoryAccessSerializer(many=True)
    locations = RoleLocationAccessSerializer(many=True)
    statuses = RoleStatusVisibilitySerializer(many=True)
    departments = RoleDepartmentAccessSerializer(many=True)