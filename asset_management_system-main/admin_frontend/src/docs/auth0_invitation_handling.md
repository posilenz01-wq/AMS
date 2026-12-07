# Auth0 Invitation Handling in Frontend

This document explains how Auth0 invitation links are handled in the frontend application.

## Overview

Auth0 invitations **do not create users immediately** — the user must complete the signup/login process via the **invitation link** to be added to the organization. The frontend application needs to detect invitation parameters in the URL and redirect to Auth0 login/signup with these parameters.

## Implementation Details

### Components

1. **InvitationHandler** (`src/components/auth/InvitationHandler.tsx`)
   - Detects invitation parameters in the URL
   - Redirects to Auth0 login/signup with the invitation parameters
   - Shows a loading indicator while redirecting
   - Passes the organization_name to Auth0 via appState for later use

2. **InvitationDetector** (`src/components/auth/InvitationDetector.tsx`)
   - Placed at the application root level **before** authentication checks
   - Detects invitation parameters in the URL for unauthenticated users
   - Redirects to the invitation page if invitation parameters are found
   - Preserves all invitation parameters, including organization_name
   - Includes detailed logging for troubleshooting

3. **InvitationPage** (`src/pages/Auth/InvitationPage.tsx`)
   - Dedicated page for handling invitations
   - Displays the organization name if available
   - Provides a user-friendly UI while the invitation is being processed

### Routes and Routing Structure

- `/invite` - Dedicated route for handling invitations (outside of authentication)
- `/` - Root route with InvitationDetector placed **before** authentication checks

#### Important Implementation Details

The routing structure is critical for invitation handling to work correctly:

```jsx
// routes.tsx
const routes = [
  // Root path handler - checks for invitation parameters before auth
  {
    path: '/',
    element: (
      <Suspense fallback={<LoadingScreen />}>
        <InvitationDetector />
        <RequireAuth>
          <MainLayout />
        </RequireAuth>
      </Suspense>
    ),
    // ...
  },
  // Auth routes
  {
    path: 'invite',
    element: (
      <Suspense fallback={<LoadingScreen />}>
        <InvitationPage />
      </Suspense>
    )
  },
  // ...
];
```

Key points:
1. The InvitationDetector must be placed **before** the RequireAuth component
2. The `/invite` route must be outside of any authentication checks
3. This ensures invitation links work for unauthenticated users

## Flow

1. User receives an invitation email with a link like:
   ```
   http://localhost:3000/?invitation=INVITE_TOKEN&organization=ORG_ID&organization_name=ORG_NAME
   ```

2. User clicks the link and is directed to the application

3. The application detects the invitation parameters and either:
   - If the URL is the root (`/`), the InvitationDetector redirects to `/invite`
   - If the URL is already `/invite`, the InvitationHandler processes the invitation

4. The InvitationHandler redirects to Auth0 login/signup with the invitation parameters

5. User completes the Auth0 login/signup flow

6. Auth0 redirects back to the application, and the user is now authenticated and added to the organization

## Testing

To test the invitation handling:

1. Generate an invitation link via the backend
2. Open the invitation link in a browser
3. Verify that the application redirects to Auth0 login/signup
4. Complete the login/signup flow
5. Verify that the user is redirected back to the application and is authenticated
6. Check the Auth0 dashboard to confirm the user has been added to the organization

## Notes

- The invitation parameters are passed to Auth0 using the `authorizationParams` object
- The `screen_hint: 'signup'` parameter is explicitly set to ensure users are directed to the signup flow
- The `appState` parameter is used to store additional information that will be available after the redirect
- While the invitation flow works for both new users and existing users, the UI will default to the signup screen

## Organization Name Handling

The `organization_name` parameter is optional but provides a better user experience:

1. When included in the invitation URL, it's displayed on the invitation page
2. It's passed to Auth0 via the `appState` object, making it available after authentication
3. This allows for personalized welcome messages and organization-specific UI elements
4. The parameter is preserved when redirecting from the root URL to the invitation page

## Troubleshooting

### Common Issues

#### 1. Users are redirected to regular login instead of signup

- Ensure the `screen_hint: 'signup'` parameter is being passed in the `authorizationParams` object
- Check that both the `invitation` and `organization` parameters are correctly extracted from the URL
- Verify in the Auth0 dashboard that the invitation is still valid and has not expired

#### 2. Invitation parameters are not detected

- Check browser console logs for the "InvitationDetector mounted" message
- If not present, the detector is not being executed - check routing structure
- Ensure the InvitationDetector is placed **before** the RequireAuth component
- Verify the URL contains the correct parameters (invitation, organization)

#### 3. Redirect to invitation page not working

- Check for any errors in the browser console during redirection
- Verify that the `/invite` route is correctly configured and accessible without authentication
- Try manually navigating to `/invite` with the parameters to test the route

### Debugging Tips

1. Enable verbose logging in the browser console:
   ```javascript
   localStorage.setItem('debug', 'auth0:*');
   ```

2. Use the browser's network tab to monitor redirects and Auth0 API calls

3. Check the Auth0 logs in the Auth0 dashboard for any errors related to the invitation

4. Test with a fresh invitation link to ensure the invitation hasn't expired