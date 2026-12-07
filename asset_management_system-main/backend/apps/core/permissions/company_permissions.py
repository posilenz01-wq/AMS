"""
Permission classes for company-specific data access.
"""

from rest_framework import permissions
from django.core.exceptions import FieldDoesNotExist
from apps.core.company_context import get_current_company_id
from apps.core.managers import INDIRECT_COMPANY_RELATIONS


class SameCompanyPermission(permissions.BasePermission):
    """
    Permission class that only allows access to objects that belong to the same company as the user.
    """
    
    def has_permission(self, request, view):
        """
        Check if the user has permission to access the view.
        
        Args:
            request: The request object.
            view: The view object.
            
        Returns:
            bool: True if the user has permission, False otherwise.
        """
        # Always allow GET, HEAD, OPTIONS requests for authenticated users
        if request.method in permissions.SAFE_METHODS and request.user and request.user.is_authenticated:
            return True
        
        # Check if company_id is in the request
        if not hasattr(request, 'company_id') or not request.company_id:
            return False
        
        # Check if user has a company_id
        if not hasattr(request.user, 'company_id') or not request.user.company_id:
            return False
        
        # Check if user's company_id matches the request's company_id
        return str(request.user.company_id) == str(request.company_id)
    
    def has_object_permission(self, request, view, obj):
        """
        Check if the user has permission to access the object.
        
        Args:
            request: The request object.
            view: The view object.
            obj: The object to check permission for.
            
        Returns:
            bool: True if the user has permission, False otherwise.
        """
        # Always allow GET, HEAD, OPTIONS requests for authenticated users
        if request.method in permissions.SAFE_METHODS and request.user and request.user.is_authenticated:
            return True
        
        # Check if object has a company_id
        if not hasattr(obj, 'company_id') or not obj.company_id:
            return False
        
        # Check if user has a company_id
        if not hasattr(request.user, 'company_id') or not request.user.company_id:
            return False
        
        # Check if user's company_id matches the object's company_id
        return str(request.user.company_id) == str(obj.company_id)


class CompanyFilterBackend:
    """
    Filter backend that filters querysets by company_id.
    """
    
    def filter_queryset(self, request, queryset, view):
        """
        Filter the queryset by company_id.
        
        Args:
            request: The request object.
            queryset: The queryset to filter.
            view: The view object.
            
        Returns:
            QuerySet: The filtered queryset.
        """
        company_id = get_current_company_id()

        return self.filter_by_company(queryset, company_id)

    def filter_by_company(self, queryset, company_id):
        """
        Filter the queryset by company_id.
        
        Args:
            queryset: The queryset to filter.
            company_id: The company ID to filter by.
            
        Returns:
            QuerySet: The filtered queryset.
        """
        if not company_id:
            return queryset

        model = queryset.model
        
        # Case 1: Model has direct known relation to Company            
        if hasattr(model, 'company_id'):
            print(f"Applying the global company filter [{company_id}] on company_id")
            return queryset.filter(company_id=company_id)

        # Case 2: Model has known relation to Asset (which has company_id)
        related_field_candidates = INDIRECT_COMPANY_RELATIONS

        for field_name in related_field_candidates:
            try:
                field = model._meta.get_field(field_name)
                # Only proceed if it’s a ForeignKey or OneToOne to something
                if field.is_relation:
                    print(f"Applying the global company filter [{company_id}] on {field_name}__company_id")
                    return queryset.filter(**{f"{field_name}__company_id": company_id})
            except FieldDoesNotExist:
                continue  # Field not found; skip
        
        # Fallback: no match found, return full queryset
        return queryset


def filter_by_current_company(queryset):
    """
    Filter the queryset by the current user's company_id.
    
    Args:
        queryset: The queryset to filter.
        
    Returns:
        QuerySet: The filtered queryset.
    """
    company_id = get_current_company_id()
    return CompanyFilterBackend().filter_by_company(queryset, company_id)


class IsCompanyUser(permissions.BasePermission):
    """
    Permission class that only allows access to users that belong to a company.
    
    This permission checks if the user has a company associated with their account.
    It's used to restrict access to company-specific views and endpoints.
    """
    
    def has_permission(self, request, view):
        """
        Check if the user has permission to access the view.
        
        Args:
            request: The request object.
            view: The view object.
            
        Returns:
            bool: True if the user has a company, False otherwise.
        """
        # Check if user is authenticated
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Check if user has a company
        return hasattr(request.user, 'company') and request.user.company is not None
