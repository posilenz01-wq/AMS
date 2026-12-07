# US-SCH-TM-03/04: Edit/Delete Cost Templates - Task Breakdown

## User Story
**As a** schedule manager,  
**I want to** edit and delete existing cost templates,  
**So that** I can update cost information or remove templates that are no longer needed.

## Acceptance Criteria

### Edit Cost Template
- Given I am logged in as a schedule manager
- When I select an existing cost template to edit
- Then I should be able to modify all attributes of the cost template
- And I should be able to add, edit, or remove cost items
- And the system should validate that all required fields are completed
- And the changes should be saved to the system
- And the updated cost template should be reflected in all relevant parts of the system

### Delete Cost Template
- Given I am logged in as a schedule manager
- When I select an existing cost template to delete
- Then the system should check if the cost template is in use
- And if the cost template is not in use, I should be able to delete it
- And if the cost template is in use, the system should prevent deletion and display an appropriate message
- And deleted cost templates should no longer appear in the system

## Backend Tasks

### API Endpoints

1. Create an API endpoint to update a cost template:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/cost-templates/{template_id}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "costItems": [
         {
           "id": "uuid",
           "name": "string",
           "description": "string",
           "unitCost": "decimal",
           "quantity": "integer",
           "totalCost": "decimal"
         }
       ],
       "totalEstimatedCost": "decimal"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "templateId": "uuid",
       "name": "string",
       "description": "string",
       "costItems": [
         {
           "id": "uuid",
           "name": "string",
           "description": "string",
           "unitCost": "decimal",
           "quantity": "integer",
           "totalCost": "decimal"
         }
       ],
       "totalEstimatedCost": "decimal",
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Create an API endpoint to delete a cost template:
   - **Endpoint**: `DELETE /api/schedule/companies/{company_id}/cost-templates/{template_id}`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string"
     }
     ```

3. Create an API endpoint to check if a cost template can be deleted:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/cost-templates/{template_id}/can-delete`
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

1. Implement cost template update service:
   ```python
   def update_cost_template(company_id, template_id, template_data, current_user):
       # Check if cost template exists and belongs to the company
       cost_template = db.get_one('CostTemplate', {
           'templateId': template_id,
           'companyId': company_id
       })
       
       if not cost_template:
           raise NotFoundError("Cost template not found")
       
       # Validate required fields
       if 'name' not in template_data or not template_data['name']:
           raise ValidationError("Name is required")
       
       # Check for duplicate name
       if template_data['name'] != cost_template['name']:
           existing = db.get_one('CostTemplate', {
               'companyId': company_id,
               'name': template_data['name']
           })
           
           if existing:
               raise ValidationError("A cost template with this name already exists")
       
       # Validate cost items
       if 'costItems' not in template_data or not template_data['costItems']:
           raise ValidationError("At least one cost item is required")
       
       for item in template_data['costItems']:
           if 'name' not in item or not item['name']:
               raise ValidationError("Cost item name is required")
           
           if 'unitCost' not in item or item['unitCost'] < 0:
               raise ValidationError("Unit cost must be a non-negative number")
           
           if 'quantity' not in item or item['quantity'] < 0:
               raise ValidationError("Quantity must be a non-negative number")
       
       # Calculate total estimated cost
       total_estimated_cost = sum(item['unitCost'] * item['quantity'] for item in template_data['costItems'])
       
       # Start transaction
       with db.transaction():
           # Update cost template
           update_data = {
               'name': template_data['name'],
               'description': template_data.get('description', ''),
               'totalEstimatedCost': total_estimated_cost,
               'updatedAt': datetime.now(),
               'updatedBy': current_user.id
           }
           
           db.update('CostTemplate', {'templateId': template_id}, update_data)
           
           # Delete existing cost items
           db.delete('CostItem', {'templateId': template_id})
           
           # Add new cost items
           for item in template_data['costItems']:
               item_id = item.get('id') or generate_uuid()
               
               db.insert('CostItem', {
                   'itemId': item_id,
                   'templateId': template_id,
                   'name': item['name'],
                   'description': item.get('description', ''),
                   'unitCost': item['unitCost'],
                   'quantity': item['quantity'],
                   'totalCost': item['unitCost'] * item['quantity']
               })
       
       # Get updated cost template with all details
       return get_cost_template_by_id(company_id, template_id)
   ```

2. Implement cost template deletion service:
   ```python
   def delete_cost_template(company_id, template_id):
       # Check if cost template exists and belongs to the company
       cost_template = db.get_one('CostTemplate', {
           'templateId': template_id,
           'companyId': company_id
       })
       
       if not cost_template:
           raise NotFoundError("Cost template not found")
       
       # Check if cost template can be deleted
       can_delete_result = can_delete_cost_template(company_id, template_id)
       
       if not can_delete_result['canDelete']:
           raise ValidationError(can_delete_result['reason'])
       
       # Start transaction
       with db.transaction():
           # Delete cost items
           db.delete('CostItem', {'templateId': template_id})
           
           # Delete cost template
           db.delete('CostTemplate', {'templateId': template_id})
       
       return {
           'success': True,
           'message': "Cost template deleted successfully"
       }
   ```

3. Implement check if cost template can be deleted:
   ```python
   def can_delete_cost_template(company_id, template_id):
       # Check if cost template exists and belongs to the company
       cost_template = db.get_one('CostTemplate', {
           'templateId': template_id,
           'companyId': company_id
       })
       
       if not cost_template:
           return {
               'canDelete': False,
               'reason': "Cost template not found"
           }
       
       # Check if cost template is used in schedules
       schedule_count_query = """
       SELECT COUNT(*) as count
       FROM ScheduleTemplate
       WHERE templateId = %s AND templateType = 'cost'
       """
       
       schedule_count_result = db.execute_query(schedule_count_query, [template_id])
       schedule_count = schedule_count_result[0]['count'] if schedule_count_result else 0
       
       # Determine if cost template can be deleted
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
               'reason': "Cost template is in use and cannot be deleted",
               'usageCount': {
                   'schedules': schedule_count
               }
           }
   ```

## Frontend Tasks

### UI Components

1. Create Cost Template Edit Form component:
   - Implement a form with fields for all cost template attributes
   - Add dynamic cost item management (add, edit, remove)
   - Implement automatic calculation of total costs
   - Add validation for required fields
   - Include success/error notifications
   - Add confirmation dialog for saving changes

2. Create Cost Template Delete component:
   - Implement a delete button with confirmation dialog
   - Add error handling for cases where deletion is not allowed
   - Include success/error notifications

3. Update Cost Template Detail component:
   - Add edit and delete buttons
   - Implement navigation to edit form
   - Add delete confirmation dialog

### API Integration

1. Implement service for updating a cost template:
   ```typescript
   async function updateCostTemplate(companyId, templateId, templateData) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/cost-templates/${templateId}`,
         templateData
       );
       return response.data;
     } catch (error) {
       console.error('Error updating cost template:', error);
       throw error;
     }
   }
   ```

2. Implement service for deleting a cost template:
   ```typescript
   async function deleteCostTemplate(companyId, templateId) {
     try {
       const response = await api.delete(
         `/api/schedule/companies/${companyId}/cost-templates/${templateId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error deleting cost template:', error);
       throw error;
     }
   }
   ```

3. Implement service for checking if a cost template can be deleted:
   ```typescript
   async function canDeleteCostTemplate(companyId, templateId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/cost-templates/${templateId}/can-delete`
       );
       return response.data;
     } catch (error) {
       console.error('Error checking if cost template can be deleted:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement cost template edit form:
   ```typescript
   function CostTemplateEditForm() {
     const { templateId } = useParams();
     const [costTemplate, setCostTemplate] = useState(null);
     const [loading, setLoading] = useState(true);
     const [saving, setSaving] = useState(false);
     const [error, setError] = useState(null);
     const [formData, setFormData] = useState({
       name: '',
       description: '',
       costItems: []
     });
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadData() {
         try {
           setLoading(true);
           setError(null);
           
           const costTemplateResult = await getCostTemplateById(companyId, templateId);
           
           setCostTemplate(costTemplateResult);
           
           // Initialize form data
           setFormData({
             name: costTemplateResult.name,
             description: costTemplateResult.description || '',
             costItems: costTemplateResult.costItems.map(item => ({
               id: item.id,
               name: item.name,
               description: item.description || '',
               unitCost: item.unitCost,
               quantity: item.quantity,
               totalCost: item.totalCost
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
     
     const handleAddCostItem = () => {
       const newItem = {
         id: uuidv4(),
         name: '',
         description: '',
         unitCost: 0,
         quantity: 1,
         totalCost: 0
       };
       
       setFormData({
         ...formData,
         costItems: [...formData.costItems, newItem]
       });
     };
     
     const handleRemoveCostItem = (itemId) => {
       setFormData({
         ...formData,
         costItems: formData.costItems.filter(item => item.id !== itemId)
       });
     };
     
     const handleCostItemChange = (itemId, field, value) => {
       const updatedItems = formData.costItems.map(item => {
         if (item.id === itemId) {
           const updatedItem = { ...item, [field]: value };
           
           // Recalculate total cost if unit cost or quantity changes
           if (field === 'unitCost' || field === 'quantity') {
             updatedItem.totalCost = updatedItem.unitCost * updatedItem.quantity;
           }
           
           return updatedItem;
         }
         
         return item;
       });
       
       setFormData({
         ...formData,
         costItems: updatedItems
       });
     };
     
     const calculateTotalEstimatedCost = () => {
       return formData.costItems.reduce((total, item) => total + item.totalCost, 0);
     };
     
     const validateForm = () => {
       if (!formData.name) {
         showErrorNotification('Validation Error', 'Name is required');
         return false;
       }
       
       if (formData.costItems.length === 0) {
         showErrorNotification('Validation Error', 'At least one cost item is required');
         return false;
       }
       
       for (const item of formData.costItems) {
         if (!item.name) {
           showErrorNotification('Validation Error', 'Cost item name is required');
           return false;
         }
         
         if (item.unitCost < 0) {
           showErrorNotification('Validation Error', 'Unit cost must be a non-negative number');
           return false;
         }
         
         if (item.quantity < 0) {
           showErrorNotification('Validation Error', 'Quantity must be a non-negative number');
           return false;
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
         
         const dataToSubmit = {
           ...formData,
           totalEstimatedCost: calculateTotalEstimatedCost()
         };
         
         await updateCostTemplate(companyId, templateId, dataToSubmit);
         
         setSaving(false);
         showSuccessNotification('Cost template updated successfully');
         
         // Navigate back to cost template details
         navigate(`/cost-templates/${templateId}`);
       } catch (error) {
         setSaving(false);
         showErrorNotification('Failed to update cost template', error.message);
       }
     };
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     if (error) {
       return <ErrorMessage message={error} />;
     }
     
     if (!costTemplate) {
       return <NotFoundMessage message="Cost template not found" />;
     }
     
     return (
       <div className="cost-template-edit">
         <Breadcrumbs aria-label="breadcrumb">
           <Link color="inherit" to="/cost-templates">
             Cost Templates
           </Link>
           <Link color="inherit" to={`/cost-templates/${templateId}`}>
             {costTemplate.name}
           </Link>
           <Typography color="textPrimary">Edit</Typography>
         </Breadcrumbs>
         
         <Typography variant="h4" gutterBottom>
           Edit Cost Template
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
               title="Cost Items" 
               action={
                 <Button
                   variant="contained"
                   color="primary"
                   startIcon={<AddIcon />}
                   onClick={handleAddCostItem}
                 >
                   Add Item
                 </Button>
               }
             />
             <CardContent>
               {formData.costItems.length === 0 ? (
                 <Typography color="textSecondary">
                   No cost items added yet. Click "Add Item" to add a cost item.
                 </Typography>
               ) : (
                 <TableContainer>
                   <Table>
                     <TableHead>
                       <TableRow>
                         <TableCell>Name</TableCell>
                         <TableCell>Description</TableCell>
                         <TableCell>Unit Cost</TableCell>
                         <TableCell>Quantity</TableCell>
                         <TableCell>Total Cost</TableCell>
                         <TableCell>Actions</TableCell>
                       </TableRow>
                     </TableHead>
                     <TableBody>
                       {formData.costItems.map((item) => (
                         <TableRow key={item.id}>
                           <TableCell>
                             <TextField
                               fullWidth
                               value={item.name}
                               onChange={(e) => handleCostItemChange(item.id, 'name', e.target.value)}
                               required
                               error={!item.name}
                             />
                           </TableCell>
                           <TableCell>
                             <TextField
                               fullWidth
                               value={item.description}
                               onChange={(e) => handleCostItemChange(item.id, 'description', e.target.value)}
                             />
                           </TableCell>
                           <TableCell>
                             <TextField
                               type="number"
                               inputProps={{ min: 0, step: 0.01 }}
                               value={item.unitCost}
                               onChange={(e) => handleCostItemChange(item.id, 'unitCost', parseFloat(e.target.value) || 0)}
                               required
                             />
                           </TableCell>
                           <TableCell>
                             <TextField
                               type="number"
                               inputProps={{ min: 0, step: 1 }}
                               value={item.quantity}
                               onChange={(e) => handleCostItemChange(item.id, 'quantity', parseInt(e.target.value) || 0)}
                               required
                             />
                           </TableCell>
                           <TableCell>
                             {formatCurrency(item.totalCost)}
                           </TableCell>
                           <TableCell>
                             <IconButton
                               color="error"
                               onClick={() => handleRemoveCostItem(item.id)}
                             >
                               <DeleteIcon />
                             </IconButton>
                           </TableCell>
                         </TableRow>
                       ))}
                     </TableBody>
                     <TableFooter>
                       <TableRow>
                         <TableCell colSpan={4} align="right">
                           <Typography variant="subtitle1">
                             Total Estimated Cost:
                           </Typography>
                         </TableCell>
                         <TableCell>
                           <Typography variant="subtitle1" fontWeight="bold">
                             {formatCurrency(calculateTotalEstimatedCost())}
                           </Typography>
                         </TableCell>
                         <TableCell />
                       </TableRow>
                     </TableFooter>
                   </Table>
                 </TableContainer>
               )}
             </CardContent>
           </Card>
           
           <Box sx={{ mt: 2 }}>
             <Button
               type="submit"
               variant="contained"
               color="primary"
               disabled={saving || !formData.name || formData.costItems.length === 0}
             >
               {saving ? <CircularProgress size={24} /> : 'Save Changes'}
             </Button>
             
             <Button
               variant="outlined"
               onClick={() => navigate(`/cost-templates/${templateId}`)}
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

2. Implement cost template deletion:
   ```typescript
   function CostTemplateDeleteButton({ templateId, onDeleted }) {
     const [open, setOpen] = useState(false);
     const [loading, setLoading] = useState(false);
     const [canDelete, setCanDelete] = useState(null);
     
     const { companyId } = useCompany();
     
     const handleOpen = async () => {
       try {
         setLoading(true);
         
         const result = await canDeleteCostTemplate(companyId, templateId);
         
         setCanDelete(result);
         setOpen(true);
         setLoading(false);
       } catch (error) {
         setLoading(false);
         showErrorNotification('Failed to check if cost template can be deleted', error.message);
       }
     };
     
     const handleClose = () => {
       setOpen(false);
     };
     
     const handleDelete = async () => {
       try {
         setLoading(true);
         
         await deleteCostTemplate(companyId, templateId);
         
         setLoading(false);
         setOpen(false);
         
         showSuccessNotification('Cost template deleted successfully');
         
         if (onDeleted) {
           onDeleted();
         }
         
         // Navigate back to cost template list
         navigate('/cost-templates');
       } catch (error) {
         setLoading(false);
         showErrorNotification('Failed to delete cost template', error.message);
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
           <DialogTitle>Delete Cost Template</DialogTitle>
           <DialogContent>
             {canDelete && !canDelete.canDelete ? (
               <>
                 <DialogContentText>
                   This cost template cannot be deleted because it is in use.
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
                 Are you sure you want to delete this cost template? This action cannot be undone.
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
- Cost Template creation functionality must be implemented (US-SCH-TM-01)
- Cost Template viewing functionality must be implemented (US-SCH-TM-02)
- User authentication and authorization system must be in place
- Permission system must be in place to control access to cost templates

### Cross-team Dependencies
- UI/UX team must provide design mockups for the cost template edit form and delete confirmation
- Database team must ensure proper indexing for efficient cost template queries
- Integration with schedule system to check for usage before deletion