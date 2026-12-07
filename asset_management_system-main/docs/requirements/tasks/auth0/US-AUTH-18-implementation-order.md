# Implementation Order for Frontend API Refactoring

To ensure a smooth implementation process, follow this recommended order:

## Step 1: Create the userApi.ts File
First, implement the [User API Implementation](./US-AUTH-18-userApi-implementation.md):
- Create the new `frontend/src/store/api/userApi.ts` file
- Define all the types and endpoints
- This file won't affect existing functionality until it's integrated

## Step 2: Update the Redux Store
Next, implement the [Store Updates](./US-AUTH-18-store-updates.md):
- Update the store configuration to include the userApi reducer and middleware
- This connects the new API to the Redux store but won't affect existing components yet

## Step 3: Update useAuth0Redirect.ts
Before modifying components:
- Add the missing functionality from useAuth0WithRedux.ts to useAuth0Redirect.ts
- This ensures the consolidated hook has all necessary functionality before components start using it

## Step 4: Update Components One by One
Finally, implement the [Component Updates](./US-AUTH-18-component-updates.md) in this order:

1. Start with UserList.tsx:
   - Update imports
   - Replace direct API calls with RTK Query hooks
   - Test to ensure it works correctly

2. Then update InviteUserForm.tsx:
   - Update imports
   - Replace useAuth0WithRedux with useAuth0Redirect
   - Replace direct API calls with RTK Query hooks
   - Test to ensure it works correctly

3. Finally, update CreateUserForm.tsx:
   - Update imports
   - Replace useAuth0WithRedux with useAuth0Redirect
   - Replace direct API calls with RTK Query hooks
   - Test to ensure it works correctly

## Step 5: Remove useAuth0WithRedux.ts
Only after all components have been updated and tested:
- Remove the useAuth0WithRedux.ts file
- Verify that no imports of this file remain in the codebase

## Testing After Each Step
After each component update:
- Test the specific functionality of that component
- Ensure there are no regressions
- Fix any issues before moving to the next component

This incremental approach minimizes risk and makes it easier to identify and fix any issues that arise during implementation.