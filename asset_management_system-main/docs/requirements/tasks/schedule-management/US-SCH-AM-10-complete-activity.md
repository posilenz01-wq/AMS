# US-SCH-AM-10: Complete Activity - Task Breakdown

## User Story
**As a** user,  
**I want to** complete an activity I'm working on,  
**So that** I can mark it as finished and record all required information.

## Acceptance Criteria
- Given I am viewing an activity in "Started" status that is assigned to me
- When I click the "Close" button
- Then I should be prompted to enter completion comments
- And I should be required to complete all mandatory cost fields
- And I should be required to complete the checklist
- And if any required information is missing, I should see validation messages
- And when all required information is provided, the activity status should change to "Completed"
- And the system should record the completion timestamp
- And the system should calculate the total time taken, excluding paused periods
- And the completed activity should no longer appear in the pending activities list

## Backend Tasks

### API Endpoints

1. Create a new API endpoint for completing an activity:
   - **Endpoint**: `POST /api/schedule/activities/{activityId}/complete`
   - **Request Schema**:
     ```json
     {
       "comments": "string",
       "costs": [
         {
           "activityCostId": "uuid",
           "value": "number"
         }
       ],
       "checklist": [
         {
           "activityChecklistId": "uuid",
           "isCompleted": "boolean"
         }
       ],
       "attachments": [
         {
           "fileName": "string",
           "fileSize": "number",
           "fileType": "string",
           "fileContent": "base64-encoded-string"
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "status": "string",
       "completionDate": "datetime",
       "timeTaken": "number",
       "comments": "string"
     }
     ```

### Business Logic

1. Implement activity completion service:
   ```python
   def complete_activity(activity_id, completion_data, current_user):
       # Get activity
       activity = get_activity_by_id(activity_id)
       
       # Validate activity can be completed
       validate_activity_completion(activity, current_user)
       
       # Validate completion data
       validate_completion_data(activity, completion_data)
       
       # Calculate time taken
       time_taken = calculate_time_taken(activity)
       
       # Start transaction
       with db.transaction():
           # Update activity status
           db.update('Activity', {
               'activityId': activity_id,
               'status': 'COMPLETED',
               'completionDate': datetime.now(),
               'comments': completion_data['comments'],
               'timeTaken': time_taken,
               'updatedAt': datetime.now()
           })
           
           # Update cost entries
           for cost in completion_data['costs']:
               db.update('ActivityCost', {
                   'activityCostId': cost['activityCostId'],
                   'value': cost['value'],
                   'updatedAt': datetime.now(),
                   'updatedBy': current_user.id
               })
           
           # Update checklist entries
           for checklist_item in completion_data['checklist']:
               db.update('ActivityChecklist', {
                   'activityChecklistId': checklist_item['activityChecklistId'],
                   'isCompleted': checklist_item['isCompleted'],
                   'completedAt': datetime.now() if checklist_item['isCompleted'] else None,
                   'completedBy': current_user.id if checklist_item['isCompleted'] else None,
                   'updatedAt': datetime.now()
               })
           
           # Save attachments
           if 'attachments' in completion_data and completion_data['attachments']:
               save_activity_attachments(activity_id, completion_data['attachments'], current_user)
       
       # Return updated activity
       return {
           'activityId': activity_id,
           'status': 'COMPLETED',
           'completionDate': datetime.now(),
           'timeTaken': time_taken,
           'comments': completion_data['comments']
       }
   ```

2. Implement validation logic:
   ```python
   def validate_activity_completion(activity, current_user):
       # Check if activity exists
       if not activity:
           raise ValidationError("Activity not found")
       
       # Check if activity is in started status
       if activity['status'] != 'STARTED':
           raise ValidationError("Only activities in 'Started' status can be completed")
       
       # Check if activity is assigned to current user
       if activity['assignedUserId'] != current_user.id:
           raise ValidationError("You can only complete activities assigned to you")
   
   def validate_completion_data(activity, completion_data):
       errors = []
       
       # Validate comments
       if 'comments' not in completion_data or not completion_data['comments']:
           errors.append("Completion comments are required")
       
       # Validate costs if activity type requires payment
       activity_type = get_activity_type_by_id(activity['activityTypeId'])
       if activity_type['paymentRequired']:
           # Get mandatory cost items
           mandatory_costs = db.query("""
               SELECT ac.activityCostId, cti.label, cti.isMandatory
               FROM ActivityCost ac
               JOIN CostTemplateItem cti ON ac.costTemplateItemId = cti.costTemplateItemId
               WHERE ac.activityId = %s AND cti.isMandatory = TRUE
           """, [activity['activityId']])
           
           # Check if all mandatory costs are provided
           provided_cost_ids = {cost['activityCostId'] for cost in completion_data.get('costs', [])}
           for cost in mandatory_costs:
               if cost['activityCostId'] not in provided_cost_ids:
                   errors.append(f"Cost value for '{cost['label']}' is required")
               else:
                   # Find the provided cost
                   provided_cost = next(c for c in completion_data['costs'] if c['activityCostId'] == cost['activityCostId'])
                   if 'value' not in provided_cost or provided_cost['value'] is None:
                       errors.append(f"Cost value for '{cost['label']}' is required")
       
       # Validate checklist if activity type requires checklist
       if activity_type['checklistRequired']:
           # Get all checklist items
           checklist_items = db.query("""
               SELECT activityChecklistId, label
               FROM ActivityChecklist
               WHERE activityId = %s
           """, [activity['activityId']])
           
           # Check if all checklist items are addressed
           provided_checklist_ids = {item['activityChecklistId'] for item in completion_data.get('checklist', [])}
           for item in checklist_items:
               if item['activityChecklistId'] not in provided_checklist_ids:
                   errors.append(f"Checklist item '{item['label']}' must be completed")
       
       # Validate attachments if activity type requires file upload
       if activity_type['fileUploadRequired']:
           if 'attachments' not in completion_data or not completion_data['attachments']:
               errors.append("At least one file attachment is required")
       
       if errors:
           raise ValidationError(errors)
   ```

3. Implement time taken calculation:
   ```python
   def calculate_time_taken(activity):
       """
       Calculate the total time taken for an activity, excluding paused periods.
       """
       # Get activity time logs
       time_logs = db.query("""
           SELECT action, timestamp
           FROM ActivityTimeLog
           WHERE activityId = %s
           ORDER BY timestamp
       """, [activity['activityId']])
       
       total_seconds = 0
       start_time = None
       
       for log in time_logs:
           if log['action'] == 'START':
               start_time = log['timestamp']
           elif log['action'] == 'PAUSE' and start_time:
               # Add time from start to pause
               total_seconds += (log['timestamp'] - start_time).total_seconds()
               start_time = None
           elif log['action'] == 'RESUME':
               start_time = log['timestamp']
       
       # Add time from last start/resume to completion
       if start_time:
           total_seconds += (datetime.now() - start_time).total_seconds()
       
       # Convert to minutes and round
       return round(total_seconds / 60)
   ```

4. Implement attachment saving:
   ```python
   def save_activity_attachments(activity_id, attachments, current_user):
       """
       Save file attachments for an activity.
       """
       for attachment in attachments:
           # Decode base64 content
           file_content = base64.b64decode(attachment['fileContent'])
           
           # Generate unique filename
           filename = f"{uuid.uuid4()}_{attachment['fileName']}"
           
           # Save file to storage
           file_path = save_file_to_storage(filename, file_content)
           
           # Create attachment record
           db.insert('ActivityAttachment', {
               'attachmentId': generate_uuid(),
               'activityId': activity_id,
               'fileName': attachment['fileName'],
               'fileSize': attachment['fileSize'],
               'fileType': attachment['fileType'],
               'filePath': file_path,
               'uploadedAt': datetime.now(),
               'uploadedBy': current_user.id
           })
   ```

## Frontend Tasks

### UI Components

1. Create Activity Completion Form component:
   - Create a form with field for completion comments
   - Display cost fields from the cost template with validation for mandatory fields
   - Display checklist items with checkboxes
   - Implement file upload section if required
   - Implement form validation for required fields
   - Add real-time validation feedback
   - Include success/error notifications

2. Create Activity Completion Modal:
   - Create a modal that appears when the "Close" button is clicked
   - Include the Activity Completion Form
   - Add submit and cancel buttons
   - Show loading state during submission

### API Integration

1. Implement service for completing an activity:
   ```typescript
   async function completeActivity(activityId, completionData) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/complete`, completionData);
       return response.data;
     } catch (error) {
       console.error('Error completing activity:', error);
       throw error;
     }
   }
   ```

2. Implement file upload handling:
   ```typescript
   async function handleFileUpload(files) {
     const attachments = [];
     
     for (const file of files) {
       try {
         // Read file as base64
         const fileContent = await readFileAsBase64(file);
         
         attachments.push({
           fileName: file.name,
           fileSize: file.size,
           fileType: file.type,
           fileContent: fileContent
         });
       } catch (error) {
         console.error('Error processing file:', error);
         throw error;
       }
     }
     
     return attachments;
   }
   
   function readFileAsBase64(file) {
     return new Promise((resolve, reject) => {
       const reader = new FileReader();
       reader.onload = () => resolve(reader.result.split(',')[1]);
       reader.onerror = error => reject(error);
       reader.readAsDataURL(file);
     });
   }
   ```

### User Flows

1. Implement activity completion flow:
   ```typescript
   async function handleActivityCompletion(activityId, formData) {
     try {
       setSubmitting(true);
       
       // Process file uploads if any
       let attachments = [];
       if (formData.files && formData.files.length > 0) {
         attachments = await handleFileUpload(formData.files);
       }
       
       // Prepare completion data
       const completionData = {
         comments: formData.comments,
         costs: formData.costs,
         checklist: formData.checklist,
         attachments: attachments
       };
       
       // Submit completion
       const result = await completeActivity(activityId, completionData);
       
       setSubmitting(false);
       showSuccessNotification('Activity completed successfully');
       closeModal();
       refreshActivityList();
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to complete activity', error.message);
     }
   }
   ```

2. Implement form validation:
   ```typescript
   function validateCompletionForm(formData, activity) {
     const errors = {};
     
     // Validate comments
     if (!formData.comments) {
       errors.comments = 'Completion comments are required';
     }
     
     // Validate costs if required
     if (activity.activityType.paymentRequired) {
       const costErrors = {};
       let hasCostErrors = false;
       
       formData.costs.forEach(cost => {
         if (cost.isMandatory && (cost.value === null || cost.value === undefined)) {
           costErrors[cost.activityCostId] = 'This cost value is required';
           hasCostErrors = true;
         }
       });
       
       if (hasCostErrors) {
         errors.costs = costErrors;
       }
     }
     
     // Validate checklist if required
     if (activity.activityType.checklistRequired) {
       const allCompleted = formData.checklist.every(item => item.isCompleted !== undefined);
       if (!allCompleted) {
         errors.checklist = 'All checklist items must be completed';
       }
     }
     
     // Validate file uploads if required
     if (activity.activityType.fileUploadRequired && (!formData.files || formData.files.length === 0)) {
       errors.files = 'At least one file attachment is required';
     }
     
     return errors;
   }
   ```

3. Implement cost field handling:
   ```typescript
   function handleCostChange(costId, value) {
     const updatedCosts = costs.map(cost => {
       if (cost.activityCostId === costId) {
         return { ...cost, value };
       }
       return cost;
     });
     
     setCosts(updatedCosts);
   }
   ```

4. Implement checklist handling:
   ```typescript
   function handleChecklistChange(itemId, isCompleted) {
     const updatedChecklist = checklist.map(item => {
       if (item.activityChecklistId === itemId) {
         return { ...item, isCompleted };
       }
       return item;
     });
     
     setChecklist(updatedChecklist);
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Activity management system must be implemented
- Activity Type management must be implemented
- Cost Template management must be implemented
- Checklist Template management must be implemented
- File storage system must be in place
- API framework must support validation and error handling

### Cross-team Dependencies
- UI/UX team must provide design mockups for the activity completion form
- Database team must create the necessary tables and relationships
- File storage team must provide APIs for file upload and retrieval