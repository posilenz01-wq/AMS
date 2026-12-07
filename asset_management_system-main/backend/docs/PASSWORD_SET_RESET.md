# Password Set / Reset — Implementation Guide (AMS)

This document describes the step-by-step implementation for setting and resetting
passwords for the two user management types supported in AMS.

## User Management Types

| Type | Description |
|---|---|
| **Admin Managed User** | Admin creates the username and initial password, then shares it with the user. |
| **Self-Administered User** | An invite is sent to the user, and the user sets their own initial password. |

---

## 1. Admin Managed User

### 1.1 Create User Flow

**Trigger:** Admin creates a new user.

**Steps:**
1. Admin fills in user details and sets an **initial password** for the user.
2. Admin clicks **Submit**.
3. System registers the user.
4. On successful registration, the system **automatically downloads an Excel file** containing:
   - `Organization`
   - `User Email`
   - `Password`
5. Admin shares this Excel file with the user through an appropriate offline/secure channel.

**Implementation checklist:**
- [ ] Add password input field to the Create User form (with initial value set by admin).
- [ ] On successful `Submit`/user-registration API response, trigger Excel generation and download.
- [ ] Excel export must include exactly 3 columns: `Organization`, `User Email`, `Password`.
- [ ] Ensure the password value is included in the export only at time of generation (not persisted/logged elsewhere in plain text).
- [ ] Confirm download happens automatically — no separate "export" action required by admin.

### 1.2 View User Flow (Password Reset)

**Trigger:** Admin opens View User screen for an existing Admin Managed user.

**Steps:**
1. Admin navigates to **View User**.
2. Password field is **not visible/retrievable** — admin cannot view the existing password.
3. To change the password, admin switches to **Edit mode**.
4. Admin clicks **Reset Password**.
5. System resets the password (e.g., generates/sets a new password).
6. As with the create flow, the system **automatically downloads an Excel file** with:
   - `Organization`
   - `User Email`
   - `Password` (new password)
7. Admin shares the updated Excel file with the user.

**Implementation checklist:**
- [ ] Ensure the password field is masked/omitted entirely in View mode (no "reveal" option).
- [ ] Add **Reset Password** button, visible only in Edit mode.
- [ ] On click, call reset-password API/logic and generate a new password.
- [ ] Trigger the same Excel auto-download behavior as the Create User flow.
- [ ] Confirm old password is invalidated once reset is confirmed.

---

## 2. Self-Administered User

### 2.1 Invite Sent — User Yet to Register

**Trigger:** User has been invited but has not yet accepted/set their password.

**Steps:**
1. Admin can trigger **Resend Invite** from either:
   - **List View** screen, or
   - **View User** screen.
2. Clicking Resend Invite re-sends the invitation email/link to the user.

**Implementation checklist:**
- [ ] Add **Resend Invite** action/button on the List View screen (per-row action).
- [ ] Add **Resend Invite** action/button on the View User screen.
- [ ] Resend Invite should only be available/visible while the user's status is "Invited / Not yet registered."
- [ ] Clicking Resend Invite re-triggers the invitation email flow (same or refreshed invite link/token).
- [ ] Provide confirmation feedback to admin (e.g., toast/notification) once invite is resent.

### 2.2 Invitation Accepted — User Signed In

**Trigger:** User has accepted the invite, set their password, and is an active user.

**Steps:**
1. If the user needs to reset their password, they use the **Forgot Password** option on the **Login screen**.
2. Standard forgot-password flow is followed (e.g., email verification link, reset form).

**Implementation checklist:**
- [ ] Ensure **Forgot Password** link is present on the Login screen.
- [ ] Forgot Password flow is self-service — no admin action or Excel export required.
- [ ] Admin has no ability to view or reset password for this user state (handled entirely by the user).

---

## Summary Table

| User Type | Scenario | Trigger | Password Handling |
|---|---|---|---|
| Admin Managed | New user created | Admin clicks Submit | Excel auto-downloaded (Org, Email, Password) |
| Admin Managed | Existing user, password change | Admin clicks Reset Password (Edit mode) | Excel auto-downloaded (Org, Email, new Password) |
| Self-Administered | Invite not yet accepted | Admin clicks Resend Invite (List/View) | Invite email resent |
| Self-Administered | Invite accepted, user active | User clicks Forgot Password (Login screen) | Standard self-service reset flow |

## Key Implementation Notes
- Admins **never** have visibility into an existing password — only the ability to reset it.
- Excel download is **automatic**, not a manual export step, for both Create and Reset actions on Admin Managed users.
- Self-Administered users are fully self-service once their invite is accepted; admin involvement is limited to resending invites before acceptance.
