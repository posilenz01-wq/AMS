# Transfer Request Validation Frontend Tasks

This document outlines the frontend tasks required to implement the Transfer Request Validation feature for RFID-enabled transfers (US-RFID-DJANGO-22).

## Frontend Tasks

### UI Components

1. **Validation Error Display Component**
   - Create a reusable component to display validation errors
   - Support different error types (warning, error, info)
   - Include ability to show suggestions for resolving validation failures
   - Style with appropriate colors and icons for different error types

2. **Asset Validation Status Component**
   - Create a component to display validation status for each asset
   - Show validation status icon (checkmark, warning, error)
   - Display validation errors when present
   - Include tooltips for additional information

3. **Vehicle Validation Status Component**
   - Create a component to display validation status for a vehicle
   - Show validation status icon (checkmark, warning, error)
   - Display validation errors when present
   - Include tooltips for additional information

4. **Validation Summary Component**
   - Create a component to display a summary of all validation results
   - Show count of assets with validation errors
   - Show count of assets that passed validation
   - Include ability to expand/collapse details

### API Calls

1. **Asset Validation API**
   - Implement function to call `GET /api/assets/transfers/validate-assets/` endpoint
   - Accept a list of asset IDs as input
   - Return validation results for each asset
   - Handle error cases and loading states

2. **Vehicle Validation API**
   - Implement function to call `GET /api/assets/transfers/validate-vehicle/` endpoint
   - Accept a vehicle ID as input
   - Return validation results for the vehicle
   - Handle error cases and loading states

3. **Transfer Request Creation API**
   - Update existing transfer request creation function to handle validation errors
   - Display validation errors returned from the API
   - Prevent submission if validation fails
   - Provide option to override validation warnings (if allowed by user permissions)

### User Flows

1. **Asset Selection Validation**
   - Implement real-time validation when assets are selected for transfer
   - Show validation status for each selected asset
   - Disable "Next" button if any asset has critical validation errors
   - Show warning message if any asset has non-critical validation warnings

2. **Vehicle Selection Validation**
   - Implement real-time validation when a vehicle is selected for transfer
   - Show validation status for the selected vehicle
   - Disable "Next" button if vehicle has critical validation errors
   - Show warning message if vehicle has non-critical validation warnings

3. **Transfer Request Form Validation**
   - Implement validation for the entire transfer request form
   - Show validation summary at the top of the form
   - Highlight fields with validation errors
   - Provide clear error messages for each validation failure

4. **Validation Override Flow**
   - Implement flow for users with appropriate permissions to override validation warnings
   - Require reason for override
   - Log override actions for audit purposes
   - Show confirmation dialog before allowing override

### Error Handling

1. **Validation Error Display**
   - Implement error handling for validation API calls
   - Show appropriate error messages when validation API calls fail
   - Provide retry options for failed API calls
   - Include fallback UI for when validation services are unavailable

2. **Form Submission Error Handling**
   - Implement error handling for form submission with validation errors
   - Show clear error messages when submission fails due to validation
   - Highlight fields that need correction
   - Provide guidance on how to resolve validation errors

3. **Network Error Handling**
   - Implement handling for network errors during validation
   - Show appropriate error messages when network errors occur
   - Provide retry options for failed network requests
   - Include offline support where possible

### Example Implementation

```typescript
// Asset validation function
async function validateAssetsForTransfer(assetIds: string[]): Promise<ValidationResult> {
  try {
    const response = await api.get('/api/assets/transfers/validate-assets/', {
      params: { asset_ids: assetIds.join(',') }
    });
    
    return {
      valid: Object.values(response.data).every(result => result.valid),
      results: response.data,
      error: null
    };
  } catch (error) {
    return {
      valid: false,
      results: {},
      error: 'Failed to validate assets. Please try again.'
    };
  }
}

// Vehicle validation function
async function validateVehicleForTransfer(vehicleId: string): Promise<ValidationResult> {
  try {
    const response = await api.get('/api/assets/transfers/validate-vehicle/', {
      params: { vehicle_id: vehicleId }
    });
    
    return {
      valid: response.data.valid,
      results: response.data,
      error: null
    };
  } catch (error) {
    return {
      valid: false,
      results: {},
      error: 'Failed to validate vehicle. Please try again.'
    };
  }
}

// Transfer request creation with validation
async function createTransferRequest(data: TransferRequestData): Promise<CreateTransferResult> {
  // Validate assets first
  const assetValidation = await validateAssetsForTransfer(data.asset_ids);
  if (!assetValidation.valid && !data.override_validation) {
    return {
      success: false,
      transfer: null,
      validation: assetValidation,
      error: 'Asset validation failed. Please review the errors and try again.'
    };
  }
  
  // Validate vehicle if movement tracking is enabled
  if (data.movement_tracking_enabled && data.tracking_type === 'VEHICLE' && data.vehicle_id) {
    const vehicleValidation = await validateVehicleForTransfer(data.vehicle_id);
    if (!vehicleValidation.valid && !data.override_validation) {
      return {
        success: false,
        transfer: null,
        validation: vehicleValidation,
        error: 'Vehicle validation failed. Please review the errors and try again.'
      };
    }
  }
  
  // Create transfer request
  try {
    const response = await api.post('/api/assets/transfers/', data);
    
    return {
      success: true,
      transfer: response.data,
      validation: null,
      error: null
    };
  } catch (error) {
    return {
      success: false,
      transfer: null,
      validation: null,
      error: 'Failed to create transfer request. Please try again.'
    };
  }
}
```

### Dependencies & Assumptions

#### Prerequisites
- Asset Transfer UI must be implemented
- Vehicle selection UI must be implemented
- API endpoints for validation must be implemented by the backend team

#### Cross-team Needs
- Backend team needs to implement validation API endpoints
- Design team needs to provide mockups for validation error displays
- UX team needs to define validation error messages and suggestions