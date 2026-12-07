# US-SCH-DC-05: Assign Schedule to User Group - Task Breakdown

## User Story
**As a** user,  
**I want to** assign schedules to specific user groups,  
**So that** the right teams are responsible for the activities.

## Acceptance Criteria
- Given I am creating or editing a schedule
- When I configure the assignment settings
- Then I should be able to select a user group from a dropdown list
- And the dropdown should only show user groups that have access to the selected asset's location and category
- And the system should validate that a user group is selected
- And the assignment should be saved with the schedule

## Backend Tasks

### Database Changes
1. Update the `Schedule` table to include user group assignment:
   ```sql
   ALTER TABLE Schedule
   ADD COLUMN userGroupId UUID REFERENCES UserGroup(userGroupId);
   ```

2. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_schedule_user_group ON Schedule(userGroupId);
   ```

### API Endpoints

1. Create an API endpoint to assign a user group to a schedule:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/schedules/{schedule_id}/assignment`
   - **Request Schema**:
     ```json
     {
       "userGroupId": "uuid"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "scheduleId": "uuid",
       "name": "string",
       "description": "string",
       "activityTypeId": "uuid",
       "assetId": "uuid",
       "locationId": "uuid",
       "userGroupId": "uuid",
       "userGroup": {
         "userGroupId": "uuid",
         "name": "string"
       },
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Create an API endpoint to get eligible user groups for a schedule:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/schedules/{schedule_id}/eligible-user-groups`
   - **Response Schema**:
     ```json
     [
       {
         "userGroupId": "uuid",
         "name": "string",
         "description": "string",
         "memberCount": "integer"
       }
     ]
     ```

### Business Logic

1. Implement schedule assignment service:
   ```python
   def assign_user_group_to_schedule(company_id, schedule_id, assignment_data, current_user):
       # Validate required fields
       if 'userGroupId' not in assignment_data or not assignment_data['userGroupId']:
           raise ValidationError("User group ID is required")
       
       # Check if schedule exists and belongs to the company
       schedule = db.get_one('Schedule', {
           'scheduleId': schedule_id,
           'companyId': company_id
       })
       
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # Check if user group exists and belongs to the company
       user_group = db.get_one('UserGroup', {
           'userGroupId': assignment_data['userGroupId'],
           'companyId': company_id
       })
       
       if not user_group:
           raise ValidationError("Invalid user group")
       
       # Check if user group has access to the asset's location and category
       asset = db.get_one('Asset', {
           'assetId': schedule['assetId']
       })
       
       if not has_access_to_asset(user_group['userGroupId'], asset):
           raise ValidationError("User group does not have access to the selected asset")
       
       # Update schedule with user group assignment
       update_data = {
           'userGroupId': assignment_data['userGroupId'],
           'updatedBy': current_user.id,
           'updatedAt': datetime.now()
       }
       
       db.update('Schedule', {'scheduleId': schedule_id}, update_data)
       
       # Return updated schedule
       return get_schedule_by_id(company_id, schedule_id)
   ```

2. Implement logic to get eligible user groups:
   ```python
   def get_eligible_user_groups(company_id, schedule_id):
       # Get schedule details
       schedule = db.get_one('Schedule', {
           'scheduleId': schedule_id,
           'companyId': company_id
       })
       
       if not schedule:
           raise NotFoundError("Schedule not found")
       
       # Get asset details
       asset = db.get_one('Asset', {
           'assetId': schedule['assetId']
       })
       
       if not asset:
           raise NotFoundError("Asset not found")
       
       # Get user groups that have access to the asset's location and category
       query = """
       SELECT ug.userGroupId, ug.name, ug.description, 
              (SELECT COUNT(*) FROM UserGroupMember WHERE userGroupId = ug.userGroupId) as memberCount
       FROM UserGroup ug
       JOIN UserGroupAccess uga ON ug.userGroupId = uga.userGroupId
       WHERE ug.companyId = %s
       AND (
           (uga.locationId = %s OR uga.locationId IS NULL)
           AND
           (uga.categoryId = %s OR uga.categoryId IS NULL)
       )
       ORDER BY ug.name
       """
       
       user_groups = db.execute_query(query, [
           company_id,
           asset['locationId'],
           asset['categoryId']
       ])
       
       return user_groups
   ```

3. Implement helper function to check if a user group has access to an asset:
   ```python
   def has_access_to_asset(user_group_id, asset):
       # Check if user group has access to the asset's location and category
       access = db.get_one('UserGroupAccess', {
           'userGroupId': user_group_id,
           'locationId': asset['locationId'],
           'categoryId': asset['categoryId']
       })
       
       if access:
           return True
       
       # Check if user group has access to the location (all categories)
       location_access = db.get_one('UserGroupAccess', {
           'userGroupId': user_group_id,
           'locationId': asset['locationId'],
           'categoryId': None
       })
       
       if location_access:
           return True
       
       # Check if user group has access to the category (all locations)
       category_access = db.get_one('UserGroupAccess', {
           'userGroupId': user_group_id,
           'locationId': None,
           'categoryId': asset['categoryId']
       })
       
       if category_access:
           return True
       
       # Check if user group has global access
       global_access = db.get_one('UserGroupAccess', {
           'userGroupId': user_group_id,
           'locationId': None,
           'categoryId': None
       })
       
       return global_access is not None
   ```

## Frontend Tasks

### UI Components

1. Create Schedule Assignment component:
   - Create a form section with a dropdown for user group selection
   - Implement loading state for fetching eligible user groups
   - Add validation for required selection
   - Display helpful messages if no eligible user groups are available

2. Update Schedule Creation/Edit page:
   - Integrate the assignment component into the schedule form
   - Ensure proper validation before form submission
   - Add clear visual feedback for validation errors

### API Integration

1. Implement service for fetching eligible user groups:
   ```typescript
   async function getEligibleUserGroups(companyId, scheduleId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}/eligible-user-groups`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching eligible user groups:', error);
       throw error;
     }
   }
   ```

2. Implement service for assigning user group to schedule:
   ```typescript
   async function assignUserGroupToSchedule(companyId, scheduleId, userGroupId) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}/assignment`,
         { userGroupId }
       );
       return response.data;
     } catch (error) {
       console.error('Error assigning user group to schedule:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement user group selection handling:
   ```typescript
   function handleUserGroupChange(userGroupId) {
     setSelectedUserGroup(userGroupId);
     
     // Clear any previous errors
     if (errors.userGroup) {
       setErrors({
         ...errors,
         userGroup: null
       });
     }
   }
   ```

2. Implement loading of eligible user groups:
   ```typescript
   useEffect(() => {
     async function loadEligibleUserGroups() {
       if (!scheduleId || !assetId) {
         return;
       }
       
       try {
         setLoading(true);
         const { companyId } = useCompany();
         const userGroups = await getEligibleUserGroups(companyId, scheduleId);
         
         setEligibleUserGroups(userGroups);
         setLoading(false);
         
         // If there's only one eligible user group, select it automatically
         if (userGroups.length === 1) {
           setSelectedUserGroup(userGroups[0].userGroupId);
         }
         
         // If no eligible user groups, show message
         if (userGroups.length === 0) {
           setNoUserGroupsMessage('No eligible user groups found for this asset. Please create a user group with access to this asset first.');
         }
       } catch (error) {
         setLoading(false);
         setError('Failed to load eligible user groups');
         console.error(error);
       }
     }
     
     loadEligibleUserGroups();
   }, [scheduleId, assetId]);
   ```

3. Implement form submission:
   ```typescript
   async function handleSubmit() {
     // Validate form data
     if (!selectedUserGroup) {
       setErrors({
         ...errors,
         userGroup: 'User group selection is required'
       });
       return;
     }
     
     try {
       setSubmitting(true);
       
       // Get company ID from context
       const { companyId } = useCompany();
       
       await assignUserGroupToSchedule(companyId, scheduleId, selectedUserGroup);
       
       setSubmitting(false);
       showSuccessNotification('Schedule assignment configured successfully');
       
       // Navigate to next configuration step or schedule details
       navigateToNextStep();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to assign user group to schedule', error.message);
     }
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Schedule creation functionality must be implemented (US-SCH-DC-01)
- User Group creation functionality must be implemented (US-SCH-MD-05)
- User authentication and authorization system must be in place
- Asset management system must be in place to retrieve asset details

### Cross-team Dependencies
- UI/UX team must provide design mockups for the assignment configuration form
- Database team must update the Schedule table schema
- Integration with user group access control system to filter eligible user groups