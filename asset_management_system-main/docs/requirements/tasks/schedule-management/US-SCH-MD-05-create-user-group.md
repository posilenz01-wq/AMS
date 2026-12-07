# US-SCH-MD-05: Create User Group - Task Breakdown

## User Story
**As an** admin user,  
**I want to** create new user groups with specific users and asset access,  
**So that** I can assign schedules to appropriate teams.

## Acceptance Criteria
- Given I am logged in as an admin user
- When I navigate to the User Group management screen
- Then I should be able to create a new user group with the following fields:
  - User Group Name (mandatory)
  - Description (mandatory)
  - User List (multi-select dropdown of users, mandatory)
  - Is External flag (yes/no, mandatory)
  - Asset Locations (multi-select list of locations)
  - Asset Categories (multi-select list of categories)
- And the system should validate that all mandatory fields are completed
- And the new user group should be saved to the system
- And the new user group should be available for selection when creating schedules

## Backend Tasks

### Database Changes
1. Create the `UserGroup` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS UserGroup (
     userGroupId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     name VARCHAR(100) NOT NULL,
     description TEXT NOT NULL,
     isExternal BOOLEAN NOT NULL DEFAULT FALSE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId),
     UNIQUE(companyId, name)
   );
   ```

2. Create the `UserGroupMember` junction table for users in groups:
   ```sql
   CREATE TABLE IF NOT EXISTS UserGroupMember (
     userGroupId UUID REFERENCES UserGroup(userGroupId) ON DELETE CASCADE,
     userId UUID REFERENCES User(userId) ON DELETE CASCADE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     PRIMARY KEY (userGroupId, userId)
   );
   ```

3. Create the `UserGroupLocation` junction table for location access:
   ```sql
   CREATE TABLE IF NOT EXISTS UserGroupLocation (
     userGroupId UUID REFERENCES UserGroup(userGroupId) ON DELETE CASCADE,
     locationId UUID REFERENCES Location(locationId) ON DELETE CASCADE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     PRIMARY KEY (userGroupId, locationId)
   );
   ```

4. Create the `UserGroupCategory` junction table for category access:
   ```sql
   CREATE TABLE IF NOT EXISTS UserGroupCategory (
     userGroupId UUID REFERENCES UserGroup(userGroupId) ON DELETE CASCADE,
     categoryId UUID REFERENCES AssetCategory(categoryId) ON DELETE CASCADE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     PRIMARY KEY (userGroupId, categoryId)
   );
   ```

5. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_user_group_company ON UserGroup(companyId);
   CREATE INDEX idx_user_group_name ON UserGroup(name);
   CREATE INDEX idx_user_group_member_user ON UserGroupMember(userId);
   CREATE INDEX idx_user_group_location_location ON UserGroupLocation(locationId);
   CREATE INDEX idx_user_group_category_category ON UserGroupCategory(categoryId);
   ```

### API Endpoints

1. Create API endpoint for user group creation:
   - **Endpoint**: `POST /api/master/schedule/companies/{company_id}/user-groups`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "isExternal": "boolean",
       "userIds": ["uuid"],
       "locationIds": ["uuid"],
       "categoryIds": ["uuid"]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "userGroupId": "uuid",
       "companyId": "uuid",
       "name": "string",
       "description": "string",
       "isExternal": "boolean",
       "users": [
         {
           "userId": "uuid",
           "name": "string",
           "email": "string"
         }
       ],
       "locations": [
         {
           "locationId": "uuid",
           "name": "string"
         }
       ],
       "categories": [
         {
           "categoryId": "uuid",
           "name": "string"
         }
       ],
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Get API endpoint for retrieving all user groups:
   - **Endpoint**: `GET /api/master/schedule/companies/{company_id}/user-groups`
   - **Query Parameters**:
     - page: integer (optional)
     - limit: integer (optional)
     - search: string (optional)
   - **Response Schema**:
     ```json
     {
       "total": "integer",
       "page": "integer",
       "limit": "integer",
       "data": [
         {
           "userGroupId": "uuid",
           "companyId": "uuid",
           "name": "string",
           "description": "string",
           "isExternal": "boolean",
           "userCount": "integer",
           "createdAt": "datetime"
         }
       ]
     }
     ```

3. Get API endpoint for retrieving a specific user group:
   - **Endpoint**: `GET /api/master/schedule/companies/{company_id}/user-groups/{user_group_id}`
   - **Response Schema**:
     ```json
     {
       "userGroupId": "uuid",
       "companyId": "uuid",
       "name": "string",
       "description": "string",
       "isExternal": "boolean",
       "users": [
         {
           "userId": "uuid",
           "name": "string",
           "email": "string"
         }
       ],
       "locations": [
         {
           "locationId": "uuid",
           "name": "string"
         }
       ],
       "categories": [
         {
           "categoryId": "uuid",
           "name": "string"
         }
       ],
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       },
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

4. Update API endpoint for modifying a user group:
   - **Endpoint**: `PUT /api/master/schedule/companies/{company_id}/user-groups/{user_group_id}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "isExternal": "boolean",
       "userIds": ["uuid"],
       "locationIds": ["uuid"],
       "categoryIds": ["uuid"]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "userGroupId": "uuid",
       "companyId": "uuid",
       "name": "string",
       "description": "string",
       "isExternal": "boolean",
       "users": [
         {
           "userId": "uuid",
           "name": "string",
           "email": "string"
         }
       ],
       "locations": [
         {
           "locationId": "uuid",
           "name": "string"
         }
       ],
       "categories": [
         {
           "categoryId": "uuid",
           "name": "string"
         }
       ],
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

5. Delete API endpoint for removing a user group:
   - **Endpoint**: `DELETE /api/master/schedule/companies/{company_id}/user-groups/{user_group_id}`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string"
     }
     ```

6. Implement API endpoint for retrieving users for selection:
   - **Endpoint**: `GET /api/master/companies/{company_id}/users`
   - **Response Schema**:
     ```json
     [
       {
         "userId": "uuid",
         "name": "string",
         "email": "string"
       }
     ]
     ```

7. Implement API endpoint for retrieving locations for selection:
   - **Endpoint**: `GET /api/master/companies/{company_id}/locations`
   - **Response Schema**:
     ```json
     [
       {
         "locationId": "uuid",
         "name": "string",
         "path": "string"
       }
     ]
     ```

8. Implement API endpoint for retrieving asset categories for selection:
   - **Endpoint**: `GET /api/master/companies/{company_id}/asset-categories`
   - **Response Schema**:
     ```json
     [
       {
         "categoryId": "uuid",
         "name": "string"
       }
     ]
     ```

### Business Logic

1. Implement user group creation service:
   ```python
   def create_user_group(company_id, user_group_data, current_user):
       # Validate required fields
       validate_required_fields(user_group_data)
       
       # Check for duplicate name within the company
       if db.exists('UserGroup', {'companyId': company_id, 'name': user_group_data['name']}):
           raise ValidationError("User group name must be unique within the company")
       
       # Start transaction
       with db.transaction():
           # Generate unique user group ID
           user_group_id = generate_uuid()
           
           # Set audit fields
           user_group = {
               'userGroupId': user_group_id,
               'companyId': company_id,
               'name': user_group_data['name'],
               'description': user_group_data['description'],
               'isExternal': user_group_data['isExternal'],
               'createdBy': current_user.id,
               'updatedBy': current_user.id
           }
           
           # Insert user group
           db.insert('UserGroup', user_group)
           
           # Insert user group members
           for user_id in user_group_data['userIds']:
               db.insert('UserGroupMember', {
                   'userGroupId': user_group_id,
                   'userId': user_id
               })
           
           # Insert user group locations
           if 'locationIds' in user_group_data and user_group_data['locationIds']:
               for location_id in user_group_data['locationIds']:
                   db.insert('UserGroupLocation', {
                       'userGroupId': user_group_id,
                       'locationId': location_id
                   })
           
           # Insert user group categories
           if 'categoryIds' in user_group_data and user_group_data['categoryIds']:
               for category_id in user_group_data['categoryIds']:
                   db.insert('UserGroupCategory', {
                       'userGroupId': user_group_id,
                       'categoryId': category_id
                   })
       
       # Retrieve complete user group record with related entities
       return get_user_group_by_id(company_id, user_group_id)
   ```

2. Implement user group retrieval service:
   ```python
   def get_user_groups(company_id, page=1, limit=20, search=None):
       # Build query conditions
       conditions = {'companyId': company_id}
       
       # Add search condition if provided
       if search:
           conditions['name'] = {'$like': f'%{search}%'}
       
       # Calculate pagination
       skip = (page - 1) * limit
       
       # Query database
       total = db.count('UserGroup', conditions)
       user_groups = db.find('UserGroup', conditions, skip=skip, limit=limit, sort=[('name', 1)])
       
       # Get user count for each group
       for user_group in user_groups:
           user_group['userCount'] = db.count('UserGroupMember', {'userGroupId': user_group['userGroupId']})
       
       return {
           'total': total,
           'page': page,
           'limit': limit,
           'data': user_groups
       }
   ```

3. Implement single user group retrieval service:
   ```python
   def get_user_group_by_id(company_id, user_group_id):
       # Query database for user group
       user_group = db.find_one('UserGroup', {
           'companyId': company_id,
           'userGroupId': user_group_id
       })
       
       if not user_group:
           raise NotFoundError(f"User group with ID {user_group_id} not found")
       
       # Get creator and updater information
       user_group['createdBy'] = get_user_info(user_group['createdBy'])
       if 'updatedBy' in user_group:
           user_group['updatedBy'] = get_user_info(user_group['updatedBy'])
       
       # Get users in the group
       user_group['users'] = []
       user_ids = db.find('UserGroupMember', {'userGroupId': user_group_id}, projection=['userId'])
       for user_id_obj in user_ids:
           user = get_user_info(user_id_obj['userId'])
           if user:
               user_group['users'].append(user)
       
       # Get locations for the group
       user_group['locations'] = []
       location_ids = db.find('UserGroupLocation', {'userGroupId': user_group_id}, projection=['locationId'])
       for location_id_obj in location_ids:
           location = get_location_info(location_id_obj['locationId'])
           if location:
               user_group['locations'].append(location)
       
       # Get categories for the group
       user_group['categories'] = []
       category_ids = db.find('UserGroupCategory', {'userGroupId': user_group_id}, projection=['categoryId'])
       for category_id_obj in category_ids:
           category = get_category_info(category_id_obj['categoryId'])
           if category:
               user_group['categories'].append(category)
       
       return user_group
   ```

4. Implement user group update service:
   ```python
   def update_user_group(company_id, user_group_id, user_group_data, current_user):
       # Validate required fields
       validate_required_fields(user_group_data)
       
       # Check if user group exists
       existing_user_group = db.find_one('UserGroup', {
           'companyId': company_id,
           'userGroupId': user_group_id
       })
       
       if not existing_user_group:
           raise NotFoundError(f"User group with ID {user_group_id} not found")
       
       # Check for duplicate name within the company (excluding current record)
       if user_group_data['name'] != existing_user_group['name'] and db.exists('UserGroup', {
           'companyId': company_id,
           'name': user_group_data['name'],
           'userGroupId': {'$ne': user_group_id}
       }):
           raise ValidationError("User group name must be unique within the company")
       
       # Start transaction
       with db.transaction():
           # Update user group
           db.update('UserGroup',
               {'companyId': company_id, 'userGroupId': user_group_id},
               {'$set': {
                   'name': user_group_data['name'],
                   'description': user_group_data['description'],
                   'isExternal': user_group_data['isExternal'],
                   'updatedBy': current_user.id,
                   'updatedAt': datetime.now()
               }}
           )
           
           # Update user group members
           # First, delete all existing members
           db.delete('UserGroupMember', {'userGroupId': user_group_id})
           
           # Then, insert new members
           for user_id in user_group_data['userIds']:
               db.insert('UserGroupMember', {
                   'userGroupId': user_group_id,
                   'userId': user_id
               })
           
           # Update user group locations
           # First, delete all existing locations
           db.delete('UserGroupLocation', {'userGroupId': user_group_id})
           
           # Then, insert new locations
           if 'locationIds' in user_group_data and user_group_data['locationIds']:
               for location_id in user_group_data['locationIds']:
                   db.insert('UserGroupLocation', {
                       'userGroupId': user_group_id,
                       'locationId': location_id
                   })
           
           # Update user group categories
           # First, delete all existing categories
           db.delete('UserGroupCategory', {'userGroupId': user_group_id})
           
           # Then, insert new categories
           if 'categoryIds' in user_group_data and user_group_data['categoryIds']:
               for category_id in user_group_data['categoryIds']:
                   db.insert('UserGroupCategory', {
                       'userGroupId': user_group_id,
                       'categoryId': category_id
                   })
       
       # Retrieve updated user group record with related entities
       return get_user_group_by_id(company_id, user_group_id)
   ```

5. Implement user group deletion service:
   ```python
   def delete_user_group(company_id, user_group_id):
       # Check if user group exists
       existing_user_group = db.find_one('UserGroup', {
           'companyId': company_id,
           'userGroupId': user_group_id
       })
       
       if not existing_user_group:
           raise NotFoundError(f"User group with ID {user_group_id} not found")
       
       # Check if user group is in use
       if db.exists('Schedule', {'userGroupId': user_group_id}):
           raise ValidationError("Cannot delete user group that is in use by schedules")
       
       # Start transaction
       with db.transaction():
           # Delete user group members
           db.delete('UserGroupMember', {'userGroupId': user_group_id})
           
           # Delete user group locations
           db.delete('UserGroupLocation', {'userGroupId': user_group_id})
           
           # Delete user group categories
           db.delete('UserGroupCategory', {'userGroupId': user_group_id})
           
           # Delete user group
           db.delete('UserGroup', {
               'companyId': company_id,
               'userGroupId': user_group_id
           })
       
       return {
           'success': True,
           'message': 'User group deleted successfully'
       }
   ```

6. Implement validation logic:
   ```python
   def validate_required_fields(user_group_data):
       required_fields = ['name', 'description', 'isExternal', 'userIds']
       
       for field in required_fields:
           if field not in user_group_data or not user_group_data[field]:
               raise ValidationError(f"Field '{field}' is required")
       
       if not user_group_data['userIds'] or len(user_group_data['userIds']) == 0:
           raise ValidationError("At least one user must be selected")
       
       # Validate that all user IDs exist
       for user_id in user_group_data['userIds']:
           if not db.exists('User', {'userId': user_id}):
               raise ValidationError(f"User with ID {user_id} does not exist")
       
       # Validate that all location IDs exist
       if 'locationIds' in user_group_data and user_group_data['locationIds']:
           for location_id in user_group_data['locationIds']:
               if not db.exists('Location', {'locationId': location_id}):
                   raise ValidationError(f"Location with ID {location_id} does not exist")
       
       # Validate that all category IDs exist
       if 'categoryIds' in user_group_data and user_group_data['categoryIds']:
           for category_id in user_group_data['categoryIds']:
               if not db.exists('AssetCategory', {'categoryId': category_id}):
                   raise ValidationError(f"Category with ID {category_id} does not exist")
   ```

## Frontend Tasks

### UI Components

1. Create User Group Form component:
   - Create a form with fields for name, description, and isExternal flag
   - Implement multi-select component for users
   - Implement multi-select component for locations
   - Implement multi-select component for asset categories
   - Implement form validation for required fields
   - Add real-time validation feedback
   - Include success/error notifications
   - Support both create and edit modes

2. Create User Group Management page:
   - Create a page with a list of existing user groups
   - Add a button to create a new user group
   - Implement search and pagination controls
   - Add edit and delete buttons for each user group
   - Implement a modal or separate page for the user group form
   - Add confirmation dialog for delete operations

3. Create User Group Detail component:
   - Display all user group details
   - Show list of users in the group
   - Show list of locations the group has access to
   - Show list of asset categories the group has access to
   - Show audit information (created/updated by, timestamps)
   - Include edit and delete buttons

### API Integration

1. Implement service for fetching users:
   ```typescript
   async function fetchUsers(companyId) {
     try {
       const response = await api.get(`/api/master/companies/${companyId}/users`);
       return response.data;
     } catch (error) {
       console.error('Error fetching users:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching locations:
   ```typescript
   async function fetchLocations(companyId) {
     try {
       const response = await api.get(`/api/master/companies/${companyId}/locations`);
       return response.data;
     } catch (error) {
       console.error('Error fetching locations:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching asset categories:
   ```typescript
   async function fetchAssetCategories(companyId) {
     try {
       const response = await api.get(`/api/master/companies/${companyId}/asset-categories`);
       return response.data;
     } catch (error) {
       console.error('Error fetching asset categories:', error);
       throw error;
     }
   }
   ```

4. Implement service for creating user group:
   ```typescript
   async function createUserGroup(companyId, userGroupData) {
     try {
       const response = await api.post(`/api/master/schedule/companies/${companyId}/user-groups`, userGroupData);
       return response.data;
     } catch (error) {
       console.error('Error creating user group:', error);
       throw error;
     }
   }
   ```

5. Implement service for retrieving all user groups:
   ```typescript
   async function getUserGroups(companyId, page = 1, limit = 20, search = '') {
     try {
       const params = new URLSearchParams({
         page: page.toString(),
         limit: limit.toString()
       });
       
       if (search) {
         params.append('search', search);
       }
       
       const response = await api.get(
         `/api/master/schedule/companies/${companyId}/user-groups?${params.toString()}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching user groups:', error);
       throw error;
     }
   }
   ```

6. Implement service for retrieving a specific user group:
   ```typescript
   async function getUserGroup(companyId, userGroupId) {
     try {
       const response = await api.get(
         `/api/master/schedule/companies/${companyId}/user-groups/${userGroupId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching user group:', error);
       throw error;
     }
   }
   ```

7. Implement service for updating a user group:
   ```typescript
   async function updateUserGroup(companyId, userGroupId, userGroupData) {
     try {
       const response = await api.put(
         `/api/master/schedule/companies/${companyId}/user-groups/${userGroupId}`,
         userGroupData
       );
       return response.data;
     } catch (error) {
       console.error('Error updating user group:', error);
       throw error;
     }
   }
   ```

8. Implement service for deleting a user group:
   ```typescript
   async function deleteUserGroup(companyId, userGroupId) {
     try {
       const response = await api.delete(
         `/api/master/schedule/companies/${companyId}/user-groups/${userGroupId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error deleting user group:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement user group listing flow:
   ```typescript
   async function loadUserGroups(page = 1, search = '') {
     try {
       setLoading(true);
       const result = await getUserGroups(currentCompanyId, page, pageSize, search);
       setUserGroups(result.data);
       setTotalItems(result.total);
       setCurrentPage(result.page);
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load user groups', error.message);
     }
   }
   ```

2. Implement form initialization flow:
   ```typescript
   async function initializeForm(userGroupId = null) {
     try {
       setLoading(true);
       
       // Fetch dropdown options
       const [users, locations, categories] = await Promise.all([
         fetchUsers(currentCompanyId),
         fetchLocations(currentCompanyId),
         fetchAssetCategories(currentCompanyId)
       ]);
       
       setAvailableUsers(users);
       setAvailableLocations(locations);
       setAvailableCategories(categories);
       
       // If editing existing user group, fetch its data
       if (userGroupId) {
         const userGroup = await getUserGroup(currentCompanyId, userGroupId);
         setFormData({
           name: userGroup.name,
           description: userGroup.description,
           isExternal: userGroup.isExternal,
           userIds: userGroup.users.map(user => user.userId),
           locationIds: userGroup.locations.map(location => location.locationId),
           categoryIds: userGroup.categories.map(category => category.categoryId)
         });
       }
       
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load form data', error.message);
     }
   }
   ```

3. Implement user group creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       const result = await createUserGroup(currentCompanyId, formData);
       setSubmitting(false);
       showSuccessNotification('User group created successfully');
       refreshUserGroupList();
       closeModal();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create user group', error.message);
     }
   }
   ```

4. Implement user group edit flow:
   ```typescript
   async function handleEditSubmit(formData) {
     try {
       setSubmitting(true);
       const result = await updateUserGroup(currentCompanyId, selectedUserGroupId, formData);
       setSubmitting(false);
       showSuccessNotification('User group updated successfully');
       refreshUserGroupList();
       closeModal();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update user group', error.message);
     }
   }
   ```

5. Implement user group deletion flow:
   ```typescript
   async function handleDelete(userGroupId) {
     try {
       setDeleting(true);
       await deleteUserGroup(currentCompanyId, userGroupId);
       setDeleting(false);
       showSuccessNotification('User group deleted successfully');
       refreshUserGroupList();
     } catch (error) {
       setDeleting(false);
       showErrorNotification('Failed to delete user group', error.message);
     }
   }
   ```

6. Implement form validation:
   ```typescript
   function validateForm(formData) {
     const errors = {};
     
     if (!formData.name) {
       errors.name = 'User group name is required';
     }
     
     if (!formData.description) {
       errors.description = 'Description is required';
     }
     
     if (!formData.userIds || formData.userIds.length === 0) {
       errors.userIds = 'At least one user must be selected';
     }
     
     return errors;
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Company context must be implemented
- User management system must be implemented
- Location and asset category management must be implemented
- API framework must support validation and error handling

### Cross-team Dependencies
- UI/UX team must provide design mockups for the user group creation form
- Database team must create the necessary tables and relationships