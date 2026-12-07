"""
Service for validating asset transfer requests.
"""
import logging
from django.utils.translation import gettext_lazy as _

from apps.assets.models import Asset
from apps.assets.transfers.models import AssetTransferRequest, TrackingType
from apps.rfid.models import Vehicle, Reader

logger = logging.getLogger(__name__)


class TransferValidationService:
    """
    Service for validating asset transfer requests.
    """

    @staticmethod
    def check_vehicle_availability(vehicle_id):
        """
        Check if a vehicle is available for transfer.
        
        Args:
            vehicle_id: The vehicle ID to check
            
        Returns:
            dict: Availability information
        """
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
            
            # Check if vehicle is in an active transfer
            active_transfers = AssetTransferRequest.objects.filter(
                vehicle=vehicle,
                status__in=['approved', 'checked_out'],
                movement_tracking_enabled=True,
                tracking_type=TrackingType.VEHICLE
            )

            is_available = not active_transfers.exists()
            
            active_transfer_data = None
            if not is_available:
                active_transfer = active_transfers.first()
                active_transfer_data = {
                    'transfer_id': str(active_transfer.id),
                    'status': active_transfer.status,
                    'status_display': active_transfer.get_status_display()
                }
            
            # Check if vehicle has RFID tag
            has_rfid_tag = bool(vehicle.epc_id)
            
            return {
                'vehicle_id': str(vehicle.id),
                'vehicle_name': vehicle.name,
                'registration_number': vehicle.registration_number,
                'available': is_available,
                'has_rfid_tag': has_rfid_tag,
                'active_transfer': active_transfer_data
            }
            
        except Vehicle.DoesNotExist:
            return {
                'error': f"Vehicle not found with ID {vehicle_id}"
            }
        except Exception as e:
            logger.error(f"Error checking vehicle availability: {str(e)}")
            return {
                'error': f"Error checking vehicle availability: {str(e)}"
            }
    
    @staticmethod
    def check_asset_rfid_compatibility(asset_ids):
        """
        Check if assets have RFID tags assigned.
        
        Args:
            asset_ids: List of asset IDs to check
            
        Returns:
            dict: Compatibility information
        """
        results = {
            'compatible': True,
            'assets_without_rfid': []
        }
        
        try:
            for asset_id in asset_ids:
                try:
                    asset = Asset.objects.get(id=asset_id)
                    
                    if not asset.rfid_epc_id:
                        results['compatible'] = False
                        results['assets_without_rfid'].append({
                            'id': str(asset.id),
                            'name': asset.asset_name,
                            'tag': asset.asset_tag
                        })
                        
                except Asset.DoesNotExist:
                    results['compatible'] = False
                    results['assets_without_rfid'].append({
                        'id': str(asset_id),
                        'name': f"Unknown asset ({asset_id})",
                        'tag': 'N/A'
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"Error checking asset RFID compatibility: {str(e)}")
            return {
                'error': f"Error checking asset RFID compatibility: {str(e)}"
            }
    
    @staticmethod
    def check_location_reader_availability(location_id, reader_type=None):
        """
        Check if a location has RFID readers.
        
        Args:
            location_id: The location ID to check
            reader_type: Optional reader type to filter by
            
        Returns:
            dict: Reader availability information
        """
        from apps.master.models import Location
        
        try:
            location = Location.objects.get(id=location_id)
            
            # Query for readers
            readers_query = Reader.objects.filter(
                location=location,
                is_active=True
            )
            
            if reader_type:
                readers_query = readers_query.filter(reader_type=reader_type)
            
            readers = readers_query.values('id', 'name', 'reader_type')
            
            return {
                'location_id': str(location.id),
                'location_name': location.name,
                'has_readers': readers.exists(),
                'readers': list(readers),
                'reader_count': readers.count()
            }
            
        except Location.DoesNotExist:
            return {
                'error': f"Location not found with ID {location_id}"
            }
        except Exception as e:
            logger.error(f"Error checking location reader availability: {str(e)}")
            return {
                'error': f"Error checking location reader availability: {str(e)}"
            }
    
    @staticmethod
    def assets_with_open_disposal(asset_ids):
        """
        Return the subset of asset_ids that have an open (non-terminal) disposal request.
        """
        from apps.assets.concurrency_service import AssetConcurrencyService

        return AssetConcurrencyService.open_disposal_asset_ids(asset_ids)

    @staticmethod
    def assets_with_open_transfer(asset_ids, exclude_transfer_id=None):
        """
        Return the subset of asset_ids already part of an open transfer request.
        """
        from apps.assets.concurrency_service import AssetConcurrencyService

        return AssetConcurrencyService.open_transfer_asset_ids(asset_ids, exclude_transfer_id=exclude_transfer_id)

    @staticmethod
    def assets_with_movement_schedule(asset_ids):
        """
        Return the subset of asset_ids tied to an active, movement-tracked schedule activity.
        """
        from apps.assets.concurrency_service import AssetConcurrencyService
        from apps.schedule.models import ActivityStatus

        return AssetConcurrencyService.open_activity_asset_ids(
            asset_ids,
            statuses=[ActivityStatus.PENDING, ActivityStatus.IN_PROGRESS],
            movement_only=True,
        )

    @staticmethod
    def vehicle_has_open_transfer(vehicle_id, exclude_transfer_id=None):
        """
        Check whether a vehicle is already associated with an open transfer request.
        """
        from apps.assets.concurrency_service import AssetConcurrencyService

        return AssetConcurrencyService.vehicle_has_open_transfer(vehicle_id, exclude_transfer_id=exclude_transfer_id)

    @staticmethod
    def vehicle_has_movement_activity(vehicle_id):
        """
        Check whether a vehicle is tied to an active, movement-tracked schedule activity.
        """
        from apps.assets.concurrency_service import AssetConcurrencyService

        return AssetConcurrencyService.vehicle_has_movement_activity(vehicle_id)

    @staticmethod
    def engaged_vehicle_ids():
        """
        Return the IDs of every vehicle currently tied up in an open transfer
        request or an open, movement-tracked schedule activity. Used to exclude
        engaged vehicles from selection dropdowns up front, rather than letting
        the user pick one and find out only at submission time.
        """
        from apps.assets.concurrency_service import AssetConcurrencyService

        return AssetConcurrencyService.engaged_vehicle_ids()

