# US-SCH-TM-09: Select Templates for Activities - Task Breakdown

## User Story
**As a** schedule manager,  
**I want to** select appropriate cost and checklist templates for activities,  
**So that** I can ensure standardized data collection during activity execution.

## Acceptance Criteria
- Given I am logged in as a schedule manager
- When I am configuring a schedule or viewing an activity
- Then I should be able to select from available cost templates
- And I should be able to select from available checklist templates
- And I should be able to see a preview of the selected templates
- And the system should validate that the selected templates are compatible with the activity type
- And the selected templates should be associated with the activity

## Backend Tasks

### Database Changes
1. Update the `Activity` table to include template references:
   ```sql
   ALTER TABLE Activity
   ADD COLUMN costTemplateId UUID REFERENCES CostTemplate(costTemplateId),
   ADD COLUMN checklistTemplateId UUID REFERENCES ChecklistTemplate(checklistTemplateId);
   ```

2. Create a new table for activity template selections:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityTemplateSelection (
     selectionId UUID PRIMARY KEY,
     activityId UUID NOT NULL REFERENCES Activity(activityId) ON DELETE CASCADE,
     costTemplateId UUID REFERENCES CostTemplate(costTemplateId),
     checklistTemplateId UUID REFERENCES ChecklistTemplate(checklistTemplateId),
     selectedBy UUID REFERENCES User(userId),
     selectedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(activityId)
   );
   ```

3. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_activity_cost_template ON Activity(costTemplateId);
   CREATE INDEX idx_activity_checklist_template ON Activity(checklistTemplateId);
   CREATE INDEX idx_activity_template_selection ON ActivityTemplateSelection(activityId);
   ```

### API Endpoints

1. Create a new API endpoint for template selection:
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/templates`
   - **Request Schema**:
     ```json
     {
       "costTemplateId": "uuid",
       "checklistTemplateId": "uuid"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "selectionId": "uuid",
       "activityId": "uuid",
       "costTemplate": {
         "costTemplateId": "uuid",
         "name": "string",
         "items": [
           {
             "costTemplateItemId": "uuid",
             "label": "string",
             "isMandatory": "boolean"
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
             "isMandatory": "boolean"
           }
         ]
       },
       "selectedBy": {
         "userId": "uuid",
         "name": "string"
       },
       "selectedAt": "datetime"
     }
     ```

2. Create an API endpoint to get available templates for an activity:
   - **Endpoint**: `GET /api/schedule/activities/{activity_id}/available-templates`
   - **Response Schema**:
     ```json
     {
       "costTemplates": [
         {
           "costTemplateId": "uuid",
           "name": "string",
           "itemCount": "integer"
         }
       ],
       "checklistTemplates": [
         {
           "checklistTemplateId": "uuid",
           "name": "string",
           "itemCount": "integer"
         }
       ]
     }
     ```

### Business Logic

1. Implement template selection service:
   ```python
   def select_templates_for_activity(activity_id, template_data, current_user):
       # Validate activity exists and user has permission
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to modify this activity
       validate_user_permission(current_user, activity)
       
       # Validate templates exist
       cost_template = None
       checklist_template = None
       
       if 'costTemplateId' in template_data and template_data['costTemplateId']:
           cost_template = get_cost_template_by_id(template_data['costTemplateId'])
           if not cost_template:
               raise ValidationError("Cost template not found")
       
       if 'checklistTemplateId' in template_data and template_data['checklistTemplateId']:
           checklist_template = get_checklist_template_by_id(template_data['checklistTemplateId'])
           if not checklist_template:
               raise ValidationError("Checklist template not found")
       
       # Validate templates are compatible with activity type
       validate_template_compatibility(activity, cost_template, checklist_template)
       
       # Start transaction
       with db.transaction():
           # Check if selection already exists
           existing_selection = db.get_one(
               'ActivityTemplateSelection', 
               {'activityId': activity_id}
           )
           
           if existing_selection:
               # Update existing selection
               db.update(
                   'ActivityTemplateSelection',
                   {'selectionId': existing_selection['selectionId']},
                   {
                       'costTemplateId': template_data.get('costTemplateId'),
                       'checklistTemplateId': template_data.get('checklistTemplateId'),
                       'selectedBy': current_user.id,
                       'selectedAt': datetime.now()
                   }
               )
               selection_id = existing_selection['selectionId']
           else:
               # Create new selection
               selection_id = generate_uuid()
               db.insert('ActivityTemplateSelection', {
                   'selectionId': selection_id,
                   'activityId': activity_id,
                   'costTemplateId': template_data.get('costTemplateId'),
                   'checklistTemplateId': template_data.get('checklistTemplateId'),
                   'selectedBy': current_user.id
               })
           
           # Update activity with template references
           db.update(
               'Activity',
               {'activityId': activity_id},
               {
                   'costTemplateId': template_data.get('costTemplateId'),
                   'checklistTemplateId': template_data.get('checklistTemplateId'),
                   'updatedBy': current_user.id,
                   'updatedAt': datetime.now()
               }
           )
       
       # Return complete selection with template details
       return get_activity_template_selection(activity_id)
   ```

2. Implement template compatibility validation:
   ```python
   def validate_template_compatibility(activity, cost_template, checklist_template):
       # Get activity type requirements
       activity_type = get_activity_type_by_id(activity['activityTypeId'])
       
       # Check if cost template is required but not provided
       if activity_type['requiresCostTracking'] and not cost_template:
           raise ValidationError("Cost template is required for this activity type")
       
       # Check if checklist template is required but not provided
       if activity_type['requiresChecklist'] and not checklist_template:
           raise ValidationError("Checklist template is required for this activity type")
       
       # Additional compatibility checks can be added here
       # For example, checking if the templates have the required fields
       # or if they are approved for use with this activity type
   ```

3. Implement service to get available templates:
   ```python
   def get_available_templates_for_activity(activity_id):
       # Get activity and its type
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       activity_type = get_activity_type_by_id(activity['activityTypeId'])
       company_id = activity['companyId']
       
       # Get all cost templates for the company
       cost_templates = db.query(
           """
           SELECT 
               ct.costTemplateId, 
               ct.name,
               COUNT(cti.costTemplateItemId) as itemCount
           FROM 
               CostTemplate ct
           LEFT JOIN 
               CostTemplateItem cti ON ct.costTemplateId = cti.costTemplateId
           WHERE 
               ct.companyId = %s
           GROUP BY 
               ct.costTemplateId, ct.name
           ORDER BY 
               ct.name
           """,
           [company_id]
       )
       
       # Get all checklist templates for the company
       checklist_templates = db.query(
           """
           SELECT 
               ct.checklistTemplateId, 
               ct.name,
               COUNT(cti.checklistTemplateItemId) as itemCount
           FROM 
               ChecklistTemplate ct
           LEFT JOIN 
               ChecklistTemplateItem cti ON ct.checklistTemplateId = cti.checklistTemplateId
           WHERE 
               ct.companyId = %s
           GROUP BY 
               ct.checklistTemplateId, ct.name
           ORDER BY 
               ct.name
           """,
           [company_id]
       )
       
       return {
           'costTemplates': cost_templates,
           'checklistTemplates': checklist_templates
       }
   ```

## Frontend Tasks

### UI Components

1. Create Template Selection component:
   - Create a form with dropdown selectors for cost and checklist templates
   - Implement template preview functionality
   - Add validation for required templates
   - Include success/error notifications
   - Add loading states for async operations

2. Create Template Preview component:
   - Display a read-only view of the selected template
   - Show cost items with their labels and mandatory flags
   - Show checklist items with their descriptions and mandatory flags
   - Implement collapsible sections for better organization

3. Update Activity Detail page:
   - Add a section for template selection
   - Display currently selected templates
   - Add a button to change template selections
   - Show template preview in a modal or expandable panel

### API Integration

1. Implement service for template selection:
   ```typescript
   async function selectTemplatesForActivity(activityId, templateData) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/templates`, templateData);
       return response.data;
     } catch (error) {
       console.error('Error selecting templates:', error);
       throw error;
     }
   }
   ```

2. Implement service to fetch available templates:
   ```typescript
   async function getAvailableTemplates(activityId) {
     try {
       const response = await api.get(`/api/schedule/activities/${activityId}/available-templates`);
       return response.data;
     } catch (error) {
       console.error('Error fetching available templates:', error);
       throw error;
     }
   }
   ```

3. Implement service to fetch template details:
   ```typescript
   async function getCostTemplateDetails(templateId) {
     try {
       const response = await api.get(`/api/schedule/cost-templates/${templateId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching cost template details:', error);
       throw error;
     }
   }
   
   async function getChecklistTemplateDetails(templateId) {
     try {
       const response = await api.get(`/api/schedule/checklist-templates/${templateId}`);
       return response.data;
     } catch (error) {
       console.error('Error fetching checklist template details:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement template selection flow:
   ```typescript
   function TemplateSelectionForm({ activityId, onSuccess }) {
     const [costTemplateId, setCostTemplateId] = useState(null);
     const [checklistTemplateId, setChecklistTemplateId] = useState(null);
     const [availableTemplates, setAvailableTemplates] = useState(null);
     const [loading, setLoading] = useState(true);
     const [submitting, setSubmitting] = useState(false);
     const [error, setError] = useState(null);
     
     useEffect(() => {
       async function loadTemplates() {
         try {
           setLoading(true);
           const templates = await getAvailableTemplates(activityId);
           setAvailableTemplates(templates);
           
           // Get current selections if any
           const activity = await getActivityDetails(activityId);
           setCostTemplateId(activity.costTemplateId);
           setChecklistTemplateId(activity.checklistTemplateId);
           
           setLoading(false);
         } catch (err) {
           setError('Failed to load templates');
           setLoading(false);
         }
       }
       
       loadTemplates();
     }, [activityId]);
     
     async function handleSubmit() {
       try {
         setSubmitting(true);
         setError(null);
         
         await selectTemplatesForActivity(activityId, {
           costTemplateId,
           checklistTemplateId
         });
         
         setSubmitting(false);
         showSuccessNotification('Templates selected successfully');
         
         if (onSuccess) {
           onSuccess();
         }
       } catch (err) {
         setSubmitting(false);
         setError(err.message || 'Failed to select templates');
       }
     }
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     return (
       <Form onSubmit={handleSubmit}>
         {error && <Alert severity="error">{error}</Alert>}
         
         <FormControl fullWidth margin="normal">
           <InputLabel>Cost Template</InputLabel>
           <Select
             value={costTemplateId || ''}
             onChange={(e) => setCostTemplateId(e.target.value)}
           >
             <MenuItem value="">None</MenuItem>
             {availableTemplates?.costTemplates.map(template => (
               <MenuItem key={template.costTemplateId} value={template.costTemplateId}>
                 {template.name} ({template.itemCount} items)
               </MenuItem>
             ))}
           </Select>
         </FormControl>
         
         {costTemplateId && (
           <TemplatePreview 
             type="cost" 
             templateId={costTemplateId} 
           />
         )}
         
         <FormControl fullWidth margin="normal">
           <InputLabel>Checklist Template</InputLabel>
           <Select
             value={checklistTemplateId || ''}
             onChange={(e) => setChecklistTemplateId(e.target.value)}
           >
             <MenuItem value="">None</MenuItem>
             {availableTemplates?.checklistTemplates.map(template => (
               <MenuItem key={template.checklistTemplateId} value={template.checklistTemplateId}>
                 {template.name} ({template.itemCount} items)
               </MenuItem>
             ))}
           </Select>
         </FormControl>
         
         {checklistTemplateId && (
           <TemplatePreview 
             type="checklist" 
             templateId={checklistTemplateId} 
           />
         )}
         
         <Button
           type="submit"
           variant="contained"
           color="primary"
           disabled={submitting}
           startIcon={submitting ? <CircularProgress size={20} /> : null}
         >
           Save Template Selection
         </Button>
       </Form>
     );
   }
   ```

2. Implement template preview component:
   ```typescript
   function TemplatePreview({ type, templateId }) {
     const [template, setTemplate] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     
     useEffect(() => {
       async function loadTemplate() {
         try {
           setLoading(true);
           
           if (type === 'cost') {
             const data = await getCostTemplateDetails(templateId);
             setTemplate(data);
           } else if (type === 'checklist') {
             const data = await getChecklistTemplateDetails(templateId);
             setTemplate(data);
           }
           
           setLoading(false);
         } catch (err) {
           setError(`Failed to load ${type} template`);
           setLoading(false);
         }
       }
       
       if (templateId) {
         loadTemplate();
       }
     }, [type, templateId]);
     
     if (loading) {
       return <Skeleton height={100} />;
     }
     
     if (error) {
       return <Alert severity="error">{error}</Alert>;
     }
     
     if (!template) {
       return null;
     }
     
     return (
       <Card variant="outlined" sx={{ mt: 2, mb: 2 }}>
         <CardHeader
           title={`${template.name} Preview`}
           subheader={`${type === 'cost' ? 'Cost' : 'Checklist'} Template`}
         />
         <CardContent>
           {type === 'cost' && (
             <List>
               {template.items.map(item => (
                 <ListItem key={item.costTemplateItemId}>
                   <ListItemText
                     primary={item.label}
                     secondary={item.isMandatory ? 'Required' : 'Optional'}
                   />
                 </ListItem>
               ))}
             </List>
           )}
           
           {type === 'checklist' && (
             <List>
               {template.items.map(item => (
                 <ListItem key={item.checklistTemplateItemId}>
                   <ListItemText
                     primary={item.description}
                     secondary={item.isMandatory ? 'Required' : 'Optional'}
                   />
                 </ListItem>
               ))}
             </List>
           )}
         </CardContent>
       </Card>
     );
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Cost Template and Checklist Template management must be implemented
- Activity management system must be in place
- User authentication and authorization system must be implemented
- API framework must support validation and error handling

### Cross-team Dependencies
- UI/UX team must provide design mockups for the template selection interface
- Database team must implement the necessary table changes
- Integration with the activity lifecycle management system is required