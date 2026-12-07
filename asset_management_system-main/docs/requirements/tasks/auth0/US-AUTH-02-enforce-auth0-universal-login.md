# US-AUTH-02 enforce-auth0-universal-login

## 📄 Task: Enforce Auth0 Universal Login for All Unauthenticated Access

### 🧾 Objective

As a React developer, Already Auth0 implemention done we just need Ensure that any unauthenticated access (first visit, refresh, logout, session expiry) directly redirects to the **Auth0 Universal Login Page**, bypassing any legacy or custom login screen.

### 🧩 Scope

- ✅ Remove all existing login form logic and references from the React application.
- ✅ Rely entirely on Auth0's Universal Login flow.
- ✅ Use silent authentication (`checkSession`/`getAccessTokenSilently`) to avoid flickering on refresh.
- ✅ If user is not authenticated, automatically redirect to Auth0 login without any UI prompt.
- ✅ Make sure the Auth0 config is already coming from `.env.local` file.

### 🛠️ Implementation Steps

#### 🔹 1. Remove All Custom Login Components

- Delete any existing:
  - Login forms
  - Manual credential validation logic
  - References to old login UI in routes/components

#### 🔹 2. Use `Auth0Provider` Properly

Ensure the `Auth0Provider` is wrapping your app and using `cacheLocation="localstorage"` and `useRefreshTokens=true` for better refresh behavior.

```tsx
<Auth0Provider
  domain={process.env.REACT_APP_AUTH0_DOMAIN}
  clientId={process.env.REACT_APP_AUTH0_CLIENT_ID}
  authorizationParams={{
    redirect_uri: window.location.origin,
    audience: process.env.REACT_APP_AUTH0_API_AUDIENCE,
    scope: 'openid profile email offline_access',
  }}
undaki:  useRefreshTokens
  cacheLocation="localstorage"
>
  <App />
</Auth0Provider>
```

#### 🔹 3. Enforce Auto-Redirect to Auth0 on Load or Refresh

Create a `RequireAuth` wrapper that automatically logs in if the user is not authenticated.

```tsx
// components/RequireAuth.tsx
import { useEffect } from 'react';
import { useAuth0 } from '@auth0/auth0-react';

const RequireAuth = ({ children }: { children: JSX.Element }) => {
  const { isLoading, isAuthenticated, loginWithRedirect } = useAuth0();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      loginWithRedirect();
    }
  }, [isLoading, isAuthenticated, loginWithRedirect]);

  if (isLoading || !isAuthenticated) {
    return <div>Loading authentication...</div>; // Optional
  }

  return children;
};

export default RequireAuth;
```

Then wrap your main app entry with this:

```tsx
<RequireAuth>
  <Routes />
</RequireAuth>
```

#### 🔹 4. Test Scenarios

- 🔁 Refresh the browser: Should instantly redirect to Auth0 and return authenticated session
- 🚪 Logout: Should clear tokens and return to Auth0 login
- ⏰ Expired session: Should redirect to Auth0 again silently

### 🚫 What to Remove

- `LoginForm.tsx` (or equivalent)
- Any routes like `/login` or `/signin`
- Conditional UI that checks `isAuthenticated === false` to render custom login screens

### 🧪 Verification

- ✅ Application never shows a login form
- ✅ Refresh keeps user signed in if tokens are valid
- ✅ Expired tokens are silently renewed (if refresh token is valid)
- ✅ After logout, Auth0 login page is displayed immediately