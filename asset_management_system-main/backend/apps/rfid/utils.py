"""
Utility functions for the RFID app.
"""
import logging
from django.conf import settings
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)


def encrypt_text(text):
    """
    Encrypt text using the configured encryption key.
    
    Args:
        text (str): The text to encrypt.
        
    Returns:
        str: The encrypted text.
    """
    f = Fernet(settings.ENCRYPTION_KEY.encode('utf-8'))
    return f.encrypt(text.encode('utf-8')).decode('utf-8')


def decrypt_text(encrypted_text):
    """
    Decrypt text using the configured encryption key.
    
    Args:
        encrypted_text (str): The encrypted text to decrypt.
        
    Returns:
        str: The decrypted text.
    """
    f = Fernet(settings.ENCRYPTION_KEY.encode('utf-8'))
    return f.decrypt(encrypted_text.encode('utf-8')).decode('utf-8')


def get_client_ip(request):
    """
    Get the client IP address from the request.
    
    Args:
        request: The request object.
        
    Returns:
        str: The client IP address.
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')


# TODO(rfid-cleanup): process_asset_scan and track_asset_movement were removed. Both had no
# callers anywhere in the codebase (dead entry points, only reachable from each other) and
# depended directly on AssetScan / AssetMovement, which no longer exist on apps.rfid.models.
# If a scan -> movement pipeline is needed again, build it on top of `MovementSession`
# (apps.rfid.models) instead of restoring these as-is; note track_asset_movement also updated
# `asset.location` directly on an ENTRY scan, which the new Asset.last_scanned_location/
# last_scanned_at fields (apps.assets.models.Asset) look like the intended replacement for.


def match_asset_movement_with_location(asset_id, reader_id):
    """
    Match an asset movement with a location based on the reader.
    
    Args:
        asset_id (uuid.UUID): The ID of the asset.
        reader_id (uuid.UUID): The ID of the reader.
        
    Returns:
        Location or TransferRequest: The matched location or transfer request,
            or None if matching failed.
    """
    from .models import Reader
    from apps.assets.models import Asset
    from apps.master.models import Location
    
    try:
        reader = Reader.objects.get(id=reader_id)
        asset = Asset.objects.get(id=asset_id)
        
        if not reader.location:
            return None
        
        # Get the reader's location and its ancestors
        location_hierarchy = reader.location.location_hierarchy
        
        # In a real system, you would check for transfer requests that match
        # any location in the hierarchy. This is a placeholder implementation.
        # 
        # transfer_requests = TransferRequest.objects.filter(
        #     asset=asset,
        #     status='PENDING',
        #     destination_location__in=location_hierarchy
        # )
        # 
        # if transfer_requests.exists():
        #     # Match with the most specific location in the hierarchy
        #     # that has a pending transfer request
        #     for location in reversed(location_hierarchy):
        #         matching_request = transfer_requests.filter(
        #             destination_location=location
        #         ).first()
        #         
        #         if matching_request:
        #             return matching_request
        
        # If no matching transfer request, just record the movement
        # at the reader's assigned location
        return reader.location
    except (Reader.DoesNotExist, Asset.DoesNotExist):
        return None


def is_location_match(actual_location, expected_location):
    """
    Check if actual_location matches expected_location or any of its ancestors.
    This allows for hierarchical location matching.
    
    Args:
        actual_location (Location): The actual location.
        expected_location (Location): The expected location.
        
    Returns:
        bool: True if the locations match, False otherwise.
    """
    if actual_location == expected_location:
        return True
    
    # Check if expected_location is an ancestor of actual_location
    current = actual_location.parent_location
    while current:
        if current == expected_location:
            return True
        current = current.parent_location
    
    return False


# TODO(rfid-cleanup): get_reader_report_data was removed. It had no callers anywhere in the
# codebase and built its report entirely off AssetScan (per-reader/per-day scan, asset, and
# vehicle counts), which no longer exists on apps.rfid.models. Rebuild on top of `MovementSession`
# (apps.rfid.models) if this reporting is needed again.