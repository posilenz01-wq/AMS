# Task: US-AUTH-08 - Menu separation based in loggedin user

**Task Id:** US-AUTH-08

## 🎯 Objective

Implement role-based menu separation in the frontend application to dynamically render sidebar menu items based on the logged-in user's role: SuperAdmin, Owner, or Member.

---

## 🔍 Background

In the AMS application, users have one of the following roles:
- **SuperAdmin**: Platform-level administrator with access across organizations
- **Owner**: Organization administrator with permissions to manage users, roles, and settings within their org
- **Member**: Regular user with restricted access (usually view-only for administrative functions)

Currently, the application hides the sidebar completely for SuperAdmin users but shows the same menu items for all other users. This approach needs to be refined to provide appropriate menu options based on user roles.

---

## 📋 Role-Based Menu Matrix

| **Menu / Screen**              | **SuperAdmin** | **Owner** | **Member** |
|-------------------------------|:--------------:|:---------:|:----------:|
| **Dashboard**                 | ✅             | ✅        | ✅         |
| **Organization Management**   | ✅             | ❌        | ❌         |
| **Org-Level User Admin**      | ✅             | ❌        | ❌         |
| **User Management** (within own org) | ❌      | ✅        | ❌         |
| **Assets**                    | ❌             | ✅        | ✅         |
| **Barcode Examples**          | ❌             | ✅        | ✅         |
| **Maintenance**               | ❌             | ✅        | ✅         |
| **Reports**                   | ❌             | ✅        | ✅         |
| **Floor Plan**                | ❌             | ✅        | ✅         |
| **Master Data**               | ❌             | ✅        | ✅         |
| **Settings**                  | ❌             | ✅        | ✅         |
| **Help**                      | ✅             | ✅        | ✅         |
| **Profile / My Account**      | ✅             | ✅        | ✅         |

---

## 🧩 Implementation Steps

1. **Update MainLayout Component**
   - Modify the current approach that completely hides the sidebar for SuperAdmin
   - Show the sidebar for all users but with role-appropriate menu items

2. **Create Role-Based Menu Configuration**
   - Define a role-based menu configuration structure in a separate file
   - Map each role to its allowed menu items based on the matrix above
   ```typescript
   // Example structure
   const menuConfig = {
     superadmin: ['Dashboard', 'Organization Management', 'Org-Level User Admin', 'Help', 'Profile'],
     owner: ['Dashboard', 'User Management', 'Assets', 'Barcode Examples', ...],
     member: ['Dashboard', 'Assets', 'Barcode Examples', ...]
   };
   ```

3. **Update Sidebar Component**
   - Modify the Sidebar component to filter menu items based on user role
   - Use the getUsersRoles utility to determine the current user's role
   - Filter the menuNavigation array based on the role

4. **Create Menu Filtering Utility**
   - Implement a utility function like `getMenuItemsForRole(role: string, menuItems: MenuItem[]): MenuItem[]`
   - This function will filter the menu items based on the user's role

5. **Handle Nested Menu Items**
   - Ensure proper filtering of nested menu items (like those under Master Data)
   - If a parent menu has no visible children for a role, hide the parent menu as well

6. **Route Protection**
   - Ensure routes are protected with appropriate role-based guards
   - Use the existing RequireRole component for route protection

7. **Testing**
   - Test the implementation by logging in as different user roles
   - Verify that each role sees only the appropriate menu items
   - Ensure unauthorized users cannot access hidden menus via direct URL navigation

---

## 📌 Notes

- This requirement is strictly **role-level**, not permission-based
- The current implementation already has the getUsersRoles utility and RequireRole component
- SuperAdmin users will now see the sidebar with their specific menu items instead of no sidebar
- Future enhancement: permission-based dynamic UI controls (e.g., CRUD toggle buttons)

---

## ✅ Acceptance Criteria

- [ ] SuperAdmin users see only: Dashboard, Organization Management, Org-Level User Admin, Help, and Profile
- [ ] Owner users see all operational menus plus User Management within their organization
- [ ] Member users see all operational menus except User Management
- [ ] The sidebar is visible for all user roles with appropriate menu items
- [ ] Menu items are properly filtered based on user role, including nested items
- [ ] Routes are protected by role-based guards to prevent unauthorized access
- [ ] Direct URL navigation to unauthorized routes is blocked
