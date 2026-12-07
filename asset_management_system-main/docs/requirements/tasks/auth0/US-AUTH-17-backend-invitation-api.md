# Task: Implement Backend Invitation API

## Description
Create new API endpoints and supporting backend logic to handle user invitation password setup without Auth0 dependency, using a two-step validation and setup process. Auth0 will still send the initial invitation email, but when users click the invitation link, our frontend will intercept it and use our custom backend API for validation and password setup.

## User Story Reference
US-AUTH-15-custom-invitation-flow

## Backend Tasks

### 1. Create Invitation Validation API Endpoint
- Implement new endpoint: `POST /api/auth/validate-invitation`
- Create controller/view function to handle the request:
  ```python
  # Example Django view
  @api_view(['POST'])
  def validate_invitation(request):
      invitation_token = request.data.get('invitation')
      organization_id = request.data.get('organization')
      
      # Validate inputs
      if not all([invitation_token, organization_id]):
          return Response(
              {'success': False, 'message': 'Missing required fields'},
              status=status.HTTP_400_BAD_REQUEST
          )
      
      # Validate invitation
      user, error = validate_invitation_token(invitation_token, organization_id)
      if error:
          return Response(
              {'success': False, 'message': error},
              status=status.HTTP_400_BAD_REQUEST
          )
      
      # Generate temporary token for password setup
      temp_token = generate_temporary_token(user)
      
      # Get organization name
      organization = Organization.objects.get(id=organization_id)
      organization_name = organization.name
      
      return Response({
          'success': True,
          'tempToken': temp_token,
          'userEmail': user.email,
          'orgName': organization_name,
          'expiresIn': 900  # 15 minutes in seconds
      })
  ```
- Add URL routing configuration
- Implement request validation
- Add rate limiting middleware

### 2. Create Password Setup API Endpoint
- Implement new endpoint: `POST /api/auth/setup-password`
- Create controller/view function to handle the request:
  ```python
  # Example Django view
  @api_view(['POST'])
  def setup_password(request):
      # Extract token from Authorization header
      auth_header = request.headers.get('Authorization', '')
      if not auth_header.startswith('Bearer '):
          return Response(
              {'success': False, 'message': 'Invalid authorization header'},
              status=status.HTTP_401_UNAUTHORIZED
          )
      
      temp_token = auth_header[7:]  # Remove 'Bearer ' prefix
      password = request.data.get('password')
      
      # Validate inputs
      if not password:
          return Response(
              {'success': False, 'message': 'Missing password'},
              status=status.HTTP_400_BAD_REQUEST
          )
      
      # Validate temporary token
      user = validate_temporary_token(temp_token)
      if not user:
          return Response(
              {'success': False, 'message': 'Invalid or expired token'},
              status=status.HTTP_401_UNAUTHORIZED
          )
      
      # Validate password
      password_errors = validate_password(password)
      if password_errors:
          return Response({
              'success': False,
              'message': 'Invalid password format',
              'errors': {'password': password_errors}
          }, status=status.HTTP_400_BAD_REQUEST)
      
      # Set user password and activate account
      user, error = complete_user_invitation(user, password)
      if error:
          return Response(
              {'success': False, 'message': error},
              status=status.HTTP_400_BAD_REQUEST
          )
      
      # Generate access token for the new user
      access_token = generate_access_token(user)
      
      return Response({
          'success': True,
          'message': 'Password setup successful',
          'accessToken': access_token,
          'user': {
              'id': str(user.id),
              'email': user.email,
              'firstName': user.first_name,
              'lastName': user.last_name
          },
          'redirect': '/login'
      })
  ```
- Add URL routing configuration
- Implement request validation
- Add rate limiting middleware

### 3. Use Existing User Model for Invitation Tracking
- Utilize existing fields in the User model:
  ```python
  # Example of existing User model fields
  # auth0_invitation_id - stores the invitation token
  # invitation_sent_at - stores when the invitation was sent
  # invitation_accepted_at - stores when the invitation was accepted
  ```
- Create utility functions to work with existing fields:
  ```python
  def is_invitation_valid(user):
      # Check if invitation exists and hasn't been accepted
      return (
          user.auth0_invitation_id is not None and 
          user.invitation_sent_at is not None and
          user.invitation_accepted_at is None
      )
      
  def is_invitation_expired(user, expiration_days=7):
      # Check if invitation has expired
      if not user.invitation_sent_at:
          return True
          
      expiration_date = user.invitation_sent_at + timezone.timedelta(days=expiration_days)
      return timezone.now() > expiration_date
  ```
- Implement token validation using existing fields
- No new database schema or migrations needed

### 4. Implement Temporary Token Management
- Create cache-based storage for temporary tokens:
  ```python
  # Example using Django cache
  def generate_temporary_token(user):
      # Generate a secure random token
      token = secrets.token_urlsafe(32)
      
      # Store in cache with 15-minute expiration
      cache_key = f"temp_token:{token}"
      cache_data = {
          'user_id': user.id,
          'email': user.email,
          'created_at': timezone.now().isoformat()
      }
      cache.set(cache_key, json.dumps(cache_data), timeout=900)  # 15 minutes
      
      return token
  
  def validate_temporary_token(token):
      cache_key = f"temp_token:{token}"
      cached_data = cache.get(cache_key)
      
      if not cached_data:
          return None
      
      data = json.loads(cached_data)
      
      try:
          user = User.objects.get(id=data['user_id'])
          if is_invitation_valid(user) and not is_invitation_expired(user):
              return user
      except User.DoesNotExist:
          pass
      
      return None
  ```
- Implement secure token generation
- Add token expiration (15 minutes)
- Implement token invalidation after use

### 5. Implement Invitation Token Validation
- Create service to validate invitation tokens:
  ```python
  def validate_invitation_token(token, organization_id):
      try:
          # Find user with matching invitation token
          user = User.objects.get(auth0_invitation_id=token)
          
          # Check if user belongs to the specified organization
          user_org = UserOrganization.objects.filter(
              user=user, 
              organization_id=organization_id
          ).first()
          
          if not user_org:
              return None, "User not associated with this organization"
              
      except User.DoesNotExist:
          return None, "Invitation not found"
      
      # Check if invitation has been accepted
      if user.invitation_accepted_at:
          return None, "Invitation has already been used"
      
      # Check if invitation has expired
      if is_invitation_expired(user):
          return None, "Invitation has expired"
      
      return user, None
  ```
- Add organization validation
- Implement secure token comparison
- Add comprehensive error handling

### 6. Implement User Account Activation
- Create service to handle user activation:
  ```python
  def complete_user_invitation(user, password):
      try:
          # Start a transaction
          with transaction.atomic():
              # Set password securely
              user.set_password(password)
              
              # Mark invitation as accepted
              user.invitation_accepted_at = timezone.now()
              
              # Activate user account if needed
              user.is_active = True
              
              # Save changes
              user.save()
              
              # Assign Member role to the user
              if user.company:
                  # Find the Member role for this company
                  member_role = Role.objects.filter(
                      company=user.company,
                      name__iexact='Member'  # Case-insensitive match for 'Member'
                  ).first()
                  
                  if member_role:
                      # Check if user already has this role
                      existing_assignment = UserRoleAssignment.objects.filter(
                          user=user,
                          role=member_role
                      ).exists()
                      
                      if not existing_assignment:
                          # Create role assignment
                          UserRoleAssignment.objects.create(
                              user=user,
                              role=member_role,
                              created_by=user  # Self-assigned
                          )
                          logger.info(f"Assigned Member role to user {user.email}")
                  else:
                      logger.warning(f"Member role not found for company {user.company.name}")
              
              # Invalidate any temporary tokens for this user
              # This depends on your token storage implementation
              
          return user, None
      except Exception as e:
          return None, f"Error setting up user account: {str(e)}"
  ```
- Implement secure password hashing
- Add transaction management to ensure data consistency
- Update user status and organization relationship
- Assign Member role by default by checking user_role table with company_id

### 7. Implement Password Validation
- Create password validation service:
  ```python
  def validate_password(password):
      errors = []
      
      if len(password) < 8:
          errors.append("Password must be at least 8 characters")
      
      if not any(c.isupper() for c in password):
          errors.append("Password must contain at least one uppercase letter")
      
      if not any(c.islower() for c in password):
          errors.append("Password must contain at least one lowercase letter")
      
      if not any(c.isdigit() for c in password):
          errors.append("Password must contain at least one number")
      
      if not any(c in "!@#$%^&*()-_=+[]{}|;:,.<>?/" for c in password):
          errors.append("Password must contain at least one special character")
      
      return errors
  ```
- Add common password check against dictionary
- Implement password strength scoring
- Add configurable password policy

### 8. Implement Rate Limiting
- Add rate limiting middleware:
  ```python
  # Example using Django Rest Framework
  from rest_framework.throttling import AnonRateThrottle
  
  class InvitationValidationThrottle(AnonRateThrottle):
      rate = '10/hour'  # Limit to 10 validation attempts per hour per IP
      
  class PasswordSetupThrottle(AnonRateThrottle):
      rate = '5/hour'  # Limit to 5 password setup attempts per hour per IP
  ```
- Configure rate limits based on IP address
- Add rate limit headers to responses
- Implement exponential backoff for repeated failures

### 9. Keep Existing Invitation Creation Process
- Continue using the existing `Auth0UserInviteView` (located at `backend/apps/users/views.py:297`) for sending invitations
- Auth0 will send the invitation email with their URL
- When users click the invitation link, our frontend will intercept it and use our custom backend API for validation and password setup
- No changes needed to the invitation creation process

### 10. Add Logging and Monitoring
- Implement comprehensive logging:
  ```python
  import logging
  logger = logging.getLogger(__name__)
  
  # In the view
  logger.info(f"Invitation validation attempt for token {invitation_token[:8]}...")
  logger.info(f"Password setup attempt for user {user.email}")
  
  # For security events
  logger.warning(f"Failed invitation validation: {error}")
  logger.warning(f"Failed password setup attempt: {error}")
  ```
- Add audit trail for security events
- Implement monitoring for failed attempts
- Create admin dashboard for invitation status

### 11. Write Unit and Integration Tests
- Create unit tests for token validation:
  ```python
  def test_validate_expired_token(self):
      # Create user with expired invitation
      expired_date = timezone.now() - timezone.timedelta(days=8)
      user = User.objects.create(
          email="test@example.com",
          auth0_invitation_id="test_token",
          invitation_sent_at=expired_date,
          invitation_accepted_at=None
      )
      
      # Create organization relationship
      UserOrganization.objects.create(
          user=user,
          organization=self.organization,
          role="user"
      )
      
      # Test validation
      result, error = validate_invitation_token("test_token", self.organization.id)
      self.assertIsNone(result)
      self.assertEqual(error, "Invitation has expired")
  ```
- Add integration tests for API endpoints
- Test rate limiting functionality
- Create test cases for error scenarios

## API Contract

### Validate Invitation

#### Request
```
POST /api/auth/validate-invitation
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
POST /api/auth/setup-password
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
- Assumes Django/DRF backend architecture
- Uses existing User model with invitation tracking fields (auth0_invitation_id, invitation_sent_at, invitation_accepted_at)
- Auth0 will continue to send invitation emails via the existing `Auth0UserInviteView` (backend/apps/users/views.py:297)
- Password hashing will use Django's built-in password hashing
- Email sending functionality is already implemented
- Organization model already exists
- Role model exists with a "Member" role for each company
- Cache system is available for temporary token storage