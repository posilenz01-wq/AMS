# Task Auth0 Invitation Handling in Frontend

**Task ID:** US-AUTH-07

This document explains how to handle Auth0 invitation links in the frontend application. Auth0 invitations **do not create users immediately** — the user must complete the signup/login process via the **invitation link** to be added to the organization.

---

## ✅ Scenario

- Auth0 invitation is triggered via backend.
- User receives email with a link like:

```
http://localhost:3000/?invitation=INVITE_TOKEN&organization=ORG_ID or 
http://localhost:3000/?invitation=YyqrDNnR2UrA9Siu6aUEEFsnwPfQZIwz&organization=org_ZtH3Ow3G56tlFk36&organization_name=nr
```

- Frontend must detect this and **redirect to Auth0 login/signup** with invitation params.

---

## 🧠 Why?

Auth0 only creates the user **after** they:
- Click the invite link
- Complete the login or signup flow via Universal Login

---

## ⚙️ Implementation (React or Next.js using `auth0-react`)

### 1. Install Auth0 SDK (if not done)

```bash
npm install @auth0/auth0-react
```

---

### 2. Auth0Provider Setup

Wrap your app with Auth0Provider in `_app.tsx` or `index.tsx`:

```tsx
<Auth0Provider
  domain={YOUR_AUTH0_DOMAIN}
  clientId={YOUR_CLIENT_ID}
  authorizationParams={
    redirect_uri: window.location.origin
  }
>
  <App />
</Auth0Provider>
```

---

### 3. Create an `InvitationHandler.tsx` component

```tsx
import { useEffect } from 'react';
import { useAuth0 } from '@auth0/auth0-react';

const InvitationHandler = () => {
  const { loginWithRedirect } = useAuth0();

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const invitation = params.get('invitation');
    const organization = params.get('organization');

    if (invitation && organization) {
      loginWithRedirect({
        invitation,
        organization,
        redirectUri: window.location.origin, // ✅ Change if needed
      });
    }
  }, []);

  return <p>Redirecting to complete your signup...</p>;
};

export default InvitationHandler;
```

---

### 4. Usage in Page (e.g., `pages/index.tsx` or `pages/invite.tsx`)

```tsx
import dynamic from 'next/dynamic';

const InvitationHandler = dynamic(() => import('../components/InvitationHandler'), { ssr: false });

export default function Home() {
  return <InvitationHandler />;
}
```

---

## 🔒 Notes

- Auth0 **creates the user only after** invitation is accepted via login/signup.
- You can customize post-login path using `redirectUri`.
- You may add loading indicators or fallback UI if needed.

---

## 🧪 Test It

1. Trigger invite via backend
2. Open the invitation email and click the link
3. The frontend should redirect to Auth0 Universal Login
4. Complete login/signup
5. Check Auth0 dashboard — user will appear in the org!

---

_Last updated: 2025-06-18 17:46:42_
