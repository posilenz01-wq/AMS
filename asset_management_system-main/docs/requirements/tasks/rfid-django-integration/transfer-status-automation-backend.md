# Transfer Status Automation Backend Tasks

This document outlines the backend tasks required to implement the Transfer Status Automation feature for RFID-enabled transfers.

## Backend Tasks

### API Endpoints

1. Enhance `POST /api/rfid/scans/` endpoint:
   - Add logic to process asset/vehicle scans for transfer status updates
   - Return updated transfer status information in the response

2. Create `GET /api/assets/transfers/status-flow/` endpoint:
   - Return the configured status flow for asset transfers
   - Include information about which statuses can be triggered by RFID scans

3. Create `POST /api/assets/transfers/{id}/update-status/` endpoint:
   - Allow manual update of transfer status
   - Validate status transitions based on configured flow
   - Record user, timestamp, and reason for manual updates

4. Create `GET /api/assets/transfers/dashboard/` endpoint:
   - Return transfer requests with their current status
   - Include filtering options for status, date range, location, etc.
   - Include counts of transfers by status for dashboard widgets

### Database Changes

1. Update `AssetTransferRequest` model:
   - Add new status choices to `TransferStatus`:
     - `CHECKED_OUT` - Asset has been scanned by exit reader at source location
     - `CHECK_OUT_APPROVED` - Check-out has been approved
     - `CHECKED_IN` - Asset has been scanned by entry reader at destination location
   - Add fields to track RFID scan information:
     - `checkout_scan_id` - Reference to the scan record for check-out
     - `checkout_timestamp` - Timestamp of check-out scan
     - `checkout_reader_id` - Reader that performed the check-out scan
     - `checkout_approved_by` - User who approved the check-out
     - `checkout_approved_at` - Timestamp of check-out approval
     - `checkin_scan_id` - Reference to the scan record for check-in
     - `checkin_timestamp` - Timestamp of check-in scan
     - `checkin_reader_id` - Reader that performed the check-in scan
     - `checkin_approved_by` - User who approved the check-in
     - `checkin_approved_at` - Timestamp of check-in approval

2. Create `TransferStatusHistory` model:
   - Fields to track status changes:
     - `transfer_request` - ForeignKey to AssetTransferRequest
     - `previous_status` - Previous status
     - `new_status` - New status
     - `changed_by` - User who changed the status (null for RFID-triggered changes)
     - `changed_at` - Timestamp of status change
     - `reason` - Reason for status change
     - `scan_id` - Reference to the scan record (if status change was triggered by RFID scan)
     - `reader_id` - Reader that triggered the status change (if applicable)

### Business Logic

#### Create `TransferStatusAutomationService` class:

```python
class TransferStatusAutomationService:
    """
    Service for automating asset transfer status updates based on RFID scans.
    """
    
    @staticmethod
    def process_scan_for_transfer_status(scan_data, reader, user=None):
        """
        Process a scan for transfer status updates.
        
        Args:
            scan_data (dict): Scan data
            reader (Reader): Reader that performed the scan
            user (User, optional): User who initiated the scan (for manual scans)
            
        Returns:
            dict: Processing results
        """
        results = {
            'transfers_updated': [],
            'errors': []
        }
        
        # Process vehicle scans
        if scan_data.get('vehicle_id'):
            vehicle_result = TransferStatusAutomationService._process_vehicle_scan(
                scan_data.get('vehicle_id'),
                reader,
                user
            )
            if vehicle_result.get('transfer_updated'):
                results['transfers_updated'].append(vehicle_result)
            elif vehicle_result.get('error'):
                results['errors'].append(vehicle_result.get('error'))
        
        # Process asset scans
        if scan_data.get('asset_ids'):
            for asset_id in scan_data.get('asset_ids'):
                asset_result = TransferStatusAutomationService._process_asset_scan(
                    asset_id,
                    reader,
                    user
                )
                if asset_result.get('transfer_updated'):
                    results['transfers_updated'].append(asset_result)
                elif asset_result.get('error'):
                    results['errors'].append(asset_result.get('error'))
        
        return results
    
    @staticmethod
    def _process_vehicle_scan(vehicle_id, reader, user=None):
        """
        Process a vehicle scan for transfer status updates.
        
        Args:
            vehicle_id (str): Vehicle ID
            reader (Reader): Reader that performed the scan
            user (User, optional): User who initiated the scan (for manual scans)
            
        Returns:
            dict: Processing results
        """
        try:
            # Get the vehicle
            vehicle = Vehicle.objects.get(id=vehicle_id)
            
            # Find active transfer for this vehicle
            transfer = AssetTransferRequest.objects.filter(
                vehicle=vehicle,
                status__in=[
                    TransferStatus.APPROVED,
                    TransferStatus.CHECKED_OUT
                ],
                movement_tracking_enabled=True,
                tracking_type='VEHICLE'
            ).first()
            
            if not transfer:
                return {
                    'error': f"No active transfer found for vehicle {vehicle.name} ({vehicle.registration_number})"
                }
            
            # Process based on reader type and transfer status
            if reader.reader_type == 'EXIT' and transfer.status == TransferStatus.APPROVED:
                # Vehicle is leaving source location
                if reader.location != transfer.details.first().from_location:
                    return {
                        'error': f"Vehicle {vehicle.name} scanned at incorrect exit location"
                    }
                
                # Update transfer status
                previous_status = transfer.status
                transfer.status = TransferStatus.CHECKED_OUT
                transfer.checkout_scan_id = scan_data.get('scan_id')
                transfer.checkout_timestamp = timezone.now()
                transfer.checkout_reader_id = reader.id
                transfer.save(update_fields=[
                    'status', 'checkout_scan_id', 'checkout_timestamp', 'checkout_reader_id'
                ])
                
                # Create status history record
                TransferStatusHistory.objects.create(
                    transfer_request=transfer,
                    previous_status=previous_status,
                    new_status=transfer.status,
                    changed_at=timezone.now(),
                    scan_id=scan_data.get('scan_id'),
                    reader_id=reader.id
                )
                
                # Create notification
                from apps.notifications.services import NotificationService
                NotificationService.create_notification(
                    user=transfer.created_by,
                    title=f"Transfer {transfer.id} checked out",
                    message=f"Vehicle {vehicle.name} has been checked out for transfer {transfer.id}",
                    notification_type='transfer_status_update',
                    reference_object_id=str(transfer.id),
                    reference_object_type='asset_transfer'
                )
                
                return {
                    'transfer_updated': True,
                    'transfer_id': str(transfer.id),
                    'previous_status': previous_status,
                    'new_status': transfer.status,
                    'vehicle_id': str(vehicle.id),
                    'vehicle_name': vehicle.name
                }
                
            elif reader.reader_type == 'ENTRY' and transfer.status == TransferStatus.CHECKED_OUT:
                # Vehicle is arriving at destination location
                if reader.location != transfer.to_location:
                    return {
                        'error': f"Vehicle {vehicle.name} scanned at incorrect entry location"
                    }
                
                # Update transfer status
                previous_status = transfer.status
                transfer.status = TransferStatus.CHECKED_IN
                transfer.checkin_scan_id = scan_data.get('scan_id')
                transfer.checkin_timestamp = timezone.now()
                transfer.checkin_reader_id = reader.id
                transfer.save(update_fields=[
                    'status', 'checkin_scan_id', 'checkin_timestamp', 'checkin_reader_id'
                ])
                
                # Create status history record
                TransferStatusHistory.objects.create(
                    transfer_request=transfer,
                    previous_status=previous_status,
                    new_status=transfer.status,
                    changed_at=timezone.now(),
                    scan_id=scan_data.get('scan_id'),
                    reader_id=reader.id
                )
                
                # Create notification
                from apps.notifications.services import NotificationService
                NotificationService.create_notification(
                    user=transfer.created_by,
                    title=f"Transfer {transfer.id} checked in",
                    message=f"Vehicle {vehicle.name} has been checked in for transfer {transfer.id}",
                    notification_type='transfer_status_update',
                    reference_object_id=str(transfer.id),
                    reference_object_type='asset_transfer'
                )
                
                return {
                    'transfer_updated': True,
                    'transfer_id': str(transfer.id),
                    'previous_status': previous_status,
                    'new_status': transfer.status,
                    'vehicle_id': str(vehicle.id),
                    'vehicle_name': vehicle.name
                }
            
            return {
                'error': f"No status update needed for vehicle {vehicle.name} scan"
            }
            
        except Vehicle.DoesNotExist:
            return {
                'error': f"Vehicle not found with ID {vehicle_id}"
            }
        except Exception as e:
            return {
                'error': f"Error processing vehicle scan: {str(e)}"
            }
    
    @staticmethod
    def _process_asset_scan(asset_id, reader, user=None):
        """
        Process an asset scan for transfer status updates.
        
        Args:
            asset_id (str): Asset ID
            reader (Reader): Reader that performed the scan
            user (User, optional): User who initiated the scan (for manual scans)
            
        Returns:
            dict: Processing results
        """
        try:
            # Get the asset
            asset = Asset.objects.get(id=asset_id)
            
            # Find active transfer for this asset
            transfer_detail = AssetTransferRequestDetail.objects.filter(
                asset=asset,
                transfer_request__status__in=[
                    TransferStatus.APPROVED,
                    TransferStatus.CHECKED_OUT
                ]
            ).first()
            
            if not transfer_detail:
                return {
                    'error': f"No active transfer found for asset {asset.asset_name} ({asset.asset_tag})"
                }
            
            transfer = transfer_detail.transfer_request
            
            # Process based on reader type and transfer status
            if reader.reader_type == 'EXIT' and transfer.status == TransferStatus.APPROVED:
                # Asset is leaving source location
                if reader.location != transfer_detail.from_location:
                    return {
                        'error': f"Asset {asset.asset_name} scanned at incorrect exit location"
                    }
                
                # Update transfer status
                previous_status = transfer.status
                transfer.status = TransferStatus.CHECKED_OUT
                transfer.checkout_scan_id = scan_data.get('scan_id')
                transfer.checkout_timestamp = timezone.now()
                transfer.checkout_reader_id = reader.id
                transfer.save(update_fields=[
                    'status', 'checkout_scan_id', 'checkout_timestamp', 'checkout_reader_id'
                ])
                
                # Create status history record
                TransferStatusHistory.objects.create(
                    transfer_request=transfer,
                    previous_status=previous_status,
                    new_status=transfer.status,
                    changed_at=timezone.now(),
                    scan_id=scan_data.get('scan_id'),
                    reader_id=reader.id
                )
                
                # Create notification
                from apps.notifications.services import NotificationService
                NotificationService.create_notification(
                    user=transfer.created_by,
                    title=f"Transfer {transfer.id} checked out",
                    message=f"Asset {asset.asset_name} has been checked out for transfer {transfer.id}",
                    notification_type='transfer_status_update',
                    reference_object_id=str(transfer.id),
                    reference_object_type='asset_transfer'
                )
                
                return {
                    'transfer_updated': True,
                    'transfer_id': str(transfer.id),
                    'previous_status': previous_status,
                    'new_status': transfer.status,
                    'asset_id': str(asset.id),
                    'asset_name': asset.asset_name
                }
                
            elif reader.reader_type == 'ENTRY' and transfer.status == TransferStatus.CHECKED_OUT:
                # Asset is arriving at destination location
                if reader.location != transfer.to_location:
                    return {
                        'error': f"Asset {asset.asset_name} scanned at incorrect entry location"
                    }
                
                # Update transfer status
                previous_status = transfer.status
                transfer.status = TransferStatus.CHECKED_IN
                transfer.checkin_scan_id = scan_data.get('scan_id')
                transfer.checkin_timestamp = timezone.now()
                transfer.checkin_reader_id = reader.id
                transfer.save(update_fields=[
                    'status', 'checkin_scan_id', 'checkin_timestamp', 'checkin_reader_id'
                ])
                
                # Create status history record
                TransferStatusHistory.objects.create(
                    transfer_request=transfer,
                    previous_status=previous_status,
                    new_status=transfer.status,
                    changed_at=timezone.now(),
                    scan_id=scan_data.get('scan_id'),
                    reader_id=reader.id
                )
                
                # Create notification
                from apps.notifications.services import NotificationService
                NotificationService.create_notification(
                    user=transfer.created_by,
                    title=f"Transfer {transfer.id} checked in",
                    message=f"Asset {asset.asset_name} has been checked in for transfer {transfer.id}",
                    notification_type='transfer_status_update',
                    reference_object_id=str(transfer.id),
                    reference_object_type='asset_transfer'
                )
                
                return {
                    'transfer_updated': True,
                    'transfer_id': str(transfer.id),
                    'previous_status': previous_status,
                    'new_status': transfer.status,
                    'asset_id': str(asset.id),
                    'asset_name': asset.asset_name
                }
            
            return {
                'error': f"No status update needed for asset {asset.asset_name} scan"
            }
            
        except Asset.DoesNotExist:
            return {
                'error': f"Asset not found with ID {asset_id}"
            }
        except Exception as e:
            return {
                'error': f"Error processing asset scan: {str(e)}"
            }
    
    @staticmethod
    def update_transfer_status(transfer_id, new_status, user, reason=None):
        """
        Update a transfer status manually.
        
        Args:
            transfer_id (str): Transfer ID
            new_status (str): New status
            user (User): User updating the status
            reason (str, optional): Reason for status update
            
        Returns:
            dict: Update results
        """
        try:
            # Get the transfer
            transfer = AssetTransferRequest.objects.get(id=transfer_id)
            
            # Validate status transition
            valid_transitions = TransferStatusAutomationService.get_valid_status_transitions(transfer.status)
            if new_status not in valid_transitions:
                return {
                    'success': False,
                    'error': f"Invalid status transition from {transfer.status} to {new_status}"
                }
            
            # Update transfer status
            previous_status = transfer.status
            transfer.status = new_status
            
            # Update additional fields based on status
            if new_status == TransferStatus.CHECK_OUT_APPROVED:
                transfer.checkout_approved_by = user
                transfer.checkout_approved_at = timezone.now()
                transfer.save(update_fields=['status', 'checkout_approved_by', 'checkout_approved_at'])
            elif new_status == TransferStatus.COMPLETED:
                transfer.checkin_approved_by = user
                transfer.checkin_approved_at = timezone.now()
                transfer.completed_at = timezone.now()
                transfer.save(update_fields=['status', 'checkin_approved_by', 'checkin_approved_at', 'completed_at'])
            else:
                transfer.save(update_fields=['status'])
            
            # Create status history record
            TransferStatusHistory.objects.create(
                transfer_request=transfer,
                previous_status=previous_status,
                new_status=new_status,
                changed_by=user,
                changed_at=timezone.now(),
                reason=reason
            )
            
            # Create notification
            from apps.notifications.services import NotificationService
            NotificationService.create_notification(
                user=transfer.created_by,
                title=f"Transfer {transfer.id} status updated",
                message=f"Transfer {transfer.id} status updated from {previous_status} to {new_status}",
                notification_type='transfer_status_update',
                reference_object_id=str(transfer.id),
                reference_object_type='asset_transfer'
            )
            
            return {
                'success': True,
                'transfer_id': str(transfer.id),
                'previous_status': previous_status,
                'new_status': new_status
            }
            
        except AssetTransferRequest.DoesNotExist:
            return {
                'success': False,
                'error': f"Transfer not found with ID {transfer_id}"
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Error updating transfer status: {str(e)}"
            }
    
    @staticmethod
    def get_valid_status_transitions(current_status):
        """
        Get valid status transitions for a given status.
        
        Args:
            current_status (str): Current status
            
        Returns:
            list: List of valid status transitions
        """
        # Define status flow
        status_flow = {
            TransferStatus.DRAFT: [TransferStatus.PENDING, TransferStatus.CANCELLED],
            TransferStatus.PENDING: [TransferStatus.APPROVED, TransferStatus.REJECTED, TransferStatus.CANCELLED],
            TransferStatus.APPROVED: [TransferStatus.CHECKED_OUT, TransferStatus.CANCELLED],
            TransferStatus.CHECKED_OUT: [TransferStatus.CHECK_OUT_APPROVED, TransferStatus.CANCELLED],
            TransferStatus.CHECK_OUT_APPROVED: [TransferStatus.CHECKED_IN, TransferStatus.CANCELLED],
            TransferStatus.CHECKED_IN: [TransferStatus.COMPLETED, TransferStatus.CANCELLED],
            TransferStatus.COMPLETED: [],
            TransferStatus.REJECTED: [],
            TransferStatus.CANCELLED: []
        }
        
        return status_flow.get(current_status, [])
    
    @staticmethod
    def get_status_flow():
        """
        Get the complete status flow for asset transfers.
        
        Returns:
            dict: Status flow information
        """
        # Define status flow
        status_flow = {
            TransferStatus.DRAFT: {
                'next_statuses': [TransferStatus.PENDING, TransferStatus.CANCELLED],
                'rfid_triggered': False,
                'description': 'Transfer request created but not submitted'
            },
            TransferStatus.PENDING: {
                'next_statuses': [TransferStatus.APPROVED, TransferStatus.REJECTED, TransferStatus.CANCELLED],
                'rfid_triggered': False,
                'description': 'Transfer request submitted and awaiting approval'
            },
            TransferStatus.APPROVED: {
                'next_statuses': [TransferStatus.CHECKED_OUT, TransferStatus.CANCELLED],
                'rfid_triggered': True,
                'description': 'Transfer request approved and ready for check-out'
            },
            TransferStatus.CHECKED_OUT: {
                'next_statuses': [TransferStatus.CHECK_OUT_APPROVED, TransferStatus.CANCELLED],
                'rfid_triggered': True,
                'description': 'Asset/vehicle checked out from source location'
            },
            TransferStatus.CHECK_OUT_APPROVED: {
                'next_statuses': [TransferStatus.CHECKED_IN, TransferStatus.CANCELLED],
                'rfid_triggered': False,
                'description': 'Check-out approved by supervisor'
            },
            TransferStatus.CHECKED_IN: {
                'next_statuses': [TransferStatus.COMPLETED, TransferStatus.CANCELLED],
                'rfid_triggered': True,
                'description': 'Asset/vehicle checked in at destination location'
            },
            TransferStatus.COMPLETED: {
                'next_statuses': [],
                'rfid_triggered': False,
                'description': 'Transfer completed and finalized'
            },
            TransferStatus.REJECTED: {
                'next_statuses': [],
                'rfid_triggered': False,
                'description': 'Transfer request rejected'
            },
            TransferStatus.CANCELLED: {
                'next_statuses': [],
                'rfid_triggered': False,
                'description': 'Transfer request cancelled'
            }
        }
        
        return status_flow
```

#### Update `VehicleScanService` class:

```python
@staticmethod
def process_fixed_reader_scan(reader_id, epc_ids, scan_timestamp=None):
    """
    Process a fixed reader scan of multiple EPC IDs.
    
    Args:
        reader_id (UUID): Reader ID
        epc_ids (list): List of EPC IDs
        scan_timestamp (datetime, optional): Scan timestamp
        
    Returns:
        dict: Scan results
    """
    # Check if reader exists and is a fixed type
    try:
        reader = Reader.objects.get(id=reader_id)
    except Reader.DoesNotExist:
        raise ValidationError("Reader not found")
    
    if reader.reader_type not in ['ENTRY', 'EXIT', 'OTHER']:
        raise ValidationError("Reader is not a fixed type")
    
    # Use provided timestamp or current time
    timestamp = scan_timestamp or timezone.now()
    
    # Process each EPC ID
    scanned_vehicles = []
    scanned_assets = []
    unrecognized_epc_ids = []
    transfer_updates = []
    
    for epc_id in epc_ids:
        # Check if EPC ID belongs to a vehicle
        try:
            vehicle = Vehicle.objects.get(epc_id=epc_id)
            scan_result = VehicleScanService._process_vehicle_scan(vehicle, reader, timestamp)
            scanned_vehicles.append(scan_result)
            
            # Process for transfer status updates
            if reader.reader_type in ['ENTRY', 'EXIT']:
                transfer_result = TransferStatusAutomationService.process_scan_for_transfer_status(
                    {'vehicle_id': str(vehicle.id), 'scan_id': scan_result.get('scan_id')},
                    reader
                )
                if transfer_result.get('transfers_updated'):
                    transfer_updates.extend(transfer_result.get('transfers_updated'))
            
            continue
        except Vehicle.DoesNotExist:
            pass
        
        # Check if EPC ID belongs to an asset
        try:
            from apps.assets.models import Asset
            asset = Asset.objects.get(epc_id=epc_id)
            scan_result = VehicleScanService._process_asset_scan(asset, reader, timestamp)
            scanned_assets.append(scan_result)
            
            # Process for transfer status updates
            if reader.reader_type in ['ENTRY', 'EXIT']:
                transfer_result = TransferStatusAutomationService.process_scan_for_transfer_status(
                    {'asset_ids': [str(asset.id)], 'scan_id': scan_result.get('scan_id')},
                    reader
                )
                if transfer_result.get('transfers_updated'):
                    transfer_updates.extend(transfer_result.get('transfers_updated'))
            
            continue
        except Asset.DoesNotExist:
            pass
        
        # If EPC ID is not recognized
        unrecognized_epc_ids.append(epc_id)
    
    return {
        'scanned_vehicles': scanned_vehicles,
        'scanned_assets': scanned_assets,
        'unrecognized_epc_ids': unrecognized_epc_ids,
        'transfer_updates': transfer_updates
    }
```

### Dependencies & Assumptions

#### Prerequisites
- Asset Transfer functionality must be implemented
- RFID Reader infrastructure must be implemented
- Movement Tracking Configuration must be implemented
- Notification system must be implemented

#### Cross-team Needs
- Frontend team needs to implement UI for displaying transfer status updates
- Frontend team needs to implement dashboard view for transfers with current status
- Frontend team needs to implement UI for manual status updates