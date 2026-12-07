# US-SCH-TM-07/08: Edit/Delete Checklist Templates - Task Breakdown

## User Story
**As a** schedule manager,  
**I want to** edit and delete existing checklist templates,  
**So that** I can update checklist items or remove templates that are no longer needed.

## Acceptance Criteria

### Edit Checklist Template
- Given I am logged in as a schedule manager
- When I select an existing checklist template to edit
- Then I should be able to modify all attributes of the checklist template
- And I should be able to add, edit, or remove checklist items
- And I should be able to reorder checklist items
- And the system should validate that all required fields are completed
- And the changes should be saved to the system
- And the updated checklist template should be reflected in all relevant parts of the system

### Delete Checklist Template
- Given I am logged in as a schedule manager
- When I select an existing checklist template to delete
- Then the system should check if the checklist template is in use
- And if the checklist template is not in use, I should be able to delete it
- And if the checklist template is in use, the system should prevent deletion and display an appropriate message
- And deleted checklist templates should no longer appear in the system

## Backend Tasks

### API Endpoints

1. Create an API endpoint to update a checklist template:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/checklist-templates/{template_id}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "checklistItems": [
         {
           "id": "uuid",
           "name": "string",
           "description": "string",
           "required": "boolean",
           "order": "integer",
           "type": "string",
           "options": [
             {
               "id": "uuid",
               "value": "string"
             }
           ]
         }
       ]
     }
     ```
   - **Response Schema**:
     ```json
     {
       "templateId": "uuid",
       "name": "string",
       "description": "string",
       "checklistItems": [
         {
           "id": "uuid",
           "name": "string",
           "description": "string",
           "required": "boolean",
           "order": "integer",
           "type": "string",
           "options": [
             {
               "id": "uuid",
               "value": "string"
             }
           ]
         }
       ],
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Create an API endpoint to delete a checklist template:
   - **Endpoint**: `DELETE /api/schedule/companies/{company_id}/checklist-templates/{template_id}`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string"
     }
     ```

3. Create an API endpoint to check if a checklist template can be deleted:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/checklist-templates/{template_id}/can-delete`
   - **Response Schema**:
     ```json
     {
       "canDelete": "boolean",
       "reason": "string",
       "usageCount": {
         "schedules": "integer"
       }
     }
     ```

### Business Logic

1. Implement checklist template update service:
   ```python
   def update_checklist_template(company_id, template_id, template_data, current_user):
       # Check if checklist template exists and belongs to the company
       checklist_template = db.get_one('ChecklistTemplate', {
           'templateId': template_id,
           'companyId': company_id
       })
       
       if not checklist_template:
           raise NotFoundError("Checklist template not found")
       
       # Validate required fields
       if 'name' not in template_data or not template_data['name']:
           raise ValidationError("Name is required")
       
       # Check for duplicate name
       if template_data['name'] != checklist_template['name']:
           existing = db.get_one('ChecklistTemplate', {
               'companyId': company_id,
               'name': template_data['name']
           })
           
           if existing:
               raise ValidationError("A checklist template with this name already exists")
       
       # Validate checklist items
       if 'checklistItems' not in template_data or not template_data['checklistItems']:
           raise ValidationError("At least one checklist item is required")
       
       for item in template_data['checklistItems']:
           if 'name' not in item or not item['name']:
               raise ValidationError("Checklist item name is required")
           
           if 'type' not in item or not item['type']:
               raise ValidationError("Checklist item type is required")
           
           # Validate item type
           valid_types = ['checkbox', 'text', 'number', 'select', 'date', 'file']
           if item['type'] not in valid_types:
               raise ValidationError(f"Invalid checklist item type. Valid types are: {', '.join(valid_types)}")
           
           # Validate options for select type
           if item['type'] == 'select':
               if 'options' not in item or not item['options'] or len(item['options']) < 1:
                   raise ValidationError("Select type checklist items must have at least one option")
               
               for option in item['options']:
                   if 'value' not in option or not option['value']:
                       raise ValidationError("Option value is required")
       
       # Start transaction
       with db.transaction():
           # Update checklist template
           update_data = {
               'name': template_data['name'],
               'description': template_data.get('description', ''),
               'updatedAt': datetime.now(),
               'updatedBy': current_user.id
           }
           
           db.update('ChecklistTemplate', {'templateId': template_id}, update_data)
           
           # Delete existing checklist items and options
           item_ids = db.query('ChecklistItem', {'templateId': template_id}, ['itemId'])
           for item_id in item_ids:
               db.delete('ChecklistItemOption', {'itemId': item_id['itemId']})
           
           db.delete('ChecklistItem', {'templateId': template_id})
           
           # Add new checklist items
           for item in template_data['checklistItems']:
               item_id = item.get('id') or generate_uuid()
               
               db.insert('ChecklistItem', {
                   'itemId': item_id,
                   'templateId': template_id,
                   'name': item['name'],
                   'description': item.get('description', ''),
                   'required': item.get('required', False),
                   'order': item.get('order', 0),
                   'type': item['type']
               })
               
               # Add options for select type
               if item['type'] == 'select' and 'options' in item:
                   for option in item['options']:
                       option_id = option.get('id') or generate_uuid()
                       
                       db.insert('ChecklistItemOption', {
                           'optionId': option_id,
                           'itemId': item_id,
                           'value': option['value']
                       })
       
       # Get updated checklist template with all details
       return get_checklist_template_by_id(company_id, template_id)
   ```

2. Implement checklist template deletion service:
   ```python
   def delete_checklist_template(company_id, template_id):
       # Check if checklist template exists and belongs to the company
       checklist_template = db.get_one('ChecklistTemplate', {
           'templateId': template_id,
           'companyId': company_id
       })
       
       if not checklist_template:
           raise NotFoundError("Checklist template not found")
       
       # Check if checklist template can be deleted
       can_delete_result = can_delete_checklist_template(company_id, template_id)
       
       if not can_delete_result['canDelete']:
           raise ValidationError(can_delete_result['reason'])
       
       # Start transaction
       with db.transaction():
           # Delete checklist item options
           item_ids = db.query('ChecklistItem', {'templateId': template_id}, ['itemId'])
           for item_id in item_ids:
               db.delete('ChecklistItemOption', {'itemId': item_id['itemId']})
           
           # Delete checklist items
           db.delete('ChecklistItem', {'templateId': template_id})
           
           # Delete checklist template
           db.delete('ChecklistTemplate', {'templateId': template_id})
       
       return {
           'success': True,
           'message': "Checklist template deleted successfully"
       }
   ```

3. Implement check if checklist template can be deleted:
   ```python
   def can_delete_checklist_template(company_id, template_id):
       # Check if checklist template exists and belongs to the company
       checklist_template = db.get_one('ChecklistTemplate', {
           'templateId': template_id,
           'companyId': company_id
       })
       
       if not checklist_template:
           return {
               'canDelete': False,
               'reason': "Checklist template not found"
           }
       
       # Check if checklist template is used in schedules
       schedule_count_query = """
       SELECT COUNT(*) as count
       FROM ScheduleTemplate
       WHERE templateId = %s AND templateType = 'checklist'
       """
       
       schedule_count_result = db.execute_query(schedule_count_query, [template_id])
       schedule_count = schedule_count_result[0]['count'] if schedule_count_result else 0
       
       # Determine if checklist template can be deleted
       can_delete = schedule_count == 0
       
       if can_delete:
           return {
               'canDelete': True,
               'reason': "",
               'usageCount': {
                   'schedules': schedule_count
               }
           }
       else:
           return {
               'canDelete': False,
               'reason': "Checklist template is in use and cannot be deleted",
               'usageCount': {
                   'schedules': schedule_count
               }
           }
   ```

## Frontend Tasks

### UI Components

1. Create Checklist Template Edit Form component:
   - Implement a form with fields for all checklist template attributes
   - Add dynamic checklist item management (add, edit, remove, reorder)
   - Implement different input types based on item type (checkbox, text, number, select, date, file)
   - Add validation for required fields
   - Include success/error notifications
   - Add confirmation dialog for saving changes

2. Create Checklist Template Delete component:
   - Implement a delete button with confirmation dialog
   - Add error handling for cases where deletion is not allowed
   - Include success/error notifications

3. Update Checklist Template Detail component:
   - Add edit and delete buttons
   - Implement navigation to edit form
   - Add delete confirmation dialog

### API Integration

1. Implement service for updating a checklist template:
   ```typescript
   async function updateChecklistTemplate(companyId, templateId, templateData) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/checklist-templates/${templateId}`,
         templateData
       );
       return response.data;
     } catch (error) {
       console.error('Error updating checklist template:', error);
       throw error;
     }
   }
   ```

2. Implement service for deleting a checklist template:
   ```typescript
   async function deleteChecklistTemplate(companyId, templateId) {
     try {
       const response = await api.delete(
         `/api/schedule/companies/${companyId}/checklist-templates/${templateId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error deleting checklist template:', error);
       throw error;
     }
   }
   ```

3. Implement service for checking if a checklist template can be deleted:
   ```typescript
   async function canDeleteChecklistTemplate(companyId, templateId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/checklist-templates/${templateId}/can-delete`
       );
       return response.data;
     } catch (error) {
       console.error('Error checking if checklist template can be deleted:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement checklist template edit form:
   ```typescript
   function ChecklistTemplateEditForm() {
     const { templateId } = useParams();
     const [checklistTemplate, setChecklistTemplate] = useState(null);
     const [loading, setLoading] = useState(true);
     const [saving, setSaving] = useState(false);
     const [error, setError] = useState(null);
     const [formData, setFormData] = useState({
       name: '',
       description: '',
       checklistItems: []
     });
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadData() {
         try {
           setLoading(true);
           setError(null);
           
           const checklistTemplateResult = await getChecklistTemplateById(companyId, templateId);
           
           setChecklistTemplate(checklistTemplateResult);
           
           // Initialize form data
           setFormData({
             name: checklistTemplateResult.name,
             description: checklistTemplateResult.description || '',
             checklistItems: checklistTemplateResult.checklistItems.map(item => ({
               id: item.id,
               name: item.name,
               description: item.description || '',
               required: item.required,
               order: item.order,
               type: item.type,
               options: item.options ? [...item.options] : []
             }))
           });
           
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load data');
           console.error(error);
         }
       }
       
       loadData();
     }, [companyId, templateId]);
     
     const handleInputChange = (field, value) => {
       setFormData({
         ...formData,
         [field]: value
       });
     };
     
     const handleAddChecklistItem = () => {
       const newItem = {
         id: uuidv4(),
         name: '',
         description: '',
         required: false,
         order: formData.checklistItems.length,
         type: 'checkbox',
         options: []
       };
       
       setFormData({
         ...formData,
         checklistItems: [...formData.checklistItems, newItem]
       });
     };
     
     const handleRemoveChecklistItem = (itemId) => {
       const updatedItems = formData.checklistItems.filter(item => item.id !== itemId);
       
       // Update order of remaining items
       const reorderedItems = updatedItems.map((item, index) => ({
         ...item,
         order: index
       }));
       
       setFormData({
         ...formData,
         checklistItems: reorderedItems
       });
     };
     
     const handleChecklistItemChange = (itemId, field, value) => {
       const updatedItems = formData.checklistItems.map(item => {
         if (item.id === itemId) {
           const updatedItem = { ...item, [field]: value };
           
           // Clear options if type is changed from select
           if (field === 'type' && value !== 'select' && item.type === 'select') {
             updatedItem.options = [];
           }
           
           // Initialize options if type is changed to select
           if (field === 'type' && value === 'select' && item.type !== 'select') {
             updatedItem.options = [{ id: uuidv4(), value: '' }];
           }
           
           return updatedItem;
         }
         
         return item;
       });
       
       setFormData({
         ...formData,
         checklistItems: updatedItems
       });
     };
     
     const handleAddOption = (itemId) => {
       const updatedItems = formData.checklistItems.map(item => {
         if (item.id === itemId) {
           return {
             ...item,
             options: [...item.options, { id: uuidv4(), value: '' }]
           };
         }
         
         return item;
       });
       
       setFormData({
         ...formData,
         checklistItems: updatedItems
       });
     };
     
     const handleRemoveOption = (itemId, optionId) => {
       const updatedItems = formData.checklistItems.map(item => {
         if (item.id === itemId) {
           return {
             ...item,
             options: item.options.filter(option => option.id !== optionId)
           };
         }
         
         return item;
       });
       
       setFormData({
         ...formData,
         checklistItems: updatedItems
       });
     };
     
     const handleOptionChange = (itemId, optionId, value) => {
       const updatedItems = formData.checklistItems.map(item => {
         if (item.id === itemId) {
           return {
             ...item,
             options: item.options.map(option => {
               if (option.id === optionId) {
                 return { ...option, value };
               }
               
               return option;
             })
           };
         }
         
         return item;
       });
       
       setFormData({
         ...formData,
         checklistItems: updatedItems
       });
     };
     
     const handleMoveItem = (itemId, direction) => {
       const itemIndex = formData.checklistItems.findIndex(item => item.id === itemId);
       
       if (
         (direction === 'up' && itemIndex === 0) ||
         (direction === 'down' && itemIndex === formData.checklistItems.length - 1)
       ) {
         return;
       }
       
       const newIndex = direction === 'up' ? itemIndex - 1 : itemIndex + 1;
       const updatedItems = [...formData.checklistItems];
       
       // Swap items
       [updatedItems[itemIndex], updatedItems[newIndex]] = [updatedItems[newIndex], updatedItems[itemIndex]];
       
       // Update order
       const reorderedItems = updatedItems.map((item, index) => ({
         ...item,
         order: index
       }));
       
       setFormData({
         ...formData,
         checklistItems: reorderedItems
       });
     };
     
     const validateForm = () => {
       if (!formData.name) {
         showErrorNotification('Validation Error', 'Name is required');
         return false;
       }
       
       if (formData.checklistItems.length === 0) {
         showErrorNotification('Validation Error', 'At least one checklist item is required');
         return false;
       }
       
       for (const item of formData.checklistItems) {
         if (!item.name) {
           showErrorNotification('Validation Error', 'Checklist item name is required');
           return false;
         }
         
         if (item.type === 'select') {
           if (!item.options || item.options.length === 0) {
             showErrorNotification('Validation Error', 'Select type checklist items must have at least one option');
             return false;
           }
           
           for (const option of item.options) {
             if (!option.value) {
               showErrorNotification('Validation Error', 'Option value is required');
               return false;
             }
           }
         }
       }
       
       return true;
     };
     
     const handleSubmit = async (event) => {
       event.preventDefault();
       
       if (!validateForm()) {
         return;
       }
       
       try {
         setSaving(true);
         
         await updateChecklistTemplate(companyId, templateId, formData);
         
         setSaving(false);
         showSuccessNotification('Checklist template updated successfully');
         
         // Navigate back to checklist template details
         navigate(`/checklist-templates/${templateId}`);
       } catch (error) {
         setSaving(false);
         showErrorNotification('Failed to update checklist template', error.message);
       }
     };
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     if (error) {
       return <ErrorMessage message={error} />;
     }
     
     if (!checklistTemplate) {
       return <NotFoundMessage message="Checklist template not found" />;
     }
     
     return (
       <div className="checklist-template-edit">
         <Breadcrumbs aria-label="breadcrumb">
           <Link color="inherit" to="/checklist-templates">
             Checklist Templates
           </Link>
           <Link color="inherit" to={`/checklist-templates/${templateId}`}>
             {checklistTemplate.name}
           </Link>
           <Typography color="textPrimary">Edit</Typography>
         </Breadcrumbs>
         
         <Typography variant="h4" gutterBottom>
           Edit Checklist Template
         </Typography>
         
         <form onSubmit={handleSubmit}>
           <Card sx={{ mb: 2 }}>
             <CardHeader title="Basic Information" />
             <CardContent>
               <Grid container spacing={3}>
                 <Grid item xs={12}>
                   <TextField
                     fullWidth
                     label="Name"
                     value={formData.name}
                     onChange={(e) => handleInputChange('name', e.target.value)}
                     required
                     error={!formData.name}
                     helperText={!formData.name ? 'Name is required' : ''}
                   />
                 </Grid>
                 
                 <Grid item xs={12}>
                   <TextField
                     fullWidth
                     label="Description"
                     value={formData.description}
                     onChange={(e) => handleInputChange('description', e.target.value)}
                     multiline
                     rows={3}
                   />
                 </Grid>
               </Grid>
             </CardContent>
           </Card>
           
           <Card sx={{ mb: 2 }}>
             <CardHeader 
               title="Checklist Items" 
               action={
                 <Button
                   variant="contained"
                   color="primary"
                   startIcon={<AddIcon />}
                   onClick={handleAddChecklistItem}
                 >
                   Add Item
                 </Button>
               }
             />
             <CardContent>
               {formData.checklistItems.length === 0 ? (
                 <Typography color="textSecondary">
                   No checklist items added yet. Click "Add Item" to add a checklist item.
                 </Typography>
               ) : (
                 <div>
                   {formData.checklistItems.map((item, index) => (
                     <Card key={item.id} sx={{ mb: 2, p: 2 }}>
                       <Grid container spacing={2}>
                         <Grid item xs={12} display="flex" justifyContent="space-between">
                           <Typography variant="subtitle1">
                             Item #{index + 1}
                           </Typography>
                           <Box>
                             <IconButton
                               disabled={index === 0}
                               onClick={() => handleMoveItem(item.id, 'up')}
                             >
                               <ArrowUpwardIcon />
                             </IconButton>
                             <IconButton
                               disabled={index === formData.checklistItems.length - 1}
                               onClick={() => handleMoveItem(item.id, 'down')}
                             >
                               <ArrowDownwardIcon />
                             </IconButton>
                             <IconButton
                               color="error"
                               onClick={() => handleRemoveChecklistItem(item.id)}
                             >
                               <DeleteIcon />
                             </IconButton>
                           </Box>
                         </Grid>
                         
                         <Grid item xs={12} md={6}>
                           <TextField
                             fullWidth
                             label="Name"
                             value={item.name}
                             onChange={(e) => handleChecklistItemChange(item.id, 'name', e.target.value)}
                             required
                             error={!item.name}
                           />
                         </Grid>
                         
                         <Grid item xs={12} md={6}>
                           <FormControl fullWidth>
                             <InputLabel>Type</InputLabel>
                             <Select
                               value={item.type}
                               onChange={(e) => handleChecklistItemChange(item.id, 'type', e.target.value)}
                             >
                               <MenuItem value="checkbox">Checkbox</MenuItem>
                               <MenuItem value="text">Text</MenuItem>
                               <MenuItem value="number">Number</MenuItem>
                               <MenuItem value="select">Select</MenuItem>
                               <MenuItem value="date">Date</MenuItem>
                               <MenuItem value="file">File</MenuItem>
                             </Select>
                           </FormControl>
                         </Grid>
                         
                         <Grid item xs={12}>
                           <TextField
                             fullWidth
                             label="Description"
                             value={item.description}
                             onChange={(e) => handleChecklistItemChange(item.id, 'description', e.target.value)}
                             multiline
                             rows={2}
                           />
                         </Grid>
                         
                         <Grid item xs={12}>
                           <FormControlLabel
                             control={
                               <Switch
                                 checked={item.required}
                                 onChange={(e) => handleChecklistItemChange(item.id, 'required', e.target.checked)}
                                 color="primary"
                               />
                             }
                             label="Required"
                           />
                         </Grid>
                         
                         {item.type === 'select' && (
                           <Grid item xs={12}>
                             <Typography variant="subtitle2" gutterBottom>
                               Options
                             </Typography>
                             
                             {item.options.map((option, optionIndex) => (
                               <Box key={option.id} display="flex" alignItems="center" mb={1}>
                                 <TextField
                                   fullWidth
                                   label={`Option ${optionIndex + 1}`}
                                   value={option.value}
                                   onChange={(e) => handleOptionChange(item.id, option.id, e.target.value)}
                                   required
                                   error={!option.value}
                                 />
                                 <IconButton
                                   color="error"
                                   onClick={() => handleRemoveOption(item.id, option.id)}
                                   disabled={item.options.length <= 1}
                                 >
                                   <DeleteIcon />
                                 </IconButton>
                               </Box>
                             ))}
                             
                             <Button
                               startIcon={<AddIcon />}
                               onClick={() => handleAddOption(item.id)}
                               size="small"
                             >
                               Add Option
                             </Button>
                           </Grid>
                         )}
                       </Grid>
                     </Card>
                   ))}
                 </div>
               )}
             </CardContent>
           </Card>
           
           <Box sx={{ mt: 2 }}>
             <Button
               type="submit"
               variant="contained"
               color="primary"
               disabled={saving || !formData.name || formData.checklistItems.length === 0}
             >
               {saving ? <CircularProgress size={24} /> : 'Save Changes'}
             </Button>
             
             <Button
               variant="outlined"
               onClick={() => navigate(`/checklist-templates/${templateId}`)}
               sx={{ ml: 2 }}
             >
               Cancel
             </Button>
           </Box>
         </form>
       </div>
     );
   }
   ```

2. Implement checklist template deletion:
   ```typescript
   function ChecklistTemplateDeleteButton({ templateId, onDeleted }) {
     const [open, setOpen] = useState(false);
     const [loading, setLoading] = useState(false);
     const [canDelete, setCanDelete] = useState(null);
     
     const { companyId } = useCompany();
     
     const handleOpen = async () => {
       try {
         setLoading(true);
         
         const result = await canDeleteChecklistTemplate(companyId, templateId);
         
         setCanDelete(result);
         setOpen(true);
         setLoading(false);
       } catch (error) {
         setLoading(false);
         showErrorNotification('Failed to check if checklist template can be deleted', error.message);
       }
     };
     
     const handleClose = () => {
       setOpen(false);
     };
     
     const handleDelete = async () => {
       try {
         setLoading(true);
         
         await deleteChecklistTemplate(companyId, templateId);
         
         setLoading(false);
         setOpen(false);
         
         showSuccessNotification('Checklist template deleted successfully');
         
         if (onDeleted) {
           onDeleted();
         }
         
         // Navigate back to checklist template list
         navigate('/checklist-templates');
       } catch (error) {
         setLoading(false);
         showErrorNotification('Failed to delete checklist template', error.message);
       }
     };
     
     return (
       <>
         <Button
           variant="contained"
           color="error"
           onClick={handleOpen}
           disabled={loading}
         >
           {loading ? <CircularProgress size={24} /> : 'Delete'}
         </Button>
         
         <Dialog open={open} onClose={handleClose}>
           <DialogTitle>Delete Checklist Template</DialogTitle>
           <DialogContent>
             {canDelete && !canDelete.canDelete ? (
               <>
                 <DialogContentText>
                   This checklist template cannot be deleted because it is in use.
                 </DialogContentText>
                 <Typography variant="subtitle2" sx={{ mt: 2 }}>
                   Usage:
                 </Typography>
                 <List dense>
                   <ListItem>
                     <ListItemText primary={`Schedules: ${canDelete.usageCount.schedules}`} />
                   </ListItem>
                 </List>
               </>
             ) : (
               <DialogContentText>
                 Are you sure you want to delete this checklist template? This action cannot be undone.
               </DialogContentText>
             )}
           </DialogContent>
           <DialogActions>
             <Button onClick={handleClose}>Cancel</Button>
             {canDelete && canDelete.canDelete && (
               <Button onClick={handleDelete} color="error">
                 Delete
               </Button>
             )}
           </DialogActions>
         </Dialog>
       </>
     );
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Checklist Template creation functionality must be implemented (US-SCH-TM-05)
- Checklist Template viewing functionality must be implemented (US-SCH-TM-06)
- User authentication and authorization system must be in place
- Permission system must be in place to control access to checklist templates

### Cross-team Dependencies
- UI/UX team must provide design mockups for the checklist template edit form and delete confirmation
- Database team must ensure proper indexing for efficient checklist template queries
- Integration with schedule system to check for usage before deletion