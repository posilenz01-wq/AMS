# US-SCH-MD-01: Create Activity Type - Task Breakdown

## User Story
**As an** admin user,  
**I want to** create new activity types with specific attributes,  
**So that** I can define what types of activities can be scheduled in the system.

## Acceptance Criteria
- Given I am logged in as an admin user
- When I navigate to the Activity Type management screen
- Then I should be able to create a new activity type with the following fields:
  - Activity Type name
  - Description
  - Payment Required flag (yes/no)
  - Checklist Required flag (yes/no)
  - File Upload Required flag (yes/no)
- And the system should validate that all required fields are completed
- And the new activity type should be saved to the system
- And the new activity type should be available for selection when creating schedules

## Backend Tasks

### Database Changes
1. Create the `ActivityType` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityType (
     activityTypeId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     name VARCHAR(100) NOT NULL,
     description TEXT,
     paymentRequired BOOLEAN NOT NULL DEFAULT FALSE,
     checklistRequired BOOLEAN NOT NULL DEFAULT FALSE,
     fileUploadRequired BOOLEAN NOT NULL DEFAULT FALSE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId),
     UNIQUE(companyId, name)
   );
   ```

2. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_activity_type_company ON ActivityType(companyId);
   CREATE INDEX idx_activity_type_name ON ActivityType(name);
   ```

### API Endpoints

1. Create API endpoint for activity type creation:
   - **Endpoint**: `POST /api/master/schedule/companies/{company_id}/activity-types`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "paymentRequired": "boolean",
       "checklistRequired": "boolean",
       "fileUploadRequired": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "activityTypeId": "uuid",
       "companyId": "uuid",
       "name": "string",
       "description": "string",
       "paymentRequired": "boolean",
       "checklistRequired": "boolean",
       "fileUploadRequired": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Get API endpoint for retrieving all activity types:
   - **Endpoint**: `GET /api/master/schedule/companies/{company_id}/activity-types`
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
           "activityTypeId": "uuid",
           "companyId": "uuid",
           "name": "string",
           "description": "string",
           "paymentRequired": "boolean",
           "checklistRequired": "boolean",
           "fileUploadRequired": "boolean",
           "createdAt": "datetime"
         }
       ]
     }
     ```

3. Get API endpoint for retrieving a specific activity type:
   - **Endpoint**: `GET /api/master/schedule/companies/{company_id}/activity-types/{activity_type_id}`
   - **Response Schema**:
     ```json
     {
       "activityTypeId": "uuid",
       "companyId": "uuid",
       "name": "string",
       "description": "string",
       "paymentRequired": "boolean",
       "checklistRequired": "boolean",
       "fileUploadRequired": "boolean",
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

4. Update API endpoint for modifying an activity type:
   - **Endpoint**: `PUT /api/master/schedule/companies/{company_id}/activity-types/{activity_type_id}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "paymentRequired": "boolean",
       "checklistRequired": "boolean",
       "fileUploadRequired": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "activityTypeId": "uuid",
       "companyId": "uuid",
       "name": "string",
       "description": "string",
       "paymentRequired": "boolean",
       "checklistRequired": "boolean",
       "fileUploadRequired": "boolean",
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

5. Delete API endpoint for removing an activity type:
   - **Endpoint**: `DELETE /api/master/schedule/companies/{company_id}/activity-types/{activity_type_id}`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string"
     }
     ```

### Business Logic

1. Implement activity type creation service:
   ```python
   def create_activity_type(company_id, activity_type_data, current_user):
       # Validate required fields
       validate_required_fields(activity_type_data)
       
       # Check for duplicate name within the company
       if db.exists('ActivityType', {'companyId': company_id, 'name': activity_type_data['name']}):
           raise ValidationError("Activity type name must be unique within the company")
       
       # Generate unique activity type ID
       activity_type_id = generate_uuid()
       
       # Set audit fields
       activity_type_data['activityTypeId'] = activity_type_id
       activity_type_data['companyId'] = company_id
       activity_type_data['createdBy'] = current_user.id
       activity_type_data['updatedBy'] = current_user.id
       
       # Insert into database
       db.insert('ActivityType', activity_type_data)
       
       # Retrieve complete activity type record with related entities
       return get_activity_type_by_id(company_id, activity_type_id)
   ```

2. Implement activity type retrieval service:
   ```python
   def get_activity_types(company_id, page=1, limit=20, search=None):
       # Build query conditions
       conditions = {'companyId': company_id}
       
       # Add search condition if provided
       if search:
           conditions['name'] = {'$like': f'%{search}%'}
       
       # Calculate pagination
       skip = (page - 1) * limit
       
       # Query database
       total = db.count('ActivityType', conditions)
       activity_types = db.find('ActivityType', conditions, skip=skip, limit=limit, sort=[('name', 1)])
       
       return {
           'total': total,
           'page': page,
           'limit': limit,
           'data': activity_types
       }
   ```

3. Implement single activity type retrieval service:
   ```python
   def get_activity_type_by_id(company_id, activity_type_id):
       # Query database
       activity_type = db.find_one('ActivityType', {
           'companyId': company_id,
           'activityTypeId': activity_type_id
       })
       
       if not activity_type:
           raise NotFoundError(f"Activity type with ID {activity_type_id} not found")
       
       # Get creator and updater information
       activity_type['createdBy'] = get_user_info(activity_type['createdBy'])
       if 'updatedBy' in activity_type:
           activity_type['updatedBy'] = get_user_info(activity_type['updatedBy'])
       
       return activity_type
   ```

4. Implement activity type update service:
   ```python
   def update_activity_type(company_id, activity_type_id, activity_type_data, current_user):
       # Validate required fields
       validate_required_fields(activity_type_data)
       
       # Check if activity type exists
       existing_activity_type = db.find_one('ActivityType', {
           'companyId': company_id,
           'activityTypeId': activity_type_id
       })
       
       if not existing_activity_type:
           raise NotFoundError(f"Activity type with ID {activity_type_id} not found")
       
       # Check for duplicate name within the company (excluding current record)
       if activity_type_data['name'] != existing_activity_type['name'] and db.exists('ActivityType', {
           'companyId': company_id,
           'name': activity_type_data['name'],
           'activityTypeId': {'$ne': activity_type_id}
       }):
           raise ValidationError("Activity type name must be unique within the company")
       
       # Set audit fields
       activity_type_data['updatedBy'] = current_user.id
       activity_type_data['updatedAt'] = datetime.now()
       
       # Update database
       db.update('ActivityType',
           {'companyId': company_id, 'activityTypeId': activity_type_id},
           {'$set': activity_type_data}
       )
       
       # Retrieve updated activity type record
       return get_activity_type_by_id(company_id, activity_type_id)
   ```

5. Implement activity type deletion service:
   ```python
   def delete_activity_type(company_id, activity_type_id):
       # Check if activity type exists
       existing_activity_type = db.find_one('ActivityType', {
           'companyId': company_id,
           'activityTypeId': activity_type_id
       })
       
       if not existing_activity_type:
           raise NotFoundError(f"Activity type with ID {activity_type_id} not found")
       
       # Check if activity type is in use
       if db.exists('Schedule', {'activityTypeId': activity_type_id}):
           raise ValidationError("Cannot delete activity type that is in use by schedules")
       
       # Delete from database
       db.delete('ActivityType', {
           'companyId': company_id,
           'activityTypeId': activity_type_id
       })
       
       return {
           'success': True,
           'message': 'Activity type deleted successfully'
       }
   ```

6. Implement validation logic:
   ```python
   def validate_required_fields(activity_type_data):
       required_fields = ['name']
       
       for field in required_fields:
           if field not in activity_type_data or not activity_type_data[field]:
               raise ValidationError(f"Field '{field}' is required")
   ```

## Frontend Tasks

### UI Components

1. Create Activity Type Form component:
   - Create a form with fields for name, description, and toggle switches for required flags
   - Implement form validation for required fields
   - Add real-time validation feedback
   - Include success/error notifications
   - Support both create and edit modes

2. Create Activity Type Management page:
   - Create a page with a list of existing activity types
   - Add a button to create a new activity type
   - Implement search and pagination controls
   - Add edit and delete buttons for each activity type
   - Implement a modal or separate page for the activity type form
   - Add confirmation dialog for delete operations

3. Create Activity Type Detail component:
   - Display all activity type details
   - Show audit information (created/updated by, timestamps)
   - Include edit and delete buttons

### API Integration

1. Implement service for creating activity type:
   ```typescript
   async function createActivityType(companyId, activityTypeData) {
     try {
       const response = await api.post(`/api/master/schedule/companies/${companyId}/activity-types`, activityTypeData);
       return response.data;
     } catch (error) {
       console.error('Error creating activity type:', error);
       throw error;
     }
   }
   ```

2. Implement service for retrieving all activity types:
   ```typescript
   async function getActivityTypes(companyId, page = 1, limit = 20, search = '') {
     try {
       const params = new URLSearchParams({
         page: page.toString(),
         limit: limit.toString()
       });
       
       if (search) {
         params.append('search', search);
       }
       
       const response = await api.get(
         `/api/master/schedule/companies/${companyId}/activity-types?${params.toString()}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching activity types:', error);
       throw error;
     }
   }
   ```

3. Implement service for retrieving a specific activity type:
   ```typescript
   async function getActivityType(companyId, activityTypeId) {
     try {
       const response = await api.get(
         `/api/master/schedule/companies/${companyId}/activity-types/${activityTypeId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching activity type:', error);
       throw error;
     }
   }
   ```

4. Implement service for updating an activity type:
   ```typescript
   async function updateActivityType(companyId, activityTypeId, activityTypeData) {
     try {
       const response = await api.put(
         `/api/master/schedule/companies/${companyId}/activity-types/${activityTypeId}`,
         activityTypeData
       );
       return response.data;
     } catch (error) {
       console.error('Error updating activity type:', error);
       throw error;
     }
   }
   ```

5. Implement service for deleting an activity type:
   ```typescript
   async function deleteActivityType(companyId, activityTypeId) {
     try {
       const response = await api.delete(
         `/api/master/schedule/companies/${companyId}/activity-types/${activityTypeId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error deleting activity type:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement activity type listing flow:
   ```typescript
   async function loadActivityTypes(page = 1, search = '') {
     try {
       setLoading(true);
       const result = await getActivityTypes(currentCompanyId, page, pageSize, search);
       setActivityTypes(result.data);
       setTotalItems(result.total);
       setCurrentPage(result.page);
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load activity types', error.message);
     }
   }
   ```

2. Implement activity type creation flow:
   ```typescript
   async function handleCreateSubmit(formData) {
     try {
       setSubmitting(true);
       const result = await createActivityType(currentCompanyId, formData);
       setSubmitting(false);
       showSuccessNotification('Activity type created successfully');
       refreshActivityTypeList();
       closeModal();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create activity type', error.message);
     }
   }
   ```

3. Implement activity type edit flow:
   ```typescript
   async function handleEditSubmit(formData) {
     try {
       setSubmitting(true);
       const result = await updateActivityType(currentCompanyId, selectedActivityTypeId, formData);
       setSubmitting(false);
       showSuccessNotification('Activity type updated successfully');
       refreshActivityTypeList();
       closeModal();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to update activity type', error.message);
     }
   }
   ```

4. Implement activity type deletion flow:
   ```typescript
   async function handleDelete(activityTypeId) {
     try {
       setDeleting(true);
       await deleteActivityType(currentCompanyId, activityTypeId);
       setDeleting(false);
       showSuccessNotification('Activity type deleted successfully');
       refreshActivityTypeList();
     } catch (error) {
       setDeleting(false);
       showErrorNotification('Failed to delete activity type', error.message);
     }
   }
   ```

5. Implement form validation:
   ```typescript
   function validateForm(formData) {
     const errors = {};
     
     if (!formData.name) {
       errors.name = 'Activity type name is required';
     }
     
     return errors;
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Company context must be implemented
- API framework must support validation and error handling

### Cross-team Dependencies
- UI/UX team must provide design mockups for the activity type creation form
- Database team must create the necessary tables and relationships