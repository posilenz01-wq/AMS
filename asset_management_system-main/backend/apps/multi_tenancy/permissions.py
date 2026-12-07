from rest_framework import permissions
from .models import ClientAdminUser


class IsSystemAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow system administrators to edit objects.
    Read-only access is allowed for authenticated users.
    """

    def has_permission(self, request, view):
        # Read permissions are allowed to any authenticated user
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        
        # Write permissions are only allowed to staff users
        return request.user and request.user.is_staff


class IsClientAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to allow client administrators to edit objects for their organization.
    Read-only access is allowed for authenticated users.
    """

    def has_permission(self, request, view):
        # Read permissions are allowed to any authenticated user
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        
        # Write permissions are allowed to staff users
        if request.user and request.user.is_staff:
            return True
        
        # Check if the user is a client admin for any organization
        return request.user and ClientAdminUser.objects.filter(
            user=request.user,
            is_active=True
        ).exists()

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any authenticated user
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        
        # Staff users can edit any object
        if request.user and request.user.is_staff:
            return True
        
        # Get the client organization from the object
        if hasattr(obj, 'client_organization'):
            client_organization = obj.client_organization
        elif hasattr(obj, 'client_organization_id'):
            client_organization_id = obj.client_organization_id
            return request.user and ClientAdminUser.objects.filter(
                user=request.user,
                client_organization_id=client_organization_id,
                is_active=True
            ).exists()
        else:
            return False
        
        # Check if the user is an admin for this client organization
        return request.user and ClientAdminUser.objects.filter(
            user=request.user,
            client_organization=client_organization,
            is_active=True
        ).exists()


class IsClientAdminForOrganization(permissions.BasePermission):
    """
    Custom permission to only allow client administrators to access their organization's data.
    """

    def has_permission(self, request, view):
        # Staff users can access any organization
        if request.user and request.user.is_staff:
            return True
        
        # Get the client organization ID from the URL
        client_organization_id = view.kwargs.get('client_organization_id')
        if not client_organization_id:
            return False
        
        # Check if the user is an admin for this client organization
        return request.user and ClientAdminUser.objects.filter(
            user=request.user,
            client_organization_id=client_organization_id,
            is_active=True
        ).exists()

    def has_object_permission(self, request, view, obj):
        # Staff users can access any organization
        if request.user and request.user.is_staff:
            return True
        
        # Get the client organization from the object
        if hasattr(obj, 'client_organization'):
            client_organization = obj.client_organization
        elif hasattr(obj, 'client_organization_id'):
            client_organization_id = obj.client_organization_id
            return request.user and ClientAdminUser.objects.filter(
                user=request.user,
                client_organization_id=client_organization_id,
                is_active=True
            ).exists()
        else:
            return False
        
        # Check if the user is an admin for this client organization
        return request.user and ClientAdminUser.objects.filter(
            user=request.user,
            client_organization=client_organization,
            is_active=True
        ).exists()