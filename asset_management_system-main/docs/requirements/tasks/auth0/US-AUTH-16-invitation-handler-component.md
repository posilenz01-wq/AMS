# Task: Modify InvitationHandler Component

## Description
Modify the InvitationHandler component to replace Auth0 authentication with a custom password setup form for invited users.
```
frontend/src/components/auth/InvitationDetector.tsx

frontend/src/components/auth/InvitationHandler.tsx
```

## User Story Reference
US-AUTH-15-custom-invitation-flow

## Frontend Tasks

### 1. Remove Auth0 Dependencies

- Remove `useAuth0` import and hook usage
- Remove `loginWithRedirect` call and related code
- Update component state management to handle the new flow

### 2. Implement Invitation Validation
- Extract invitation token and organization ID from URL parameters
- Create API call to validate invitation:
  ```tsx
  // In a separate API file
  export const validateInvitation = async (data: {
    invitation: string;
    organization: string;
  }): Promise<ValidateInvitationResponse> => {
    const response = await fetch('/api/v1/users/auth0/validate-invitation', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(data)
    });
    
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || 'Failed to validate invitation');
    }
    
    return response.json();
  };
  ```
- Store temporary token in component state (not localStorage)
- Handle validation errors (expired, already used, invalid)

### 3. Create Password Setup Form
- Implement form with the following fields for style use exising style guides:
  ```tsx
  // Form structure
  <form onSubmit={handleSubmit}>
    <UserEmailDisplay value={userEmail} />
    <OrganizationNameDisplay value={orgName} />
    <PasswordField />
    <ConfirmPasswordField />
    <PasswordStrengthIndicator />
    <SubmitButton />
  </form>
  ```
- UI Should follow yup validaitons
- Display user email (non-editable) from validation response
- Display organization name (non-editable) from validation response
- Add password input field with:
  - Label and helper text
  - Error state handling
  - Show/hide password toggle button
  - Proper accessibility attributes
  - Focus management

- Add confirm password field with:
  - Matching validation against password field
  - Error state for non-matching passwords
  - Show/hide password toggle button

- Add submit button with:
  - Loading state during API calls
  - Disabled state when form is invalid
  - Clear call-to-action text

### 3. Implement Password Validation
- Create password validation logic with the following rules:
  - Minimum 8 characters
  - At least one uppercase letter
  - At least one lowercase letter
  - At least one number
  - At least one special character
  - No common passwords or patterns

- Implement real-time validation feedback:
  ```tsx
  // Example validation function
  const validatePassword = (password: string): ValidationResult => {
    const results = {
      length: password.length >= 8,
      uppercase: /[A-Z]/.test(password),
      lowercase: /[a-z]/.test(password),
      number: /[0-9]/.test(password),
      special: /[^A-Za-z0-9]/.test(password),
      isValid: false
    };
    
    results.isValid = Object.values(results).every(v => v === true);
    return results;
  };
  ```

### 4. Create Password Strength Indicator
- Implement visual strength meter that updates in real-time
- Show validation rules with checkmarks for passed rules
- Use color coding for strength levels (weak, medium, strong)
- Provide helpful messages for improving password strength

### 5. Handle Form Submission
- Create form submission handler using the temporary token:
  ```tsx
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isFormValid) return;
    
    setIsSubmitting(true);
    try {
      const response = await setupPassword({
        password: password,
        tempToken: tempToken // From validation response
      });
      
      // Handle successful response
      setSuccess(true);
      
      // Store access token if returned
      if (response.accessToken) {
        // Store token in secure storage
        // This depends on your auth management approach
      }
      
      // Redirect after delay
      setTimeout(() => {
        navigate('/login');
      }, 2000);
    } catch (error) {
      // Handle error cases
      setError(getErrorMessage(error));
    } finally {
      setIsSubmitting(false);
    }
  };
  ```

### 6. Implement API Integration
- Create API call function to setup password:
  ```tsx
  // In a separate API file
  export const setupPassword = async (data: {
    password: string;
    tempToken: string;
  }): Promise<SetupPasswordResponse> => {
    const response = await fetch('/api/v1/users/auth0/setup-password', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${data.tempToken}`
      },
      body: JSON.stringify({
        password: data.password
      })
    });
    
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || 'Failed to setup password');
    }
    
    return response.json();
  };
  ```

### 7. Add Success/Error States
- Implement success message display after successful password setup
- Create error message component for displaying API errors
- Handle specific error cases:
  - Expired invitation
  - Already used invitation
  - Invalid token
  - Password requirements not met
  - Rate limiting errors

### 8. Add Organization Name Display
- Extract and display organization name from URL parameters
- Style organization name to be prominent in the UI
- Handle cases where organization name is not available

### 9. Implement Redirect Logic
- Add redirect to login page after successful password setup
- Alternatively, redirect to dashboard if auto-login is implemented
- Add loading state during redirect

## API Contract

### Validate Invitation

#### Request
```
POST /api/v1/users/auth0/validate-invitation
Content-Type: application/json

{
  "invitation": "string",
  "organization": "string"
}
```

#### Success Response
```
HTTP/1.1 200 OK
Content-Type: application/json

{
  "success": true,
  "tempToken": "string",
  "userEmail": "user@example.com",
  "orgName": "Organization Name",
  "expiresIn": 900
}
```

#### Error Responses
```
HTTP/1.1 400 Bad Request
Content-Type: application/json

{
  "success": false,
  "message": "Invalid invitation format"
}
```

```
HTTP/1.1 404 Not Found
Content-Type: application/json

{
  "success": false,
  "message": "Invitation not found or expired"
}
```

```
HTTP/1.1 409 Conflict
Content-Type: application/json

{
  "success": false,
  "message": "Invitation has already been used"
}
```

### Setup Password

#### Request
```
POST /api/v1/users/auth0/setup-password
Content-Type: application/json
Authorization: Bearer <tempToken>

{
  "password": "string"
}
```

#### Success Response
```
HTTP/1.1 200 OK
Content-Type: application/json

{
  "success": true,
  "message": "Password setup successful",
  "accessToken": "string",
  "user": {
    "id": "string",
    "email": "string",
    "firstName": "string",
    "lastName": "string"
  },
  "redirect": "/login"
}
```

#### Error Responses
```
HTTP/1.1 400 Bad Request
Content-Type: application/json

{
  "success": false,
  "message": "Invalid password format",
  "errors": {
    "password": ["Password must be at least 8 characters"]
  }
}
```

```
HTTP/1.1 401 Unauthorized
Content-Type: application/json

{
  "success": false,
  "message": "Invalid or expired temporary token"
}
```

```
HTTP/1.1 429 Too Many Requests
Content-Type: application/json

{
  "success": false,
  "message": "Too many attempts. Please try again later."
}
```

## Dependencies & Assumptions
- Requires backend API endpoint to be implemented first
- Assumes React Hook Form or similar for form management
- Material-UI components will be used for UI consistency
- Password validation will happen on both client and server