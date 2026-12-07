"""
Asset positioning services for floor plan management.
"""

import random
import math
from typing import List, Dict, Tuple, Optional, Any
from django.db import models, transaction
from django.utils.translation import gettext_lazy as _
from django.utils import timezone

from .spatial_calculations import SpatialCalculationService


class AssetPositioningService:
    """
    Service for calculating and managing asset positions on floor plans.
    """
    
    @staticmethod
    def calculate_asset_positions(floor_plan, assets_queryset=None) -> Dict[str, Any]:
        """
        Auto-position all assets within their sub-location polygons.
        
        Args:
            floor_plan: FloorPlan instance
            assets_queryset: Optional queryset of assets to position
            
        Returns:
            Dict with positioning results
        """
        from apps.floor_plans.models import FloorPlanPolygon, FloorPlanAssetPosition
        from apps.assets.models import Asset
        
        if assets_queryset is None:
            # Get all assets for the floor plan's location and its children
            if floor_plan.location:
                location_ids = AssetPositioningService._get_location_hierarchy_ids(floor_plan.location)
                assets_queryset = Asset.objects.filter(
                    location_id__in=location_ids
                )
            else:
                assets_queryset = Asset.objects.none()
        
        results = {
            'positioned_count': 0,
            'failed_count': 0,
            'unassigned_count': 0,
            'errors': [],
            'positions': []
        }
        
        # Get all active polygons for this floor plan
        polygons = FloorPlanPolygon.objects.filter(
            floor_plan=floor_plan,
            is_deleted=False
        ).select_related('sub_location')
        
        polygon_map = {polygon.sub_location_id: polygon for polygon in polygons}
        
        with transaction.atomic():
            for asset in assets_queryset:
                try:
                    position_result = AssetPositioningService._position_single_asset(
                        asset, floor_plan, polygon_map
                    )
                    
                    if position_result['success']:
                        results['positioned_count'] += 1
                        results['positions'].append(position_result['position'])
                    else:
                        results['failed_count'] += 1
                        results['errors'].append({
                            'asset_id': str(asset.id),
                            'asset_name': asset.asset_name,
                            'error': position_result['error']
                        })
                        
                except Exception as e:
                    results['failed_count'] += 1
                    results['errors'].append({
                        'asset_id': str(asset.id),
                        'asset_name': asset.asset_name,
                        'error': str(e)
                    })
        
        return results
    
    @staticmethod
    def _position_single_asset(asset, floor_plan, polygon_map) -> Dict[str, Any]:
        """
        Position a single asset within its assigned sub-location polygon.
        
        Args:
            asset: Asset instance
            floor_plan: FloorPlan instance
            polygon_map: Dict mapping location_id to FloorPlanPolygon
            
        Returns:
            Dict with positioning result
        """
        from apps.floor_plans.models import FloorPlanAssetPosition
        
        if not asset.location_id:
            return {
                'success': False,
                'error': 'Asset has no location assigned'
            }
        
        # Find the most specific polygon for this asset's location
        polygon = AssetPositioningService._find_asset_polygon(asset, polygon_map)
        
        if not polygon:
            # Position at floor plan center or location marker
            x, y = AssetPositioningService._get_default_position(floor_plan, asset.location)
            positioning_method = 'default_center'
        else:
            # Position within the polygon
            position = AssetPositioningService._calculate_position_in_polygon(
                polygon.polygon_data, asset, polygon_map
            )
            if position:
                x, y = position['x'], position['y']
                positioning_method = 'polygon_auto'
            else:
                # Fallback to polygon centroid
                centroid = SpatialCalculationService.calculate_polygon_centroid(polygon.polygon_data)
                if centroid:
                    x, y = centroid['x'], centroid['y']
                    positioning_method = 'polygon_centroid'
                else:
                    x, y = AssetPositioningService._get_default_position(floor_plan, asset.location)
                    positioning_method = 'default_fallback'
        
        # Create or update asset position
        position_obj, created = FloorPlanAssetPosition.objects.update_or_create(
            floor_plan=floor_plan,
            asset=asset,
            defaults={
                'x_coordinate': x,
                'y_coordinate': y,
                'is_auto_positioned': True,
                'updated_by': None  # System positioning
            }
        )
        
        return {
            'success': True,
            'position': {
                'asset_id': str(asset.id),
                'asset_name': asset.asset_name,
                'x': float(x),
                'y': float(y),
                'method': positioning_method,
                'polygon_id': str(polygon.id) if polygon else None,
                'created': created
            }
        }
    
    @staticmethod
    def _find_asset_polygon(asset, polygon_map):
        """
        Find the most specific polygon for an asset's location.
        
        Args:
            asset: Asset instance
            polygon_map: Dict mapping location_id to FloorPlanPolygon
            
        Returns:
            FloorPlanPolygon instance or None
        """
        # Start with asset's direct location
        current_location = asset.location
        
        while current_location:
            if current_location.id in polygon_map:
                return polygon_map[current_location.id]
            current_location = current_location.parent_location
        
        return None
    
    @staticmethod
    def _calculate_position_in_polygon(polygon_data: List[Dict], asset, polygon_map, 
                                     avoid_overlaps: bool = True) -> Optional[Dict[str, float]]:
        """
        Calculate a position for an asset within a polygon, avoiding overlaps.
        
        Args:
            polygon_data: Polygon coordinate points
            asset: Asset instance
            polygon_map: Dict mapping location_id to FloorPlanPolygon
            avoid_overlaps: Whether to avoid overlapping with other assets
            
        Returns:
            Dict with x, y coordinates or None
        """
        from apps.floor_plans.models import FloorPlanAssetPosition
        
        if not polygon_data or len(polygon_data) < 3:
            return None
        
        # Get polygon bounds
        bounds = SpatialCalculationService.calculate_polygon_bounds(polygon_data)
        if not bounds:
            return None
        
        # Calculate polygon centroid as starting point
        centroid = SpatialCalculationService.calculate_polygon_centroid(polygon_data)
        if not centroid:
            return None
        
        if not avoid_overlaps:
            # Simple positioning at centroid
            return centroid
        
        # Get existing asset positions in this polygon area
        existing_positions = []
        if avoid_overlaps:
            # Find all assets positioned in this polygon area
            polygon_bounds_expanded = {
                'min_x': bounds['min_x'] - 10,
                'max_x': bounds['max_x'] + 10,
                'min_y': bounds['min_y'] - 10,
                'max_y': bounds['max_y'] + 10
            }
            
            nearby_positions = FloorPlanAssetPosition.objects.filter(
                floor_plan=asset.location.floor_plans.first() if asset.location else None,
                x_coordinate__gte=polygon_bounds_expanded['min_x'],
                x_coordinate__lte=polygon_bounds_expanded['max_x'],
                y_coordinate__gte=polygon_bounds_expanded['min_y'],
                y_coordinate__lte=polygon_bounds_expanded['max_y']
            ).exclude(asset=asset)
            
            existing_positions = [
                {'x': float(pos.x_coordinate), 'y': float(pos.y_coordinate)}
                for pos in nearby_positions
            ]
        
        # Try to find a non-overlapping position
        max_attempts = 50
        min_distance = 20  # Minimum distance between assets
        
        for attempt in range(max_attempts):
            if attempt == 0:
                # First try centroid
                candidate = centroid
            else:
                # Generate random position within polygon
                candidate = AssetPositioningService._generate_random_position_in_polygon(
                    polygon_data, bounds
                )
            
            if not candidate:
                continue
            
            # Check if position is actually inside polygon
            if not SpatialCalculationService.calculate_polygon_containment(
                polygon_data, candidate['x'], candidate['y']
            ):
                continue
            
            # Check distance from existing positions
            too_close = False
            for existing_pos in existing_positions:
                distance = SpatialCalculationService.calculate_distance_between_points(
                    candidate, existing_pos
                )
                if distance < min_distance:
                    too_close = True
                    break
            
            if not too_close:
                return candidate
        
        # If we couldn't find a non-overlapping position, return centroid
        return centroid
    
    @staticmethod
    def _generate_random_position_in_polygon(polygon_data: List[Dict], bounds: Dict) -> Optional[Dict[str, float]]:
        """
        Generate a random position within a polygon using bounding box sampling.
        
        Args:
            polygon_data: Polygon coordinate points
            bounds: Polygon bounding box
            
        Returns:
            Dict with x, y coordinates or None
        """
        max_attempts = 100
        
        for _ in range(max_attempts):
            # Generate random point within bounding box
            x = random.uniform(bounds['min_x'], bounds['max_x'])
            y = random.uniform(bounds['min_y'], bounds['max_y'])
            
            # Check if point is inside polygon
            if SpatialCalculationService.calculate_polygon_containment(polygon_data, x, y):
                return {'x': x, 'y': y}
        
        return None
    
    @staticmethod
    def _get_default_position(floor_plan, location) -> Tuple[float, float]:
        """
        Get default position for assets without specific polygon assignment.
        
        Args:
            floor_plan: FloorPlan instance
            location: Location instance
            
        Returns:
            Tuple of (x, y) coordinates
        """
        # Use floor plan center as default
        if floor_plan.width and floor_plan.height:
            center_x = floor_plan.width / 2
            center_y = floor_plan.height / 2
        else:
            # Default coordinates if dimensions not available
            center_x = 500
            center_y = 500
        
        # Add small random offset to avoid exact overlaps
        offset_x = random.uniform(-50, 50)
        offset_y = random.uniform(-50, 50)
        
        return center_x + offset_x, center_y + offset_y
    
    @staticmethod
    def _get_location_hierarchy_ids(location) -> List[str]:
        """
        Get all location IDs in the hierarchy starting from the given location.
        
        Args:
            location: Location instance
            
        Returns:
            List of location IDs
        """
        location_ids = [location.id]
        
        # Add all child locations recursively
        def add_children(parent_location):
            children = parent_location.child_locations.filter( is_deleted=False)
            for child in children:
                location_ids.append(child.id)
                add_children(child)
        
        add_children(location)
        return location_ids
    
    @staticmethod
    def distribute_assets_evenly(polygon_data: List[Dict], asset_count: int, 
                               min_distance: float = 20.0) -> List[Dict[str, float]]:
        """
        Distribute multiple assets evenly within a polygon.
        
        Args:
            polygon_data: Polygon coordinate points
            asset_count: Number of assets to position
            min_distance: Minimum distance between assets
            
        Returns:
            List of position dictionaries with x, y coordinates
        """
        if asset_count <= 0 or not polygon_data:
            return []
        
        positions = []
        bounds = SpatialCalculationService.calculate_polygon_bounds(polygon_data)
        
        if not bounds:
            return []
        
        if asset_count == 1:
            # Single asset - place at centroid
            centroid = SpatialCalculationService.calculate_polygon_centroid(polygon_data)
            return [centroid] if centroid else []
        
        # For multiple assets, try grid-based distribution
        area = SpatialCalculationService.calculate_polygon_area(polygon_data)
        
        # Calculate approximate grid size
        area_per_asset = area / asset_count
        grid_spacing = math.sqrt(area_per_asset)
        
        # Ensure minimum spacing
        grid_spacing = max(grid_spacing, min_distance)
        
        # Generate grid positions within polygon
        x_start = bounds['min_x']
        y_start = bounds['min_y']
        
        x_steps = int((bounds['max_x'] - bounds['min_x']) / grid_spacing) + 1
        y_steps = int((bounds['max_y'] - bounds['min_y']) / grid_spacing) + 1
        
        candidate_positions = []
        
        for i in range(x_steps):
            for j in range(y_steps):
                x = x_start + i * grid_spacing
                y = y_start + j * grid_spacing
                
                if SpatialCalculationService.calculate_polygon_containment(polygon_data, x, y):
                    candidate_positions.append({'x': x, 'y': y})
        
        # Select positions with minimum distance constraint
        selected_positions = []
        
        for candidate in candidate_positions:
            if len(selected_positions) >= asset_count:
                break
            
            # Check distance from already selected positions
            too_close = False
            for selected in selected_positions:
                distance = SpatialCalculationService.calculate_distance_between_points(
                    candidate, selected
                )
                if distance < min_distance:
                    too_close = True
                    break
            
            if not too_close:
                selected_positions.append(candidate)
        
        # If we don't have enough positions, fill with random positions
        while len(selected_positions) < asset_count:
            random_pos = AssetPositioningService._generate_random_position_in_polygon(
                polygon_data, bounds
            )
            if random_pos:
                selected_positions.append(random_pos)
            else:
                break
        
        return selected_positions[:asset_count]
    
    @staticmethod
    def validate_asset_position(asset, x: float, y: float, floor_plan) -> Tuple[bool, Optional[str]]:
        """
        Validate that an asset position is appropriate for its location assignment.
        
        Args:
            asset: Asset instance
            x, y: Proposed coordinates
            floor_plan: FloorPlan instance
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        from apps.floor_plans.models import FloorPlanPolygon
        
        # Basic bounds checking
        if floor_plan.width and floor_plan.height:
            if x < 0 or y < 0 or x > floor_plan.width or y > floor_plan.height:
                return False, _("Position is outside floor plan boundaries")
        
        # Check if asset has location assignment
        if not asset.location:
            return True, None  # No location constraint
        
        # Find polygon for asset's location
        polygon = FloorPlanPolygon.objects.filter(
            floor_plan=floor_plan,
            sub_location=asset.location,
            is_deleted=False
        ).first()
        
        if polygon:
            # Asset must be within its assigned polygon
            if not SpatialCalculationService.calculate_polygon_containment(
                polygon.polygon_data, x, y
            ):
                return False, _(f"Asset must be positioned within {asset.location.name} polygon")
        
        return True, None