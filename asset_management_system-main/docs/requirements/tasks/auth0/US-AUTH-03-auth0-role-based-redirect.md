# Task: Auth0 Role-Based Redirection & Company Management Page Refactor

**Task ID:** US-AUTH-03

## 🎯 Objective

Redirect users with the `Superadmin` Auth0 role to the `CompanyList` screen immediately after login.  
Also, restrict access to the `CompanyList` screen so only users with `Superadmin` role can view it.

---

## 🧩 Context

- Auth0 is configured and roles are assigned per user.
- Currently, after login, all users are redirected to `/dashboard`.
- We need to redirect only `Superadmin` users to `/CompanyManagement/CompanyList`.
- The `CompanyList` screen already exists at:  
  `frontend/src/pages/CompanyManagement/index.tsx`
- This folder structure is already aligned with existing style guides and should be retained.

---

## ✅ Tasks

### 1. **Read Auth0 Roles on Login**

- Use `@auth0/auth0-react` or equivalent Auth0 SDK.
- Read custom claim `https://your-app.com/roles` from ID token.
- Ensure this role is injected via Auth0 Actions or Rules.

### 2. **Implement Redirection Logic**

- Create a new component or hook (e.g., `AuthRedirectHandler.tsx`).
- On first login:
  - If `Superadmin` → redirect to `/CompanyManagement`
  - Else → redirect to `/dashboard`
- Apply the redirection logic in `_app.tsx` or wherever appropriate.

### 3. **Restrict Route Access to Superadmin Only**

- In the `CompanyList` screen (`frontend/src/pages/CompanyManagement/index.tsx`), add a role guard.
- If the user does not have the `Superadmin` role:
  - Redirect to `/unauthorized` or show an "Access Denied" message.
- Use context/hook to access user roles and protect the page accordingly.

---

## 🧪 Acceptance Criteria

- ✅ Superadmin logs in and is redirected to `/CompanyManagement`
- ✅ All other users go to `/dashboard`
- ✅ Non-Superadmin users trying to access `/CompanyManagement` are blocked or redirected
- ✅ Folder structure is retained as per current setup
- ✅ Existing style guides are followed and unchanged

---

## 🧑‍🏫 Manual Tasks for Dev or QA Team

- Verify that the `https://your-app.com/roles` claim appears in the Auth0 ID token
- Confirm that redirection works on different roles
- Confirm that `/CompanyManagement` is accessible only to `Superadmin` users
- Manually test redirection and route protection

---

## 📦 Deliverables

- [ ] `AuthRedirectHandler.tsx` or hook with role logic
- [ ] Updated `_app.tsx` or equivalent to call redirect
- [ ] Access guard logic in `CompanyList` screen
- [ ] Optional `/unauthorized` page for blocked users
