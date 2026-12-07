# US-SCH-DC-01: Create New Schedule - Task Breakdown

## User Story
**As a** user,  
**I want to** create new schedules with basic information,  
**So that** I can define what activities will be performed on which assets.

## Acceptance Criteria
- Given I am logged in as a user with schedule creation permissions
- When I navigate to the Schedule management screen
- Then I should be able to create a new schedule with the following basic fields:
  - Name (mandatory)
  - Description (mandatory)
  - Activity Type (dropdown from Activity Type master, mandatory)
  - Asset (searchable list of assets, mandatory)
  - Location (auto-populated based on selected asset, read-only)
- And the system should validate that all mandatory fields are completed
- And the new schedule should be saved to the system

## Backend Tasks

### Database Changes
1. Create the `Schedule` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Schedule (
     scheduleId UUID PRIMARY KEY,
     name VARCHAR(100) NOT NULL,
     description TEXT NOT NULL,
     activityTypeId UUID REFERENCES ActivityType(activityTypeId),
     assetId UUID REFERENCES Asset(assetId),
     locationId UUID REFERENCES Location(locationId),
     startDate DATE,
     frequency INTEGER,
     endDate DATE,
     userGroupId UUID REFERENCES UserGroup(userGroupId),
     executionBefore INTEGER,
     reminderBefore INTEGER,
     costTemplateId UUID REFERENCES CostTemplate(costTemplateId),
     checklistTemplateId UUID REFERENCES ChecklistTemplate(checklistTemplateId),
     status VARCHAR(20) NOT NULL DEFAULT 'DRAFT',
     isActive BOOLEAN NOT NULL DEFAULT FALSE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     createdBy UUID REFERENCES User(userId),
     updatedBy UUID REFERENCES User(userId)
   );
   ```

2. Create the `ScheduleAttachment` table for file attachments:
   ```sql
   CREATE TABLE IF NOT EXISTS ScheduleAttachment (
     attachmentId UUID PRIMARY KEY,
     scheduleId UUID REFERENCES Schedule(scheduleId) ON DELETE CASCADE,
     fileName VARCHAR(255) NOT NULL,
     fileSize INTEGER NOT NULL,
     fileType VARCHAR(100) NOT NULL,
     filePath VARCHAR(500) NOT NULL,
     uploadedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     uploadedBy UUID REFERENCES User(userId)
   );
   ```

3. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_schedule_name ON Schedule(name);
   CREATE INDEX idx_schedule_activity_type ON Schedule(activityTypeId);
   CREATE INDEX idx_schedule_asset ON Schedule(assetId);
   CREATE INDEX idx_schedule_location ON Schedule(locationId);
   CREATE INDEX idx_schedule_user_group ON Schedule(userGroupId);
   CREATE INDEX idx_schedule_status ON Schedule(status);
   CREATE INDEX idx_schedule_active ON Schedule(isActive);
   CREATE INDEX idx_schedule_attachment_schedule ON ScheduleAttachment(scheduleId);
   ```

### API Endpoints

1. Create a new API endpoint for schedule creation:
   - **Endpoint**: `POST /api/schedule/schedules`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "activityTypeId": "uuid",
       "assetId": "uuid"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "scheduleId": "uuid",
       "name": "string",
       "description": "string",
       "activityType": {
         "activityTypeId": "uuid",
         "name": "string"
       },
       "asset": {
         "assetId": "uuid",
         "assetTag": "string",
         "assetName": "string"
       },
       "location": {
         "locationId": "uuid",
         "name": "string"
       },
       "status": "string",
       "isActive": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Implement API endpoint for retrieving activity types:
   - **Endpoint**: `GET /api/schedule/activity-types`
   - **Response Schema**:
     ```json
     [
       {
         "activityTypeId": "uuid",
         "name": "string",
         "description": "string",
         "paymentRequired": "boolean",
         "checklistRequired": "boolean",
         "fileUploadRequired": "boolean"
       }
     ]
     ```

3. Implement API endpoint for searching assets:
   - **Endpoint**: `GET /api/assets/search`
   - **Query Parameters**:
     - `query`: Search term for asset name or tag
     - `page`: Page number for pagination
     - `limit`: Number of results per page
   - **Response Schema**:
     ```json
     {
       "total": "integer",
       "page": "integer",
       "limit": "integer",
       "results": [
         {
           "assetId": "uuid",
           "assetTag": "string",
           "assetName": "string",
           "location": {
             "locationId": "uuid",
             "name": "string"
           }
         }
       ]
     }
     ```

### Business Logic

1. Implement schedule creation service:
   ```python
   def create_schedule(schedule_data, current_user):
       # Validate required fields
       validate_required_fields(schedule_data)
       
       # Validate references
       validate_references(schedule_data)
       
       # Get location from asset
       asset = db.get_one('Asset', {'assetId': schedule_data['assetId']})
       location_id = asset['locationId']
       
       # Generate unique schedule ID
       schedule_id = generate_uuid()
       
       # Set audit fields and defaults
       schedule = {
           'scheduleId': schedule_id,
           'name': schedule_data['name'],
           'description': schedule_data['description'],
           'activityTypeId': schedule_data['activityTypeId'],
           'assetId': schedule_data['assetId'],
           'locationId': location_id,
           'status': 'DRAFT',
           'isActive': False,
           'createdBy': current_user.id,
           'updatedBy': current_user.id
       }
       
       # Insert into database
       db.insert('Schedule', schedule)
       
       # Retrieve complete schedule record with related entities
       return get_schedule_by_id(schedule_id)
   ```

2. Implement validation logic:
   ```python
   def validate_required_fields(schedule_data):
       required_fields = ['name', 'description', 'activityTypeId', 'assetId']
       
       for field in required_fields:
           if field not in schedule_data or not schedule_data[field]:
               raise ValidationError(f"Field '{field}' is required")
   
   def validate_references(schedule_data):
       # Validate activity type exists
       if not db.exists('ActivityType', {'activityTypeId': schedule_data['activityTypeId']}):
           raise ValidationError("Referenced activity type does not exist")
       
       # Validate asset exists
       if not db.exists('Asset', {'assetId': schedule_data['assetId']}):
           raise ValidationError("Referenced asset does not exist")
   ```

## Frontend Tasks

### UI Components

1. Create Schedule Form component:
   - Create a form with fields for name and description
   - Implement dropdown for activity type selection
   - Implement searchable asset selector
   - Display read-only location field based on selected asset
   - Implement form validation for required fields
   - Add real-time validation feedback
   - Include success/error notifications

2. Create Schedule Management page:
   - Create a page with a list of existing schedules
   - Add a button to create a new schedule
   - Implement a modal or separate page for the schedule form

3. Create Asset Selector component:
   - Implement a searchable dropdown for asset selection
   - Include asset tag and name in the display
   - Handle pagination for large asset lists
   - Update location field when asset is selected

### API Integration

1. Implement service for fetching activity types:
   ```typescript
   async function fetchActivityTypes() {
     try {
       const response = await api.get('/api/schedule/activity-types');
       return response.data;
     } catch (error) {
       console.error('Error fetching activity types:', error);
       throw error;
     }
   }
   ```

2. Implement service for searching assets:
   ```typescript
   async function searchAssets(query, page = 1, limit = 10) {
     try {
       const response = await api.get('/api/assets/search', {
         params: { query, page, limit }
       });
       return response.data;
     } catch (error) {
       console.error('Error searching assets:', error);
       throw error;
     }
   }
   ```

3. Implement service for creating schedule:
   ```typescript
   async function createSchedule(scheduleData) {
     try {
       const response = await api.post('/api/schedule/schedules', scheduleData);
       return response.data;
     } catch (error) {
       console.error('Error creating schedule:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement form initialization flow:
   ```typescript
   async function initializeForm() {
     try {
       setLoading(true);
       const activityTypes = await fetchActivityTypes();
       setAvailableActivityTypes(activityTypes);
       setLoading(false);
     } catch (error) {
       setLoading(false);
       showErrorNotification('Failed to load form data', error.message);
     }
   }
   ```

2. Implement asset search flow:
   ```typescript
   async function handleAssetSearch(query) {
     try {
       setSearching(true);
       const result = await searchAssets(query);
       setAssetSearchResults(result.results);
       setSearching(false);
     } catch (error) {
       setSearching(false);
       showErrorNotification('Failed to search assets', error.message);
     }
   }
   ```

3. Implement asset selection flow:
   ```typescript
   function handleAssetSelect(asset) {
     setSelectedAsset(asset);
     setSelectedLocation(asset.location);
     setFormData({
       ...formData,
       assetId: asset.assetId
     });
   }
   ```

4. Implement form submission flow:
   ```typescript
   async function handleSubmit(formData) {
     try {
       setSubmitting(true);
       const result = await createSchedule(formData);
       setSubmitting(false);
       showSuccessNotification('Schedule created successfully');
       navigateToScheduleDetails(result.scheduleId);
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to create schedule', error.message);
     }
   }
   ```

5. Implement form validation:
   ```typescript
   function validateForm(formData) {
     const errors = {};
     
     if (!formData.name) {
       errors.name = 'Schedule name is required';
     }
     
     if (!formData.description) {
       errors.description = 'Description is required';
     }
     
     if (!formData.activityTypeId) {
       errors.activityTypeId = 'Activity type is required';
     }
     
     if (!formData.assetId) {
       errors.assetId = 'Asset is required';
     }
     
     return errors;
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User authentication and authorization system must be in place
- Activity Type management must be implemented
- Asset management system must be implemented
- Location management must be implemented
- API framework must support validation and error handling

### Cross-team Dependencies
- UI/UX team must provide design mockups for the schedule creation form
- Database team must create the necessary tables and relationships