# US-SCH-TM-10: Apply Templates to Activities - Task Breakdown

## User Story
**As a** field technician,  
**I want to** have cost and checklist templates automatically applied to my activities,  
**So that** I can follow standardized procedures and collect required data consistently.

## Acceptance Criteria
- Given I am logged in as a field technician
- When I start or view an activity
- Then the system should automatically apply any associated cost templates
- And the system should automatically apply any associated checklist templates
- And I should see all cost fields that need to be filled out
- And I should see all checklist items that need to be completed
- And the system should indicate which fields and items are mandatory
- And the system should prevent activity completion until all mandatory items are addressed

## Backend Tasks

### Database Changes
1. Create a new table for activity cost entries:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityCostEntry (
     costEntryId UUID PRIMARY KEY,
     activityId UUID NOT NULL REFERENCES Activity(activityId) ON DELETE CASCADE,
     costTemplateItemId UUID NOT NULL REFERENCES CostTemplateItem(costTemplateItemId),
     value DECIMAL(15,2),
     notes TEXT,
     enteredBy UUID REFERENCES User(userId),
     enteredAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedBy UUID REFERENCES User(userId),
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(activityId, costTemplateItemId)
   );
   ```

2. Create a new table for activity checklist entries:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityChecklistEntry (
     checklistEntryId UUID PRIMARY KEY,
     activityId UUID NOT NULL REFERENCES Activity(activityId) ON DELETE CASCADE,
     checklistTemplateItemId UUID NOT NULL REFERENCES ChecklistTemplateItem(checklistTemplateItemId),
     isCompleted BOOLEAN DEFAULT FALSE,
     completedBy UUID REFERENCES User(userId),
     completedAt TIMESTAMP,
     notes TEXT,
     UNIQUE(activityId, checklistTemplateItemId)
   );
   ```

3. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_activity_cost_entry_activity ON ActivityCostEntry(activityId);
   CREATE INDEX idx_activity_cost_entry_item ON ActivityCostEntry(costTemplateItemId);
   CREATE INDEX idx_activity_checklist_entry_activity ON ActivityChecklistEntry(activityId);
   CREATE INDEX idx_activity_checklist_entry_item ON ActivityChecklistEntry(checklistTemplateItemId);
   CREATE INDEX idx_activity_checklist_entry_completed ON ActivityChecklistEntry(isCompleted);
   ```

### API Endpoints

1. Create an API endpoint to get activity with applied templates:
   - **Endpoint**: `GET /api/schedule/activities/{activity_id}/with-templates`
   - **Response Schema**:
     ```json
     {
       "activity": {
         "activityId": "uuid",
         "title": "string",
         "description": "string",
         "status": "string",
         "dueDate": "datetime",
         "startedAt": "datetime",
         "completedAt": "datetime"
       },
       "costTemplate": {
         "costTemplateId": "uuid",
         "name": "string",
         "items": [
           {
             "costTemplateItemId": "uuid",
             "label": "string",
             "isMandatory": "boolean",
             "value": "decimal",
             "notes": "string",
             "isComplete": "boolean"
           }
         ]
       },
       "checklistTemplate": {
         "checklistTemplateId": "uuid",
         "name": "string",
         "items": [
           {
             "checklistTemplateItemId": "uuid",
             "description": "string",
             "isMandatory": "boolean",
             "isCompleted": "boolean",
             "completedBy": {
               "userId": "uuid",
               "name": "string"
             },
             "completedAt": "datetime",
             "notes": "string"
           }
         ]
       }
     }
     ```

2. Create an API endpoint to update cost entries:
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/cost-entries`
   - **Request Schema**:
     ```json
     {
       "entries": [
         {
           "costTemplateItemId": "uuid",
           "value": "decimal",
           "notes": "string"
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "entries": [
         {
           "costEntryId": "uuid",
           "costTemplateItemId": "uuid",
           "value": "decimal",
           "notes": "string",
           "enteredBy": {
             "userId": "uuid",
             "name": "string"
           },
           "enteredAt": "datetime"
         }
       ]
     }
     ```

3. Create an API endpoint to update checklist entries:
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
       "success": "boolean",
       "entries": [
         {
           "checklistEntryId": "uuid",
           "checklistTemplateItemId": "uuid",
           "isCompleted": "boolean",
           "completedBy": {
             "userId": "uuid",
             "name": "string"
           },
           "completedAt": "datetime",
           "notes": "string"
         }
       ]
     }
     ```

### Business Logic

1. Implement service to get activity with applied templates:
   ```python
   def get_activity_with_templates(activity_id):
       # Get activity details
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       result = {
           'activity': activity,
           'costTemplate': None,
           'checklistTemplate': None
       }
       
       # Get cost template if associated
       if activity.get('costTemplateId'):
           cost_template = get_cost_template_by_id(activity['costTemplateId'])
           
           if cost_template:
               # Get cost entries for this activity
               cost_entries = db.query(
                   """
                   SELECT 
                       ce.costEntryId,
                       ce.costTemplateItemId,
                       ce.value,
                       ce.notes,
                       ce.enteredBy,
                       ce.enteredAt,
                       u.name as enteredByName
                   FROM 
                       ActivityCostEntry ce
                   LEFT JOIN 
                       User u ON ce.enteredBy = u.userId
                   WHERE 
                       ce.activityId = %s
                   """,
                   [activity_id]
               )
               
               # Create a lookup for quick access
               cost_entry_map = {entry['costTemplateItemId']: entry for entry in cost_entries}
               
               # Merge template items with entries
               for item in cost_template['items']:
                   entry = cost_entry_map.get(item['costTemplateItemId'])
                   if entry:
                       item['value'] = entry['value']
                       item['notes'] = entry['notes']
                       item['isComplete'] = entry['value'] is not None
                       item['enteredBy'] = {
                           'userId': entry['enteredBy'],
                           'name': entry['enteredByName']
                       }
                       item['enteredAt'] = entry['enteredAt']
                   else:
                       item['value'] = None
                       item['notes'] = None
                       item['isComplete'] = False
                       item['enteredBy'] = None
                       item['enteredAt'] = None
               
               result['costTemplate'] = cost_template
       
       # Get checklist template if associated
       if activity.get('checklistTemplateId'):
           checklist_template = get_checklist_template_by_id(activity['checklistTemplateId'])
           
           if checklist_template:
               # Get checklist entries for this activity
               checklist_entries = db.query(
                   """
                   SELECT 
                       ce.checklistEntryId,
                       ce.checklistTemplateItemId,
                       ce.isCompleted,
                       ce.completedBy,
                       ce.completedAt,
                       ce.notes,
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
               
               # Create a lookup for quick access
               checklist_entry_map = {entry['checklistTemplateItemId']: entry for entry in checklist_entries}
               
               # Merge template items with entries
               for item in checklist_template['items']:
                   entry = checklist_entry_map.get(item['checklistTemplateItemId'])
                   if entry:
                       item['isCompleted'] = entry['isCompleted']
                       item['notes'] = entry['notes']
                       if entry['completedBy']:
                           item['completedBy'] = {
                               'userId': entry['completedBy'],
                               'name': entry['completedByName']
                           }
                           item['completedAt'] = entry['completedAt']
                       else:
                           item['completedBy'] = None
                           item['completedAt'] = None
                   else:
                       item['isCompleted'] = False
                       item['notes'] = None
                       item['completedBy'] = None
                       item['completedAt'] = None
               
               result['checklistTemplate'] = checklist_template
       
       return result
   ```

2. Implement service to update cost entries:
   ```python
   def update_activity_cost_entries(activity_id, entries_data, current_user):
       # Validate activity exists and user has permission
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to modify this activity
       validate_user_permission(current_user, activity)
       
       # Validate activity has a cost template
       if not activity.get('costTemplateId'):
           raise ValidationError("Activity does not have a cost template")
       
       # Get cost template to validate entries
       cost_template = get_cost_template_by_id(activity['costTemplateId'])
       if not cost_template:
           raise ValidationError("Cost template not found")
       
       # Create a lookup of valid template items
       valid_items = {item['costTemplateItemId']: item for item in cost_template['items']}
       
       # Validate all entries reference valid template items
       for entry in entries_data['entries']:
           if entry['costTemplateItemId'] not in valid_items:
               raise ValidationError(f"Invalid cost template item: {entry['costTemplateItemId']}")
       
       # Start transaction
       with db.transaction():
           updated_entries = []
           
           for entry_data in entries_data['entries']:
               # Check if entry already exists
               existing_entry = db.get_one(
                   'ActivityCostEntry', 
                   {
                       'activityId': activity_id,
                       'costTemplateItemId': entry_data['costTemplateItemId']
                   }
               )
               
               if existing_entry:
                   # Update existing entry
                   db.update(
                       'ActivityCostEntry',
                       {'costEntryId': existing_entry['costEntryId']},
                       {
                           'value': entry_data.get('value'),
                           'notes': entry_data.get('notes'),
                           'updatedBy': current_user.id,
                           'updatedAt': datetime.now()
                       }
                   )
                   entry_id = existing_entry['costEntryId']
               else:
                   # Create new entry
                   entry_id = generate_uuid()
                   db.insert('ActivityCostEntry', {
                       'costEntryId': entry_id,
                       'activityId': activity_id,
                       'costTemplateItemId': entry_data['costTemplateItemId'],
                       'value': entry_data.get('value'),
                       'notes': entry_data.get('notes'),
                       'enteredBy': current_user.id,
                       'updatedBy': current_user.id
                   })
               
               # Get the updated entry
               updated_entry = db.get_one('ActivityCostEntry', {'costEntryId': entry_id})
               updated_entries.append(updated_entry)
       
       # Return success and updated entries
       return {
           'success': True,
           'entries': updated_entries
       }
   ```

3. Implement service to update checklist entries:
   ```python
   def update_activity_checklist_entries(activity_id, entries_data, current_user):
       # Validate activity exists and user has permission
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to modify this activity
       validate_user_permission(current_user, activity)
       
       # Validate activity has a checklist template
       if not activity.get('checklistTemplateId'):
           raise ValidationError("Activity does not have a checklist template")
       
       # Get checklist template to validate entries
       checklist_template = get_checklist_template_by_id(activity['checklistTemplateId'])
       if not checklist_template:
           raise ValidationError("Checklist template not found")
       
       # Create a lookup of valid template items
       valid_items = {item['checklistTemplateItemId']: item for item in checklist_template['items']}
       
       # Validate all entries reference valid template items
       for entry in entries_data['entries']:
           if entry['checklistTemplateItemId'] not in valid_items:
               raise ValidationError(f"Invalid checklist template item: {entry['checklistTemplateItemId']}")
       
       # Start transaction
       with db.transaction():
           updated_entries = []
           
           for entry_data in entries_data['entries']:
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
                       'notes': entry_data.get('notes')
                   })
               
               # Get the updated entry
               updated_entry = db.get_one('ActivityChecklistEntry', {'checklistEntryId': entry_id})
               updated_entries.append(updated_entry)
       
       # Return success and updated entries
       return {
           'success': True,
           'entries': updated_entries
       }
   ```

4. Implement validation for activity completion:
   ```python
   def validate_activity_completion_requirements(activity_id):
       # Get activity with templates
       activity_data = get_activity_with_templates(activity_id)
       
       missing_requirements = []
       
       # Check cost template requirements
       if activity_data.get('costTemplate'):
           for item in activity_data['costTemplate']['items']:
               if item['isMandatory'] and not item['isComplete']:
                   missing_requirements.append(f"Cost item '{item['label']}' is required")
       
       # Check checklist template requirements
       if activity_data.get('checklistTemplate'):
           for item in activity_data['checklistTemplate']['items']:
               if item['isMandatory'] and not item['isCompleted']:
                   missing_requirements.append(f"Checklist item '{item['description']}' must be completed")
       
       return missing_requirements
   ```

## Frontend Tasks

### UI Components

1. Create Activity Templates View component:
   - Display activity details at the top
   - Show cost template section if available
   - Show checklist template section if available
   - Implement form fields for cost entries
   - Implement checkboxes for checklist items
   - Add validation for required fields
   - Include save buttons for each section

2. Create Cost Template Entry component:
   - Create a form with fields for each cost item
   - Implement validation for mandatory fields
   - Add support for decimal values and notes
   - Include visual indicators for mandatory fields
   - Add real-time validation feedback

3. Create Checklist Template Entry component:
   - Create a list with checkboxes for each checklist item
   - Implement completion tracking with timestamps
   - Add support for notes on each item
   - Include visual indicators for mandatory items
   - Add progress tracking for overall completion

4. Update Activity Detail page:
   - Add tabs for different activity sections
   - Include a dedicated tab for templates
   - Show completion status for cost and checklist items
   - Add validation before allowing activity completion

### API Integration

1. Implement service to get activity with templates:
   ```typescript
   async function getActivityWithTemplates(activityId) {
     try {
       const response = await api.get(`/api/schedule/activities/${activityId}/with-templates`);
       return response.data;
     } catch (error) {
       console.error('Error fetching activity with templates:', error);
       throw error;
     }
   }
   ```

2. Implement service to update cost entries:
   ```typescript
   async function updateActivityCostEntries(activityId, entriesData) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/cost-entries`, entriesData);
       return response.data;
     } catch (error) {
       console.error('Error updating cost entries:', error);
       throw error;
     }
   }
   ```

3. Implement service to update checklist entries:
   ```typescript
   async function updateActivityChecklistEntries(activityId, entriesData) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/checklist-entries`, entriesData);
       return response.data;
     } catch (error) {
       console.error('Error updating checklist entries:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement cost entry form:
   ```typescript
   function CostEntryForm({ activityId, costTemplate, onSave }) {
     const [formValues, setFormValues] = useState({});
     const [errors, setErrors] = useState({});
     const [submitting, setSubmitting] = useState(false);
     const [saveError, setSaveError] = useState(null);
     
     // Initialize form values from template
     useEffect(() => {
       if (costTemplate && costTemplate.items) {
         const initialValues = {};
         costTemplate.items.forEach(item => {
           initialValues[item.costTemplateItemId] = {
             value: item.value || '',
             notes: item.notes || ''
           };
         });
         setFormValues(initialValues);
       }
     }, [costTemplate]);
     
     const handleValueChange = (itemId, field, value) => {
       setFormValues(prev => ({
         ...prev,
         [itemId]: {
           ...prev[itemId],
           [field]: value
         }
       }));
       
       // Clear error when user types
       if (errors[itemId]) {
         setErrors(prev => ({
           ...prev,
           [itemId]: null
         }));
       }
     };
     
     const validateForm = () => {
       const newErrors = {};
       let isValid = true;
       
       costTemplate.items.forEach(item => {
         if (item.isMandatory) {
           const value = formValues[item.costTemplateItemId]?.value;
           if (!value && value !== 0) {
             newErrors[item.costTemplateItemId] = 'This field is required';
             isValid = false;
           }
         }
       });
       
       setErrors(newErrors);
       return isValid;
     };
     
     const handleSubmit = async (e) => {
       e.preventDefault();
       
       if (!validateForm()) {
         return;
       }
       
       try {
         setSubmitting(true);
         setSaveError(null);
         
         // Format data for API
         const entries = Object.entries(formValues).map(([costTemplateItemId, data]) => ({
           costTemplateItemId,
           value: data.value === '' ? null : parseFloat(data.value),
           notes: data.notes
         }));
         
         const result = await updateActivityCostEntries(activityId, { entries });
         
         setSubmitting(false);
         showSuccessNotification('Cost entries saved successfully');
         
         if (onSave) {
           onSave(result);
         }
       } catch (error) {
         setSubmitting(false);
         setSaveError(error.message || 'Failed to save cost entries');
       }
     };
     
     if (!costTemplate) {
       return <Alert severity="info">No cost template associated with this activity</Alert>;
     }
     
     return (
       <form onSubmit={handleSubmit}>
         <Typography variant="h6" gutterBottom>
           {costTemplate.name}
         </Typography>
         
         {saveError && <Alert severity="error" sx={{ mb: 2 }}>{saveError}</Alert>}
         
         {costTemplate.items.map(item => (
           <Box key={item.costTemplateItemId} sx={{ mb: 3 }}>
             <TextField
               label={item.label}
               type="number"
               required={item.isMandatory}
               fullWidth
               value={formValues[item.costTemplateItemId]?.value || ''}
               onChange={(e) => handleValueChange(item.costTemplateItemId, 'value', e.target.value)}
               error={!!errors[item.costTemplateItemId]}
               helperText={errors[item.costTemplateItemId] || (item.isMandatory ? 'Required' : 'Optional')}
               InputProps={{
                 startAdornment: <InputAdornment position="start">$</InputAdornment>,
               }}
               sx={{ mb: 1 }}
             />
             <TextField
               label="Notes"
               multiline
               rows={2}
               fullWidth
               value={formValues[item.costTemplateItemId]?.notes || ''}
               onChange={(e) => handleValueChange(item.costTemplateItemId, 'notes', e.target.value)}
             />
           </Box>
         ))}
         
         <Button
           type="submit"
           variant="contained"
           color="primary"
           disabled={submitting}
           startIcon={submitting ? <CircularProgress size={20} /> : null}
         >
           Save Cost Entries
         </Button>
       </form>
     );
   }
   ```

2. Implement checklist entry form:
   ```typescript
   function ChecklistEntryForm({ activityId, checklistTemplate, onSave }) {
     const [entries, setEntries] = useState({});
     const [submitting, setSubmitting] = useState(false);
     const [saveError, setSaveError] = useState(null);
     
     // Initialize entries from template
     useEffect(() => {
       if (checklistTemplate && checklistTemplate.items) {
         const initialEntries = {};
         checklistTemplate.items.forEach(item => {
           initialEntries[item.checklistTemplateItemId] = {
             isCompleted: item.isCompleted || false,
             notes: item.notes || ''
           };
         });
         setEntries(initialEntries);
       }
     }, [checklistTemplate]);
     
     const handleCheckChange = (itemId, checked) => {
       setEntries(prev => ({
         ...prev,
         [itemId]: {
           ...prev[itemId],
           isCompleted: checked
         }
       }));
     };
     
     const handleNotesChange = (itemId, notes) => {
       setEntries(prev => ({
         ...prev,
         [itemId]: {
           ...prev[itemId],
           notes
         }
       }));
     };
     
     const calculateProgress = () => {
       if (!checklistTemplate || !checklistTemplate.items || checklistTemplate.items.length === 0) {
         return 0;
       }
       
       const completedCount = checklistTemplate.items.filter(
         item => entries[item.checklistTemplateItemId]?.isCompleted
       ).length;
       
       return (completedCount / checklistTemplate.items.length) * 100;
     };
     
     const handleSubmit = async (e) => {
       e.preventDefault();
       
       try {
         setSubmitting(true);
         setSaveError(null);
         
         // Format data for API
         const entriesData = Object.entries(entries).map(([checklistTemplateItemId, data]) => ({
           checklistTemplateItemId,
           isCompleted: data.isCompleted,
           notes: data.notes
         }));
         
         const result = await updateActivityChecklistEntries(activityId, { entries: entriesData });
         
         setSubmitting(false);
         showSuccessNotification('Checklist entries saved successfully');
         
         if (onSave) {
           onSave(result);
         }
       } catch (error) {
         setSubmitting(false);
         setSaveError(error.message || 'Failed to save checklist entries');
       }
     };
     
     if (!checklistTemplate) {
       return <Alert severity="info">No checklist template associated with this activity</Alert>;
     }
     
     const progress = calculateProgress();
     
     return (
       <form onSubmit={handleSubmit}>
         <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
           <Typography variant="h6" sx={{ flexGrow: 1 }}>
             {checklistTemplate.name}
           </Typography>
           <Typography variant="body2" color="text.secondary" sx={{ mr: 1 }}>
             {Math.round(progress)}% Complete
           </Typography>
           <LinearProgress 
             variant="determinate" 
             value={progress} 
             sx={{ width: 100 }} 
           />
         </Box>
         
         {saveError && <Alert severity="error" sx={{ mb: 2 }}>{saveError}</Alert>}
         
         <List>
           {checklistTemplate.items.map(item => (
             <ListItem 
               key={item.checklistTemplateItemId}
               alignItems="flex-start"
               sx={{ 
                 borderLeft: item.isMandatory ? '3px solid red' : 'none',
                 pl: item.isMandatory ? 1 : 2,
                 mb: 1
               }}
             >
               <ListItemIcon>
                 <Checkbox
                   edge="start"
                   checked={entries[item.checklistTemplateItemId]?.isCompleted || false}
                   onChange={(e) => handleCheckChange(item.checklistTemplateItemId, e.target.checked)}
                 />
               </ListItemIcon>
               <ListItemText
                 primary={
                   <Typography
                     variant="body1"
                     style={{
                       textDecoration: entries[item.checklistTemplateItemId]?.isCompleted ? 'line-through' : 'none',
                       color: entries[item.checklistTemplateItemId]?.isCompleted ? 'text.secondary' : 'text.primary'
                     }}
                   >
                     {item.description}
                     {item.isMandatory && <span style={{ color: 'red' }}> *</span>}
                   </Typography>
                 }
                 secondary={
                   <TextField
                     label="Notes"
                     multiline
                     rows={2}
                     fullWidth
                     value={entries[item.checklistTemplateItemId]?.notes || ''}
                     onChange={(e) => handleNotesChange(item.checklistTemplateItemId, e.target.value)}
                     margin="normal"
                   />
                 }
               />
               {item.completedBy && (
                 <ListItemSecondaryAction>
                   <Tooltip title={`Completed by ${item.completedBy.name} on ${formatDate(item.completedAt)}`}>
                     <Chip 
                       icon={<CheckCircleIcon />} 
                       label="Completed" 
                       color="success" 
                       size="small" 
                     />
                   </Tooltip>
                 </ListItemSecondaryAction>
               )}
             </ListItem>
           ))}
         </List>
         
         <Button
           type="submit"
           variant="contained"
           color="primary"
           disabled={submitting}
           startIcon={submitting ? <CircularProgress size={20} /> : null}
         >
           Save Checklist
         </Button>
       </form>
     );
   }
   ```

3. Implement activity templates view:
   ```typescript
   function ActivityTemplatesView({ activityId }) {
     const [activityData, setActivityData] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     
     const loadActivityWithTemplates = async () => {
       try {
         setLoading(true);
         const data = await getActivityWithTemplates(activityId);
         setActivityData(data);
         setLoading(false);
       } catch (err) {
         setError('Failed to load activity templates');
         setLoading(false);
       }
     };
     
     useEffect(() => {
       loadActivityWithTemplates();
     }, [activityId]);
     
     const handleCostSave = () => {
       loadActivityWithTemplates();
     };
     
     const handleChecklistSave = () => {
       loadActivityWithTemplates();
     };
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     if (error) {
       return <Alert severity="error">{error}</Alert>;
     }