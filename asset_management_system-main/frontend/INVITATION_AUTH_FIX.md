# Invitation Page Authentication Issue Fix

## Problem Description

When users were on the invitation page (`/invite`) and typing their password in the setup password screen, they were experiencing an infinite loop of "Authentication issues detected" toast messages.

**Additional Issue**: When pasting invitation links starting with `/?invitation=...` (root path with query params), authentication errors would appear before the redirect to `/invite` completed.

## Root Cause Analysis

The issue occurred because:

1. **The invitation page doesn't require authentication** - Users are setting up their password for the first time
2. **Background authentication checks were running** - The Auth0 hooks and Redux middleware were continuously trying to authenticate the user
3. **401 errors were being triggered** - Since the user wasn't authenticated, API calls were failing with 401 errors
4. **Error middleware was showing toasts** - The error middleware was catching these 401 errors and showing "Authentication issue detected. Retrying..." toast messages repeatedly
5. **Timing issue with redirects** - When invitation links started with `/?invitation=...`, authentication hooks would start before the `InvitationDetector` could redirect to `/invite`

### Affected Components

1. **useAuth0Redirect hook** - Was trying to handle authentication on every render
2. **errorMiddleware** - Was showing toast messages for 401 errors
3. **Auth0Provider** - Was initializing Auth0 authentication
4. **baseQuery** - Was trying to attach authentication tokens to API requests
5. **InvitationDetector** - Was redirecting after authentication had already started

## Solution

Added checks to skip authentication-related logic when:
1. The user is on the invitation page (`/invite`)
2. Invitation parameters are present in the URL (`?invitation=...&organization=...`)

This ensures authentication is skipped both on the invitation page AND during the redirect process.

### Changes Made

#### 1. useAuth0Redirect.ts
```typescript
// Skip authentication handling on invitation page
if (location.pathname === '/invite') return;

// Skip if invitation parameters are present in URL (will be redirected by InvitationDetector)
const params = new URLSearchParams(location.search);
if (params.get('invitation') && params.get('organization')) return;
```

#### 2. errorMiddleware.ts
```typescript
// Skip error handling on invitation page or when invitation params are present
const params = new URLSearchParams(window.location.search);
const hasInvitationParams = params.has('invitation') && params.has('organization');
if (window.location.pathname === '/invite' || hasInvitationParams) {
  return next(action);
}
```

#### 3. Auth0Provider.tsx
**Note**: Auth0Provider is always mounted to prevent breaking `useAuth0()` hooks in `RequireAuth`. Authentication logic is skipped in downstream components (useAuth0Redirect, errorMiddleware, baseQuery) instead.

#### 4. baseQuery.ts
```typescript
// Skip authentication handling on invitation page or when invitation params are present
const params = new URLSearchParams(window.location.search);
const hasInvitationParams = params.has('invitation') && params.has('organization');
if (window.location.pathname === '/invite' || hasInvitationParams) {
  return rawBaseQuery(args, api, extraOptions);
}
```

## Testing

To verify the fix:

### Test Case 1: Direct invitation page access
1. Navigate to: `http://localhost:3000/invite?invitation=TOKEN&organization=ORG_ID`
2. Type in the password fields
3. Verify that no "Authentication issues detected" toast messages appear
4. Complete the password setup process

### Test Case 2: Root path with invitation params (the problematic case)
1. Navigate to: `http://localhost:3000/?invitation=TOKEN&organization=ORG_ID`
2. Verify it redirects to `/invite?invitation=TOKEN&organization=ORG_ID`
3. Verify that no authentication errors appear during or after redirect
4. Type in the password fields
5. Complete the password setup process

### Test Case 3: Normal authentication flow
1. Navigate to: `http://localhost:3000/`
2. Verify normal authentication works
3. Verify you're redirected to dashboard after login

## Impact

- **Positive**: Users can now complete the invitation process without being interrupted by authentication error messages, regardless of how they access the invitation link
- **No Breaking Changes**: The fix only affects invitation-related flows and doesn't impact normal authentication
- **Minimal Code Changes**: Simple conditional checks added to skip authentication logic when invitation parameters are detected

## Related Files

- `src/hooks/useAuth0Redirect.ts`
- `src/store/middleware/errorMiddleware.ts`
- `src/components/Auth0Provider.tsx`
- `src/store/api/baseQuery.ts`
- `src/components/auth/InvitationDetector.tsx`
- `src/pages/Auth/InvitationPage.tsx`
- `src/components/auth/InvitationHandler.tsx`
