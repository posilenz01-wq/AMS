# Transfer Request Validation Backend Tasks

This document outlines the backend tasks required to implement the Transfer Request Validation feature for RFID-enabled transfers (US-RFID-DJANGO-22).

## Backend Tasks

### API Endpoints

1. Enhance `POST /api/assets/transfers/` endpoint:
   - Add validation logic to check if an asset is already part of an open transfer request
   - Add validation logic to check if an asset has an open disposal request
   - Add validation logic to check if an asset is part of a scheduled activity involving movement
   - Add validation logic for vehicle tracking (if enabled)
   - Return appropriate error messages when validation fails

2. Create `GET /api/assets/transfers/validate-assets/` endpoint:
   - Accept a list of asset IDs in the request
   - Validate if the assets can be transferred
   - Return validation results for each asset

3. Create `GET /api/assets/transfers/validate-vehicle/` endpoint:
   - Accept a vehicle ID in the request
   - Validate if the vehicle can be used for transfer
   - Return validation results for the vehicle

### Database Changes

1. Update `AssetTransferRequest` model:
   - Add a `validation_errors` JSONField to store validation errors
   - Add a `validation_status` field to track validation status

2. Create `TransferValidationLog` model:
   - Fields for tracking validation attempts
   - Fields for storing validation results
   - Fields for audit purposes (timestamp, user, etc.)

### Business Logic

#### Create `TransferValidationService` class:

```python
class TransferValidationService:
    """
    Service for validating asset transfer requests.
    """
    
    @staticmethod
    def validate_assets_for_transfer(asset_ids, user):
        """
        Validate if assets can be transferred.
        
        Args:
            asset_ids (list): List of asset IDs
            user (User): Current user
            
        Returns:
            dict: Validation results for each asset
        """
        results = {}
        
        for asset_id in asset_ids:
            # Check if asset exists
            try:
                asset = Asset.objects.get(id=asset_id)
            except Asset.DoesNotExist:
                results[asset_id] = {
                    'valid': False,
                    'errors': ['Asset not found']
                }
                continue
            
            # Initialize errors list
            errors = []
            
            # Check if asset is already part of an open transfer request
            if AssetTransferRequestDetail.objects.filter(
                asset=asset,
                transfer_request__status__in=[
                    TransferStatus.DRAFT,
                    TransferStatus.PENDING,
                    TransferStatus.APPROVED
                ]
            ).exists():
                errors.append('Asset is already part of an open transfer request')
            
            # Check if asset has an open disposal request
            if AssetDisposalRequestDetail.objects.filter(
                asset=asset,
                asset_disposal_request__status__in=[
                    'draft',
                    'pending',
                    'approved'
                ]
            ).exists():
                errors.append('Asset has an open disposal request')
            
            # Check if asset is part of a scheduled activity
            if ScheduledActivity.objects.filter(
                assets=asset,
                status__in=['scheduled', 'in_progress'],
                involves_movement=True
            ).exists():
                errors.append('Asset is part of a scheduled activity involving movement')
            
            # Store results
            results[asset_id] = {
                'valid': len(errors) == 0,
                'errors': errors
            }
        
        return results
    
    @staticmethod
    def validate_vehicle_for_transfer(vehicle_id, user):
        """
        Validate if a vehicle can be used for transfer.
        
        Args:
            vehicle_id (UUID): Vehicle ID
            user (User): Current user
            
        Returns:
            dict: Validation results for the vehicle
        """
        # Check if vehicle exists
        try:
            vehicle = Vehicle.objects.get(id=vehicle_id)
        except Vehicle.DoesNotExist:
            return {
                'valid': False,
                'errors': ['Vehicle not found']
            }
        
        # Initialize errors list
        errors = []
        
        # Check if vehicle is already associated with another open transfer request
        if AssetTransferRequest.objects.filter(
            vehicle=vehicle,
            status__in=[
                TransferStatus.DRAFT,
                TransferStatus.PENDING,
                TransferStatus.APPROVED
            ],
            movement_tracking_enabled=True,
            tracking_type='VEHICLE'
        ).exists():
            errors.append('Vehicle is already associated with another open transfer request')
        
        # Check if vehicle is associated with any open activities
        if ScheduledActivity.objects.filter(
            vehicles=vehicle,
            status__in=['scheduled', 'in_progress']
        ).exists():
            errors.append('Vehicle is associated with an open activity')
        
        # Check if vehicle has a valid RFID tag registered
        if not vehicle.epc_id:
            errors.append('Vehicle does not have a valid RFID tag registered')
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    @staticmethod
    def validate_transfer_request(transfer_request, user):
        """
        Validate a transfer request.
        
        Args:
            transfer_request (AssetTransferRequest): Transfer request
            user (User): Current user
            
        Returns:
            dict: Validation results
        """
        # Initialize errors list
        errors = []
        
        # Validate assets
        asset_ids = [str(item.asset.id) for item in transfer_request.details.all()]
        asset_validation = TransferValidationService.validate_assets_for_transfer(asset_ids, user)
        
        # Check if any assets failed validation
        for asset_id, result in asset_validation.items():
            if not result['valid']:
                asset = Asset.objects.get(id=asset_id)
                errors.append(f"Asset {asset.asset_name} ({asset.asset_tag}): {', '.join(result['errors'])}")
        
        # Validate vehicle if movement tracking is enabled
        if transfer_request.movement_tracking_enabled and transfer_request.tracking_type == 'VEHICLE':
            if not transfer_request.vehicle:
                errors.append('Vehicle is required for vehicle tracking')
            else:
                vehicle_validation = TransferValidationService.validate_vehicle_for_transfer(
                    str(transfer_request.vehicle.id),
                    user
                )
                if not vehicle_validation['valid']:
                    errors.append(f"Vehicle: {', '.join(vehicle_validation['errors'])}")
        
        # Store validation results
        transfer_request.validation_errors = errors
        transfer_request.validation_status = 'valid' if len(errors) == 0 else 'invalid'
        transfer_request.save(update_fields=['validation_errors', 'validation_status'])
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
```

#### Update `AssetTransferService` class:

```python
def create_transfer_request(cls, data, user):
    """
    Create a new asset transfer request.
    
    Args:
        data: Dictionary containing transfer request data
        user: The user creating the transfer request
        
    Returns:
        AssetTransferRequest: The created transfer request
    """
    try:
        with transaction.atomic():
            # Create the transfer request
            transfer_request = AssetTransferRequest.objects.create(
                reason=data.get('reason'),
                to_location=data.get('to_location'),
                target_custodian=data.get('target_custodian'),
                target_department=data.get('target_department'),
                transfer_cost=data.get('transfer_cost'),
                status=TransferStatus.DRAFT,
                comments=data.get('comments', ''),
                created_by=user,
                company=user.company,
                movement_tracking_enabled=data.get('movement_tracking_enabled', False),
                tracking_type=data.get('tracking_type'),
                vehicle=data.get('vehicle')
            )
            
            # Add assets to the transfer request
            assets = data.get('assets', [])
            for asset_id in assets:
                try:
                    asset = Asset.objects.get(id=asset_id)
                    AssetTransferRequestDetail.objects.create(
                        transfer_request=transfer_request,
                        asset=asset,
                        from_location=asset.location,
                        current_custodian=asset.assigned_to,
                        current_department=asset.department
                    )
                except Asset.DoesNotExist:
                    logger.warning(f"Asset not found: {asset_id}")
            
            # Validate the transfer request
            validation_result = TransferValidationService.validate_transfer_request(transfer_request, user)
            
            # Log validation attempt
            TransferValidationLog.objects.create(
                transfer_request=transfer_request,
                user=user,
                validation_status=transfer_request.validation_status,
                validation_errors=transfer_request.validation_errors
            )
            
            logger.info(f"Transfer request created: {transfer_request.id} by {user}")
            return transfer_request, validation_result
            
    except Exception as e:
        logger.error(f"Error creating transfer request: {str(e)}")
        raise ValidationError(_(f"Error creating transfer request: {str(e)}"))
```

### Dependencies & Assumptions

#### Prerequisites
- Asset Transfer functionality must be implemented
- Vehicle Master must be implemented
- Schedule and Activity management must be implemented
- RFID integration with asset transfers must be implemented

#### Cross-team Needs
- Frontend team needs to implement UI for displaying validation errors
- Frontend team needs to implement UI for validating assets and vehicles before creating a transfer request