# User Story: Custom Invitation Flow Implementation

## Description
As a system administrator, I want to implement a custom invitation flow without Auth0 dependency so that users can set up their passwords directly in our application, providing a more seamless onboarding experience.

## Acceptance Criteria
- Users receive invitation emails with a secure token link
- When clicking the link, frontend validates the invitation token with the backend
- Backend returns a temporary token for password setup (short-lived)
- Users are presented with a password setup form showing organization name and email
- Password must meet security requirements (min 8 chars, uppercase, lowercase, number, special character)
- After successful password setup, users are redirected to the login page
- Invitation tokens are securely stored and have expiration dates
- System handles expired or already used tokens appropriately
- Rate limiting is implemented for password setup attempts

## Frontend Tasks

### 1. Modify InvitationHandler Component
- Remove Auth0 loginWithRedirect call
- Create password setup form with:
  - Password field with strength validation
  - Confirm password field
  - Show/hide password toggle
  - Organization name display (if available)
  - Submit button with loading state
- Add password validation rules (minimum 8 chars, uppercase, lowercase, number, special character)
- Implement form submission to call backend API
- Add success/error message handling
- Implement redirect to login page or dashboard after successful password setup

### 2. Create Password Strength Indicator Component
- Implement visual password strength meter
- Display validation rules status (passed/failed)
- Show helpful messages for improving password strength

### 3. Update InvitationPage Component
- Modify to support the new password setup flow
- Add proper error handling for expired/invalid invitations
- Implement loading states during API calls

### 4. Add API Integration
- Create new API client function to call the password setup endpoint
- Handle API responses and error states
- Implement proper token handling

## Backend Tasks

### 1. Create Password Setup API Endpoint
- Implement POST /api/auth/setup-password endpoint
- Accept invitation token, organization ID, and password in request body
- Validate request parameters
- Return appropriate success/error responses

### 2. Implement Token Validation Logic
- Verify invitation token hasn't expired
- Check if token has already been used
- Validate organization exists
- Return appropriate error messages for invalid tokens

### 3. Implement User Account Creation
- Create new user account with provided password
- Hash password securely using appropriate algorithm
- Link user to organization
- Invalidate the invitation token after successful use
- Return user details or login redirect information

### 4. Add Database Schema Updates
- Create/modify table for storing invitation tokens
- Add expiration date field
- Add token status tracking (unused, used, expired)
- Add organization reference

### 5. Implement Security Measures
- Add rate limiting for password setup attempts
- Implement proper error logging
- Add email verification if needed
- Ensure secure token generation

### 6. Update Authentication Flow
- Modify login process to work without Auth0 for invited users
- Ensure proper session handling
- Update token validation middleware

## Dependencies & Assumptions
- Requires removal of Auth0 dependency for invitation flow
- Assumes email delivery system is already in place
- Frontend components will use Material-UI for consistency
- Password hashing will use industry-standard algorithms
- Rate limiting will be implemented at the API level

## Notes
- Consider adding a resend invitation feature
- Ensure proper error handling for network failures
- Add comprehensive logging for security auditing
- Consider implementing progressive password requirements based on organization settings