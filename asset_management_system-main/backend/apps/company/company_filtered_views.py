"""
API views for location and site that filter data based on company_id.

These views filter data based on company_id from one of these sources (in order of priority):
1. company_id query parameter (?company_id=uuid)
2. company_id from the authentication token
3. HTTP_X_COMPANY_ID header (for testing purposes)
"""

from rest_framework import generics, filters, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from django.db import models
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.master.models import Location, Site
from apps.master.serializers import LocationSerializer, SiteSerializer
from apps.core.permissions.role_permissions import IsAssetManager


class CompanyFilteredSiteListView(generics.ListAPIView):
    """
    List all sites filtered by company_id.
    
    This view filters sites based on company_id from one of these sources (in order of priority):
    1. company_id query parameter (?company_id=uuid)
    2. company_id from the authentication token
    3. HTTP_X_COMPANY_ID header (for testing purposes)
    """
    permission_classes = [IsAssetManager]
    serializer_class = SiteSerializer
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = ["country", "state", "company_id"]
    search_fields = ["name", "address_line1", "city", "zip_code"]
    ordering_fields = ["name", "country__name", "state__name"]
    
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                name='company_id',
                in_=openapi.IN_QUERY,
                description='Filter sites by company ID (UUID format)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=False
            )
        ],
        operation_description="List all sites filtered by company_id from query parameter, token, or header"
    )
    def get(self, request, *args, **kwargs):
        """
        Override get method to add swagger documentation
        """
        return super().get(request, *args, **kwargs)
        
    def get_queryset(self):
        """
        Filter queryset based on company_id from query parameter, token, or header.
        
        Priority:
        1. company_id query parameter
        2. company_id from token (set by Auth0Middleware)
        3. HTTP_X_COMPANY_ID header (for testing)
        """
        # First check for company_id query parameter
        company_id = self.request.query_params.get("company_id")
        
        # If not in query params, get from the request (set by Auth0Middleware)
        if not company_id:
            company_id = getattr(self.request, 'company_id', None)
        
        # For testing: also check for HTTP_X_COMPANY_ID header
        if not company_id and 'HTTP_X_COMPANY_ID' in self.request.META:
            company_id = self.request.META.get('HTTP_X_COMPANY_ID')
            
        if not company_id:
            return Site.objects.none()
        
        # Filter sites by company_id
        queryset = Site.objects.filter(company_id=company_id)
            
        return queryset


class CompanyFilteredLocationListView(generics.ListAPIView):
    """
    List all locations filtered by company_id.
    
    This view filters locations based on company_id from one of these sources (in order of priority):
    1. company_id query parameter (?company_id=uuid)
    2. company_id from the authentication token
    3. HTTP_X_COMPANY_ID header (for testing purposes)
    
    It first finds all sites belonging to the company, then returns locations associated with those sites.
    """
    permission_classes = [IsAssetManager]
    serializer_class = LocationSerializer
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = ["location_type", "parent_location"]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "location_type", "site__name", "location_hierarchy"]
    
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                name='company_id',
                in_=openapi.IN_QUERY,
                description='Filter locations by company ID (UUID format)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=False
            )
        ],
        operation_description="List all locations filtered by company_id from query parameter, token, or header"
    )
    def get(self, request, *args, **kwargs):
        """
        Override get method to add swagger documentation
        """
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        """
        Filter queryset based on company_id from query parameter, token, or header.
        
        Priority:
        1. company_id query parameter
        2. company_id from token (set by Auth0Middleware)
        3. HTTP_X_COMPANY_ID header (for testing)
        """
        # First check for company_id query parameter
        company_id = self.request.query_params.get("company_id")
        
        # If not in query params, get from the request (set by Auth0Middleware)
        if not company_id:
            company_id = getattr(self.request, 'company_id', None)
        
        # For testing: also check for HTTP_X_COMPANY_ID header
        if not company_id and 'HTTP_X_COMPANY_ID' in self.request.META:
            company_id = self.request.META.get('HTTP_X_COMPANY_ID')
            
        if not company_id:
            return Location.objects.none()
        
        # Find all sites belonging to the company
        company_sites = Site.objects.filter(company_id=company_id).values_list('id', flat=True)
        
        # Filter locations by those sites
        queryset = Location.objects.filter(site_id__in=company_sites)
        
        # Apply additional filters
        site_id = self.request.query_params.get("site_id")
        if site_id:
            queryset = queryset.filter(site_id=site_id)
            
        hierarchy_path = self.request.query_params.get("hierarchy_path")
        if hierarchy_path:
            queryset = queryset.filter(location_hierarchy__startswith=hierarchy_path)
            
        return queryset


class CompanyFilteredLocationHierarchyView(APIView):
    """
    Retrieve the location hierarchy filtered by company_id.
    
    This view filters the location hierarchy based on company_id from one of these sources (in order of priority):
    1. company_id query parameter (?company_id=uuid)
    2. company_id from the authentication token
    3. HTTP_X_COMPANY_ID header (for testing purposes)
    """
    permission_classes = [IsAssetManager]
    
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                name='company_id',
                in_=openapi.IN_QUERY,
                description='Filter location hierarchy by company ID (UUID format)',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=False
            ),
            openapi.Parameter(
                name='site_id',
                in_=openapi.IN_QUERY,
                description='Filter by site ID',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=True
            ),
            openapi.Parameter(
                name='root_location_id',
                in_=openapi.IN_QUERY,
                description='Optional root location ID to start hierarchy from',
                type=openapi.TYPE_STRING,
                format=openapi.FORMAT_UUID,
                required=False
            ),
            openapi.Parameter(
                name='include_inactive',
                in_=openapi.IN_QUERY,
                description='Include inactive locations (default: false)',
                type=openapi.TYPE_BOOLEAN,
                required=False
            )
        ],
        operation_description="Retrieve the location hierarchy filtered by company_id from query parameter, token, or header"
    )
    def get(self, request):
        # First check for company_id query parameter
        company_id = request.query_params.get("company_id")
        
        # If not in query params, get from the request (set by Auth0Middleware)
        if not company_id:
            company_id = getattr(request, 'company_id', None)
        
        # For testing: also check for HTTP_X_COMPANY_ID header
        if not company_id and 'HTTP_X_COMPANY_ID' in request.META:
            company_id = request.META.get('HTTP_X_COMPANY_ID')
            
        if not company_id:
            return Response(
                {"error": "No company_id found in query parameter, token, or header"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        site_id = request.query_params.get("site_id")
        root_location_id = request.query_params.get("root_location_id")
        include_inactive = (
            request.query_params.get("include_inactive", "false").lower() == "true"
        )
        
        # Find all sites belonging to the company
        company_sites = Site.objects.filter(company_id=company_id)
        
        if site_id:
            # Validate site exists and belongs to the company
            try:
                site = company_sites.get(id=site_id)
            except Site.DoesNotExist:
                return Response(
                    {"error": "Site not found or does not belong to your company"}, 
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            # If no site_id provided, return an error
            return Response(
                {"error": "site_id is required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Build query filters
        filters = {"site": site}
        
        if root_location_id:
            # Start from specific location
            try:
                root_location = Location.objects.get(id=root_location_id, site=site)
                
                # Get the root location's hierarchy path
                root_hierarchy_path = root_location.location_hierarchy
                
                # Find all locations that have this path as a prefix
                hierarchy_locations = Location.objects.filter(
                    **filters, location_hierarchy__startswith=root_hierarchy_path
                ).order_by("location_hierarchy")
                
                # Build the tree
                hierarchy = self._build_location_tree_from_flat_list(
                    root_location, hierarchy_locations
                )
                
                return Response(hierarchy)
            except Location.DoesNotExist:
                return Response(
                    {"error": "Root location not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )
        else:
            # Start from top-level locations
            top_locations = Location.objects.filter(**filters, parent_location=None)
            
            # Get all locations for the site
            all_locations = Location.objects.filter(**filters).order_by(
                "location_hierarchy"
            )
            
            # Build trees for each top-level location
            hierarchy = []
            for location in top_locations:
                tree = self._build_location_tree_from_flat_list(location, all_locations)
                hierarchy.append(tree)
            
            return Response(hierarchy)
    
    def _build_location_tree_from_flat_list(self, root_location, all_locations):
        """
        Build a location tree from a flat list of locations.
        More efficient than recursive database queries.
        """
        serializer = LocationSerializer(root_location)
        data = serializer.data
        
        # Find direct children
        root_id = str(root_location.id)
        children = []
        
        for location in all_locations:
            # Skip the root location itself
            if str(location.id) == root_id:
                continue
            
            # Check if this location is a direct child of the root
            if location.parent_location and str(location.parent_location.id) == root_id:
                # Recursively build the tree for this child
                child_tree = self._build_location_tree_from_flat_list(
                    location, all_locations
                )
                children.append(child_tree)
        
        data["children"] = children
        return data