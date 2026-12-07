# User Story: Auth0 Organization to Company Integration

**User Story ID:** US-AUTH-12

**User Story:** As a system administrator, I want the system to automatically create a company record in our database when an Auth0 organization is created, so that company users can be properly managed in the system.

**Acceptance Criteria:**
1. When an Auth0 organization is created, a corresponding company record is created in our database
2. The Auth0 organization ID is stored in the company record for future reference
3. The company admin is invited to the Auth0 organization
4. If Auth0 organization creation fails, any created company record should be deleted
5. The system should handle any Auth0 API errors gracefully

## Backend Tasks

### API Integration
1. Create a new endpoint to handle Auth0 organization to company creation
   - Import the Auth0 management client in the views file
   - Create a new API endpoint that accepts Auth0 organization data
   - Create a company record based on the Auth0 organization data
   - Store the Auth0 organization ID in the company record

### Database Changes
1. Add a new field to the Company model to store the Auth0 organization ID
   - Add `auth0_organization_id` field to the Company model
   - Create and run a migration to update the database schema
   - Update the CompanySerializer to include the new field

### Business Logic
1. Integrate the existing Auth0 organization creation function with company creation
   ```python
   # In the new API endpoint
   try:
       # Create Auth0 organization
       auth0_org = auth0_management.create_organization_and_invite_admin(
           org_name=f"org_{uuid.uuid4()}",  # Create a unique org name
           org_display_name=request.data.get('name'),
           admin_email=request.data.get('admin_email')
       )
       
       # Create company record
       company_data = {
           'name': request.data.get('name'),
           'description': request.data.get('description'),
           'auth0_organization_id': auth0_org.get('organization_id'),
           # Other company fields as needed
       }
       
       serializer = CompanySerializer(data=company_data, context={'request': request})
       if serializer.is_valid():
           company = serializer.save()
           return Response(serializer.data, status=status.HTTP_201_CREATED)
       else:
           # If company creation fails, delete the Auth0 organization
           # This would require implementing a delete organization function in Auth0 management
           return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
   except Exception as e:
       # Log the error
       logger.error(f"Failed to create Auth0 organization: {str(e)}")
       return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
   ```

### Error Handling
1. Implement proper error handling for Auth0 API calls
   - Catch and log specific Auth0 API exceptions
   - If Auth0 organization creation fails, return appropriate error response
   - If company creation fails after successful Auth0 organization creation, delete the Auth0 organization
   - Add appropriate logging for troubleshooting

## Frontend Tasks

### UI Updates
1. Update the company creation form to include admin email field
   - Add a new field for admin email in `CompanyForm.tsx`
   - Make the field required when creating a new company
   - Add validation for the email format

### Service Integration
1. Update the company creation service to send admin email
   - Modify the company creation API call to include admin email
   - Handle any errors returned from the backend

### Error Handling
1. Implement proper error handling in the frontend
   - Display appropriate error messages if Auth0 organization creation fails
   - Allow the user to retry the Auth0 organization creation if it fails

## Dependencies & Assumptions

### Prerequisites
- Auth0 Management API is properly configured and accessible
- Auth0 organization creation function is already implemented and working
- Company creation API endpoints are already implemented and working

### Cross-team Dependencies
- Auth0 team may need to be consulted for any specific organization creation requirements

### Rollback Mechanism
1. Implement a rollback mechanism for failed operations
   - Create a function to delete Auth0 organization if company creation fails
   - Create a function to delete company record if subsequent operations fail
   - Ensure all operations are properly logged for audit purposes

### Testing
1. Create comprehensive tests for the integration
   - Test successful Auth0 organization and company creation
   - Test handling of Auth0 API errors
   - Test rollback mechanism when company creation fails
   - Test error handling for various edge cases

## Auth0 Management Tasks

### Organization Management
1. Enhance the Auth0 management client to support organization deletion
   ```python
   def delete_organization(self, org_id: str) -> bool:
       """
       Delete an organization in Auth0.
       
       Args:
           org_id: The ID of the organization to delete.
           
       Returns:
           bool: True if successful, False otherwise.
           
       Raises:
           Exception: If organization deletion fails.
       """
       try:
           token = self.get_token()
           
           # Delete organization in Auth0
           response = requests.delete(
               f"{self.audience}organizations/{org_id}",
               headers={
                   'Authorization': f'Bearer {token}'
               }
           )
           
           response.raise_for_status()
           return True
           
       except Exception as e:
           logger.error(f"Failed to delete organization in Auth0: {str(e)}")
           if hasattr(e, 'response') and e.response is not None:
               logger.error(f"Auth0 response: {e.response.text}")
           raise
   ```