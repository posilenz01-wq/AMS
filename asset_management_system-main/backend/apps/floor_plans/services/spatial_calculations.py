"""
Spatial calculation services for floor plan polygon management.
"""

import math
from typing import List, Dict, Tuple, Optional, Any
from django.db import models
from django.utils.translation import gettext_lazy as _


class SpatialCalculationService:
    """
    Service for performing spatial calculations on floor plan polygons.
    """
    
    @staticmethod
    def calculate_polygon_containment(polygon_data: List[Dict], x: float, y: float) -> bool:
        """
        Check if a point is inside a polygon using ray casting algorithm.
        
        Args:
            polygon_data: List of coordinate points defining the polygon
            x, y: Coordinates to check
            
        Returns:
            bool: True if point is inside polygon
        """
        if not polygon_data or len(polygon_data) < 3:
            return False
        
        # Ray casting algorithm
        inside = False
        j = len(polygon_data) - 1
        
        for i in range(len(polygon_data)):
            point_i = polygon_data[i]
            point_j = polygon_data[j]
            
            try:
                xi, yi = float(point_i['x']), float(point_i['y'])
                xj, yj = float(point_j['x']), float(point_j['y'])
                
                if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                    inside = not inside
                
                j = i
            except (KeyError, ValueError, TypeError, ZeroDivisionError):
                # Skip invalid points
                continue
        
        return inside
    
    @staticmethod
    def calculate_polygon_area(polygon_data: List[Dict]) -> float:
        """
        Calculate the area of a polygon using the shoelace formula.
        
        Args:
            polygon_data: List of coordinate points defining the polygon
            
        Returns:
            float: Area of the polygon
        """
        if not polygon_data or len(polygon_data) < 3:
            return 0.0
        
        try:
            area = 0.0
            n = len(polygon_data)
            
            for i in range(n):
                j = (i + 1) % n
                xi, yi = float(polygon_data[i]['x']), float(polygon_data[i]['y'])
                xj, yj = float(polygon_data[j]['x']), float(polygon_data[j]['y'])
                area += xi * yj - xj * yi
            
            return abs(area) / 2.0
        except (KeyError, ValueError, TypeError):
            return 0.0
    
    @staticmethod
    def calculate_polygon_centroid(polygon_data: List[Dict]) -> Optional[Dict[str, float]]:
        """
        Calculate the centroid (center point) of a polygon.
        
        Args:
            polygon_data: List of coordinate points defining the polygon
            
        Returns:
            Dict with x, y coordinates or None if invalid
        """
        if not polygon_data or len(polygon_data) < 3:
            return None
        
        try:
            area = SpatialCalculationService.calculate_polygon_area(polygon_data)
            if area == 0:
                return None
            
            cx = cy = 0.0
            n = len(polygon_data)
            
            for i in range(n):
                j = (i + 1) % n
                xi, yi = float(polygon_data[i]['x']), float(polygon_data[i]['y'])
                xj, yj = float(polygon_data[j]['x']), float(polygon_data[j]['y'])
                
                cross = xi * yj - xj * yi
                cx += (xi + xj) * cross
                cy += (yi + yj) * cross
            
            cx /= (6.0 * area)
            cy /= (6.0 * area)
            
            return {'x': cx, 'y': cy}
        except (KeyError, ValueError, TypeError, ZeroDivisionError):
            return None
    
    @staticmethod
    def calculate_polygon_bounds(polygon_data: List[Dict]) -> Optional[Dict[str, float]]:
        """
        Calculate the bounding box of a polygon.
        
        Args:
            polygon_data: List of coordinate points defining the polygon
            
        Returns:
            Dict with min_x, max_x, min_y, max_y or None if invalid
        """
        if not polygon_data:
            return None
        
        try:
            x_coords = [float(point['x']) for point in polygon_data if 'x' in point]
            y_coords = [float(point['y']) for point in polygon_data if 'y' in point]
            
            if not x_coords or not y_coords:
                return None
            
            return {
                'min_x': min(x_coords),
                'max_x': max(x_coords),
                'min_y': min(y_coords),
                'max_y': max(y_coords)
            }
        except (ValueError, TypeError):
            return None
    
    @staticmethod
    def detect_polygon_intersections(polygon1_data: List[Dict], polygon2_data: List[Dict]) -> bool:
        """
        Check if two polygons intersect using bounding box and edge intersection tests.
        
        Args:
            polygon1_data: First polygon coordinate points
            polygon2_data: Second polygon coordinate points
            
        Returns:
            bool: True if polygons intersect
        """
        # First check bounding boxes for quick elimination
        bounds1 = SpatialCalculationService.calculate_polygon_bounds(polygon1_data)
        bounds2 = SpatialCalculationService.calculate_polygon_bounds(polygon2_data)
        
        if not bounds1 or not bounds2:
            return False
        
        # Check if bounding boxes intersect
        if (bounds1['max_x'] < bounds2['min_x'] or bounds2['max_x'] < bounds1['min_x'] or
            bounds1['max_y'] < bounds2['min_y'] or bounds2['max_y'] < bounds1['min_y']):
            return False
        
        # Check if any vertex of polygon1 is inside polygon2
        for point in polygon1_data:
            try:
                x, y = float(point['x']), float(point['y'])
                if SpatialCalculationService.calculate_polygon_containment(polygon2_data, x, y):
                    return True
            except (KeyError, ValueError, TypeError):
                continue
        
        # Check if any vertex of polygon2 is inside polygon1
        for point in polygon2_data:
            try:
                x, y = float(point['x']), float(point['y'])
                if SpatialCalculationService.calculate_polygon_containment(polygon1_data, x, y):
                    return True
            except (KeyError, ValueError, TypeError):
                continue
        
        # Check for edge intersections (simplified check)
        return SpatialCalculationService._check_edge_intersections(polygon1_data, polygon2_data)
    
    @staticmethod
    def _check_edge_intersections(polygon1_data: List[Dict], polygon2_data: List[Dict]) -> bool:
        """
        Check if any edges of the two polygons intersect.
        
        Args:
            polygon1_data: First polygon coordinate points
            polygon2_data: Second polygon coordinate points
            
        Returns:
            bool: True if any edges intersect
        """
        def line_segments_intersect(p1, q1, p2, q2):
            """Check if line segments p1q1 and p2q2 intersect."""
            def orientation(p, q, r):
                val = (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])
                if val == 0:
                    return 0  # collinear
                return 1 if val > 0 else 2  # clockwise or counterclockwise
            
            def on_segment(p, q, r):
                return (q[0] <= max(p[0], r[0]) and q[0] >= min(p[0], r[0]) and
                        q[1] <= max(p[1], r[1]) and q[1] >= min(p[1], r[1]))
            
            o1 = orientation(p1, q1, p2)
            o2 = orientation(p1, q1, q2)
            o3 = orientation(p2, q2, p1)
            o4 = orientation(p2, q2, q1)
            
            # General case
            if o1 != o2 and o3 != o4:
                return True
            
            # Special cases
            if (o1 == 0 and on_segment(p1, p2, q1) or
                o2 == 0 and on_segment(p1, q2, q1) or
                o3 == 0 and on_segment(p2, p1, q2) or
                o4 == 0 and on_segment(p2, q1, q2)):
                return True
            
            return False
        
        try:
            # Check all edge combinations
            for i in range(len(polygon1_data)):
                j = (i + 1) % len(polygon1_data)
                p1 = (float(polygon1_data[i]['x']), float(polygon1_data[i]['y']))
                q1 = (float(polygon1_data[j]['x']), float(polygon1_data[j]['y']))
                
                for k in range(len(polygon2_data)):
                    l = (k + 1) % len(polygon2_data)
                    p2 = (float(polygon2_data[k]['x']), float(polygon2_data[k]['y']))
                    q2 = (float(polygon2_data[l]['x']), float(polygon2_data[l]['y']))
                    
                    if line_segments_intersect(p1, q1, p2, q2):
                        return True
            
            return False
        except (KeyError, ValueError, TypeError, IndexError):
            return False
    
    @staticmethod
    def calculate_distance_between_points(point1: Dict, point2: Dict) -> float:
        """
        Calculate Euclidean distance between two points.
        
        Args:
            point1: First point with x, y coordinates
            point2: Second point with x, y coordinates
            
        Returns:
            float: Distance between points
        """
        try:
            x1, y1 = float(point1['x']), float(point1['y'])
            x2, y2 = float(point2['x']), float(point2['y'])
            return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
        except (KeyError, ValueError, TypeError):
            return float('inf')
    
    @staticmethod
    def find_closest_point_on_polygon(polygon_data: List[Dict], target_point: Dict) -> Optional[Dict]:
        """
        Find the closest point on a polygon's perimeter to a target point.
        
        Args:
            polygon_data: List of coordinate points defining the polygon
            target_point: Target point with x, y coordinates
            
        Returns:
            Dict with x, y coordinates of closest point or None if invalid
        """
        if not polygon_data or len(polygon_data) < 2:
            return None
        
        try:
            tx, ty = float(target_point['x']), float(target_point['y'])
            min_distance = float('inf')
            closest_point = None
            
            for i in range(len(polygon_data)):
                j = (i + 1) % len(polygon_data)
                p1 = polygon_data[i]
                p2 = polygon_data[j]
                
                x1, y1 = float(p1['x']), float(p1['y'])
                x2, y2 = float(p2['x']), float(p2['y'])
                
                # Find closest point on line segment
                A = tx - x1
                B = ty - y1
                C = x2 - x1
                D = y2 - y1
                
                dot = A * C + B * D
                len_sq = C * C + D * D
                
                if len_sq == 0:
                    # Point case
                    closest_x, closest_y = x1, y1
                else:
                    param = dot / len_sq
                    if param < 0:
                        closest_x, closest_y = x1, y1
                    elif param > 1:
                        closest_x, closest_y = x2, y2
                    else:
                        closest_x = x1 + param * C
                        closest_y = y1 + param * D
                
                distance = math.sqrt((tx - closest_x) ** 2 + (ty - closest_y) ** 2)
                if distance < min_distance:
                    min_distance = distance
                    closest_point = {'x': closest_x, 'y': closest_y}
            
            return closest_point
        except (KeyError, ValueError, TypeError, ZeroDivisionError):
            return None