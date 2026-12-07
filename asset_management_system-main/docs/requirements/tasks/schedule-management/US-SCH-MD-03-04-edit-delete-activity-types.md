# US-SCH-MD-03/04: Edit/Delete Activity Types - Task Breakdown

## User Story
**As an** admin user,  
**I want to** edit and delete existing activity types,  
**So that** I can update their attributes or remove them when they are no longer needed.

## Acceptance Criteria

### Edit Activity Type
- Given I am logged in as an admin user
- When I select an existing activity type to edit
- Then I should be able to modify all attributes of the activity type
- And the system should validate that all required fields are completed
- And the changes should be saved to the system
- And the updated activity type should be reflected in all relevant parts of the system

### Delete Activity Type
- Given I am logged in as an admin user
- When I select an existing activity type to delete
- Then the system should check if the activity type is in use
- And if the activity type is not in use, I should be able to delete it
- And if the activity type is in use, the system should prevent deletion and display an appropriate message
- And deleted activity types should no longer appear in the system

## Backend Tasks

### API Endpoints

1. Create an API endpoint to update an activity type:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/activity-types/{activity_type_id}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "requiresPayment": "boolean",
       "requiresChecklist": "boolean",
       "requiresFileUpload": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "activityTypeId": "uuid",
       "name": "string",
       "description": "string",
       "requiresPayment": "boolean",
       "requiresChecklist": "boolean",
       "requiresFileUpload": "boolean",
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Create an API endpoint to delete an activity type:
   - **Endpoint**: `DELETE /api/schedule/companies/{company_id}/activity-types/{activity_type_id}`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string"
     }
     ```

3. Create an API endpoint to check if an activity type can be deleted:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/activity-types/{activity_type_id}/can-delete`
   - **Response Schema**:
     ```json
     {
       "canDelete": "boolean",
       "reason": "string",
       "usageCount": {
         "schedules": "integer",
         "activities": "integer"
       }
     }
     ```

### Business Logic

1. Implement activity type update service:
   ```python
   def update_activity_type(company_id, activity_type_id, activity_type_data, current_user):
       # Check if activity type exists and belongs to the company
       activity_type = db.get_one('ActivityType', {
           'activityTypeId': activity_type_id,
           'companyId': company_id
       })
       
       if not activity_type:
           raise NotFoundError("Activity type not found")
       
       # Validate required fields
       if 'name' not in activity_type_data or not activity_type_data['name']:
           raise ValidationError("Name is required")
       
       # Check for duplicate name
       if activity_type_data['name'] != activity_type['name']:
           existing = db.get_one('ActivityType', {
               'companyId': company_id,
               'name': activity_type_data['name']
           })
           
           if existing:
               raise ValidationError("An activity type with this name already exists")
       
       # Update activity type
       update_data = {
           'name': activity_type_data['name'],
           'description': activity_type_data.get('description', ''),
           'requiresPayment': activity_type_data.get('requiresPayment', False),
           'requiresChecklist': activity_type_data.get('requiresChecklist', False),
           'requiresFileUpload': activity_type_data.get('requiresFileUpload', False),
           'updatedAt': datetime.now(),
           'updatedBy': current_user.id
       }
       
       db.update('ActivityType', {'activityTypeId': activity_type_id}, update_data)
       
       # Get updated activity type
       updated_activity_type = db.get_one('ActivityType', {
           'activityTypeId': activity_type_id
       })
       
       # Get updater information
       updater = db.get_one('User', {'userId': updated_activity_type['updatedBy']})
       
       # Format the result
       result = {
           'activityTypeId': updated_activity_type['activityTypeId'],
           'name': updated_activity_type['name'],
           'description': updated_activity_type['description'],
           'requiresPayment': updated_activity_type['requiresPayment'],
           'requiresChecklist': updated_activity_type['requiresChecklist'],
           'requiresFileUpload': updated_activity_type['requiresFileUpload'],
           'updatedAt': updated_activity_type['updatedAt']
       }
       
       if updater:
           result['updatedBy'] = {
               'userId': updater['userId'],
               'name': updater['name']
           }
       
       return result
   ```

2. Implement activity type deletion service:
   ```python
   def delete_activity_type(company_id, activity_type_id):
       # Check if activity type exists and belongs to the company
       activity_type = db.get_one('ActivityType', {
           'activityTypeId': activity_type_id,
           'companyId': company_id
       })
       
       if not activity_type:
           raise NotFoundError("Activity type not found")
       
       # Check if activity type can be deleted
       can_delete_result = can_delete_activity_type(company_id, activity_type_id)
       
       if not can_delete_result['canDelete']:
           raise ValidationError(can_delete_result['reason'])
       
       # Delete activity type
       db.delete('ActivityType', {'activityTypeId': activity_type_id})
       
       return {
           'success': True,
           'message': "Activity type deleted successfully"
       }
   ```

3. Implement check if activity type can be deleted:
   ```python
   def can_delete_activity_type(company_id, activity_type_id):
       # Check if activity type exists and belongs to the company
       activity_type = db.get_one('ActivityType', {
           'activityTypeId': activity_type_id,
           'companyId': company_id
       })
       
       if not activity_type:
           return {
               'canDelete': False,
               'reason': "Activity type not found"
           }
       
       # Check if activity type is used in schedules
       schedule_count_query = """
       SELECT COUNT(*) as count
       FROM Schedule
       WHERE activityTypeId = %s
       """
       
       schedule_count_result = db.execute_query(schedule_count_query, [activity_type_id])
       schedule_count = schedule_count_result[0]['count'] if schedule_count_result else 0
       
       # Check if activity type is used in activities
       activity_count_query = """
       SELECT COUNT(*) as count
       FROM Activity
       WHERE activityTypeId = %s
       """
       
       activity_count_result = db.execute_query(activity_count_query, [activity_type_id])
       activity_count = activity_count_result[0]['count'] if activity_count_result else 0
       
       # Determine if activity type can be deleted
       can_delete = schedule_count == 0 and activity_count == 0
       
       if can_delete:
           return {
               'canDelete': True,
               'reason': "",
               'usageCount': {
                   'schedules': schedule_count,
                   'activities': activity_count
               }
           }
       else:
           return {
               'canDelete': False,
               'reason': "Activity type is in use and cannot be deleted",
               'usageCount': {
                   'schedules': schedule_count,
                   'activities': activity_count
               }
           }
   ```

## Frontend Tasks

### UI Components

1. Create Activity Type Edit Form component:
   - Implement a form with fields for all activity type attributes
   - Add validation for required fields
   - Include success/error notifications
   - Add confirmation dialog for saving changes

2. Create Activity Type Delete component:
   - Implement a delete button with confirmation dialog
   - Add error handling for cases where deletion is not allowed
   - Include success/error notifications

3. Update Activity Type Detail component:
   - Add edit and delete buttons
   - Implement navigation to edit form
   - Add delete confirmation dialog

### API Integration

1. Implement service for updating an activity type:
   ```typescript
   async function updateActivityType(companyId, activityTypeId, activityTypeData) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/activity-types/${activityTypeId}`,
         activityTypeData
       );
       return response.data;
     } catch (error) {
       console.error('Error updating activity type:', error);
       throw error;
     }
   }
   ```

2. Implement service for deleting an activity type:
   ```typescript
   async function deleteActivityType(companyId, activityTypeId) {
     try {
       const response = await api.delete(
         `/api/schedule/companies/${companyId}/activity-types/${activityTypeId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error deleting activity type:', error);
       throw error;
     }
   }
   ```

3. Implement service for checking if an activity type can be deleted:
   ```typescript
   async function canDeleteActivityType(companyId, activityTypeId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/activity-types/${activityTypeId}/can-delete`
       );
       return response.data;
     } catch (error) {
       console.error('Error checking if activity type can be deleted:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement activity type edit form:
   ```typescript
   function ActivityTypeEditForm() {
     const { activityTypeId } = useParams();
     const [activityType, setActivityType] = useState(null);
     const [loading, setLoading] = useState(true);
     const [saving, setSaving] = useState(false);
     const [error, setError] = useState(null);
     const [formData, setFormData] = useState({
       name: '',
       description: '',
       requiresPayment: false,
       requiresChecklist: false,
       requiresFileUpload: false
     });
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadActivityType() {
         try {
           setLoading(true);
           setError(null);
           
           const result = await getActivityTypeById(companyId, activityTypeId);
           
           setActivityType(result);
           setFormData({
             name: result.name,
             description: result.description || '',
             requiresPayment: result.requiresPayment,
             requiresChecklist: result.requiresChecklist,
             requiresFileUpload: result.requiresFileUpload
           });
           
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load activity type');
           console.error(error);
         }
       }
       
       loadActivityType();
     }, [companyId, activityTypeId]);
     
     const handleInputChange = (field, value) => {
       setFormData({
         ...formData,
         [field]: value
       });
     };
     
     const handleSubmit = async (event) => {
       event.preventDefault();
       
       try {
         setSaving(true);
         
         await updateActivityType(companyId, activityTypeId, formData);
         
         setSaving(false);
         showSuccessNotification('Activity type updated successfully');
         
         // Navigate back to activity type details
         navigate(`/activity-types/${activityTypeId}`);
       } catch (error) {
         setSaving(false);
         showErrorNotification('Failed to update activity type', error.message);
       }
     };
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     if (error) {
       return <ErrorMessage message={error} />;
     }
     
     if (!activityType) {
       return <NotFoundMessage message="Activity type not found" />;
     }
     
     return (
       <div className="activity-type-edit">
         <Breadcrumbs aria-label="breadcrumb">
           <Link color="inherit" to="/activity-types">
             Activity Types
           </Link>
           <Link color="inherit" to={`/activity-types/${activityTypeId}`}>
             {activityType.name}
           </Link>
           <Typography color="textPrimary">Edit</Typography>
         </Breadcrumbs>
         
         <Typography variant="h4" gutterBottom>
           Edit Activity Type
         </Typography>
         
         <form onSubmit={handleSubmit}>
           <Card>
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
                 
                 <Grid item xs={12}>
                   <FormControlLabel
                     control={
                       <Switch
                         checked={formData.requiresPayment}
                         onChange={(e) => handleInputChange('requiresPayment', e.target.checked)}
                         color="primary"
                       />
                     }
                     label="Requires Payment"
                   />
                 </Grid>
                 
                 <Grid item xs={12}>
                   <FormControlLabel
                     control={
                       <Switch
                         checked={formData.requiresChecklist}
                         onChange={(e) => handleInputChange('requiresChecklist', e.target.checked)}
                         color="primary"
                       />
                     }
                     label="Requires Checklist"
                   />
                 </Grid>
                 
                 <Grid item xs={12}>
                   <FormControlLabel
                     control={
                       <Switch
                         checked={formData.requiresFileUpload}
                         onChange={(e) => handleInputChange('requiresFileUpload', e.target.checked)}
                         color="primary"
                       />
                     }
                     label="Requires File Upload"
                   />
                 </Grid>
               </Grid>
             </CardContent>
             
             <CardActions>
               <Button
                 type="submit"
                 variant="contained"
                 color="primary"
                 disabled={saving || !formData.name}
               >
                 {saving ? <CircularProgress size={24} /> : 'Save Changes'}
               </Button>
               
               <Button
                 variant="outlined"
                 onClick={() => navigate(`/activity-types/${activityTypeId}`)}
               >
                 Cancel
               </Button>
             </CardActions>
           </Card>
         </form>
       </div>
     );
   }
   ```

2. Implement activity type deletion:
   ```typescript
   function ActivityTypeDeleteButton({ activityTypeId, onDeleted }) {
     const [open, setOpen] = useState(false);
     const [loading, setLoading] = useState(false);
     const [canDelete, setCanDelete] = useState(null);
     
     const { companyId } = useCompany();
     
     const handleOpen = async () => {
       try {
         setLoading(true);
         
         const result = await canDeleteActivityType(companyId, activityTypeId);
         
         setCanDelete(result);
         setOpen(true);
         setLoading(false);
       } catch (error) {
         setLoading(false);
         showErrorNotification('Failed to check if activity type can be deleted', error.message);
       }
     };
     
     const handleClose = () => {
       setOpen(false);
     };
     
     const handleDelete = async () => {
       try {
         setLoading(true);
         
         await deleteActivityType(companyId, activityTypeId);
         
         setLoading(false);
         setOpen(false);
         
         showSuccessNotification('Activity type deleted successfully');
         
         if (onDeleted) {
           onDeleted();
         }
         
         // Navigate back to activity type list
         navigate('/activity-types');
       } catch (error) {
         setLoading(false);
         showErrorNotification('Failed to delete activity type', error.message);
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
           <DialogTitle>Delete Activity Type</DialogTitle>
           <DialogContent>
             {canDelete && !canDelete.canDelete ? (
               <>
                 <DialogContentText>
                   This activity type cannot be deleted because it is in use.
                 </DialogContentText>
                 <Typography variant="subtitle2" sx={{ mt: 2 }}>
                   Usage:
                 </Typography>
                 <List dense>
                   <ListItem>
                     <ListItemText primary={`Schedules: ${canDelete.usageCount.schedules}`} />
                   </ListItem>
                   <ListItem>
                     <ListItemText primary={`Activities: ${canDelete.usageCount.activities}`} />
                   </ListItem>
                 </List>
               </>
             ) : (
               <DialogContentText>
                 Are you sure you want to delete this activity type? This action cannot be undone.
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
- Activity Type creation functionality must be implemented (US-SCH-MD-01)
- Activity Type viewing functionality must be implemented (US-SCH-MD-02)
- User authentication and authorization system must be in place
- Permission system must be in place to control access to activity types

### Cross-team Dependencies
- UI/UX team must provide design mockups for the activity type edit form and delete confirmation
- Database team must ensure proper indexing for efficient activity type queries
- Integration with schedule and activity systems to check for usage before deletion