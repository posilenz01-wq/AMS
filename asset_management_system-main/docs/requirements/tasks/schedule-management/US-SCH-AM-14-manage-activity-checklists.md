# US-SCH-AM-14: Manage Activity Checklists - Task Breakdown

## User Story
**As a** field technician,  
**I want to** complete checklist items during activity execution,  
**So that** I can ensure all required procedures are followed.

## Acceptance Criteria
- Given I am logged in as a field technician
- When I am executing an activity with a checklist template
- Then I should be able to mark checklist items as completed
- And I should be able to add notes for each checklist item
- And the system should validate that all mandatory checklist items are completed
- And the system should track completion status and timestamps
- And I should be able to save checklist progress at any time
- And the checklist data should be available for reporting

## Backend Tasks

### Database Changes
1. Update the ActivityChecklistEntry table to include additional fields:
   ```sql
   ALTER TABLE ActivityChecklistEntry
   ADD COLUMN attachmentIds JSONB DEFAULT '[]',
   ADD COLUMN verifiedBy UUID REFERENCES User(userId),
   ADD COLUMN verifiedAt TIMESTAMP;
   ```

2. Create a new table for activity checklist summaries:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityChecklistSummary (
     summaryId UUID PRIMARY KEY,
     activityId UUID NOT NULL REFERENCES Activity(activityId) ON DELETE CASCADE,
     totalItems INT NOT NULL,
     completedItems INT NOT NULL,
     mandatoryItems INT NOT NULL,
     completedMandatoryItems INT NOT NULL,
     completionStatus VARCHAR(20) DEFAULT 'IN_PROGRESS',
     verificationStatus VARCHAR(20) DEFAULT 'PENDING',
     verifiedBy UUID REFERENCES User(userId),
     verifiedAt TIMESTAMP,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(activityId)
   );
   ```

3. Create a new table for checklist item attachments:
   ```sql
   CREATE TABLE IF NOT EXISTS ChecklistItemAttachment (
     attachmentId UUID PRIMARY KEY,
     checklistEntryId UUID NOT NULL REFERENCES ActivityChecklistEntry(checklistEntryId) ON DELETE CASCADE,
     fileName VARCHAR(255) NOT NULL,
     fileSize INT NOT NULL,
     fileType VARCHAR(100) NOT NULL,
     fileUrl VARCHAR(1000) NOT NULL,
     uploadedBy UUID REFERENCES User(userId),
     uploadedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

4. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_activity_checklist_entry_completed ON ActivityChecklistEntry(isCompleted);
   CREATE INDEX idx_activity_checklist_entry_verified ON ActivityChecklistEntry(verifiedBy);
   CREATE INDEX idx_activity_checklist_summary_activity ON ActivityChecklistSummary(activityId);
   CREATE INDEX idx_activity_checklist_summary_completion ON ActivityChecklistSummary(completionStatus);
   CREATE INDEX idx_activity_checklist_summary_verification ON ActivityChecklistSummary(verificationStatus);
   CREATE INDEX idx_checklist_item_attachment_entry ON ChecklistItemAttachment(checklistEntryId);
   ```

### API Endpoints

1. Create an API endpoint to update activity checklist entries:
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/checklist-entries`
   - **Request Schema**:
     ```json
     {
       "entries": [
         {
           "checklistTemplateItemId": "uuid",
           "isCompleted": "boolean",
           "notes": "string"
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "completionStatus": "string",
       "completionPercentage": "integer",
       "entries": [
         {
           "checklistEntryId": "uuid",
           "checklistTemplateItemId": "uuid",
           "description": "string",
           "isCompleted": "boolean",
           "completedBy": {
             "userId": "uuid",
             "name": "string"
           },
           "completedAt": "datetime",
           "notes": "string",
           "attachments": [
             {
               "attachmentId": "uuid",
               "fileName": "string",
               "fileSize": "integer",
               "fileType": "string",
               "fileUrl": "string",
               "uploadedAt": "datetime"
             }
           ]
         }
       ]
     }
     ```

2. Create an API endpoint to get activity checklist details:
   - **Endpoint**: `GET /api/schedule/activities/{activity_id}/checklist`
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "completionStatus": "string",
       "completionPercentage": "integer",
       "totalItems": "integer",
       "completedItems": "integer",
       "mandatoryItems": "integer",
       "completedMandatoryItems": "integer",
       "verificationStatus": "string",
       "verifiedBy": {
         "userId": "uuid",
         "name": "string"
       },
       "verifiedAt": "datetime",
       "entries": [
         {
           "checklistEntryId": "uuid",
           "checklistTemplateItemId": "uuid",
           "description": "string",
           "isMandatory": "boolean",
           "isCompleted": "boolean",
           "completedBy": {
             "userId": "uuid",
             "name": "string"
           },
           "completedAt": "datetime",
           "notes": "string",
           "attachments": [
             {
               "attachmentId": "uuid",
               "fileName": "string",
               "fileSize": "integer",
               "fileType": "string",
               "fileUrl": "string",
               "uploadedAt": "datetime"
             }
           ]
         }
       ],
       "checklistTemplate": {
         "checklistTemplateId": "uuid",
         "name": "string"
       }
     }
     ```

3. Create an API endpoint to verify activity checklist:
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/checklist/verify`
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "completionStatus": "string",
       "verificationStatus": "string",
       "verifiedBy": {
         "userId": "uuid",
         "name": "string"
       },
       "verifiedAt": "datetime"
     }
     ```

4. Create an API endpoint to upload checklist item attachments:
   - **Endpoint**: `POST /api/schedule/checklist-entries/{checklist_entry_id}/attachments`
   - **Request**: Multipart form data with file
   - **Response Schema**:
     ```json
     {
       "attachmentId": "uuid",
       "checklistEntryId": "uuid",
       "fileName": "string",
       "fileSize": "integer",
       "fileType": "string",
       "fileUrl": "string",
       "uploadedBy": {
         "userId": "uuid",
         "name": "string"
       },
       "uploadedAt": "datetime"
     }
     ```

### Business Logic

1. Implement service to update activity checklist entries:
   ```python
   def update_activity_checklist_entries(activity_id, entries_data, current_user):
       # Validate activity exists and user has permission
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to modify this activity
       validate_user_permission(current_user, activity)
       
       # Get checklist template
       checklist_template = None
       if activity.get('checklistTemplateId'):
           checklist_template = get_checklist_template_by_id(activity['checklistTemplateId'])
       elif activity.get('customizedChecklistTemplateId'):
           checklist_template = get_customized_checklist_template(activity['customizedChecklistTemplateId'])
       
       if not checklist_template:
           raise ValidationError("Activity does not have a checklist template")
       
       # Create a lookup of valid template items
       valid_items = {item['checklistTemplateItemId']: item for item in checklist_template['items']}
       
       # Validate all entries reference valid template items
       for entry in entries_data['entries']:
           if entry['checklistTemplateItemId'] not in valid_items:
               raise ValidationError(f"Invalid checklist template item: {entry['checklistTemplateItemId']}")
       
       # Start transaction
       with db.transaction():
           updated_entries = []
           completed_count = 0
           mandatory_count = 0
           completed_mandatory_count = 0
           
           for entry_data in entries_data['entries']:
               # Get template item
               template_item = valid_items[entry_data['checklistTemplateItemId']]
               is_mandatory = template_item['isMandatory']
               
               if is_mandatory:
                   mandatory_count += 1
               
               # Check if entry already exists
               existing_entry = db.get_one(
                   'ActivityChecklistEntry', 
                   {
                       'activityId': activity_id,
                       'checklistTemplateItemId': entry_data['checklistTemplateItemId']
                   }
               )
               
               now = None
               if entry_data.get('isCompleted'):
                   completed_count += 1
                   if is_mandatory:
                       completed_mandatory_count += 1
                   
                   if not existing_entry or not existing_entry.get('isCompleted'):
                       # Only set completion time if newly completed
                       now = datetime.now()
               
               if existing_entry:
                   # Update existing entry
                   update_data = {
                       'isCompleted': entry_data.get('isCompleted', False),
                       'notes': entry_data.get('notes')
                   }
                   
                   # Only update completion info if newly completed
                   if entry_data.get('isCompleted') and not existing_entry['isCompleted']:
                       update_data['completedBy'] = current_user.id
                       update_data['completedAt'] = now
                   
                   # If unchecking, clear completion info
                   if not entry_data.get('isCompleted') and existing_entry['isCompleted']:
                       update_data['completedBy'] = None
                       update_data['completedAt'] = None
                   
                   db.update(
                       'ActivityChecklistEntry',
                       {'checklistEntryId': existing_entry['checklistEntryId']},
                       update_data
                   )
                   entry_id = existing_entry['checklistEntryId']
               else:
                   # Create new entry
                   entry_id = generate_uuid()
                   db.insert('ActivityChecklistEntry', {
                       'checklistEntryId': entry_id,
                       'activityId': activity_id,
                       'checklistTemplateItemId': entry_data['checklistTemplateItemId'],
                       'isCompleted': entry_data.get('isCompleted', False),
                       'completedBy': current_user.id if entry_data.get('isCompleted') else None,
                       'completedAt': now if entry_data.get('isCompleted') else None,
                       'notes': entry_data.get('notes'),
                       'attachmentIds': '[]'
                   })
               
               # Get the updated entry with attachments
               updated_entry = get_checklist_entry_with_attachments(entry_id)
               
               # Add template item information
               updated_entry['description'] = template_item['description']
               updated_entry['isMandatory'] = template_item['isMandatory']
               
               updated_entries.append(updated_entry)
           
           # Calculate completion status
           total_items = len(checklist_template['items'])
           completion_percentage = int((completed_count / total_items) * 100) if total_items > 0 else 0
           
           completion_status = 'IN_PROGRESS'
           if completion_percentage == 100:
               completion_status = 'COMPLETED'
           elif completion_percentage == 0:
               completion_status = 'NOT_STARTED'
           
           # Update or create checklist summary
           existing_summary = db.get_one('ActivityChecklistSummary', {'activityId': activity_id})
           
           if existing_summary:
               db.update(
                   'ActivityChecklistSummary',
                   {'summaryId': existing_summary['summaryId']},
                   {
                       'totalItems': total_items,
                       'completedItems': completed_count,
                       'mandatoryItems': mandatory_count,
                       'completedMandatoryItems': completed_mandatory_count,
                       'completionStatus': completion_status,
                       'updatedAt': datetime.now()
                   }
               )
               summary_id = existing_summary['summaryId']
           else:
               summary_id = generate_uuid()
               db.insert('ActivityChecklistSummary', {
                   'summaryId': summary_id,
                   'activityId': activity_id,
                   'totalItems': total_items,
                   'completedItems': completed_count,
                   'mandatoryItems': mandatory_count,
                   'completedMandatoryItems': completed_mandatory_count,
                   'completionStatus': completion_status
               })
       
       # Return updated entries with completion status
       return {
           'activityId': activity_id,
           'completionStatus': completion_status,
           'completionPercentage': completion_percentage,
           'entries': updated_entries
       }
   ```

2. Implement service to get activity checklist details:
   ```python
   def get_activity_checklist_details(activity_id):
       # Validate activity exists
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Get checklist template
       checklist_template = None
       if activity.get('checklistTemplateId'):
           checklist_template = get_checklist_template_by_id(activity['checklistTemplateId'])
       elif activity.get('customizedChecklistTemplateId'):
           checklist_template = get_customized_checklist_template(activity['customizedChecklistTemplateId'])
       
       if not checklist_template:
           return {
               'activityId': activity_id,
               'completionStatus': 'NOT_APPLICABLE',
               'completionPercentage': 0,
               'totalItems': 0,
               'completedItems': 0,
               'mandatoryItems': 0,
               'completedMandatoryItems': 0,
               'entries': [],
               'checklistTemplate': None
           }
       
       # Get checklist entries
       checklist_entries = db.query(
           """
           SELECT 
               ce.checklistEntryId,
               ce.checklistTemplateItemId,
               ce.isCompleted,
               ce.completedBy,
               ce.completedAt,
               ce.notes,
               ce.attachmentIds,
               u.name as completedByName
           FROM 
               ActivityChecklistEntry ce
           LEFT JOIN 
               User u ON ce.completedBy = u.userId
           WHERE 
               ce.activityId = %s
           """,
           [activity_id]
       )
       
       # Get checklist summary
       checklist_summary = db.get_one('ActivityChecklistSummary', {'activityId': activity_id})
       
       # Create a lookup for checklist entries
       entry_map = {entry['checklistTemplateItemId']: entry for entry in checklist_entries}
       
       # Prepare entries with template information and attachments
       entries = []
       for item in checklist_template['items']:
           entry = entry_map.get(item['checklistTemplateItemId'])
           if entry:
               # Add template item information
               entry['description'] = item['description']
               entry['isMandatory'] = item['isMandatory']
               
               # Format user information
               if entry['completedBy']:
                   entry['completedBy'] = {
                       'userId': entry['completedBy'],
                       'name': entry['completedByName']
                   }
               
               # Get attachments
               attachments = []
               if entry.get('attachmentIds'):
                   attachment_ids = json.loads(entry['attachmentIds'])
                   if attachment_ids:
                       attachments = get_checklist_item_attachments(attachment_ids)
               
               entry['attachments'] = attachments
               
               entries.append(entry)
           else:
               # Create empty entry for template item
               entries.append({
                   'checklistEntryId': None,
                   'checklistTemplateItemId': item['checklistTemplateItemId'],
                   'description': item['description'],
                   'isMandatory': item['isMandatory'],
                   'isCompleted': False,
                   'completedBy': None,
                   'completedAt': None,
                   'notes': None,
                   'attachments': []
               })
       
       # Calculate completion percentage if no summary exists
       completion_percentage = 0
       completion_status = 'NOT_STARTED'
       total_items = len(checklist_template['items'])
       completed_items = 0
       mandatory_items = 0
       completed_mandatory_items = 0
       
       if not checklist_summary:
           # Count completed and mandatory items
           for entry in entries:
               if entry['isMandatory']:
                   mandatory_items += 1
                   if entry['isCompleted']:
                       completed_mandatory_items += 1
               
               if entry['isCompleted']:
                   completed_items += 1
           
           # Calculate percentage
           completion_percentage = int((completed_items / total_items) * 100) if total_items > 0 else 0
           
           # Determine status
           if completion_percentage == 100:
               completion_status = 'COMPLETED'
           elif completion_percentage > 0:
               completion_status = 'IN_PROGRESS'
       else:
           # Use summary data
           completion_status = checklist_summary['completionStatus']
           total_items = checklist_summary['totalItems']
           completed_items = checklist_summary['completedItems']
           mandatory_items = checklist_summary['mandatoryItems']
           completed_mandatory_items = checklist_summary['completedMandatoryItems']
           completion_percentage = int((completed_items / total_items) * 100) if total_items > 0 else 0
       
       # Prepare response
       result = {
           'activityId': activity_id,
           'completionStatus': completion_status,
           'completionPercentage': completion_percentage,
           'totalItems': total_items,
           'completedItems': completed_items,
           'mandatoryItems': mandatory_items,
           'completedMandatoryItems': completed_mandatory_items,
           'entries': entries,
           'checklistTemplate': {
               'checklistTemplateId': checklist_template['checklistTemplateId'],
               'name': checklist_template['name']
           }
       }
       
       # Add verification information if available
       if checklist_summary and checklist_summary.get('verificationStatus'):
           result['verificationStatus'] = checklist_summary['verificationStatus']
           
           if checklist_summary.get('verifiedBy'):
               result['verifiedBy'] = {
                   'userId': checklist_summary['verifiedBy'],
                   'name': get_user_name(checklist_summary['verifiedBy'])
               }
               result['verifiedAt'] = checklist_summary['verifiedAt']
       
       return result
   ```

3. Implement service to verify activity checklist:
   ```python
   def verify_activity_checklist(activity_id, current_user):
       # Validate activity exists and user has permission
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to verify checklist
       validate_user_verification_permission(current_user, activity)
       
       # Get checklist summary
       checklist_summary = db.get_one('ActivityChecklistSummary', {'activityId': activity_id})
       if not checklist_summary:
           raise ValidationError("No checklist data found for this activity")
       
       # Validate all mandatory checklist items are completed
       if checklist_summary['mandatoryItems'] > checklist_summary['completedMandatoryItems']:
           raise ValidationError("All mandatory checklist items must be completed before verification")
       
       # Update checklist summary with verification
       db.update(
           'ActivityChecklistSummary',
           {'summaryId': checklist_summary['summaryId']},
           {
               'verificationStatus': 'VERIFIED',
               'verifiedBy': current_user.id,
               'verifiedAt': datetime.now(),
               'updatedAt': datetime.now()
           }
       )
       
       # Get updated summary
       updated_summary = db.get_one('ActivityChecklistSummary', {'summaryId': checklist_summary['summaryId']})
       
       # Format response
       return {
           'activityId': activity_id,
           'completionStatus': updated_summary['completionStatus'],
           'verificationStatus': updated_summary['verificationStatus'],
           'verifiedBy': {
               'userId': updated_summary['verifiedBy'],
               'name': get_user_name(updated_summary['verifiedBy'])
           },
           'verifiedAt': updated_summary['verifiedAt']
       }
   ```

4. Implement service to upload checklist item attachments:
   ```python
   def upload_checklist_item_attachment(checklist_entry_id, file_data, current_user):
       # Validate checklist entry exists
       checklist_entry = db.get_one('ActivityChecklistEntry', {'checklistEntryId': checklist_entry_id})
       if not checklist_entry:
           raise NotFoundError("Checklist entry not found")
       
       # Get activity to validate permissions
       activity = get_activity_by_id(checklist_entry['activityId'])
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to modify this activity
       validate_user_permission(current_user, activity)
       
       # Upload file to storage
       file_name = file_data.filename
       file_size = len(file_data.file.read())
       file_data.file.seek(0)  # Reset file pointer after reading
       file_type = file_data.content_type
       
       # Generate unique file path
       file_path = f"checklist-attachments/{checklist_entry_id}/{uuid.uuid4()}_{file_name}"
       
       # Upload to storage service
       file_url = upload_file_to_storage(file_data.file, file_path, file_type)
       
       # Create attachment record
       attachment_id = generate_uuid()
       db.insert('ChecklistItemAttachment', {
           'attachmentId': attachment_id,
           'checklistEntryId': checklist_entry_id,
           'fileName': file_name,
           'fileSize': file_size,
           'fileType': file_type,
           'fileUrl': file_url,
           'uploadedBy': current_user.id
       })
       
       # Update checklist entry with attachment ID
       attachment_ids = json.loads(checklist_entry.get('attachmentIds', '[]'))
       attachment_ids.append(attachment_id)
       
       db.update(
           'ActivityChecklistEntry',
           {'checklistEntryId': checklist_entry_id},
           {'attachmentIds': json.dumps(attachment_ids)}
       )
       
       # Get the created attachment
       attachment = db.get_one('ChecklistItemAttachment', {'attachmentId': attachment_id})
       
       # Format response
       return {
           'attachmentId': attachment['attachmentId'],
           'checklistEntryId': attachment['checklistEntryId'],
           'fileName': attachment['fileName'],
           'fileSize': attachment['fileSize'],
           'fileType': attachment['fileType'],
           'fileUrl': attachment['fileUrl'],
           'uploadedBy': {
               'userId': attachment['uploadedBy'],
               'name': get_user_name(attachment['uploadedBy'])
           },
           'uploadedAt': attachment['uploadedAt']
       }
   ```

## Frontend Tasks

### UI Components

1. Create Activity Checklist Form component:
   - Create a form with checkboxes for each checklist item
   - Implement notes field for each item
   - Add file upload functionality for attachments
   - Include progress tracking with percentage
   - Add validation for mandatory items
   - Implement auto-save functionality

2. Create Checklist Item component:
   - Create a checkbox with label for each item
   - Add notes field with expandable textarea
   - Implement file attachment upload and display
   - Add visual indicators for mandatory items
   - Include completion status and timestamp

3. Create Checklist Summary component:
   - Display overall completion percentage with progress bar
   - Show counts of total and completed items
   - Add verification status indicator
   - Include verification action button for managers
   - Display verification history

4. Create Attachment Viewer component:
   - Display list of attachments for each checklist item
   - Add preview functionality for images
   - Implement download functionality for all file types
   - Include file type icons and size information

5. Update Activity Detail page:
   - Add a dedicated tab for checklists
   - Display checklist form with items
   - Show checklist summary
   - Include verification workflow for managers

### API Integration

1. Implement service to update activity checklist entries:
   ```typescript
   async function updateActivityChecklistEntries(activityId, entriesData) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/checklist-entries`, entriesData);
       return response.data;
     } catch (error) {
       console.error('Error updating activity checklist entries:', error);
       throw error;
     }
   }
   ```

2. Implement service to get activity checklist details:
   ```typescript
   async function getActivityChecklistDetails(activityId) {
     try {
       const response = await api.get(`/api/schedule/activities/${activityId}/checklist`);
       return response.data;
     } catch (error) {
       console.error('Error fetching activity checklist:', error);
       throw error;
     }
   }
   ```

3. Implement service to verify activity checklist:
   ```typescript
   async function verifyActivityChecklist(activityId) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/checklist/verify`);
       return response.data;
     } catch (error) {
       console.error('Error verifying activity checklist:', error);
       throw error;
     }
   }
   ```

4. Implement service to upload checklist item attachments:
   ```typescript
   async function uploadChecklistItemAttachment(checklistEntryId, file) {
     try {
       const formData = new FormData();
       formData.append('file', file);
       
       const response = await api.post(
         `/api/schedule/checklist-entries/${checklistEntryId}/attachments`, 
         formData,
         {
           headers: {
             'Content-Type': 'multipart/form-data'
           }
         }
       );
       
       return response.data;
     } catch (error) {
       console.error('Error uploading attachment:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement checklist form:
   ```typescript
   function ActivityChecklistForm({ activityId }) {
     const [checklistData, setChecklistData] = useState(null);
     const [formValues, setFormValues] = useState({});
     const [loading, setLoading] = useState(true);
     const [saving, setSaving] = useState(false);
     const [error, setError] = useState(null);
     const [saveTimeout, setSaveTimeout] = useState(null);
     
     // Load checklist data
     const loadChecklistData = async () => {
       try {
         setLoading(true);
         const data = await getActivityChecklistDetails(activityId);
         setChecklistData(data);
         
         // Initialize form values
         const initialValues = {};
         data.entries.forEach(entry => {
           initialValues[entry.checklistTemplateItemId] = {
             isCompleted: entry.isCompleted || false,
             notes: entry.notes || '',
             attachments: entry.attachments || []
           };
         });
         
         setFormValues(initialValues);
         setLoading(false);
       } catch (err) {
         setError('Failed to load checklist data');
         setLoading(false);
       }
     };
     
     useEffect(() => {
       loadChecklistData();
       
       // Clean up timeout on unmount
       return () => {
         if (saveTimeout) {
           clearTimeout(saveTimeout);
         }
       };
     }, [activityId]);
     
     const handleValueChange = (itemId, field, value) => {
       setFormValues(prev => ({
         ...prev,
         [itemId]: {
           ...prev[itemId],
           [field]: value
         }
       }));
       
       // Schedule auto-save
       if (saveTimeout) {
         clearTimeout(saveTimeout);
       }
       
       const timeout = setTimeout(() => {
         handleSave();
       }, 2000); // Auto-save after 2 seconds of inactivity
       
       setSaveTimeout(timeout);
     };
     
     const handleSave = async () => {
       try {
         setSaving(true);
         setError(null);
         
         // Format data for API
         const entries = Object.entries(formValues).map(([checklistTemplateItemId, data]) => ({
           checklistTemplateItemId,
           isCompleted: data.isCompleted,
           notes: data.notes
         }));
         
         const result = await updateActivityChecklistEntries(activityId, { entries });
         
         // Update local state with result
         setChecklistData(prev => ({
           ...prev,
           completionStatus: result.completionStatus,
           completionPercentage: result.completionPercentage,
           entries: result.entries
         }));
         
         setSaving(false);
       } catch (err) {
         setSaving(false);
         setError(err.message || 'Failed to save checklist entries');
       }
     };
     
     const handleVerify = async () => {
       try {
         setSaving(true);
         setError(null);
         
         const result = await verifyActivityChecklist(activityId);
         
         // Update local state with result
         setChecklistData(prev => ({
           ...prev,
           verificationStatus: result.verificationStatus,
           verifiedBy: result.verifiedBy,
           verifiedAt: result.verifiedAt
         }));
         
         setSaving(false);
         showSuccessNotification('Checklist verified successfully');
       } catch (err) {
         setSaving(false);
         setError(err.message || 'Failed to verify checklist');
       }
     };
     
     const handleFileUpload = async (itemId, file) => {
       try {
         // Find the checklist entry ID
         const entry = checklistData.entries.find(e => e.checklistTemplateItemId === itemId);
         if (!entry || !entry.checklistEntryId) {
           // Save the form first to create the entry
           await handleSave();
           
           // Reload data to get the entry ID
           await loadChecklistData();
           
           // Find the entry again
           const updatedEntry = checklistData.entries.find(e => e.checklistTemplateItemId === itemId);
           if (!updatedEntry || !updatedEntry.checklistEntryId) {
             throw new Error('Failed to create checklist entry for attachment');
           }
           
           // Upload the file
           const attachment = await uploadChecklistItemAttachment(updatedEntry.