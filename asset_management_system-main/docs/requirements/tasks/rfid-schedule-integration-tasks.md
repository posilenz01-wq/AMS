# RFID Schedule Integration Tasks

## Overview

These tasks are for implementing the integration between scheduled maintenance activities and RFID movement tracking as described in user story US-RFID-DJANGO-24. The integration will allow asset movements for maintenance purposes to be automatically tracked using the existing RFID infrastructure.

## Backend Tasks

### 1. Update Schedule Model

- Add `movement_tracking_required` boolean field to the `Schedule` model
- Add `tracking_type` choice field with options 'VEHICLE' and 'ASSET' to the `Schedule` model
- Create a migration for these changes

```python
# Field definitions
movement_tracking_required = models.BooleanField(
    _("Movement Tracking Required"),
    default=False,
    help_text=_("Indicates if asset movements should be tracked for this schedule")
)

TRACKING_TYPE_CHOICES = [
    ('VEHICLE', _('Vehicle Tracking')),
    ('ASSET', _('Asset Tracking')),
]

tracking_type = models.CharField(
    _("Tracking Type"),
    max_length=10,
    choices=TRACKING_TYPE_CHOICES,
    null=True,
    blank=True,
    help_text=_("Type of tracking to use when movement tracking is enabled")
)
```

### 2. Update Activity Model

- Add `movement_tracking_required` boolean field to the `Activity` model
- Add `tracking_type` choice field with options 'VEHICLE' and 'ASSET' to the `Activity` model
- Add `vehicle` foreign key field to the `Activity` model (for vehicle tracking)
- Create a migration for these changes

```python
# Field definitions
movement_tracking_required = models.BooleanField(
    _("Movement Tracking Required"),
    default=False,
    help_text=_("Indicates if asset movements should be tracked for this activity")
)

TRACKING_TYPE_CHOICES = [
    ('VEHICLE', _('Vehicle Tracking')),
    ('ASSET', _('Asset Tracking')),
]

tracking_type = models.CharField(
    _("Tracking Type"),
    max_length=10,
    choices=TRACKING_TYPE_CHOICES,
    null=True,
    blank=True,
    help_text=_("Type of tracking to use when movement tracking is enabled")
)

vehicle = models.ForeignKey(
    "rfid.Vehicle",
    on_delete=models.SET_NULL,
    related_name="activities",
    verbose_name=_("Vehicle"),
    null=True,
    blank=True
)
```

### 3. Update ActivityService

- Modify `generate_activity_for_schedule` method to copy movement tracking settings from schedule to activity
- Modify `create_one_off_activity` method to handle movement tracking settings

```python
# In generate_activity_for_schedule method
activity = Activity.objects.create(
    # Existing fields...
    movement_tracking_required=schedule.movement_tracking_required,
    tracking_type=schedule.tracking_type,
    # Other fields...
)

# In create_one_off_activity method
activity = Activity.objects.create(
    schedule=None,
    is_one_off=True,
    # Existing fields...
    movement_tracking_required=validated_data.get('movement_tracking_required', False),
    tracking_type=validated_data.get('tracking_type'),
    vehicle=vehicle if validated_data.get('tracking_type') == 'VEHICLE' else None,
    # Other fields...
)
```

### 4. Create RFID Movement Validation Service

- Create a new service class `RFIDMovementValidationService` in `apps/rfid/services.py`
- Implement method to validate if assets are available for movement tracking (not in open transfer requests)
- Implement method to check if a vehicle is available for movement tracking

```python
class RFIDMovementValidationService:
    """
    Service for validating RFID movement tracking for schedules and activities.
    """
    
    @staticmethod
    def validate_assets_for_movement_tracking(assets):
        """
        Validate that assets are not already part of open transfer requests.
        
        Args:
            assets: List of assets to validate
            
        Returns:
            tuple: (is_valid, error_message)
        """
        from apps.assets.transfers.models import AssetTransferRequest, TransferStatus
        
        # Check if any assets are in open transfer requests
        open_statuses = [
            TransferStatus.PENDING,
            TransferStatus.APPROVED,
            TransferStatus.CHECKED_OUT,
            TransferStatus.CHECK_OUT_APPROVED
        ]
        
        for asset in assets:
            if asset.transfer_request_details.filter(
                transfer_request__status__in=open_statuses
            ).exists():
                return False, f"Asset {asset.asset_name} is already part of an open transfer request"
        
        return True, None
    
    @staticmethod
    def validate_vehicle_for_movement_tracking(vehicle):
        """
        Validate that a vehicle is not already part of open transfer requests.
        
        Args:
            vehicle: Vehicle to validate
            
        Returns:
            tuple: (is_valid, error_message)
        """
        from apps.assets.transfers.models import AssetTransferRequest, TransferStatus
        
        # Check if vehicle is in open transfer requests
        open_statuses = [
            TransferStatus.PENDING,
            TransferStatus.APPROVED,
            TransferStatus.CHECKED_OUT,
            TransferStatus.CHECK_OUT_APPROVED
        ]
        
        if AssetTransferRequest.objects.filter(
            vehicle=vehicle,
            status__in=open_statuses
        ).exists():
            return False, f"Vehicle {vehicle.name} is already part of an open transfer request"
        
        return True, None
```

### 5. Create Activity Movement Tracking Service

- Create a new service class `ActivityMovementTrackingService` in `apps/rfid/services.py`
- Implement methods to handle RFID scan events for activities
- Implement methods to update activity status based on scan events

```python
class ActivityMovementTrackingService:
    """
    Service for tracking asset movements related to scheduled activities.
    """
    
    @staticmethod
    @transaction.atomic
    def record_activity_asset_movement(asset, reader, activity, timestamp=None, details=None):
        """
        Record an asset movement for an activity.
        
        Args:
            asset: The asset that moved
            reader: The reader that detected the movement
            activity: The associated activity
            timestamp: The timestamp of the movement (defaults to now)
            details: Additional details (optional)
            
        Returns:
            AssetMovement: The created movement record
        """
        if timestamp is None:
            timestamp = timezone.now()
        
        # Determine movement type based on reader type
        movement_type = 'PRESENCE'
        if reader.reader_type == 'ENTRY':
            movement_type = 'ENTRY'
        elif reader.reader_type == 'EXIT':
            movement_type = 'EXIT'
        
        # Create movement record
        movement = AssetMovement.objects.create(
            asset=asset,
            reader=reader,
            location=reader.location,
            timestamp=timestamp,
            movement_type=movement_type,
            activity=activity,
            is_authorized=True,  # Activity movements are authorized
            details=details
        )
        
        # Update activity status based on movement
        ActivityMovementTrackingService._update_activity_status(activity, movement)
        
        logger.info(
            f"Activity asset movement recorded: {asset.asset_name} - {movement_type} at {reader.name} - {timestamp}"
        )
        
        return movement
    
    @staticmethod
    @transaction.atomic
    def record_activity_vehicle_movement(vehicle, reader, activity, timestamp=None, details=None):
        """
        Record a vehicle movement for an activity.
        
        Args:
            vehicle: The vehicle that moved
            reader: The reader that detected the movement
            activity: The associated activity
            timestamp: The timestamp of the movement (defaults to now)
            details: Additional details (optional)
            
        Returns:
            dict: Dictionary with vehicle and asset movements
        """
        if timestamp is None:
            timestamp = timezone.now()
        
        # Record vehicle movement
        movement_type = 'PRESENCE'
        if reader.reader_type == 'ENTRY':
            movement_type = 'ENTRY'
        elif reader.reader_type == 'EXIT':
            movement_type = 'EXIT'
        
        # Create vehicle movement record
        vehicle_movement = VehicleMovement.objects.create(
            vehicle=vehicle,
            reader=reader,
            location=reader.location,
            timestamp=timestamp,
            movement_type=movement_type,
            is_authorized=True,
            details=details
        )
        
        # Record movements for the activity asset
        asset_movements = []
        if activity.asset:
            asset_movement = ActivityMovementTrackingService.record_activity_asset_movement(
                asset=activity.asset,
                reader=reader,
                activity=activity,
                timestamp=timestamp,
                details=details
            )
            asset_movements.append(asset_movement)
        
        # Update activity status based on movement
        ActivityMovementTrackingService._update_activity_status(activity, vehicle_movement)
        
        return {
            'vehicle_movement': vehicle_movement,
            'asset_movements': asset_movements
        }
    
    @staticmethod
    def _update_activity_status(activity, movement):
        """
        Update activity status based on movement.
        
        Args:
            activity: The activity to update
            movement: The movement record
        """
        # Only update if activity is in a state that can be affected by movement
        if activity.status not in ['PENDING', 'IN_PROGRESS']:
            return
        
        # Handle EXIT movement (check-out)
        if movement.movement_type == 'EXIT':
            # If activity is pending, mark it as in progress
            if activity.status == 'PENDING':
                activity.status = 'IN_PROGRESS'
                activity.start_date = movement.timestamp
                activity.save(update_fields=['status', 'start_date'])
                
                # Create status history record
                from apps.schedule.models import ActivityStatusHistory
                ActivityStatusHistory.objects.create(
                    activity=activity,
                    status='IN_PROGRESS',
                    comments="Automatically updated by RFID movement tracking (asset check-out)"
                )
        
        # Handle ENTRY movement (check-in)
        elif movement.movement_type == 'ENTRY':
            # Check if all assets have been checked back in
            # For vehicle tracking, we just need the vehicle to be checked in
            if activity.tracking_type == 'VEHICLE':
                # Activity can be completed if the vehicle is checked in
                pass
            else:
                # For asset tracking, we need to check if all assets are checked in
                # This is a simplified implementation - in a real system, you would need to
                # track which assets have been checked out and which have been checked in
                pass
```

### 6. Update MovementRecordingService

- Modify `process_scan_for_movements` method to check for activities associated with scanned assets/vehicles
- Implement logic to associate scan events with activities
- Ensure both scheduled and one-off activities are handled

```python
# In process_scan_for_movements method
# After checking for transfers, check for activities
if scan_data.get('vehicle_id'):
    try:
        vehicle = Vehicle.objects.get(id=scan_data.get('vehicle_id'))
        
        # Check for active activities using this vehicle (both scheduled and one-off)
        activity = Activity.objects.filter(
            vehicle=vehicle,
            status__in=['PENDING', 'IN_PROGRESS'],
            movement_tracking_required=True,
            tracking_type='VEHICLE'
        ).first()
        
        if activity:
            # Record movements for activity
            movement_results = ActivityMovementTrackingService.record_activity_vehicle_movement(
                vehicle=vehicle,
                reader=reader,
                activity=activity,
                timestamp=timestamp,
                details={'scan_id': scan_data.get('scan_id')}
            )
            
            # Add to results
            results['movements_recorded'].append({
                'activity_id': str(activity.id),
                'vehicle_movement': {
                    'id': str(movement_results['vehicle_movement'].id),
                    'vehicle_id': str(vehicle.id),
                    'vehicle_name': vehicle.name,
                    'movement_type': movement_results['vehicle_movement'].movement_type
                },
                'asset_movements': [
                    {
                        'id': str(am.id),
                        'asset_id': str(am.asset.id),
                        'asset_name': am.asset.asset_name,
                        'movement_type': am.movement_type
                    }
                    for am in movement_results['asset_movements']
                ]
            })
            
    except Vehicle.DoesNotExist:
        results['errors'].append(f"Vehicle not found with ID {scan_data.get('vehicle_id')}")
    except Exception as e:
        logger.error(f"Error recording activity vehicle movement: {str(e)}")
        results['errors'].append(f"Error recording activity vehicle movement: {str(e)}")

# For asset scans, also check for activities
if scan_data.get('asset_ids'):
    for asset_id in scan_data.get('asset_ids'):
        try:
            from apps.assets.models import Asset
            asset = Asset.objects.get(id=asset_id)
            
            # Check for active activities using this asset
            activity = Activity.objects.filter(
                asset=asset,
                status__in=['PENDING', 'IN_PROGRESS'],
                movement_tracking_required=True,
                tracking_type='ASSET'
            ).first()
            
            if activity:
                # Record movement for activity
                movement = ActivityMovementTrackingService.record_activity_asset_movement(
                    asset=asset,
                    reader=reader,
                    activity=activity,
                    timestamp=timestamp,
                    details={'scan_id': scan_data.get('scan_id')}
                )
                
                # Add to results
                results['movements_recorded'].append({
                    'activity_id': str(activity.id),
                    'asset_movement': {
                        'id': str(movement.id),
                        'asset_id': str(asset.id),
                        'asset_name': asset.asset_name,
                        'movement_type': movement.movement_type
                    }
                })
                
        except Exception as e:
            logger.error(f"Error recording activity asset movement: {str(e)}")
            results['errors'].append(f"Error recording activity asset movement for asset {asset_id}: {str(e)}")
```

### 7. Create Activity Movement API Endpoints

- Create API endpoints to view asset movements related to activities
- Implement filtering by activity, asset, and date range

```python
# In apps/rfid/views.py
class ActivityMovementViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint for viewing asset movements related to activities.
    """
    serializer_class = AssetMovementSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = AssetMovement.objects.filter(
            activity__isnull=False
        ).select_related(
            'asset', 'reader', 'location', 'activity'
        )
        
        # Filter by activity
        activity_id = self.request.query_params.get('activity_id')
        if activity_id:
            queryset = queryset.filter(activity_id=activity_id)
        
        # Filter by asset
        asset_id = self.request.query_params.get('asset_id')
        if asset_id:
            queryset = queryset.filter(asset_id=asset_id)
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        if start_date and end_date:
            queryset = queryset.filter(timestamp__range=[start_date, end_date])
        
        return queryset
```

### 8. Update Schedule and Activity Serializers

- Update `ScheduleSerializer` to include movement tracking fields
- Update `ActivitySerializer` to include movement tracking fields and vehicle
- Add validation for movement tracking settings
- Create a dedicated `OneOffActivitySerializer` with movement tracking fields

```python
# In ScheduleCreateSerializer and ScheduleUpdateSerializer
def validate(self, data):
    # Existing validation...
    
    # Validate movement tracking settings
    if data.get('movement_tracking_required'):
        if not data.get('tracking_type'):
            raise serializers.ValidationError({
                'tracking_type': _("Tracking type is required when movement tracking is enabled")
            })
        
        # If asset tracking, validate asset
        if data.get('tracking_type') == 'ASSET':
            if not data.get('asset'):
                raise serializers.ValidationError({
                    'asset': _("Asset is required for asset tracking")
                })
            
            # Validate asset is not in open transfer requests
            from apps.rfid.services import RFIDMovementValidationService
            is_valid, error_message = RFIDMovementValidationService.validate_assets_for_movement_tracking([data.get('asset')])
            if not is_valid:
                raise serializers.ValidationError({
                    'asset': error_message
                })
    
    return data

# In OneOffActivitySerializer
class OneOffActivitySerializer(serializers.Serializer):
    # Existing fields...
    movement_tracking_required = serializers.BooleanField(default=False)
    tracking_type = serializers.ChoiceField(
        choices=['ASSET', 'VEHICLE'],
        required=False,
        allow_null=True
    )
    vehicle_id = serializers.UUIDField(required=False, allow_null=True)
    
    def validate(self, data):
        # Existing validation...
        
        # Validate movement tracking settings
        if data.get('movement_tracking_required'):
            if not data.get('tracking_type'):
                raise serializers.ValidationError({
                    'tracking_type': _("Tracking type is required when movement tracking is enabled")
                })
            
            # If vehicle tracking, validate vehicle
            if data.get('tracking_type') == 'VEHICLE':
                if not data.get('vehicle_id'):
                    raise serializers.ValidationError({
                        'vehicle_id': _("Vehicle is required for vehicle tracking")
                    })
                
                # Validate vehicle is not in open transfer requests
                try:
                    from apps.rfid.models import Vehicle
                    vehicle = Vehicle.objects.get(id=data.get('vehicle_id'))
                    
                    from apps.rfid.services import RFIDMovementValidationService
                    is_valid, error_message = RFIDMovementValidationService.validate_vehicle_for_movement_tracking(vehicle)
                    if not is_valid:
                        raise serializers.ValidationError({
                            'vehicle_id': error_message
                        })
                except Vehicle.DoesNotExist:
                    raise serializers.ValidationError({
                        'vehicle_id': _("Vehicle not found")
                    })
            
            # If asset tracking, validate assets
            elif data.get('tracking_type') == 'ASSET':
                if not data.get('asset_ids') or len(data.get('asset_ids')) == 0:
                    raise serializers.ValidationError({
                        'asset_ids': _("At least one asset is required for asset tracking")
                    })
                
                # Validate assets are not in open transfer requests
                try:
                    from apps.assets.models import Asset
                    assets = Asset.objects.filter(id__in=data.get('asset_ids'))
                    
                    from apps.rfid.services import RFIDMovementValidationService
                    is_valid, error_message = RFIDMovementValidationService.validate_assets_for_movement_tracking(assets)
                    if not is_valid:
                        raise serializers.ValidationError({
                            'asset_ids': error_message
                        })
                except Exception as e:
                    raise serializers.ValidationError({
                        'asset_ids': str(e)
                    })
        
        return data
```

### 9. Update Activity Status Update Logic

- Modify activity completion logic to check if all assets have been checked back in
- Implement force completion option for activities with missing assets

```python
# In ActivityViewSet.update_status method
def update_status(self, request, pk=None):
    activity = self.get_object()
    serializer = ActivityStatusUpdateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    new_status = serializer.validated_data['status']
    force_complete = serializer.validated_data.get('force_complete', False)
    
    # If completing an activity with movement tracking, check if all assets are checked in
    if new_status == 'COMPLETED' and activity.movement_tracking_required and not force_complete:
        # Check if all assets have been checked back in
        if activity.tracking_type == 'VEHICLE':
            # For vehicle tracking, check if vehicle has been checked in
            latest_movement = VehicleMovement.objects.filter(
                vehicle=activity.vehicle,
                activity=activity
            ).order_by('-timestamp').first()
            
            if not latest_movement or latest_movement.movement_type != 'ENTRY':
                return Response(
                    {"detail": "Cannot complete activity until vehicle has been checked back in. Use force_complete=true to override."},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            # For asset tracking, check if asset has been checked in
            latest_movement = AssetMovement.objects.filter(
                asset=activity.asset,
                activity=activity
            ).order_by('-timestamp').first()
            
            if not latest_movement or latest_movement.movement_type != 'ENTRY':
                return Response(
                    {"detail": "Cannot complete activity until asset has been checked back in. Use force_complete=true to override."},
                    status=status.HTTP_400_BAD_REQUEST
                )
    
    # Proceed with status update
    # Existing status update logic...
```

## Frontend Tasks

### 1. Update Schedule and One-Off Activity Form Components

- Add "Asset Movement Tracking Required" checkbox to both schedule and one-off activity forms
- Add conditional tracking type radio buttons (Vehicle/Asset)
- Add validation for tracking type selection
- Add validation for asset/vehicle selection based on tracking type

```javascript
// UI components needed for both Schedule and One-Off Activity forms
<FormControlLabel
  control={<Checkbox />}
  label="Asset Movement Tracking Required"
  checked={formData.movementTrackingRequired}
  onChange={handleMovementTrackingChange}
/>

{formData.movementTrackingRequired && (
  <FormControl component="fieldset">
    <FormLabel component="legend">Tracking Type</FormLabel>
    <RadioGroup
      value={formData.trackingType}
      onChange={handleTrackingTypeChange}
    >
      <FormControlLabel value="ASSET" control={<Radio />} label="Asset Tracking" />
      <FormControlLabel value="VEHICLE" control={<Radio />} label="Vehicle Tracking" />
    </RadioGroup>
  </FormControl>
)}

// If Vehicle tracking is selected, show vehicle selector
{formData.movementTrackingRequired && formData.trackingType === 'VEHICLE' && (
  <VehicleSelector
    value={formData.vehicleId}
    onChange={handleVehicleChange}
    error={errors.vehicleId}
  />
)}

// For One-Off Activity form, add validation
const validateForm = () => {
  const errors = {};
  
  // Existing validation...
  
  // Movement tracking validation
  if (formData.movementTrackingRequired) {
    if (!formData.trackingType) {
      errors.trackingType = 'Tracking type is required when movement tracking is enabled';
    }
    
    if (formData.trackingType === 'VEHICLE' && !formData.vehicleId) {
      errors.vehicleId = 'Vehicle is required for vehicle tracking';
    }
    
    if (formData.trackingType === 'ASSET' && (!formData.assetIds || formData.assetIds.length === 0)) {
      errors.assetIds = 'At least one asset is required for asset tracking';
    }
  }
  
  return errors;
};
```

### 2. Update Activity Detail View

- Add movement tracking information to activity detail view
- Display asset/vehicle movement history
- Add UI for force completion of activities with missing check-ins

```javascript
// Movement tracking section in activity detail
<Card>
  <CardHeader title="Movement Tracking" />
  <CardContent>
    {activity.movementTrackingRequired ? (
      <>
        <Typography variant="body1">
          Tracking Type: {activity.trackingType === 'VEHICLE' ? 'Vehicle Tracking' : 'Asset Tracking'}
        </Typography>
        
        {activity.trackingType === 'VEHICLE' && (
          <Typography variant="body1">
            Vehicle: {activity.vehicle?.name || 'None'}
          </Typography>
        )}
        
        <Typography variant="h6" sx={{ mt: 2 }}>Movement History</Typography>
        <MovementHistoryTable movements={movements} />
        
        {/* Force complete button for activities with missing check-ins */}
        {activity.status !== 'COMPLETED' && !allAssetsCheckedIn && (
          <Button
            variant="contained"
            color="warning"
            onClick={handleForceComplete}
            sx={{ mt: 2 }}
          >
            Force Complete Activity
          </Button>
        )}
      </>
    ) : (
      <Typography variant="body1">Movement tracking not enabled for this activity.</Typography>
    )}
  </CardContent>
</Card>
```

### 3. Create Movement History Component

- Create a reusable component to display movement history
- Include filtering options for date range and movement type
- Display movement details including timestamp, reader, location, and movement type

```javascript
// MovementHistoryTable component
function MovementHistoryTable({ movements }) {
  return (
    <TableContainer component={Paper}>
      <Table>
        <TableHead>
          <TableRow>
            <TableCell>Asset/Vehicle</TableCell>
            <TableCell>Movement Type</TableCell>
            <TableCell>Reader</TableCell>
            <TableCell>Location</TableCell>
            <TableCell>Timestamp</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {movements.map((movement) => (
            <TableRow key={movement.id}>
              <TableCell>{movement.assetName || movement.vehicleName}</TableCell>
              <TableCell>
                {movement.movementType === 'ENTRY' ? (
                  <Chip label="Check In" color="success" />
                ) : movement.movementType === 'EXIT' ? (
                  <Chip label="Check Out" color="primary" />
                ) : (
                  <Chip label="Presence" color="default" />
                )}
              </TableCell>
              <TableCell>{movement.readerName}</TableCell>
              <TableCell>{movement.locationName}</TableCell>
              <TableCell>{formatDateTime(movement.timestamp)}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}
```

### 4. Update Activity List View

- Add movement tracking status indicators to activity list
- Display check-out/check-in status for activities with movement tracking

```javascript
// In activity list row
<TableCell>
  {activity.movementTrackingRequired && (
    <>
      {activity.lastMovementType === 'EXIT' ? (
        <Tooltip title="Asset checked out">
          <Chip icon={<ExitToAppIcon />} label="Checked Out" color="primary" size="small" />
        </Tooltip>
      ) : activity.lastMovementType === 'ENTRY' ? (
        <Tooltip title="Asset checked in">
          <Chip icon={<CheckCircleIcon />} label="Checked In" color="success" size="small" />
        </Tooltip>
      ) : (
        <Tooltip title="No movement recorded">
          <Chip icon={<HelpIcon />} label="No Movement" color="default" size="small" />
        </Tooltip>
      )}
    </>
  )}
</TableCell>
```

### 5. Create API Services for Movement Tracking

- Create API service functions to fetch movement data
- Implement functions to update activity status with force completion

```javascript
// API service functions
export const getActivityMovements = async (activityId) => {
  try {
    const response = await api.get(`/api/rfid/activity-movements/?activity_id=${activityId}`);
    return response.data;
  } catch (error) {
    throw error;
  }
};

export const forceCompleteActivity = async (activityId) => {
  try {
    const response = await api.post(`/api/schedule/activities/${activityId}/update_status/`, {
      status: 'COMPLETED',
      force_complete: true
    });
    return response.data;
  } catch (error) {
    throw error;
  }
};
```

## Dependencies & Assumptions

### Prerequisites
- Schedule and Activity management is already implemented
- RFID reader infrastructure is already implemented
- Asset Master is already implemented
- Vehicle Master is already implemented

### Cross-team Needs
- UI/UX team should provide mockups for the movement tracking UI components
- QA team should develop test cases for RFID movement tracking with activities
- DevOps team should ensure RFID readers are properly configured for activity tracking

## Notes
- Unlike transfers, scheduled activities with movement tracking don't have a source and destination - only check-out and check-in to the same location
- Vehicle selection happens at the activity level, not at the schedule level
- The system should prevent closing an activity until all assets have been checked back in (unless force completed)
- One-off activities can also have movement tracking enabled, with the same functionality as scheduled activities
- For one-off activities, movement tracking settings are configured directly during activity creation rather than being inherited from a schedule