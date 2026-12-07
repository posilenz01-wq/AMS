# Asset Transfer Frontend Tasks

This document outlines the frontend tasks required to implement the Asset Transfer functionality in the Asset Management System.

## UI Components

### Task F-ATR-01: Create Asset Transfer Menu Item ✅

**Description**: Add an "Asset Transfer" option to the main navigation menu.

**Steps**:
1. Update the `menuNavigation` array in `frontend/src/components/layout/Sidebar/Sidebar.tsx` to include a new menu item:
   ```typescript
   {
     title: 'Asset Transfer',
     path: '/asset-transfer',
     icon: Images.TRANSFER, // Need to add this icon to assets
     icon_size: 16,
   }
   ```

2. Ensure the menu item is only visible to users with the "Asset Transfer" permission by updating the permission checks in the `getMenuItemsForRole` function in `frontend/src/utils/menuRoleUtils.ts`.

**Status**: Completed

**Dependencies**: None

**Estimated Time**: 2 hours

### Task F-ATR-02: Create Asset Transfer Icon ✅

**Description**: Create or obtain an icon for the Asset Transfer menu item.

**Steps**:
1. Design or source an appropriate icon for asset transfers.
2. Add the icon to the `frontend/src/assets/Images` directory.
3. Update the `Images` object in `frontend/src/assets/Images.ts` to include the new icon:
   ```typescript
   TRANSFER: require('./icons/transfer.svg'),
   ```

**Status**: Completed

**Dependencies**: None

**Estimated Time**: 1 hour

### Task F-ATR-03: Create Asset Transfer Routes ✅

**Description**: Create routes for the Asset Transfer pages.

**Steps**:
1. Update the application routes in `frontend/src/routes/index.tsx` to include:
   ```typescript
   {
     path: '/asset-transfer',
     element: <AssetTransferPage />,
     exact: true,
   },
   {
     path: '/asset-transfer/new',
     element: <AssetTransferFormPage />,
     exact: true,
   },
   {
     path: '/asset-transfer/bulk',
     element: <BulkAssetTransferPage />,
     exact: true,
   },
   {
     path: '/asset-transfer/:id',
     element: <AssetTransferDetailPage />,
     exact: true,
   }
   ```

2. Create placeholder components for these routes.

**Status**: Completed

**Dependencies**: F-ATR-01

**Estimated Time**: 2 hours

## Asset Transfer Components

### Task F-ATR-04: Create Asset Search Component

**Description**: Create a component for searching and selecting assets for transfer.

**Steps**:
1. Create a new file `frontend/src/components/assetTransfer/AssetSearch.tsx` with:
   - Input field for asset code
   - Input field for asset name
   - Autocomplete functionality that displays matching assets as user types
   - Display of selected asset details (category, location, department, custodian)
   - Validation to ensure selected asset is eligible for transfer

2. Implement API integration with the asset search endpoint.

**Status**: Pending

**Dependencies**: Backend API for asset search

**Estimated Time**: 6 hours

### Task F-ATR-05: Create Transfer Form Component

**Description**: Create a component for the asset transfer form.

**Steps**:
1. Create a new file `frontend/src/components/assetTransfer/TransferForm.tsx` with:
   - Form fields for all required transfer information:
     - Reason for Transfer (dropdown)
     - Destination Location (selector)
     - Target Custodian (user list)
     - Target Department (department list)
     - Comments (text area)
     - Cost of Transfer (number input)
     - File Upload section
   - Validation for mandatory fields
   - Submit button
   - Cancel button

2. Implement form state management using React hooks or a form library like Formik.

3. Implement API integration with the transfer request endpoint.

**Status**: Pending

**Dependencies**: Backend API for transfer requests

**Estimated Time**: 8 hours

### Task F-ATR-06: Create Asset Transfer List Component

**Description**: Create a component for displaying a list of asset transfer requests.

**Steps**:
1. Create a new file `frontend/src/components/assetTransfer/TransferList.tsx` with:
   - Table or list view of transfer requests
   - Columns for:
     - Asset Code/Name
     - From Location
     - To Location
     - Request Date
     - Status
     - Actions
   - Filtering and sorting capabilities
   - Pagination

2. Implement API integration with the transfer request list endpoint.

**Status**: Pending

**Dependencies**: Backend API for transfer requests

**Estimated Time**: 6 hours

### Task F-ATR-07: Create Asset Transfer Detail Component

**Description**: Create a component for displaying details of a specific transfer request.

**Steps**:
1. Create a new file `frontend/src/components/assetTransfer/TransferDetail.tsx` with:
   - Display of all transfer request details
   - Status indicator
   - Document list with download links
   - Workflow status information
   - Action buttons based on current status

2. Implement API integration with the transfer request detail endpoint.

**Status**: Pending

**Dependencies**: Backend API for transfer request details

**Estimated Time**: 6 hours

## Multi-Asset Transfer Components

### Task F-ATR-08: Create Asset Selection Component

**Description**: Create a component for selecting multiple assets for bulk transfer.

**Steps**:
1. Create a new file `frontend/src/components/assetTransfer/AssetSelection.tsx` with:
   - Table view of assets with checkboxes
   - Search and filter functionality
   - Selection counter
   - "Select All" functionality
   - Validation to ensure selected assets are eligible for transfer

2. Implement API integration with the asset list endpoint.

**Status**: Pending

**Dependencies**: Backend API for asset list

**Estimated Time**: 6 hours

### Task F-ATR-09: Create Bulk Transfer Form Component

**Description**: Create a component for the bulk asset transfer form.

**Steps**:
1. Create a new file `frontend/src/components/assetTransfer/BulkTransferForm.tsx` with:
   - Display of selected assets
   - Common transfer parameters:
     - Reason for Transfer (dropdown)
     - Destination Location (selector)
     - Target Custodian (user list)
     - Target Department (department list)
     - Comments (text area)
     - File Upload section
   - Validation for mandatory fields
   - Submit button
   - Cancel button

2. Implement form state management using React hooks or a form library like Formik.

3. Implement API integration with the bulk transfer endpoint.

**Status**: Pending

**Dependencies**: F-ATR-08, Backend API for bulk transfers

**Estimated Time**: 8 hours

## Page Components

### Task F-ATR-10: Create Asset Transfer List Page ✅

**Description**: Create a page for displaying and managing asset transfer requests.

**Steps**:
1. Create a new file `frontend/src/pages/AssetTransferPage.tsx` with:
   - Page title and description
   - "New Transfer" button
   - "Bulk Transfer" button
   - TransferList component
   - Filter controls

2. Implement navigation to detail, new, and bulk transfer pages.

**Status**: Partially Completed (Basic structure created, but TransferList component integration pending)

**Dependencies**: F-ATR-06

**Estimated Time**: 4 hours

### Task F-ATR-11: Create Asset Transfer Form Page ✅

**Description**: Create a page for initiating a new asset transfer.

**Steps**:
1. Create a new file `frontend/src/pages/AssetTransferFormPage.tsx` with:
   - Page title and description
   - AssetSearch component
   - TransferForm component
   - Navigation back to list page

**Status**: Partially Completed (Basic structure created, but component integration pending)

**Dependencies**: F-ATR-04, F-ATR-05

**Estimated Time**: 4 hours

### Task F-ATR-12: Create Bulk Asset Transfer Page ✅

**Description**: Create a page for initiating a bulk asset transfer.

**Steps**:
1. Create a new file `frontend/src/pages/BulkAssetTransferPage.tsx` with:
   - Page title and description
   - AssetSelection component
   - BulkTransferForm component
   - Navigation back to list page

**Status**: Partially Completed (Basic structure created, but component integration pending)

**Dependencies**: F-ATR-08, F-ATR-09

**Estimated Time**: 4 hours

### Task F-ATR-13: Create Asset Transfer Detail Page ✅

**Description**: Create a page for viewing details of a specific transfer request.

**Steps**:
1. Create a new file `frontend/src/pages/AssetTransferDetailPage.tsx` with:
   - Page title
   - TransferDetail component
   - Navigation back to list page

**Status**: Partially Completed (Basic structure created, but TransferDetail component integration pending)

**Dependencies**: F-ATR-07

**Estimated Time**: 3 hours

## API Integration

### Task F-ATR-14: Create Asset Transfer API Service ✅

**Description**: Create a service for interacting with the asset transfer API endpoints.

**Steps**:
1. Create a new file `frontend/src/services/assetTransferService.ts` with functions for:
   - `getTransferRequests` - Get a list of transfer requests
   - `getTransferRequestById` - Get details of a specific transfer request
   - `createTransferRequest` - Create a new transfer request
   - `updateTransferRequest` - Update an existing transfer request
   - `deleteTransferRequest` - Delete a transfer request
   - `searchAssets` - Search for assets by code or name
   - `uploadTransferDocument` - Upload a document for a transfer request
   - `createBulkTransferRequest` - Create a bulk transfer request

2. Implement error handling and response parsing.

**Status**: Completed

**Dependencies**: Backend API endpoints

**Estimated Time**: 6 hours

### Task F-ATR-15: Create Asset Transfer Redux Slice ✅

**Description**: Create a Redux slice for managing asset transfer state.

**Steps**:
1. Create a new file `frontend/src/store/slices/assetTransferSlice.ts` with:
   - State interface
   - Reducers for all asset transfer actions
   - Thunks for async operations
   - Selectors for accessing state

2. Update the root reducer to include the asset transfer slice.

**Status**: Completed

**Dependencies**: F-ATR-14

**Estimated Time**: 6 hours

## Testing

### Task F-ATR-16: Write Unit Tests for Asset Transfer Components

**Description**: Write unit tests for asset transfer components.

**Steps**:
1. Create test files for each component:
   - `frontend/src/components/assetTransfer/__tests__/AssetSearch.test.tsx`
   - `frontend/src/components/assetTransfer/__tests__/TransferForm.test.tsx`
   - `frontend/src/components/assetTransfer/__tests__/TransferList.test.tsx`
   - `frontend/src/components/assetTransfer/__tests__/TransferDetail.test.tsx`
   - `frontend/src/components/assetTransfer/__tests__/AssetSelection.test.tsx`
   - `frontend/src/components/assetTransfer/__tests__/BulkTransferForm.test.tsx`

2. Write tests for component rendering, user interactions, and error states.

**Status**: Pending

**Dependencies**: All component tasks

**Estimated Time**: 8 hours

### Task F-ATR-17: Write Integration Tests for Asset Transfer Pages

**Description**: Write integration tests for asset transfer pages.

**Steps**:
1. Create test files for each page:
   - `frontend/src/pages/__tests__/AssetTransferPage.test.tsx`
   - `frontend/src/pages/__tests__/AssetTransferFormPage.test.tsx`
   - `frontend/src/pages/__tests__/BulkAssetTransferPage.test.tsx`
   - `frontend/src/pages/__tests__/AssetTransferDetailPage.test.tsx`

2. Write tests for page rendering, navigation, and integration with components.

**Status**: Pending

**Dependencies**: All page tasks

**Estimated Time**: 6 hours

### Task F-ATR-18: Write Unit Tests for API Service and Redux Slice

**Description**: Write unit tests for the asset transfer API service and Redux slice.

**Steps**:
1. Create test files:
   - `frontend/src/services/__tests__/assetTransferService.test.ts`
   - `frontend/src/store/slices/__tests__/assetTransferSlice.test.ts`

2. Write tests for API calls, reducers, thunks, and selectors.

**Status**: Pending

**Dependencies**: F-ATR-14, F-ATR-15

**Estimated Time**: 4 hours

## UI/UX Improvements

### Task F-ATR-19: Implement Responsive Design

**Description**: Ensure the asset transfer UI is responsive and works well on different screen sizes.

**Steps**:
1. Review all asset transfer components and pages for responsive design issues.
2. Implement responsive layout adjustments using Material-UI's responsive utilities.
3. Test on different screen sizes and devices.

**Status**: Pending

**Dependencies**: All UI component tasks

**Estimated Time**: 4 hours

### Task F-ATR-20: Implement Error Handling and Feedback

**Description**: Implement comprehensive error handling and user feedback for asset transfer operations.

**Steps**:
1. Add error handling for all API calls.
2. Implement toast notifications for success and error states.
3. Add loading indicators for async operations.
4. Implement form validation feedback.

**Status**: Pending

**Dependencies**: All UI component tasks

**Estimated Time**: 4 hours