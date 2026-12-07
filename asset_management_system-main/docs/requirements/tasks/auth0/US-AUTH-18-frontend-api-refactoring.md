# User Story: Frontend API Refactoring

## Description
Refactor the frontend API calls in the users folder to use Redux Toolkit Query (RTK Query) pattern similar to the organization API. Also consolidate Auth0 hooks by keeping useAuth0Redirect.ts and removing useAuth0WithRedux.ts.

## Acceptance Criteria
- Create a new userApi.ts file in the store/api directory following the pattern of organizationApi.ts
- Modify all user components to use the new RTK Query-based API
- Consolidate Auth0 hooks by keeping useAuth0Redirect.ts and removing useAuth0WithRedux.ts
- Update all references to useAuth0WithRedux to use useAuth0Redirect instead
- Ensure all functionality works as before

## Backend Tasks
No backend changes required.

## Frontend Tasks

### Create RTK Query API for Users
1. Create a new userApi.ts file in the frontend/src/store/api directory
   - Define types for request and response objects
   - Create API endpoints for user operations (invite, create, list, resend invitation)
   - Export hooks for each endpoint

### Update User Components
1. Modify InviteUserForm.tsx
   - Replace direct API calls with RTK Query hooks
   - Replace useAuth0WithRedux with useAuth0Redirect
   - Update form submission logic to use mutation hooks

2. Modify CreateUserForm.tsx
   - Replace direct API calls with RTK Query hooks
   - Replace useAuth0WithRedux with useAuth0Redirect
   - Update form submission logic to use mutation hooks

3. Modify UserList.tsx
   - Replace userService functions with RTK Query hooks
   - Update pagination and filtering logic to work with RTK Query

### Consolidate Auth0 Hooks
1. Update useAuth0Redirect.ts
   - Add any missing functionality from useAuth0WithRedux.ts
   - Ensure it provides all necessary methods and properties

2. Remove useAuth0WithRedux.ts
   - After updating all references to use useAuth0Redirect

### Update Redux Store
1. Add the userApi reducer to the store configuration

## Implementation Details

For detailed implementation guidance, refer to the following documents:

1. [User API Implementation](./US-AUTH-18-userApi-implementation.md) - Detailed structure and implementation for the userApi.ts file
2. [Component Updates](./US-AUTH-18-component-updates.md) - Specific changes needed for each user component
3. [Store Updates](./US-AUTH-18-store-updates.md) - Redux store configuration updates
4. [Implementation Order](./US-AUTH-18-implementation-order.md) - Recommended sequence for implementing the changes

## Dependencies & Assumptions
- Requires understanding of Redux Toolkit Query
- No changes to backend API endpoints
- All existing functionality must be preserved
- Existing API endpoints must be maintained