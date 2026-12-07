# US-SCH-TM-11: Customize Templates for Activities - Task Breakdown

## User Story
**As a** schedule manager,  
**I want to** customize templates for specific activities,  
**So that** I can adapt standardized processes to unique situations while maintaining consistency.

## Acceptance Criteria
- Given I am logged in as a schedule manager
- When I am configuring a schedule or viewing an activity
- Then I should be able to customize the selected cost template for this specific activity
- And I should be able to customize the selected checklist template for this specific activity
- And I should be able to add, remove, or modify items in the templates
- And the system should maintain the link to the original template for reference
- And the customizations should only apply to the specific activity

## Backend Tasks

### Database Changes
1. Create a new table for customized cost templates:
   ```sql
   CREATE TABLE IF NOT EXISTS CustomizedCostTemplate (
     customizedTemplateId UUID PRIMARY KEY,
     activityId UUID NOT NULL REFERENCES Activity(activityId) ON DELETE CASCADE,
     originalTemplateId UUID NOT NULL REFERENCES CostTemplate(costTemplateId),
     name VARCHAR(100) NOT NULL,
     createdBy UUID REFERENCES User(userId),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(activityId)
   );
   ```

2. Create a new table for customized cost template items:
   ```sql
   CREATE TABLE IF NOT EXISTS CustomizedCostTemplateItem (
     customizedItemId UUID PRIMARY KEY,
     customizedTemplateId UUID NOT NULL REFERENCES CustomizedCostTemplate(customizedTemplateId) ON DELETE CASCADE,
     originalItemId UUID REFERENCES CostTemplateItem(costTemplateItemId),
     label VARCHAR(100) NOT NULL,
     isMandatory BOOLEAN NOT NULL DEFAULT FALSE,
     displayOrder INT NOT NULL,
     isCustomAdded BOOLEAN NOT NULL DEFAULT FALSE
   );
   ```

3. Create a new table for customized checklist templates:
   ```sql
   CREATE TABLE IF NOT EXISTS CustomizedChecklistTemplate (
     customizedTemplateId UUID PRIMARY KEY,
     activityId UUID NOT NULL REFERENCES Activity(activityId) ON DELETE CASCADE,
     originalTemplateId UUID NOT NULL REFERENCES ChecklistTemplate(checklistTemplateId),
     name VARCHAR(100) NOT NULL,
     createdBy UUID REFERENCES User(userId),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(activityId)
   );
   ```

4. Create a new table for customized checklist template items:
   ```sql
   CREATE TABLE IF NOT EXISTS CustomizedChecklistTemplateItem (
     customizedItemId UUID PRIMARY KEY,
     customizedTemplateId UUID NOT NULL REFERENCES CustomizedChecklistTemplate(customizedTemplateId) ON DELETE CASCADE,
     originalItemId UUID REFERENCES ChecklistTemplateItem(checklistTemplateItemId),
     description TEXT NOT NULL,
     isMandatory BOOLEAN NOT NULL DEFAULT FALSE,
     displayOrder INT NOT NULL,
     isCustomAdded BOOLEAN NOT NULL DEFAULT FALSE
   );
   ```

5. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_customized_cost_template_activity ON CustomizedCostTemplate(activityId);
   CREATE INDEX idx_customized_cost_template_original ON CustomizedCostTemplate(originalTemplateId);
   CREATE INDEX idx_customized_cost_item_template ON CustomizedCostTemplateItem(customizedTemplateId);
   CREATE INDEX idx_customized_cost_item_original ON CustomizedCostTemplateItem(originalItemId);
   CREATE INDEX idx_customized_checklist_template_activity ON CustomizedChecklistTemplate(activityId);
   CREATE INDEX idx_customized_checklist_template_original ON CustomizedChecklistTemplate(originalTemplateId);
   CREATE INDEX idx_customized_checklist_item_template ON CustomizedChecklistTemplateItem(customizedTemplateId);
   CREATE INDEX idx_customized_checklist_item_original ON CustomizedChecklistTemplateItem(originalItemId);
   ```

6. Update the Activity table to reference customized templates:
   ```sql
   ALTER TABLE Activity
   ADD COLUMN customizedCostTemplateId UUID REFERENCES CustomizedCostTemplate(customizedTemplateId),
   ADD COLUMN customizedChecklistTemplateId UUID REFERENCES CustomizedChecklistTemplate(customizedTemplateId);
   ```

### API Endpoints

1. Create an API endpoint to customize a cost template for an activity:
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/customize-cost-template`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "items": [
         {
           "originalItemId": "uuid",
           "label": "string",
           "isMandatory": "boolean",
           "displayOrder": "integer"
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "customizedTemplateId": "uuid",
       "activityId": "uuid",
       "originalTemplateId": "uuid",
       "name": "string",
       "items": [
         {
           "customizedItemId": "uuid",
           "originalItemId": "uuid",
           "label": "string",
           "isMandatory": "boolean",
           "displayOrder": "integer",
           "isCustomAdded": "boolean"
         }
       ],
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       },
       "createdAt": "datetime"
     }
     ```

2. Create an API endpoint to customize a checklist template for an activity:
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/customize-checklist-template`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "items": [
         {
           "originalItemId": "uuid",
           "description": "string",
           "isMandatory": "boolean",
           "displayOrder": "integer"
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "customizedTemplateId": "uuid",
       "activityId": "uuid",
       "originalTemplateId": "uuid",
       "name": "string",
       "items": [
         {
           "customizedItemId": "uuid",
           "originalItemId": "uuid",
           "description": "string",
           "isMandatory": "boolean",
           "displayOrder": "integer",
           "isCustomAdded": "boolean"
         }
       ],
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       },
       "createdAt": "datetime"
     }
     ```

3. Create an API endpoint to get customized templates for an activity:
   - **Endpoint**: `GET /api/schedule/activities/{activity_id}/customized-templates`
   - **Response Schema**:
     ```json
     {
       "costTemplate": {
         "customizedTemplateId": "uuid",
         "originalTemplateId": "uuid",
         "originalTemplateName": "string",
         "name": "string",
         "items": [
           {
             "customizedItemId": "uuid",
             "originalItemId": "uuid",
             "label": "string",
             "isMandatory": "boolean",
             "displayOrder": "integer",
             "isCustomAdded": "boolean"
           }
         ]
       },
       "checklistTemplate": {
         "customizedTemplateId": "uuid",
         "originalTemplateId": "uuid",
         "originalTemplateName": "string",
         "name": "string",
         "items": [
           {
             "customizedItemId": "uuid",
             "originalItemId": "uuid",
             "description": "string",
             "isMandatory": "boolean",
             "displayOrder": "integer",
             "isCustomAdded": "boolean"
           }
         ]
       }
     }
     ```

### Business Logic

1. Implement service to customize a cost template:
   ```python
   def customize_cost_template_for_activity(activity_id, template_data, current_user):
       # Validate activity exists and user has permission
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to modify this activity
       validate_user_permission(current_user, activity)
       
       # Validate activity has a cost template
       if not activity.get('costTemplateId'):
           raise ValidationError("Activity does not have a cost template assigned")
       
       # Get original template
       original_template_id = activity['costTemplateId']
       original_template = get_cost_template_by_id(original_template_id)
       if not original_template:
           raise ValidationError("Original cost template not found")
       
       # Create a lookup of valid original items
       original_items = {item['costTemplateItemId']: item for item in original_template['items']}
       
       # Validate template data
       if not template_data.get('name'):
           template_data['name'] = f"Custom - {original_template['name']}"
       
       # Start transaction
       with db.transaction():
           # Check if customized template already exists
           existing_custom = db.get_one(
               'CustomizedCostTemplate', 
               {'activityId': activity_id}
           )
           
           if existing_custom:
               # Delete existing customized template and its items
               db.delete('CustomizedCostTemplateItem', {'customizedTemplateId': existing_custom['customizedTemplateId']})
               db.delete('CustomizedCostTemplate', {'customizedTemplateId': existing_custom['customizedTemplateId']})
           
           # Create new customized template
           customized_template_id = generate_uuid()
           db.insert('CustomizedCostTemplate', {
               'customizedTemplateId': customized_template_id,
               'activityId': activity_id,
               'originalTemplateId': original_template_id,
               'name': template_data['name'],
               'createdBy': current_user.id
           })
           
           # Create customized items
           for item_data in template_data['items']:
               customized_item_id = generate_uuid()
               
               # Determine if this is a custom added item
               is_custom_added = not item_data.get('originalItemId') or item_data['originalItemId'] not in original_items
               
               db.insert('CustomizedCostTemplateItem', {
                   'customizedItemId': customized_item_id,
                   'customizedTemplateId': customized_template_id,
                   'originalItemId': item_data.get('originalItemId'),
                   'label': item_data['label'],
                   'isMandatory': item_data.get('isMandatory', False),
                   'displayOrder': item_data.get('displayOrder', 0),
                   'isCustomAdded': is_custom_added
               })
           
           # Update activity to use customized template
           db.update(
               'Activity',
               {'activityId': activity_id},
               {
                   'customizedCostTemplateId': customized_template_id,
                   'updatedBy': current_user.id,
                   'updatedAt': datetime.now()
               }
           )
       
       # Return complete customized template
       return get_customized_cost_template(customized_template_id)
   ```

2. Implement service to customize a checklist template:
   ```python
   def customize_checklist_template_for_activity(activity_id, template_data, current_user):
       # Validate activity exists and user has permission
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Validate user has permission to modify this activity
       validate_user_permission(current_user, activity)
       
       # Validate activity has a checklist template
       if not activity.get('checklistTemplateId'):
           raise ValidationError("Activity does not have a checklist template assigned")
       
       # Get original template
       original_template_id = activity['checklistTemplateId']
       original_template = get_checklist_template_by_id(original_template_id)
       if not original_template:
           raise ValidationError("Original checklist template not found")
       
       # Create a lookup of valid original items
       original_items = {item['checklistTemplateItemId']: item for item in original_template['items']}
       
       # Validate template data
       if not template_data.get('name'):
           template_data['name'] = f"Custom - {original_template['name']}"
       
       # Start transaction
       with db.transaction():
           # Check if customized template already exists
           existing_custom = db.get_one(
               'CustomizedChecklistTemplate', 
               {'activityId': activity_id}
           )
           
           if existing_custom:
               # Delete existing customized template and its items
               db.delete('CustomizedChecklistTemplateItem', {'customizedTemplateId': existing_custom['customizedTemplateId']})
               db.delete('CustomizedChecklistTemplate', {'customizedTemplateId': existing_custom['customizedTemplateId']})
           
           # Create new customized template
           customized_template_id = generate_uuid()
           db.insert('CustomizedChecklistTemplate', {
               'customizedTemplateId': customized_template_id,
               'activityId': activity_id,
               'originalTemplateId': original_template_id,
               'name': template_data['name'],
               'createdBy': current_user.id
           })
           
           # Create customized items
           for item_data in template_data['items']:
               customized_item_id = generate_uuid()
               
               # Determine if this is a custom added item
               is_custom_added = not item_data.get('originalItemId') or item_data['originalItemId'] not in original_items
               
               db.insert('CustomizedChecklistTemplateItem', {
                   'customizedItemId': customized_item_id,
                   'customizedTemplateId': customized_template_id,
                   'originalItemId': item_data.get('originalItemId'),
                   'description': item_data['description'],
                   'isMandatory': item_data.get('isMandatory', False),
                   'displayOrder': item_data.get('displayOrder', 0),
                   'isCustomAdded': is_custom_added
               })
           
           # Update activity to use customized template
           db.update(
               'Activity',
               {'activityId': activity_id},
               {
                   'customizedChecklistTemplateId': customized_template_id,
                   'updatedBy': current_user.id,
                   'updatedAt': datetime.now()
               }
           )
       
       # Return complete customized template
       return get_customized_checklist_template(customized_template_id)
   ```

3. Implement service to get customized templates:
   ```python
   def get_customized_templates_for_activity(activity_id):
       # Get activity details
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       result = {
           'costTemplate': None,
           'checklistTemplate': None
       }
       
       # Get customized cost template if exists
       if activity.get('customizedCostTemplateId'):
           customized_cost_template = get_customized_cost_template(activity['customizedCostTemplateId'])
           if customized_cost_template:
               # Get original template name
               original_template = get_cost_template_by_id(customized_cost_template['originalTemplateId'])
               if original_template:
                   customized_cost_template['originalTemplateName'] = original_template['name']
               
               result['costTemplate'] = customized_cost_template
       
       # Get customized checklist template if exists
       if activity.get('customizedChecklistTemplateId'):
           customized_checklist_template = get_customized_checklist_template(activity['customizedChecklistTemplateId'])
           if customized_checklist_template:
               # Get original template name
               original_template = get_checklist_template_by_id(customized_checklist_template['originalTemplateId'])
               if original_template:
                   customized_checklist_template['originalTemplateName'] = original_template['name']
               
               result['checklistTemplate'] = customized_checklist_template
       
       return result
   ```

## Frontend Tasks

### UI Components

1. Create Template Customization component:
   - Create a form with fields for template name
   - Implement dynamic form fields for template items
   - Add ability to add/remove/reorder items
   - Add toggle for mandatory flag for each item
   - Implement form validation for required fields
   - Include success/error notifications
   - Add visual indicators for custom vs. original items

2. Create Cost Template Customization component:
   - Extend Template Customization component for cost templates
   - Add specific fields for cost item labels
   - Implement validation for cost-specific fields
   - Add preview of customized template

3. Create Checklist Template Customization component:
   - Extend Template Customization component for checklist templates
   - Add specific fields for checklist item descriptions
   - Implement validation for checklist-specific fields
   - Add preview of customized template

4. Update Activity Detail page:
   - Add a button to customize templates
   - Show indicator when templates are customized
   - Add option to revert to original templates
   - Update template display to show customized templates

### API Integration

1. Implement service to customize cost template:
   ```typescript
   async function customizeCostTemplate(activityId, templateData) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/customize-cost-template`, templateData);
       return response.data;
     } catch (error) {
       console.error('Error customizing cost template:', error);
       throw error;
     }
   }
   ```

2. Implement service to customize checklist template:
   ```typescript
   async function customizeChecklistTemplate(activityId, templateData) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/customize-checklist-template`, templateData);
       return response.data;
     } catch (error) {
       console.error('Error customizing checklist template:', error);
       throw error;
     }
   }
   ```

3. Implement service to get customized templates:
   ```typescript
   async function getCustomizedTemplates(activityId) {
     try {
       const response = await api.get(`/api/schedule/activities/${activityId}/customized-templates`);
       return response.data;
     } catch (error) {
       console.error('Error fetching customized templates:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement cost template customization flow:
   ```typescript
   function CostTemplateCustomizer({ activityId, originalTemplate, onSave, onCancel }) {
     const [name, setName] = useState('');
     const [items, setItems] = useState([]);
     const [errors, setErrors] = useState({});
     const [submitting, setSubmitting] = useState(false);
     const [error, setError] = useState(null);
     
     // Initialize form with original template data
     useEffect(() => {
       if (originalTemplate) {
         setName(`Custom - ${originalTemplate.name}`);
         
         // Map original items to customizable format
         const mappedItems = originalTemplate.items.map(item => ({
           originalItemId: item.costTemplateItemId,
           label: item.label,
           isMandatory: item.isMandatory,
           displayOrder: item.displayOrder,
           isOriginal: true
         }));
         
         setItems(mappedItems);
       }
     }, [originalTemplate]);
     
     const handleAddItem = () => {
       const newItem = {
         originalItemId: null,
         label: '',
         isMandatory: false,
         displayOrder: items.length,
         isOriginal: false
       };
       
       setItems([...items, newItem]);
     };
     
     const handleRemoveItem = (index) => {
       const newItems = [...items];
       newItems.splice(index, 1);
       
       // Update display order
       newItems.forEach((item, i) => {
         item.displayOrder = i;
       });
       
       setItems(newItems);
     };
     
     const handleItemChange = (index, field, value) => {
       const newItems = [...items];
       newItems[index] = {
         ...newItems[index],
         [field]: value
       };
       
       setItems(newItems);
       
       // Clear error when user types
       if (errors[`items[${index}].${field}`]) {
         setErrors({
           ...errors,
           [`items[${index}].${field}`]: null
         });
       }
     };
     
     const handleReorderItem = (startIndex, endIndex) => {
       const result = Array.from(items);
       const [removed] = result.splice(startIndex, 1);
       result.splice(endIndex, 0, removed);
       
       // Update display order
       result.forEach((item, i) => {
         item.displayOrder = i;
       });
       
       setItems(result);
     };
     
     const validateForm = () => {
       const newErrors = {};
       let isValid = true;
       
       if (!name) {
         newErrors.name = 'Template name is required';
         isValid = false;
       }
       
       if (items.length === 0) {
         newErrors.items = 'At least one item is required';
         isValid = false;
       } else {
         items.forEach((item, index) => {
           if (!item.label) {
             newErrors[`items[${index}].label`] = 'Label is required';
             isValid = false;
           }
         });
       }
       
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
         setError(null);
         
         const templateData = {
           name,
           items: items.map(item => ({
             originalItemId: item.originalItemId,
             label: item.label,
             isMandatory: item.isMandatory,
             displayOrder: item.displayOrder
           }))
         };
         
         const result = await customizeCostTemplate(activityId, templateData);
         
         setSubmitting(false);
         showSuccessNotification('Cost template customized successfully');
         
         if (onSave) {
           onSave(result);
         }
       } catch (err) {
         setSubmitting(false);
         setError(err.message || 'Failed to customize cost template');
       }
     };
     
     return (
       <form onSubmit={handleSubmit}>
         <Typography variant="h6" gutterBottom>
           Customize Cost Template
         </Typography>
         
         {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
         
         <TextField
           label="Template Name"
           fullWidth
           value={name}
           onChange={(e) => setName(e.target.value)}
           error={!!errors.name}
           helperText={errors.name || ''}
           margin="normal"
           required
         />
         
         <Box sx={{ mt: 3, mb: 2 }}>
           <Typography variant="subtitle1" gutterBottom>
             Cost Items
           </Typography>
           
           {errors.items && (
             <Alert severity="error" sx={{ mb: 2 }}>{errors.items}</Alert>
           )}
           
           {items.map((item, index) => (
             <Paper 
               key={index} 
               sx={{ 
                 p: 2, 
                 mb: 2, 
                 borderLeft: item.isOriginal ? '4px solid blue' : '4px solid green',
                 display: 'flex',
                 flexDirection: 'column'
               }}
             >
               <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                 <DragIndicatorIcon sx={{ mr: 1, cursor: 'move' }} />
                 <Typography variant="body2" sx={{ flexGrow: 1 }}>
                   {item.isOriginal ? 'Original Item' : 'Custom Item'}
                 </Typography>
                 <IconButton 
                   size="small" 
                   onClick={() => handleRemoveItem(index)}
                   disabled={item.isOriginal}
                   title={item.isOriginal ? "Original items cannot be removed" : "Remove item"}
                 >
                   <DeleteIcon />
                 </IconButton>
               </Box>
               
               <TextField
                 label="Label"
                 fullWidth
                 value={item.label}
                 onChange={(e) => handleItemChange(index, 'label', e.target.value)}
                 error={!!errors[`items[${index}].label`]}
                 helperText={errors[`items[${index}].label`] || ''}
                 margin="dense"
                 required
               />
               
               <FormControlLabel
                 control={
                   <Checkbox
                     checked={item.isMandatory}
                     onChange={(e) => handleItemChange(index, 'isMandatory', e.target.checked)}
                   />
                 }
                 label="Mandatory"
               />
             </Paper>
           ))}
           
           <Button
             variant="outlined"
             startIcon={<AddIcon />}
             onClick={handleAddItem}
             fullWidth
           >
             Add Custom Item
           </Button>
         </Box>
         
         <Box sx={{ display: 'flex', justifyContent: 'flex-end', mt: 3 }}>
           <Button
             variant="outlined"
             onClick={onCancel}
             sx={{ mr: 1 }}
           >
             Cancel
           </Button>
           <Button
             type="submit"
             variant="contained"
             color="primary"
             disabled={submitting}
             startIcon={submitting ? <CircularProgress size={20} /> : null}
           >
             Save Customized Template
           </Button>
         </Box>
       </form>
     );
   }
   ```

2. Implement checklist template customization flow:
   ```typescript
   function ChecklistTemplateCustomizer({ activityId, originalTemplate, onSave, onCancel }) {
     const [name, setName] = useState('');
     const [items, setItems] = useState([]);
     const [errors, setErrors] = useState({});
     const [submitting, setSubmitting] = useState(false);
     const [error, setError] = useState(null);
     
     // Initialize form with original template data
     useEffect(() => {
       if (originalTemplate) {
         setName(`Custom - ${originalTemplate.name}`);
         
         // Map original items to customizable format
         const mappedItems = originalTemplate.items.map(item => ({
           originalItemId: item.checklistTemplateItemId,
           description: item.description,
           isMandatory: item.isMandatory,
           displayOrder: item.displayOrder,
           isOriginal: true
         }));
         
         setItems(mappedItems);
       }
     }, [originalTemplate]);
     
     const handleAddItem = () => {
       const newItem = {
         originalItemId: null,
         description: '',
         isMandatory: false,
         displayOrder: items.length,
         isOriginal: false
       };
       
       setItems([...items, newItem]);
     };
     
     const handleRemoveItem = (index) => {
       const newItems = [...items];
       newItems.splice(index, 1);
       
       // Update display order
       newItems.forEach((item, i) => {
         item.displayOrder = i;
       });
       
       setItems(newItems);
     };
     
     const handleItemChange = (index, field, value) => {
       const newItems = [...items];
       newItems[index] = {
         ...newItems[index],
         [field]: value
       };
       
       setItems(newItems);
       
       // Clear error when user types
       if (errors[`items[${index}].${field}`]) {
         setErrors({
           ...errors,
           [`items[${index}].${field}`]: null
         });
       }
     };
     
     const handleReorderItem = (startIndex, endIndex) => {
       const result = Array.from(items);
       const [removed] = result.splice(startIndex, 1);
       result.splice(endIndex, 0, removed);
       
       // Update display order
       result.forEach((item, i) => {
         item.displayOrder = i;
       });
       
       setItems(result);
     };
     
     const validateForm = () => {
       const newErrors = {};
       let isValid = true;
       
       if (!name) {
         newErrors.name = 'Template name is required';
         isValid = false;
       }
       
       if (items.length === 0) {
         newErrors.items = 'At least one item is required';
         isValid = false;
       } else {
         items.forEach((item, index) => {
           if (!item.description) {
             newErrors[`items[${index}].description`] = 'Description is required';
             isValid = false;
           }
         });
       }
       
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
         setError(null);
         
         const templateData = {
           name,
           items: items.map(item => ({
             originalItemId: item.originalItemId,
             description: item.description,
             isMandatory: item.isMandatory,
             displayOrder: item.displayOrder
           }))
         };
         
         const result = await customizeChecklistTemplate(activityId, templateData);
         
         setSubmitting(false);
         showSuccessNotification('Checklist template customized successfully');
         
         if (onSave) {
           onSave(result);
         }
       } catch (err) {
         setSubmitting(false);
         setError(err.message || 'Failed to customize checklist template');
       }
     };
     
     return (
       <form onSubmit={handleSubmit}>
         <Typography variant="h6" gutterBottom>
           Customize Checklist Template
         </Typography>
         
         {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
         
         <TextField
           label="Template Name"
           fullWidth
           value={name}
           onChange={(e) => setName(e.target.value)}
           error={!!errors.name}
           helperText={errors.name || ''}
           margin="normal"
           required
         />
         
         <Box sx={{ mt: 3, mb: 2 }}>
           <Typography variant="subtitle1" gutterBottom>
             Checklist Items
           </Typography>
           
           {errors.items && (
             <Alert severity="error" sx={{ mb: 2 }}>{errors.items}</Alert>
           )}
           
           {items.map((item, index) => (
             <Paper 
               key={index} 
               sx={{ 
                 p: 2, 
                 mb: 2, 
                 borderLeft: item.isOriginal ? '4px solid blue' : '4px solid green',
                 display: 'flex',
                 flexDirection: 'column'
               }}
             >
               <Box sx={{ display: 'flex', alignItems: 'center', mb: