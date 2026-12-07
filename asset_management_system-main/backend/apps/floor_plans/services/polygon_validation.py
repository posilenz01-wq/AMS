"""
Polygon validation services for floor plan polygon management.
"""

from typing import List, Dict, Tuple, Optional
from django.utils.translation import gettext_lazy as _
from apps.floor_plans.models import FloorPlanPolygon

from .spatial_calculations import SpatialCalculationService


class PolygonValidationService:
    """
    Service for validating polygon data and hierarchy rules.
    """
    
    @staticmethod
    def validate_polygon_hierarchy(polygon_data: List[Dict], sub_location, floor_plan) -> Tuple[bool, Optional[str]]:
        """
        Validate parent-child polygon relationships and hierarchy rules.
        
        Args:
            polygon_data: List of coordinate points defining the polygon
            sub_location: Location instance for the polygon
            floor_plan: FloorPlan instance
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        try:
            # Basic polygon validation first
            is_valid, error = PolygonValidationService.validate_polygon_data(polygon_data)
            if not is_valid:
                return False, error
            
            # Check if sub_location has a parent
            if not sub_location.parent_location:
                # Root level location - no hierarchy validation needed
                return True, None
            
            # Find parent polygon
            parent_polygons = FloorPlanPolygon.objects.filter(
                floor_plan=floor_plan,
                sub_location=sub_location.parent_location,
                is_deleted=False
            )
            
            # If parent polygon exists, validate containment
            if parent_polygons.exists():
                parent_polygon = parent_polygons.first()
                
                # Validate that child polygon is within parent polygon bounds
                is_within_parent = PolygonValidationService._validate_polygon_within_parent(
                    polygon_data, parent_polygon.polygon_data
                )
                
                if not is_within_parent:
                    return False, _("Child polygon must be within parent polygon boundaries")
            
            # If parent polygon doesn't exist, allow creation but skip containment validation
            # This allows flexible polygon creation order
            
            # Check for overlaps with sibling polygons
            sibling_polygons = FloorPlanPolygon.objects.filter(
                floor_plan=floor_plan,
                sub_location__parent_location=sub_location.parent_location,
                is_deleted=False
            ).exclude(sub_location=sub_location)
            
            for sibling in sibling_polygons:
                if SpatialCalculationService.detect_polygon_intersections(
                    polygon_data, sibling.polygon_data
                ):
                    return False, _("Polygon overlaps with sibling location: %(location)s"
                    ) % {"location": sibling.sub_location.name}
            
            return True, None
            
        except Exception as e:
            return False, f"Validation error: {str(e)}"
    
    @staticmethod
    def validate_polygon_data(polygon_data: List[Dict]) -> Tuple[bool, Optional[str]]:
        """
        Validate that polygon_data contains valid coordinate points.
        
        Args:
            polygon_data: List of coordinate points
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not polygon_data:
            return False, _("Polygon data is required")
        
        if not isinstance(polygon_data, list):
            return False, _("Polygon data must be an array")
        
        if len(polygon_data) < 3:
            return False, _("Polygon must have at least 3 points")
        
        # Validate each point
        for i, point in enumerate(polygon_data):
            if not isinstance(point, dict):
                return False, _(f"Point {i + 1} must be an object")
            
            if 'x' not in point or 'y' not in point:
                return False, _(f"Point {i + 1} must have x and y coordinates")
            
            try:
                x = float(point['x'])
                y = float(point['y'])
                
                # Basic bounds checking (assuming normalized coordinates or reasonable pixel values)
                if x < 0 or y < 0:
                    return False, _(f"Point {i + 1} coordinates cannot be negative")
                
                # Check for reasonable maximum values (adjust based on your coordinate system)
                if x > 10000 or y > 10000:
                    return False, _(f"Point {i + 1} coordinates seem too large")
                    
            except (ValueError, TypeError):
                return False, _(f"Point {i + 1} coordinates must be valid numbers")
        
        # Check for polygon closure (first and last points should be close or same)
        first_point = polygon_data[0]
        last_point = polygon_data[-1]
        
        try:
            distance = SpatialCalculationService.calculate_distance_between_points(
                first_point, last_point
            )
            # If distance is significant, polygon might not be properly closed
            # This is a warning rather than an error
            if distance > 1.0:  # Adjust threshold as needed
                # Could add a warning system here
                pass
        except:
            pass
        
        # Check for self-intersections (basic check)
        if PolygonValidationService._has_self_intersections(polygon_data):
            return False, _("Polygon cannot have self-intersections")
        
        # Validate minimum area
        area = SpatialCalculationService.calculate_polygon_area(polygon_data)
        if area < 1.0:  # Minimum area threshold
            return False, _("Polygon area is too small")
        
        return True, None
    
    @staticmethod
    def _validate_polygon_within_parent(child_polygon: List[Dict], parent_polygon: List[Dict]) -> bool:
        """
        Check if child polygon is completely within parent polygon.
        
        Args:
            child_polygon: Child polygon coordinate points
            parent_polygon: Parent polygon coordinate points
            
        Returns:
            bool: True if child is within parent
        """
        if not child_polygon or not parent_polygon:
            return False
        
        # Check if all vertices of child polygon are inside parent polygon
        for point in child_polygon:
            try:
                x, y = float(point['x']), float(point['y'])
                if not SpatialCalculationService.calculate_polygon_containment(parent_polygon, x, y):
                    return False
            except (KeyError, ValueError, TypeError):
                return False
        
        return True
    
    @staticmethod
    def _has_self_intersections(polygon_data: List[Dict]) -> bool:
        """
        Check if polygon has self-intersections (simplified check).
        
        Args:
            polygon_data: List of coordinate points
            
        Returns:
            bool: True if polygon has self-intersections
        """
        if len(polygon_data) < 4:
            return False  # Triangle cannot self-intersect
        
        try:
            # Check if any non-adjacent edges intersect
            for i in range(len(polygon_data)):
                j = (i + 1) % len(polygon_data)
                edge1_start = (float(polygon_data[i]['x']), float(polygon_data[i]['y']))
                edge1_end = (float(polygon_data[j]['x']), float(polygon_data[j]['y']))
                
                # Check against all non-adjacent edges
                for k in range(i + 2, len(polygon_data)):
                    if k == len(polygon_data) - 1 and i == 0:
                        continue  # Skip last edge with first edge (they're adjacent)
                    
                    l = (k + 1) % len(polygon_data)
                    if l == i:
                        continue  # Skip if it would be adjacent
                    
                    edge2_start = (float(polygon_data[k]['x']), float(polygon_data[k]['y']))
                    edge2_end = (float(polygon_data[l]['x']), float(polygon_data[l]['y']))
                    
                    if PolygonValidationService._line_segments_intersect(
                        edge1_start, edge1_end, edge2_start, edge2_end
                    ):
                        return True
            
            return False
        except (KeyError, ValueError, TypeError):
            return True  # Assume invalid if we can't parse
    
    @staticmethod
    def _line_segments_intersect(p1: Tuple[float, float], q1: Tuple[float, float], 
                                p2: Tuple[float, float], q2: Tuple[float, float]) -> bool:
        """
        Check if two line segments intersect.
        
        Args:
            p1, q1: First line segment endpoints
            p2, q2: Second line segment endpoints
            
        Returns:
            bool: True if segments intersect
        """
        def orientation(p, q, r):
            """Find orientation of ordered triplet (p, q, r)."""
            val = (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])
            if abs(val) < 1e-10:  # Use small epsilon for floating point comparison
                return 0  # collinear
            return 1 if val > 0 else 2  # clockwise or counterclockwise
        
        def on_segment(p, q, r):
            """Check if point q lies on segment pr."""
            return (q[0] <= max(p[0], r[0]) and q[0] >= min(p[0], r[0]) and
                    q[1] <= max(p[1], r[1]) and q[1] >= min(p[1], r[1]))
        
        o1 = orientation(p1, q1, p2)
        o2 = orientation(p1, q1, q2)
        o3 = orientation(p2, q2, p1)
        o4 = orientation(p2, q2, q1)
        
        # General case
        if o1 != o2 and o3 != o4:
            return True
        
        # Special cases - collinear points
        if (o1 == 0 and on_segment(p1, p2, q1) or
            o2 == 0 and on_segment(p1, q2, q1) or
            o3 == 0 and on_segment(p2, p1, q2) or
            o4 == 0 and on_segment(p2, q1, q2)):
            return True
        
        return False
    
    @staticmethod
    def validate_polygon_for_floor_plan(polygon_data: List[Dict], floor_plan) -> Tuple[bool, Optional[str]]:
        """
        Validate polygon coordinates against floor plan dimensions.
        
        Args:
            polygon_data: List of coordinate points
            floor_plan: FloorPlan instance
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not floor_plan.width or not floor_plan.height:
            # If floor plan dimensions are not set, skip this validation
            return True, None
        
        bounds = SpatialCalculationService.calculate_polygon_bounds(polygon_data)
        if not bounds:
            return False, _("Cannot calculate polygon bounds")
        
        # Check if polygon is within floor plan dimensions
        if (bounds['min_x'] < 0 or bounds['min_y'] < 0 or
            bounds['max_x'] > floor_plan.width or bounds['max_y'] > floor_plan.height):
            return False, _("Polygon extends beyond floor plan boundaries")
        
        return True, None
    
    @staticmethod
    def validate_asset_position_in_polygon(x: float, y: float, polygon_data: List[Dict]) -> Tuple[bool, Optional[str]]:
        """
        Validate that an asset position is within a polygon.
        
        Args:
            x, y: Asset coordinates
            polygon_data: Polygon coordinate points
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            if SpatialCalculationService.calculate_polygon_containment(polygon_data, x, y):
                return True, None
            else:
                return False, _("Asset position is outside the assigned sub-location polygon")
        except Exception as e:
            return False, f"Position validation error: {str(e)}"
    
    @staticmethod
    def suggest_polygon_corrections(polygon_data: List[Dict]) -> List[str]:
        """
        Suggest corrections for invalid polygons.
        
        Args:
            polygon_data: List of coordinate points
            
        Returns:
            List of suggestion strings
        """
        suggestions = []
        
        if not polygon_data:
            suggestions.append(_("Add at least 3 coordinate points"))
            return suggestions
        
        if len(polygon_data) < 3:
            suggestions.append(_("Add more points - polygons need at least 3 vertices"))
        
        # Check for duplicate consecutive points
        for i in range(len(polygon_data)):
            j = (i + 1) % len(polygon_data)
            try:
                if (abs(float(polygon_data[i]['x']) - float(polygon_data[j]['x'])) < 0.1 and
                    abs(float(polygon_data[i]['y']) - float(polygon_data[j]['y'])) < 0.1):
                    suggestions.append(_(f"Remove duplicate point at position {i + 1}"))
            except (KeyError, ValueError, TypeError):
                suggestions.append(_(f"Fix invalid coordinates at point {i + 1}"))
        
        # Check polygon area
        area = SpatialCalculationService.calculate_polygon_area(polygon_data)
        if area < 1.0:
            suggestions.append(_("Increase polygon size - current area is too small"))
        
        # Check for self-intersections
        if PolygonValidationService._has_self_intersections(polygon_data):
            suggestions.append(_("Remove self-intersections by reordering or removing points"))
        
        return suggestions