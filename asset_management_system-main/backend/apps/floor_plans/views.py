"""
API views for floor plans.
"""

import logging
from django.db import IntegrityError
from apps.multi_tenancy import transaction
from django.db.models import Q, Prefetch
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from simple_history.utils import update_change_reason
from rest_framework import status, filters
from rest_framework.exceptions import ValidationError
from rest_framework import status, generics, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from apps.core.utils.mixins import DeleteModelMixin
from apps.core.pagination import StandardResultsSetPagination
from apps.core.company_context import get_current_company_id

from apps.floor_plans.models import (
    FloorPlan, FloorPlanTile, FloorPlanPolygon, FloorPlanAssetPosition,
    AssetMislocationEvent, MislocationHighlightingRule
)
from apps.floor_plans.serializers import (
    FloorPlanSerializer, FloorPlanUploadSerializer,
    FloorPlanListSerializer, FloorPlanMobileDropdownSerializer, FloorPlanWebDropdownSerializer
)
from apps.floor_plans.services import (
    FloorPlanFileValidationService, FloorPlanProcessingService,
)
from apps.floor_plans.filters import (
    FloorPlanFilter, FloorPlanPolygonFilter, FloorPlanAssetPositionFilter,
    AssetMislocationEventFilter, MislocationHighlightingRuleFilter
)
from apps.master.models import Location
from apps.floor_plans.permissions import (
    HasFloorPlanAddPermission,
    HasFloorPlanDeletePermission,
    HasFloorPlanManagePermission,
    HasFloorPlanViewPermission,
)
from apps.floor_plans.tasks import generate_tiles_for_floor_plan
from apps.table_config.services.runtime_backends import (
    RuntimeDjangoFilterBackend,
    RuntimeOrderingBackend,
)

logger = logging.getLogger(__name__)

class FloorPlanUploadView(APIView):
    """
    API view for uploading floor plan files.
    """
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [HasFloorPlanAddPermission]
    
    def post(self, request):
        """Upload a floor plan file."""
        # All file uploads must be handled by the document management system via middleware
        # No direct file upload fallbacks allowed
        if not hasattr(request, 'TENANT_DOCUMENTS'):
            return Response(
                {'errors': 'File upload must be processed by document management system'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        document_obj = request.TENANT_DOCUMENTS.get('file')
        if not document_obj:
            return Response(
                {'errors': 'File not found. Please provide a file in the request.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = FloorPlanUploadSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        with transaction.atomic():
            # Get validated data
            location_id = serializer.validated_data.get('location_id')
            name = serializer.validated_data.get('name')
            description = serializer.validated_data.get('description', '')
            
            # Use filename as name if not provided
            if not name and document_obj:
                name = document_obj.filename.rsplit('.', 1)[0] if document_obj.filename else 'Floor Plan'
            
            # File validation is already handled by the central document service
            # Create validation result structure expected by FloorPlanProcessingService
            validation_result = {
                'metadata': {},
                'file_format': 'image' if document_obj.is_image() else 'pdf'  # Determine format from document
            }
            
            # Try to get image dimensions if it's an image
            if document_obj and document_obj.is_image():
                try:
                    file_obj = document_obj.get_django_fileobject()
                    if file_obj:
                        from PIL import Image
                        file_obj.seek(0)
                        with Image.open(file_obj) as img:
                            validation_result['metadata']['width'] = img.size[0]
                            validation_result['metadata']['height'] = img.size[1]
                        file_obj.seek(0)
                except Exception as e:
                    logger.warning(f"Could not extract image dimensions: {str(e)}")
                    # Set default values if we can't extract dimensions
                    validation_result['metadata']['width'] = None
                    validation_result['metadata']['height'] = None
            else:
                # For non-image files (like PDFs), set default dimensions
                validation_result['metadata']['width'] = None
                validation_result['metadata']['height'] = None
            
            # Create floor plan record
            floor_plan = FloorPlan.objects.create(
                name=name,
                description=description,
                width=validation_result['metadata'].get('width'),
                height=validation_result['metadata'].get('height'),
                location_id=location_id,
                original_document=document_obj,
                created_by=request.user,
                updated_by=request.user,
                company=request.user.company if hasattr(request.user, 'company') else None
            )
            
            # Process file
            processing_result = FloorPlanProcessingService.process(
                storage_manager=document_obj.storage_manager,
                original_document=document_obj,
                validation_result=validation_result,
                floor_plan=floor_plan,
                uploaded_by=request.user,
                generate_previews=True,
                generate_tiles=False
            )

            floor_plan.metadata = processing_result.get('metadata', {})
            floor_plan.preview_document = processing_result.get('preview_document')
            
            # Map the original document to the floor plan (ensure object_id is set)
            document_obj.assign_to_object(floor_plan)

            floor_plan.save()

            company_id = get_current_company_id()

            # Generate tiles asynchronously in the background to avoid long request times
            generate_tiles_for_floor_plan.delay(company_id, str(floor_plan.id))
            
            # Return response
            serializer_data = FloorPlanSerializer(floor_plan, context={'request': request}).data
            
            return Response(serializer_data, status=status.HTTP_201_CREATED)


class FloorPlanViewSet(DeleteModelMixin, ModelViewSet):
    """
    ViewSet for managing floor plans.
    """
    table_config_name = "floor_plan"
    permission_classes = [HasFloorPlanViewPermission]
    serializer_class = FloorPlanSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = FloorPlanFilter
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at', 'updated_at']
    ordering = ['-created_at']

    def get_filter_backends(self):
        if self.request.query_params.get("cf") == "true":
            return [RuntimeDjangoFilterBackend, RuntimeOrderingBackend]
        return self.filter_backends

    def filter_queryset(self, queryset):
        for backend in self.get_filter_backends():
            queryset = backend().filter_queryset(self.request, queryset, self)
        return queryset

    def get_permissions(self):
        if self.request.method in ['POST', 'PUT', 'PATCH']:
            self.permission_classes = [HasFloorPlanAddPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [HasFloorPlanDeletePermission]
        return super().get_permissions()

    def get_queryset(self):
        """
        Optimized queryset with proper select_related and prefetch_related
        to avoid N+1 queries.
        """
        # Use Prefetch for tiles so we can select_related FK fields on each tile,
        # preventing N queries for tile.floor_plan and tile.tile_document.uploaded_by.
        tiles_qs = FloorPlanTile.objects.select_related(
            'floor_plan',
            'tile_document',
            'tile_document__uploaded_by',
        )

        return FloorPlan.objects.all().select_related(
            # Location and its full hierarchy (needed by LocationSerializer)
            'location',
            'location__site',
            'location__site__state',
            'location__site__country',
            'original_document',
            'preview_document',
            'created_by',
            'updated_by',
        ).prefetch_related(
            Prefetch('tiles', queryset=tiles_qs),
        )

    def get_serializer_class(self):

        if self.action == 'list':
            return FloorPlanListSerializer

        return super().get_serializer_class()
    
    def create(self, request, *args, **kwargs):
        """Create floor plan"""
        raise ValidationError("You can use this endpoint for create. There is a seperate endpoint for floor plan upload.")

    def update(self, request, *args, **kwargs):
        """Update floor plan metadata using PUT method."""
        # Block PUT requests - encourage PATCH usage
        raise ValidationError("You can't use PUT method to update floor plan. Please use the PATCH method instead.")
    
    def partial_update(self, request, *args, **kwargs):
        """Partial update floor plan metadata using PATCH method."""
        # Get the floor plan instance
        instance = self.get_object()

        # Use the serializer to validate and update
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        # Get the change reason from request data
        change_reason = request.data.get("change_reason")

        with transaction.atomic():
            # Perform the update
            self.perform_update(serializer)

            if change_reason:
                update_change_reason(instance, change_reason)

        return Response(serializer.data)
    
    def perform_update(self, serializer):
        """Perform the actual update with user tracking."""
        serializer.save(updated_by=self.request.user)
    
    def destroy(self, request, *args, **kwargs):
        """Soft delete floor plan with standardized error handling."""
        try:
            #  Any other logics before the soft-delete
            # PLACEHOLDER
            
            return super().destroy(request, *args, **kwargs)
            
        except Exception as e:
            logger.error(f"Failed to delete floor plan: {str(e)}")
            raise 
    
    @action(detail=True, methods=['patch'], url_path='update-image', parser_classes=[MultiPartParser, FormParser], permission_classes=[HasFloorPlanAddPermission])
    def update_image(self, request, pk=None):
        """Update floor plan image file using document service."""
        floor_plan = self.get_object()
        
        # All file uploads must be handled by the document management system via middleware
        # No direct file upload fallbacks allowed
        if not hasattr(request, 'TENANT_DOCUMENTS'):
            return Response(
                {'error': 'File upload must be processed by document management system'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        document_obj = request.TENANT_DOCUMENTS.get('file')
        if not document_obj:
            return Response(
                {'error': 'File not found. Please provide a file in the request.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # File validation is already handled by the central document service
        # Create validation result structure expected by FloorPlanProcessingService
        validation_result = {
            'metadata': {},
            'file_format': 'image' if document_obj.is_image() else 'pdf'  # Determine format from document
        }
        
        # Try to get image dimensions if it's an image
        if document_obj and document_obj.is_image():
            try:
                file_obj = document_obj.get_django_fileobject()
                if file_obj:
                    from PIL import Image
                    file_obj.seek(0)
                    with Image.open(file_obj) as img:
                        validation_result['metadata']['width'] = img.size[0]
                        validation_result['metadata']['height'] = img.size[1]
                    file_obj.seek(0)
            except Exception as e:
                logger.warning(f"Could not extract image dimensions: {str(e)}")
                # Set default values if we can't extract dimensions
                validation_result['metadata']['width'] = None
                validation_result['metadata']['height'] = None
        else:
            # For non-image files (like PDFs), set default dimensions
            validation_result['metadata']['width'] = None
            validation_result['metadata']['height'] = None

        # Use atomic transaction with proper tile management
        with transaction.atomic():
        
            # Process the new file
            processing_result = FloorPlanProcessingService.process(
                storage_manager=document_obj.storage_manager,
                original_document=document_obj,
                validation_result=validation_result,
                floor_plan=floor_plan,
                uploaded_by=request.user,
                generate_previews=True,
                generate_tiles=False
            )
            
            # Assign new document to floor plan
            floor_plan.original_document = document_obj
            floor_plan.preview_document = processing_result.get('preview_document')
            
            # Update floor plan record
            floor_plan.width = validation_result['metadata'].get('width')
            floor_plan.height = validation_result['metadata'].get('height')
            floor_plan.metadata = processing_result.get('metadata', {})
            floor_plan.updated_by = request.user
            floor_plan.save()

            # Trigger asynchronous task to generate tiles for the floor plan
            company_id = get_current_company_id()

            generate_tiles_for_floor_plan.delay(company_id, str(floor_plan.id), uploaded_by=str(request.user.id))

        serializer_data = FloorPlanSerializer(floor_plan, context={'request': request}).data
        
        return Response(
            serializer_data, status=status.HTTP_200_OK
        )


class LocationFloorPlansView(generics.ListAPIView):
    """
    API view for getting floor plans associated with a location.
    """
    serializer_class = FloorPlanSerializer
    permission_classes = [HasFloorPlanViewPermission]
    filter_backends = [OrderingFilter]
    ordering_fields = ['name', 'created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Get floor plans for the specified location."""
        location_id = self.kwargs['location_id']
        return FloorPlan.objects.filter(
            location_id=location_id,
            is_deleted=False
        )

    def get(self, request, *args, **kwargs):

        
        """Get floor plans for a location."""
        # Verify location exists
        try:
            Location.objects.get(
                id=self.kwargs['location_id'],
                is_deleted=False
            )
        except Location.DoesNotExist:
            raise Http404("Location not found")
        
        return super().get(request, *args, **kwargs)
    

class FloorPlanDropdownListView(generics.ListAPIView):
    """
    ViewSet for FloorPlan model.
    """
    queryset = queryset = FloorPlan.objects.all().select_related(
            'location',
        ).order_by("-created_at")
    permission_classes = [HasFloorPlanViewPermission]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
        ]
    pagination_class = StandardResultsSetPagination
    filterset_class = FloorPlanFilter
    search_fields = ['name', 'created_by__username']
    ordering_fields = ['name', 'description', 'created_at', 'created_by__username']
    ordering = ['-created_at']

    def get_queryset(self):
        return super().get_queryset()

    def get_serializer_class(self):
        client = self.request.headers.get('requesting-client', None)
        view = self.request.headers.get('view', None)

        if client == 'mobile' and view == 'short':
            # Dropdown used in Mobile App. Returns minimal fields for dropdowns to optimize performance.
            return FloorPlanMobileDropdownSerializer
        else:
            return FloorPlanWebDropdownSerializer


# =============================================================================
# RFID INTEGRATION AND POLYGON MANAGEMENT VIEWS
# =============================================================================

from django.db.models import Q, Count
from django.utils import timezone
from datetime import timedelta

# Additional imports for RFID views - these are already imported above, removing duplicates
from apps.floor_plans.serializers import (
    FloorPlanPolygonSerializer, FloorPlanPolygonCreateSerializer,
    FloorPlanPolygonUpdateSerializer, FloorPlanAssetPositionSerializer,
    AssetPositionBulkUpdateSerializer, PolygonValidationSerializer,
    AssetAutoPositionSerializer, LocationSubLocationSerializer,
    AssetMislocationEventSerializer, MislocationResolutionSerializer,
    BulkMislocationResolutionSerializer, MislocationHighlightingRuleSerializer,
    RFIDDetectionRuleSerializer,  MislocationAnalyticsSerializer,
    RFIDDetectionEventSerializer, FloorPlanMislocatedAssetsSerializer
)
from apps.floor_plans.services import (
    PolygonValidationService, AssetPositioningService,
    SpatialCalculationService, MislocationDetectionService
)
from apps.rfid.models import RFIDDetectionRule
from apps.assets.models import Asset
from apps.core.permissions import IsCompanyUser


class FloorPlanPolygonViewSet(ModelViewSet):
    """
    ViewSet for managing floor plan polygons.
    """
    
    serializer_class = FloorPlanPolygonSerializer
    permission_classes = [HasFloorPlanViewPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = FloorPlanPolygonFilter
    search_fields = ['label', 'sub_location__name']
    ordering_fields = ['created_at', 'updated_at', 'sub_location__name']
    ordering = ['-created_at']

    def get_permissions(self):
        if self.request.method in ['POST', 'PUT', 'PATCH']:
            self.permission_classes = [HasFloorPlanAddPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [HasFloorPlanDeletePermission]
        return super().get_permissions()

    def get_queryset(self):
        """Filter polygons by floor plan and company with optimized queries."""
        floor_plan_id = self.kwargs.get('floor_plan_pk')
        if floor_plan_id:
            return FloorPlanPolygon.objects.filter(
                floor_plan_id=floor_plan_id,
                floor_plan__company=self.request.user.company
            ).select_related(
                'sub_location',
                'floor_plan',
                'created_by',
                'updated_by',
                'company'
            ).prefetch_related(
                'sub_location__child_locations'
            )
        return FloorPlanPolygon.objects.none()
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return FloorPlanPolygonCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return FloorPlanPolygonUpdateSerializer
        return FloorPlanPolygonSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new polygon with enhanced error handling."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        floor_plan_id = self.kwargs.get('floor_plan_pk')
        floor_plan = get_object_or_404(
            FloorPlan,
            id=floor_plan_id,
            created_by__company=self.request.user.company
        )
        
        try:
            with transaction.atomic():
                instance = serializer.save(
                    floor_plan=floor_plan,
                    created_by=self.request.user,
                    updated_by=self.request.user
                )
                
            headers = self.get_success_headers(serializer.data)
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
            
        except IntegrityError as e:
            error_message = str(e)
            
            # Check if it's the specific constraint violation we're interested in
            if 'unique_floor_plan_sub_location_polygon' in error_message:
                logger.warning(f"Polygon creation conflict for floor_plan {floor_plan_id}: {error_message}")
                
                # Extract sub_location info for better error message
                sub_location = serializer.validated_data.get('sub_location')
                sub_location_name = sub_location.name if sub_location else "this location"
                
                return Response({
                    "status": "error",
                    "code": "polygon_already_exists",
                    "message": f"A polygon already exists for {sub_location_name} on this floor plan",
                    "errors": {
                        "detail": f"This location ({sub_location_name}) already has a polygon defined on this floor plan. Please choose a different location or edit the existing polygon."
                    }
                }, status=status.HTTP_409_CONFLICT)
            else:
                # Handle other integrity errors with generic message
                logger.error(f"Database integrity error during polygon creation: {error_message}")
                return Response({
                    "status": "error",
                    "code": "integrity_error",
                    "message": "Database integrity error",
                    "errors": {
                        "detail": "The operation could not be completed due to data constraints."
                    }
                }, status=status.HTTP_400_BAD_REQUEST)
    
    def perform_create(self, serializer):
        """Create polygon with floor plan from URL."""
        # This method is now handled by the overridden create method above
        pass
    
    def perform_update(self, serializer):
        """Update polygon with user tracking."""
        serializer.save(updated_by=self.request.user)
    
    @action(detail=False, methods=['post'], permission_classes=[HasFloorPlanManagePermission])
    def validate_polygon(self, request, floor_plan_pk=None):
        """Validate polygon data without creating it."""
        serializer = PolygonValidationSerializer(data=request.data)
        if serializer.is_valid():
            polygon_data = serializer.validated_data['polygon_data']
            sub_location_id = serializer.validated_data.get('sub_location_id')
            
            # Basic polygon validation
            is_valid, error_message = PolygonValidationService.validate_polygon_data(polygon_data)
            
            result = {
                'is_valid': is_valid,
                'error_message': error_message,
                'polygon_area': SpatialCalculationService.calculate_polygon_area(polygon_data),
                'polygon_centroid': SpatialCalculationService.calculate_polygon_centroid(polygon_data),
                'polygon_bounds': SpatialCalculationService.calculate_polygon_bounds(polygon_data)
            }
            
            # Additional validation if sub_location provided
            if is_valid and sub_location_id:
                try:
                    sub_location = Location.objects.get(id=sub_location_id)
                    floor_plan = get_object_or_404(FloorPlan, id=floor_plan_pk)
                    
                    is_valid, error_message = PolygonValidationService.validate_polygon_hierarchy(
                        polygon_data, sub_location, floor_plan
                    )
                    result.update({
                        'is_valid': is_valid,
                        'error_message': error_message
                    })
                except Location.DoesNotExist:
                    result.update({
                        'is_valid': False,
                        'error_message': 'Sub-location not found'
                    })
            
            # Provide suggestions if invalid
            if not is_valid:
                result['suggestions'] = PolygonValidationService.suggest_polygon_corrections(polygon_data)
            
            return Response(result)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'], permission_classes=[HasFloorPlanManagePermission])
    def duplicate(self, request, floor_plan_pk=None, pk=None):
        """Duplicate a polygon for a different sub-location."""
        polygon = self.get_object()
        new_sub_location_id = request.data.get('sub_location_id')
        
        if not new_sub_location_id:
            return Response({
                "status": "error",
                "code": "missing_sub_location",
                "message": "Sub-location ID is required",
                "errors": {
                    "detail": "Please provide a valid sub_location_id in the request data."
                }
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            new_sub_location = Location.objects.get(id=new_sub_location_id)
            
            # Check if polygon already exists for this sub-location
            if FloorPlanPolygon.objects.filter(
                floor_plan=polygon.floor_plan,
                sub_location=new_sub_location,
                is_deleted=False
            ).exists():
                return Response({
                    "status": "error",
                    "code": "polygon_already_exists",
                    "message": f"A polygon already exists for {new_sub_location.name} on this floor plan",
                    "errors": {
                        "detail": f"This location ({new_sub_location.name}) already has a polygon defined on this floor plan. Please choose a different location or edit the existing polygon."
                    }
                }, status=status.HTTP_409_CONFLICT)
            
            try:
                # Create duplicate with transaction for consistency
                with transaction.atomic():
                    new_polygon = FloorPlanPolygon.objects.create(
                        floor_plan=polygon.floor_plan,
                        sub_location=new_sub_location,
                        polygon_data=polygon.polygon_data,
                        label=f"{polygon.label} (Copy)" if polygon.label else None,
                        color=polygon.color,
                        stroke_width=polygon.stroke_width,
                        fill_opacity=polygon.fill_opacity,
                        created_by=request.user,
                        updated_by=request.user
                    )
                
                serializer = FloorPlanPolygonSerializer(new_polygon)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
                
            except IntegrityError as e:
                error_message = str(e)
                
                # Handle the constraint violation that might occur due to race conditions
                if 'unique_floor_plan_sub_location_polygon' in error_message:
                    logger.warning(f"Polygon duplication conflict for floor_plan {floor_plan_pk}: {error_message}")
                    
                    return Response({
                        "status": "error",
                        "code": "polygon_already_exists",
                        "message": f"A polygon already exists for {new_sub_location.name} on this floor plan",
                        "errors": {
                            "detail": f"This location ({new_sub_location.name}) already has a polygon defined on this floor plan. Please choose a different location or edit the existing polygon."
                        }
                    }, status=status.HTTP_409_CONFLICT)
                else:
                    # Handle other integrity errors
                    logger.error(f"Database integrity error during polygon duplication: {error_message}")
                    return Response({
                        "status": "error",
                        "code": "integrity_error",
                        "message": "Database integrity error",
                        "errors": {
                            "detail": "The operation could not be completed due to data constraints."
                        }
                    }, status=status.HTTP_400_BAD_REQUEST)
            
        except Location.DoesNotExist:
            return Response({
                "status": "error",
                "code": "sub_location_not_found",
                "message": "Sub-location not found",
                "errors": {
                    "detail": "The specified sub-location does not exist or is not accessible."
                }
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=False, methods=['get'], permission_classes=[HasFloorPlanViewPermission])
    def available_locations(self, request, floor_plan_pk=None):
        """Get available sub-locations for polygon creation."""
        floor_plan = get_object_or_404(FloorPlan, id=floor_plan_pk)
        
        if not floor_plan.location:
            return Response({'locations': []})
        
        # Get all child locations of the floor plan's location
        def get_location_hierarchy(location):
            locations = [location]
            for child in location.child_locations.filter(is_deleted=False):
                locations.extend(get_location_hierarchy(child))
            return locations
        
        all_locations = get_location_hierarchy(floor_plan.location)
        
        # Exclude locations that already have polygons
        existing_polygon_locations = set(
            FloorPlanPolygon.objects.filter(
                floor_plan=floor_plan,
                is_deleted=False
            ).values_list('sub_location_id', flat=True)
        )
        
        available_locations = [
            loc for loc in all_locations
            if loc.id not in existing_polygon_locations
        ]
        
        serializer = LocationSubLocationSerializer(
            available_locations,
            many=True,
            context={'floor_plan_id': floor_plan_pk}
        )
        
        return Response({'locations': serializer.data})


class FloorPlanAssetPositionViewSet(ModelViewSet):
    """
    ViewSet for managing asset positions on floor plans.
    """
    
    serializer_class = FloorPlanAssetPositionSerializer
    permission_classes = [HasFloorPlanViewPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = FloorPlanAssetPositionFilter
    search_fields = ['asset__asset_name', 'asset__asset_tag']
    ordering_fields = ['created_at', 'updated_at', 'asset__asset_name']
    ordering = ['-updated_at']

    def get_permissions(self):
        if self.request.method in ['POST', 'PUT', 'PATCH']:
            self.permission_classes = [HasFloorPlanAddPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [HasFloorPlanDeletePermission]
        return super().get_permissions()

    def get_queryset(self):
        """Filter asset positions by floor plan and company with optimized queries."""
        floor_plan_id = self.kwargs.get('floor_plan_pk')
        if floor_plan_id:
            return FloorPlanAssetPosition.objects.filter(
                floor_plan_id=floor_plan_id,
                asset__company=self.request.user.company
            ).select_related(
                'asset',
                'asset__asset_status',
                'asset__location',
                'asset__last_scanned_location',
                'floor_plan',
                'created_by',
                'updated_by',
                'company'
            )
        return FloorPlanAssetPosition.objects.none()
    
    def perform_create(self, serializer):
        """Create asset position with floor plan from URL."""
        floor_plan_id = self.kwargs.get('floor_plan_pk')
        floor_plan = get_object_or_404(
            FloorPlan,
            id=floor_plan_id,
            created_by__company=self.request.user.company
        )
        serializer.save(
            floor_plan=floor_plan,
            is_auto_positioned=False,  # Manual positioning
            created_by=self.request.user,
            updated_by=self.request.user
        )
    
    def perform_update(self, serializer):
        """Update asset position with user tracking."""
        serializer.save(
            is_auto_positioned=False,  # Manual update
            updated_by=self.request.user
        )
    
    @action(detail=False, methods=['post'], permission_classes=[HasFloorPlanManagePermission])
    def bulk_update(self, request, floor_plan_pk=None):
        """Bulk update multiple asset positions."""
        serializer = AssetPositionBulkUpdateSerializer(data=request.data)
        if serializer.is_valid():
            positions = serializer.validated_data['positions']
            floor_plan = get_object_or_404(FloorPlan, id=floor_plan_pk)
            
            updated_positions = []
            errors = []
            
            with transaction.atomic():
                for position_data in positions:
                    try:
                        asset = Asset.objects.get(
                            id=position_data['asset_id'],
                            company=request.user.company
                        )
                        
                        position, created = FloorPlanAssetPosition.objects.update_or_create(
                            floor_plan=floor_plan,
                            asset=asset,
                            defaults={
                                'x_coordinate': float(position_data['x_coordinate']),
                                'y_coordinate': float(position_data['y_coordinate']),
                                'is_auto_positioned': False,
                                'updated_by': request.user
                            }
                        )
                        
                        updated_positions.append({
                            'asset_id': str(asset.id),
                            'asset_name': asset.asset_name,
                            'x_coordinate': float(position.x_coordinate),
                            'y_coordinate': float(position.y_coordinate),
                            'created': created
                        })
                        
                    except Asset.DoesNotExist:
                        errors.append({
                            'asset_id': position_data['asset_id'],
                            'error': 'Asset not found'
                        })
                    except Exception as e:
                        errors.append({
                            'asset_id': position_data['asset_id'],
                            'error': str(e)
                        })
            
            return Response({
                'updated_positions': updated_positions,
                'errors': errors,
                'updated_count': len(updated_positions),
                'error_count': len(errors)
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], permission_classes=[HasFloorPlanManagePermission])
    def auto_position(self, request, floor_plan_pk=None):
        """Auto-position assets within their sub-location polygons."""
        serializer = AssetAutoPositionSerializer(data=request.data)
        if serializer.is_valid():
            floor_plan = get_object_or_404(FloorPlan, id=floor_plan_pk)
            asset_ids = serializer.validated_data.get('asset_ids')
            
            # Get assets to position
            if asset_ids:
                assets_queryset = Asset.objects.filter(
                    id__in=asset_ids,
                    company=request.user.company
                )
            else:
                assets_queryset = None
            
            # Perform auto-positioning
            results = AssetPositioningService.calculate_asset_positions(
                floor_plan, assets_queryset
            )
            
            return Response(results)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], permission_classes=[HasFloorPlanViewPermission])
    def unassigned_assets(self, request, floor_plan_pk=None):
        """Get assets that don't have positions on this floor plan."""
        floor_plan = get_object_or_404(FloorPlan, id=floor_plan_pk)
        
        # Get all assets for the floor plan's location hierarchy
        if floor_plan.location:
            location_ids = AssetPositioningService._get_location_hierarchy_ids(floor_plan.location)
            all_assets = Asset.objects.filter(
                location_id__in=location_ids,
                company=request.user.company
            )
        else:
            all_assets = Asset.objects.none()
        
        # Get assets that already have positions
        positioned_asset_ids = set(
            FloorPlanAssetPosition.objects.filter(
                floor_plan=floor_plan
            ).values_list('asset_id', flat=True)
        )
        
        # Filter unassigned assets
        unassigned_assets = all_assets.exclude(id__in=positioned_asset_ids)
        
        # Serialize asset data
        asset_data = []
        for asset in unassigned_assets:
            asset_data.append({
                'id': str(asset.id),
                'asset_name': asset.asset_name,
                'asset_tag': asset.asset_tag,
                'location': asset.location.name if asset.location else None
            })
        
        return Response({
            'unassigned_assets': asset_data,
            'count': len(asset_data)
        })
    
    @action(detail=True, methods=['post'], permission_classes=[HasFloorPlanManagePermission])
    def validate_position(self, request, floor_plan_pk=None, pk=None):
        """Validate an asset position against polygon constraints."""
        position = self.get_object()
        x = request.data.get('x_coordinate', position.x_coordinate)
        y = request.data.get('y_coordinate', position.y_coordinate)
        
        try:
            x = float(x)
            y = float(y)
        except (ValueError, TypeError):
            return Response(
                {'error': 'Invalid coordinates'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate position
        is_valid, error_message = AssetPositioningService.validate_asset_position(
            position.asset, x, y, position.floor_plan
        )
        
        result = {
            'is_valid': is_valid,
            'error_message': error_message,
            'x_coordinate': x,
            'y_coordinate': y
        }
        
        # Add polygon information if position is valid
        if is_valid:
            # Find containing polygon
            polygons = FloorPlanPolygon.objects.filter(
                floor_plan=position.floor_plan,
                is_deleted=False
            )
            
            for polygon in polygons:
                if SpatialCalculationService.calculate_polygon_containment(
                    polygon.polygon_data, x, y
                ):
                    result['containing_polygon'] = {
                        'id': str(polygon.id),
                        'sub_location_name': polygon.sub_location.name,
                        'label': polygon.label
                    }
                    break
        
        return Response(result)


class AssetMislocationEventViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing and managing asset mislocation events.
    """
    
    serializer_class = AssetMislocationEventSerializer
    permission_classes = [HasFloorPlanViewPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = AssetMislocationEventFilter
    search_fields = ['asset__asset_name', 'asset__asset_tag']
    ordering_fields = ['detection_timestamp', 'resolved_timestamp', 'severity_level']
    ordering = ['-detection_timestamp']


    def get_queryset(self):
        """Filter mislocation events by company with optimized queries."""
        return AssetMislocationEvent.objects.filter(
            asset__company=self.request.user.company
        ).select_related(
            'asset',
            'expected_location',
            'detected_location',
            'rfid_reader',
            'resolved_by',
            'company'
        ).order_by('-detection_timestamp')
    
    @action(detail=True, methods=['post'], permission_classes=[HasFloorPlanAddPermission])
    def resolve(self, request, pk=None):
        """Resolve a mislocation event."""
        event = self.get_object()
        
        if event.is_resolved:
            return Response(
                {'error': 'Mislocation event is already resolved'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = MislocationResolutionSerializer(data=request.data)
        if serializer.is_valid():
            result = MislocationDetectionService.resolve_mislocation(
                str(event.id),
                serializer.validated_data['resolution_method'],
                serializer.validated_data.get('resolution_notes'),
                request.user
            )
            
            if result['success']:
                # Refresh event from database
                event.refresh_from_db()
                response_serializer = AssetMislocationEventSerializer(event)
                return Response(response_serializer.data)
            else:
                return Response(
                    {'error': result['error']},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], permission_classes=[HasFloorPlanAddPermission])
    def bulk_resolve(self, request):
        """Resolve multiple mislocation events in bulk."""
        serializer = BulkMislocationResolutionSerializer(data=request.data)
        if serializer.is_valid():
            result = MislocationDetectionService.bulk_resolve_mislocations(
                [str(event_id) for event_id in serializer.validated_data['event_ids']],
                serializer.validated_data['resolution_method'],
                serializer.validated_data.get('resolution_notes'),
                request.user
            )
            
            return Response(result)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], permission_classes=[HasFloorPlanViewPermission])
    def analytics(self, request):
        """Get mislocation analytics and trends."""
        serializer = MislocationAnalyticsSerializer(data=request.query_params)
        if serializer.is_valid():
            time_range_days = serializer.validated_data['time_range_days']
            location_id = serializer.validated_data.get('location_id')
            
            location = None
            if location_id:
                try:
                    location = Location.objects.get(id=location_id)
                except Location.DoesNotExist:
                    return Response(
                        {'error': 'Location not found'},
                        status=status.HTTP_404_NOT_FOUND
                    )
            
            analytics = MislocationDetectionService.get_mislocation_analytics(
                location=location,
                time_range_days=time_range_days
            )
            
            return Response(analytics)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MislocationHighlightingRuleViewSet(ModelViewSet):
    """
    ViewSet for managing mislocation highlighting rules.
    """
    
    serializer_class = MislocationHighlightingRuleSerializer
    permission_classes = [HasFloorPlanViewPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = MislocationHighlightingRuleFilter
    search_fields = ['asset_type', 'location_type']
    ordering_fields = ['severity_level', 'asset_type', 'created_at']
    ordering = ['severity_level', 'asset_type']

    def get_permissions(self):
        if self.request.method in ['POST', 'PUT', 'PATCH']:
            self.permission_classes = [HasFloorPlanAddPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [HasFloorPlanDeletePermission]
        return super().get_permissions()

    def get_queryset(self):
        """Filter highlighting rules by company with optimized queries."""
        return MislocationHighlightingRule.objects.filter(
            company=self.request.user.company
        ).select_related(
            'created_by',
            'updated_by',
            'company'
        ).order_by('severity_level', 'asset_type')
    
    def perform_create(self, serializer):
        """Create highlighting rule with user tracking."""
        serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user
        )
    
    def perform_update(self, serializer):
        """Update highlighting rule with user tracking."""
        serializer.save(updated_by=self.request.user)


class RFIDDetectionRuleViewSet(ModelViewSet):
    """
    ViewSet for managing RFID detection rules.
    """
    
    serializer_class = RFIDDetectionRuleSerializer
    permission_classes = [HasFloorPlanViewPermission]

    def get_permissions(self):
        if self.request.method in ['POST', 'PUT', 'PATCH']:
            self.permission_classes = [HasFloorPlanAddPermission]
        elif self.request.method == 'DELETE':
            self.permission_classes = [HasFloorPlanDeletePermission]
        return super().get_permissions()

    def get_queryset(self):
        """Filter detection rules by company."""
        # For now, return all rules - in production, filter by company
        return RFIDDetectionRule.objects.all().order_by('name')
    
    def perform_create(self, serializer):
        """Create detection rule with user tracking."""
        serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user
        )
    
    def perform_update(self, serializer):
        """Update detection rule with user tracking."""
        serializer.save(updated_by=self.request.user)


class FloorPlanRFIDIntegrationViewSet(viewsets.ViewSet):
    """
    ViewSet for floor plan RFID integration endpoints.
    """

    permission_classes = [HasFloorPlanViewPermission]
    
    def get_floor_plan(self, floor_plan_id):
        """Get floor plan with company validation."""
        return get_object_or_404(
            FloorPlan,
            id=floor_plan_id,
            created_by__company=self.request.user.company
        )
    
    @action(detail=False, methods=['get'], url_path='(?P<floor_plan_pk>[^/.]+)/mislocated-assets', permission_classes=[HasFloorPlanViewPermission])
    def mislocated_assets(self, request, floor_plan_pk=None):
        """Get mislocated assets for a specific floor plan."""
        floor_plan = self.get_floor_plan(floor_plan_pk)
        
        serializer = FloorPlanMislocatedAssetsSerializer(data=request.query_params)
        if serializer.is_valid():
            severity_filter = serializer.validated_data['severity_filter']
            time_range_hours = serializer.validated_data['time_range_hours']
            include_resolved = serializer.validated_data['include_resolved']
            
            # Get location hierarchy for this floor plan
            if not floor_plan.location:
                return Response({'mislocated_assets': [], 'highlighting_config': []})
            
            # Build location filter
            location_ids = [floor_plan.location.id]
            
            def add_child_locations(location):
                for child in location.child_locations.filter( is_deleted=False):
                    location_ids.append(child.id)
                    add_child_locations(child)
            
            add_child_locations(floor_plan.location)
            
            # Filter mislocation events
            queryset = AssetMislocationEvent.objects.filter(
                expected_location_id__in=location_ids,
                detection_timestamp__gte=timezone.now() - timedelta(hours=time_range_hours)
            )
            
            if not include_resolved:
                queryset = queryset.filter(is_resolved=False)
            
            if severity_filter != 'all':
                queryset = queryset.filter(severity_level=severity_filter)
            
            # Get events with asset positions
            events = queryset.select_related(
                'asset', 'expected_location', 'detected_location', 'rfid_reader'
            )
            
            mislocated_assets = []
            highlighting_config = []
            
            for event in events:
                # Get asset position on floor plan
                position = FloorPlanAssetPosition.objects.filter(
                    floor_plan=floor_plan,
                    asset=event.asset
                ).first()
                
                if position:
                    asset_data = {
                        'asset_id': str(event.asset.id),
                        'asset_name': event.asset.asset_name,
                        'asset_tag': event.asset.asset_tag,
                        'x_coordinate': float(position.x_coordinate),
                        'y_coordinate': float(position.y_coordinate),
                        'mislocation_event': AssetMislocationEventSerializer(event).data
                    }
                    mislocated_assets.append(asset_data)
                    
                    # Get highlighting configuration
                    highlighting_rule = MislocationHighlightingRule.objects.filter(
                        severity_level=event.severity_level,
                        is_deleted=False
                    ).filter(
                        Q(asset_type__isnull=True)
                    ).first()
                    
                    if highlighting_rule:
                        highlighting_config.append({
                            'asset_id': str(event.asset.id),
                            'highlight_color': highlighting_rule.highlight_color,
                            'blink_enabled': highlighting_rule.blink_enabled,
                            'blink_interval_ms': highlighting_rule.blink_interval_ms,
                            'warning_icon': highlighting_rule.warning_icon,
                            'severity_level': event.severity_level
                        })
            
            return Response({
                'mislocated_assets': mislocated_assets,
                'highlighting_config': highlighting_config,
                'total_count': len(mislocated_assets)
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], url_path='rfid-detection', permission_classes=[HasFloorPlanAddPermission])
    def process_rfid_detection(self, request):
        """Process RFID detection events for mislocation detection."""
        serializer = RFIDDetectionEventSerializer(data=request.data)
        if serializer.is_valid():
            detection_data = serializer.validated_data
            
            # Process the detection event
            result = MislocationDetectionService.detect_asset_mislocations(detection_data)
            
            return Response(result)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
