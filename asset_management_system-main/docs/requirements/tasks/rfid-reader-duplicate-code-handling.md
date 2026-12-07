# RFID Reader Duplicate Code Handling

## Overview

This task involves marking the duplicate RFID Reader implementation for future removal and hiding it from the user interface to prevent confusion.

## Frontend Tasks

### 1. Add Deprecation Markers

Add deprecation comments to all files in the duplicate implementation to clearly indicate they should not be used and will be removed in the future.

#### 1.1 Mark RFIDManagement/index.tsx

```typescript
/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/ instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */
```

#### 1.2 Mark RFIDManagement/components/ReaderForm.tsx

```typescript
/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/components/ReaderForm/index.tsx instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */
```

#### 1.3 Mark RFIDManagement/components/ReaderList.tsx

```typescript
/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/components/ReaderList/index.tsx instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */
```

#### 1.4 Mark RFIDManagement/components/ReaderTypeForm.tsx

```typescript
/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/components/ReaderTypeForm/index.tsx instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */
```

#### 1.5 Mark RFIDManagement/components/ReaderTypeList.tsx

```typescript
/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * Please use the implementation in frontend/src/pages/RFID/components/ReaderTypeList/index.tsx instead.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */
```

#### 1.6 Mark RFIDManagement/components/LocationAssignmentForm.tsx

```typescript
/**
 * @deprecated This is a duplicate implementation that was accidentally pulled from another branch.
 * This file will be removed in a future update.
 * JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
 */
```

### 2. Hide Duplicate Implementation from Routing

Modify the application's routing configuration to prevent access to the duplicate implementation.

#### 2.1 Update App Routes

Locate the main routing configuration file (likely `src/routes.tsx` or similar) and comment out or remove the routes for the duplicate implementation:

```typescript
// Find routes like this:
{
  path: '/rfid-management',
  element: <RFIDManagementPage />,
},
{
  path: '/rfid-management/readers/create',
  element: <ReaderCreatePage />,
},
{
  path: '/rfid-management/readers/:id',
  element: <ReaderDetailPage />,
},
{
  path: '/rfid-management/readers/:id/edit',
  element: <ReaderEditPage />,
},

// And replace with:
// @deprecated - Hidden duplicate implementation
// {
//   path: '/rfid-management',
//   element: <RFIDManagementPage />,
// },
// {
//   path: '/rfid-management/readers/create',
//   element: <ReaderCreatePage />,
// },
// {
//   path: '/rfid-management/readers/:id',
//   element: <ReaderDetailPage />,
// },
// {
//   path: '/rfid-management/readers/:id/edit',
//   element: <ReaderEditPage />,
// },
```

#### 2.2 Update Navigation Menu

If the duplicate implementation is included in any navigation menus, remove or comment out those entries:

```typescript
// Find menu items like this:
{
  title: 'RFID Management',
  path: '/rfid-management',
  icon: <RfidIcon />,
},

// And replace with:
// @deprecated - Hidden duplicate implementation
// {
//   title: 'RFID Management',
//   path: '/rfid-management',
//   icon: <RfidIcon />,
// },
```

### 3. Add Redirect for Duplicate URLs

Add a redirect from the duplicate implementation URLs to the original implementation:

```typescript
// Add these routes to handle any attempts to access the duplicate implementation
{
  path: '/rfid-management',
  element: <Navigate to="/rfid/readers" replace />,
},
{
  path: '/rfid-management/*',
  element: <Navigate to="/rfid/readers" replace />,
},
```

## Backend Tasks

### 1. Mark Commented Code in admin.py

Add clear comments to the already commented-out code in `backend/apps/rfid/admin.py`:

```python
# @deprecated - These models were planned but never implemented
# They are part of a duplicate implementation that was accidentally pulled
# JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
# class HandheldReaderInline(admin.StackedInline):
#     """Inline admin for HandheldReader model."""
#
#     model = HandheldReader
#     can_delete = False

# @deprecated - These models were planned but never implemented
# They are part of a duplicate implementation that was accidentally pulled
# JIRA Ticket: [TICKET-NUMBER] - RFID Reader Duplication Fix
# class FixedReaderInline(admin.StackedInline):
#     """Inline admin for FixedReader model."""
#
#     model = FixedReader
#     can_delete = False
```

## Dependencies & Assumptions

- The original RFID Reader implementation at `/rfid/readers` is the correct one to keep
- No users are currently relying on the duplicate implementation
- The duplicate implementation is not referenced by any other parts of the application
- The duplicate implementation will be completely removed in a future update

## Testing

1. Verify that the original RFID Reader implementation at `/rfid/readers` works correctly
2. Attempt to access the duplicate implementation at `/rfid-management` and verify that it redirects to `/rfid/readers`
3. Check that no navigation menu items for the duplicate implementation are visible
4. Verify that the application builds and runs without errors after these changes