from math import radians, cos, sin, asin, sqrt


def check_location_range(user_lat, user_lon, asset_lat, asset_lon, max_distance_km=0.1):
    """
    Check if asset is within allowed location range using haversine formula.
    
    Args:
        user_lat (float): User's latitude
        user_lon (float): User's longitude  
        asset_lat (float): Asset's latitude
        asset_lon (float): Asset's longitude
        max_distance_km (float): Maximum allowed distance in kilometers (default: 0.1)
        
    Returns:
        bool: True if asset is within allowed range, False otherwise
    """
    def haversine(lat1, lon1, lat2, lon2):
        R = 6371  # Earth's radius in kilometers
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
        return 2 * R * asin(sqrt(a))
    
    distance = haversine(user_lat, user_lon, asset_lat, asset_lon)
    return distance <= max_distance_km