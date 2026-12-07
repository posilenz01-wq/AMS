# User Activation Workflow Tasks

This document outlines the tasks related to user activation workflow in the Asset Management System.

## User Story
As an administrator, I want the system to track user invitation status and activation so that I can monitor which invited users have completed their registration process.

## Acceptance Criteria
- After sending an invitation, the user is stored in the local database with "Invite Sent" status
- When a user completes signup and logs in for the first time, their status is updated to "Invite Accepted"
- Administrators can view the status of all invited users
- The system maintains accurate records of user activation status

## Backend Tasks

### API Endpoints

1. **Update User Me Endpoint**
   - Endpoint: `GET /api/v1/users/auth0/me`
   - Description: Modify the existing endpoint to check user status and update if inactive
   - Current Behavior: Returns user profile information based on Auth0 token
   - Updated Behavior:
     - Check if user exists in local DB
     - If user exists and status is "Invite Sent", update to "Invite Accepted"
     - Return user profile with updated status
   - Response Schema:
     ```json
     {
       "id": "user-uuid",
       "email": "user@example.com",
       "first_name": "John",
       "last_name": "Doe",
       "status": "Invite Accepted",
       "is_active": true,
       "company": {
         "id": "company-uuid",
         "name": "Company Name"
       },
       "roles": ["member"]
     }
     ```
   - Permissions: Requires valid Auth0 token

### Database Changes

1. **User Status Field**
   - Utilize existing status field or add a new one:
     ```python
     # Option 1: Use existing is_active field
     is_active = models.BooleanField(default=False)  # False = "Invite Sent", True = "Invite Accepted"
     
     # Option 2: Add explicit status field
     STATUS_CHOICES = (
         ('invite_sent', 'Invite Sent'),
         ('invite_accepted', 'Invite Accepted'),
     )
     status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='invite_sent')
     ```

2. **Database Queries**
   ```python
   # Query to find all users with "Invite Sent" status
   if using_is_active_field:
       pending_users = User.objects.filter(is_active=False)
   else:
       pending_users = User.objects.filter(status='invite_sent')
   
   # Query to find recently activated users
   if using_is_active_field:
       recently_activated = User.objects.filter(
           is_active=True,
           last_login__gte=timezone.now() - timezone.timedelta(days=7)
       )
   else:
       recently_activated = User.objects.filter(
           status='invite_accepted',
           last_login__gte=timezone.now() - timezone.timedelta(days=7)
       )
   ```

### Business Logic

1. **Update Auth0 Management Client**
   ```python
   # Modify the existing invite_user_to_org method in Auth0ManagementClient
   # File: backend/asset_management_system/middleware/auth0_management.py (line 259)
   
   def invite_user_to_org(self, email: str, name: str, org_id: str, inviter_email: str = None, role_name: str = 'user',
                          first_name: str = None, last_name: str = None, company_id: str = None) -> Dict[str, Any]:
       """
       Invite a user to an Auth0 organization and store in local database.
       
       Args:
           email: The invitee's email address.
           name: The invitee's full name.
           org_id: The ID of the organization to invite the user to.
           inviter_email: The email of the person sending the invitation (optional).
           role_name: The name of the role to assign (default: 'user').
           first_name: The invitee's first name (for local DB).
           last_name: The invitee's last name (for local DB).
           company_id: request.auth.payload.get('org_id') (for local DB).
           
       Returns:
           Dict[str, Any]: The invitation data from Auth0 and local user.
           
       Raises:
           Exception: If invitation fails.
       """
       try:
           # First create user in local database with "Invite Sent" status
           from apps.users.models import User
           
           # Parse first and last name from full name if not provided
           if not first_name or not last_name:
               name_parts = name.split(' ', 1)
               first_name = name_parts[0]
               last_name = name_parts[1] if len(name_parts) > 1 else ''
           
           # Create user in local database
           user = User.objects.create(
               email=email,
               first_name=first_name,
               last_name=last_name,
               company_id=company_id,
               is_active=False,  # "Invite Sent" status
               invitation_sent_at=timezone.now()
           )
           
           # Now proceed with Auth0 invitation
           token = self.get_token()
           
           # Get role ID if role_name is provided
           role_ids = []
           if role_name:
               role_id = self.get_role_id(role_name)
               if not role_id:
                   logger.error(f"Role '{role_name}' not found in Auth0")
                   raise ValueError(f"Role '{role_name}' not found in Auth0")
               role_ids.append(role_id)
           
           # Get connection ID for Username-Password-Authentication
           connection_id = self._get_connection_id('Username-Password-Authentication')
           if not connection_id:
               raise ValueError("Connection 'Username-Password-Authentication' not found in Auth0")
           
           # Prepare invitation data
           invitation_data = {
               "invitee": {
                   "email": email
               },
               "client_id": getattr(settings, 'AUTH0_CLIENT_ID', None),
               "connection_id": connection_id,
               "send_invitation_email": True
           }
           
           # Add inviter if provided
           if inviter_email:
               invitation_data["inviter"] = {
                   "name": inviter_email
               }
           else:
               invitation_data["inviter"] = {
                   "name": "System Administrator"
               }
           
           # Add roles if any
           if role_ids:
               invitation_data["roles"] = role_ids
           
           # Send invitation
           response = requests.post(
               f"{self.audience}organizations/{org_id}/invitations",
               json=invitation_data,
               headers={
                   'Content-Type': 'application/json',
                   'Authorization': f'Bearer {token}'
               }
           )
           
           response.raise_for_status()
           invitation_data = response.json()
           
           # Update user with Auth0 invitation data
           user.auth0_invitation_id = invitation_data.get('id')
           user.save()
           
           # Return combined data
           return {
               **invitation_data,
               'local_user_id': str(user.id)
           }
           
       except Exception as e:
           logger.error(f"Failed to invite user to Auth0 organization: {str(e)}")
           if hasattr(e, 'response') and e.response is not None:
               logger.error(f"Auth0 response: {e.response.text}")
           raise
   ```

2. **User Activation in Me Endpoint**
   ```python
   def get_user_me(request):
       # Get Auth0 user ID from token (in the 'sub' field)
       # Token format example:
       # {
       #   "iss": "https://dev-1e3t2blzv1nutyh0.us.auth0.com/",
       #   "sub": "auth0|68544cfa85286e2cc3cc9e39",
       #   "aud": ["https://dev-1e3t2blzv1nutyh0.us.auth0.com/api/v2/", "..."],
       #   "iat": 1750699024,
       #   "exp": 1750785424,
       #   "scope": "openid profile email offline_access",
       #   "org_id": "org_ZtH3Ow3G56tlFk36",
       #   "azp": "nMiqNpr9wXDOJieBV5DLLhGGhqEVXtn0"
       # }
       
       # Extract user ID from the 'sub' field
       auth0_user_id = request.auth.payload.get('sub')
       org_id = request.auth.payload.get('org_id')  # Auth0's org_id maps to company_id in our system
       
       try:
           # Find user in database by Auth0 ID
           user = User.objects.get(auth0_user_id=auth0_user_id)
           
           # Check if user status is "Invite Sent"
           if not user.is_active:  # Or if status == 'invite_sent'
               # Update user status to "Invite Accepted"
               user.is_active = True  # Or status = 'invite_accepted'
               user.last_login = timezone.now()
               user.invitation_accepted_at = timezone.now()
               user.save()
               
               logger.info(f"User {user.email} activated after accepting invitation. Auth0 ID: {auth0_user_id}, Org ID: {org_id}")
           
           # Serialize and return user data
           serializer = UserSerializer(user)
           return Response(serializer.data)
           
       except User.DoesNotExist:
           # Handle case where user exists in Auth0 but not in local DB
           # This might happen for users created directly in Auth0
           # Note: org_id from Auth0 is mapped to company_id in our local database
           return create_user_from_auth0(auth0_user_id, company_id=org_id)
   ```

## Frontend Tasks

1. **User Status Indicator**
   - Add status indicator to user list view
   - Display "Invite Sent" or "Invite Accepted" based on user status
   - Use appropriate styling (green for accepted, amber for pending)

2. **User Invitation Status Tracking**
   - Update user invitation form to show confirmation of invitation sent
   - Add invitation tracking section to user management dashboard
   - Display metrics for:
     - Total invitations sent
     - Pending acceptances
     - Recently activated users

3. **API Integration**
   - Ensure the frontend calls `/api/v1/users/auth0/me` after Auth0 authentication
   - Handle the updated user status in the response
   - Update UI based on user activation status

4. **User List View Updates**
   - Add filter for invitation status
   - Add column for invitation date
   - Add column for acceptance date (if accepted)
   - Add ability to resend invitations for users with "Invite Sent" status

## Dependencies & Assumptions

1. **Prerequisites**
   - Auth0 tenant is already configured for user invitations
   - The `/api/v1/users/auth0/me` endpoint exists and is called after authentication
   - Frontend already handles Auth0 authentication flow

2. **Cross-team Dependencies**
   - Frontend team needs to ensure `/api/v1/users/auth0/me` is called after authentication
   - Backend team needs to update the endpoint to check and update user status
   - Design team must provide mockups for status indicators and filters

## Implementation Notes

1. This implementation leverages the existing authentication flow where:
   - Admin invites a user (status: "Invite Sent")
   - User receives and accepts invitation
   - User completes Auth0 signup
   - Frontend receives Auth0 token and calls `/api/v1/users/auth0/me`
   - Backend updates user status to "Invite Accepted"

2. The Auth0 token contains important information for user identification:
   - The `sub` field contains the Auth0 user ID (e.g., "auth0|68544cfa85286e2cc3cc9e39")
   - The `org_id` field contains the organization ID (e.g., "org_ZtH3Ow3G56tlFk36")
   - Auth0's `org_id` should be mapped to `company_id` in our local database
   - These fields should be used to look up and verify the user in the local database

3. The implementation focuses on modifying the existing `/api/v1/users/auth0/me` endpoint rather than creating new endpoints or Auth0 Actions

4. Consider these edge cases:
   - User receives multiple invitations
   - User exists in Auth0 but not in local database
   - Network issues during status update
   - Token doesn't contain expected fields
   - User belongs to multiple organizations

5. Add comprehensive logging for status changes to track the user activation process:
   - Log Auth0 user ID and organization ID
   - Log timestamp of status change
   - Log any errors or exceptional conditions

6. Consider adding a dashboard for administrators to monitor invitation status