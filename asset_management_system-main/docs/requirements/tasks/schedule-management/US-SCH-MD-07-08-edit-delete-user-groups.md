# US-SCH-MD-07/08: Edit/Delete User Groups - Task Breakdown

## User Story
**As an** admin user,  
**I want to** edit and delete existing user groups,  
**So that** I can update their members and access permissions or remove them when they are no longer needed.

## Acceptance Criteria

### Edit User Group
- Given I am logged in as an admin user
- When I select an existing user group to edit
- Then I should be able to modify all attributes of the user group
- And I should be able to add, edit, or remove members
- And I should be able to modify location and category access
- And the system should validate that all required fields are completed
- And the changes should be saved to the system
- And the updated user group should be reflected in all relevant parts of the system

### Delete User Group
- Given I am logged in as an admin user
- When I select an existing user group to delete
- Then the system should check if the user group is in use
- And if the user group is not in use, I should be able to delete it
- And if the user group is in use, the system should prevent deletion and display an appropriate message
- And deleted user groups should no longer appear in the system

## Backend Tasks

### API Endpoints

1. Create an API endpoint to update a user group:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/user-groups/{user_group_id}`
   - **Request Schema**:
     ```json
     {
       "name": "string",
       "description": "string",
       "members": [
         {
           "userId": "uuid"
         }
       ],
       "access": {
         "locations": [
           {
             "locationId": "uuid"
           }
         ],
         "categories": [
           {
             "categoryId": "uuid"
           }
         ],
         "hasGlobalAccess": "boolean"
       }
     }
     ```
   - **Response Schema**:
     ```json
     {
       "userGroupId": "uuid",
       "name": "string",
       "description": "string",
       "members": [
         {
           "userId": "uuid",
           "name": "string",
           "email": "string",
           "role": "string"
         }
       ],
       "access": {
         "locations": [
           {
             "locationId": "uuid",
             "name": "string"
           }
         ],
         "categories": [
           {
             "categoryId": "uuid",
             "name": "string"
           }
         ],
         "hasGlobalAccess": "boolean"
       },
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

2. Create an API endpoint to delete a user group:
   - **Endpoint**: `DELETE /api/schedule/companies/{company_id}/user-groups/{user_group_id}`
   - **Response Schema**:
     ```json
     {
       "success": "boolean",
       "message": "string"
     }
     ```

3. Create an API endpoint to check if a user group can be deleted:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/user-groups/{user_group_id}/can-delete`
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

1. Implement user group update service:
   ```python
   def update_user_group(company_id, user_group_id, user_group_data, current_user):
       # Check if user group exists and belongs to the company
       user_group = db.get_one('UserGroup', {
           'userGroupId': user_group_id,
           'companyId': company_id
       })
       
       if not user_group:
           raise NotFoundError("User group not found")
       
       # Validate required fields
       if 'name' not in user_group_data or not user_group_data['name']:
           raise ValidationError("Name is required")
       
       # Check for duplicate name
       if user_group_data['name'] != user_group['name']:
           existing = db.get_one('UserGroup', {
               'companyId': company_id,
               'name': user_group_data['name']
           })
           
           if existing:
               raise ValidationError("A user group with this name already exists")
       
       # Start transaction
       with db.transaction():
           # Update user group
           update_data = {
               'name': user_group_data['name'],
               'description': user_group_data.get('description', ''),
               'updatedAt': datetime.now(),
               'updatedBy': current_user.id
           }
           
           db.update('UserGroup', {'userGroupId': user_group_id}, update_data)
           
           # Update members
           if 'members' in user_group_data:
               # Delete existing members
               db.delete('UserGroupMember', {'userGroupId': user_group_id})
               
               # Add new members
               for member in user_group_data['members']:
                   db.insert('UserGroupMember', {
                       'userGroupMemberId': generate_uuid(),
                       'userGroupId': user_group_id,
                       'userId': member['userId']
                   })
           
           # Update access
           if 'access' in user_group_data:
               # Delete existing access
               db.delete('UserGroupAccess', {'userGroupId': user_group_id})
               
               # Add global access if specified
               if user_group_data['access'].get('hasGlobalAccess', False):
                   db.insert('UserGroupAccess', {
                       'userGroupAccessId': generate_uuid(),
                       'userGroupId': user_group_id,
                       'locationId': None,
                       'categoryId': None
                   })
               else:
                   # Add location access
                   if 'locations' in user_group_data['access']:
                       for location in user_group_data['access']['locations']:
                           db.insert('UserGroupAccess', {
                               'userGroupAccessId': generate_uuid(),
                               'userGroupId': user_group_id,
                               'locationId': location['locationId'],
                               'categoryId': None
                           })
                   
                   # Add category access
                   if 'categories' in user_group_data['access']:
                       for category in user_group_data['access']['categories']:
                           db.insert('UserGroupAccess', {
                               'userGroupAccessId': generate_uuid(),
                               'userGroupId': user_group_id,
                               'locationId': None,
                               'categoryId': category['categoryId']
                           })
       
       # Get updated user group with all details
       return get_user_group_by_id(company_id, user_group_id)
   ```

2. Implement user group deletion service:
   ```python
   def delete_user_group(company_id, user_group_id):
       # Check if user group exists and belongs to the company
       user_group = db.get_one('UserGroup', {
           'userGroupId': user_group_id,
           'companyId': company_id
       })
       
       if not user_group:
           raise NotFoundError("User group not found")
       
       # Check if user group can be deleted
       can_delete_result = can_delete_user_group(company_id, user_group_id)
       
       if not can_delete_result['canDelete']:
           raise ValidationError(can_delete_result['reason'])
       
       # Start transaction
       with db.transaction():
           # Delete user group members
           db.delete('UserGroupMember', {'userGroupId': user_group_id})
           
           # Delete user group access
           db.delete('UserGroupAccess', {'userGroupId': user_group_id})
           
           # Delete user group
           db.delete('UserGroup', {'userGroupId': user_group_id})
       
       return {
           'success': True,
           'message': "User group deleted successfully"
       }
   ```

3. Implement check if user group can be deleted:
   ```python
   def can_delete_user_group(company_id, user_group_id):
       # Check if user group exists and belongs to the company
       user_group = db.get_one('UserGroup', {
           'userGroupId': user_group_id,
           'companyId': company_id
       })
       
       if not user_group:
           return {
               'canDelete': False,
               'reason': "User group not found"
           }
       
       # Check if user group is used in schedules
       schedule_count_query = """
       SELECT COUNT(*) as count
       FROM Schedule
       WHERE userGroupId = %s
       """
       
       schedule_count_result = db.execute_query(schedule_count_query, [user_group_id])
       schedule_count = schedule_count_result[0]['count'] if schedule_count_result else 0
       
       # Check if user group is used in activities
       activity_count_query = """
       SELECT COUNT(*) as count
       FROM Activity
       WHERE userGroupId = %s
       """
       
       activity_count_result = db.execute_query(activity_count_query, [user_group_id])
       activity_count = activity_count_result[0]['count'] if activity_count_result else 0
       
       # Determine if user group can be deleted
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
               'reason': "User group is in use and cannot be deleted",
               'usageCount': {
                   'schedules': schedule_count,
                   'activities': activity_count
               }
           }
   ```

## Frontend Tasks

### UI Components

1. Create User Group Edit Form component:
   - Implement a form with fields for all user group attributes
   - Add member selection with search functionality
   - Implement location and category access selection
   - Add validation for required fields
   - Include success/error notifications
   - Add confirmation dialog for saving changes

2. Create User Group Delete component:
   - Implement a delete button with confirmation dialog
   - Add error handling for cases where deletion is not allowed
   - Include success/error notifications

3. Update User Group Detail component:
   - Add edit and delete buttons
   - Implement navigation to edit form
   - Add delete confirmation dialog

### API Integration

1. Implement service for updating a user group:
   ```typescript
   async function updateUserGroup(companyId, userGroupId, userGroupData) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/user-groups/${userGroupId}`,
         userGroupData
       );
       return response.data;
     } catch (error) {
       console.error('Error updating user group:', error);
       throw error;
     }
   }
   ```

2. Implement service for deleting a user group:
   ```typescript
   async function deleteUserGroup(companyId, userGroupId) {
     try {
       const response = await api.delete(
         `/api/schedule/companies/${companyId}/user-groups/${userGroupId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error deleting user group:', error);
       throw error;
     }
   }
   ```

3. Implement service for checking if a user group can be deleted:
   ```typescript
   async function canDeleteUserGroup(companyId, userGroupId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/user-groups/${userGroupId}/can-delete`
       );
       return response.data;
     } catch (error) {
       console.error('Error checking if user group can be deleted:', error);
       throw error;
     }
   }
   ```

4. Implement service for fetching users for member selection:
   ```typescript
   async function getUsers(companyId, searchTerm = '') {
     try {
       const response = await api.get(
         `/api/companies/${companyId}/users?search=${searchTerm}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching users:', error);
       throw error;
     }
   }
   ```

5. Implement service for fetching locations and categories:
   ```typescript
   async function getLocationsAndCategories(companyId) {
     try {
       const [locationsResponse, categoriesResponse] = await Promise.all([
         api.get(`/api/companies/${companyId}/locations`),
         api.get(`/api/companies/${companyId}/categories`)
       ]);
       
       return {
         locations: locationsResponse.data,
         categories: categoriesResponse.data
       };
     } catch (error) {
       console.error('Error fetching locations and categories:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement user group edit form:
   ```typescript
   function UserGroupEditForm() {
     const { userGroupId } = useParams();
     const [userGroup, setUserGroup] = useState(null);
     const [loading, setLoading] = useState(true);
     const [saving, setSaving] = useState(false);
     const [error, setError] = useState(null);
     const [users, setUsers] = useState([]);
     const [locations, setLocations] = useState([]);
     const [categories, setCategories] = useState([]);
     const [formData, setFormData] = useState({
       name: '',
       description: '',
       members: [],
       access: {
         locations: [],
         categories: [],
         hasGlobalAccess: false
       }
     });
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadData() {
         try {
           setLoading(true);
           setError(null);
           
           // Load user group, users, locations, and categories in parallel
           const [userGroupResult, usersResult, locationsAndCategories] = await Promise.all([
             getUserGroupById(companyId, userGroupId),
             getUsers(companyId),
             getLocationsAndCategories(companyId)
           ]);
           
           setUserGroup(userGroupResult);
           setUsers(usersResult);
           setLocations(locationsAndCategories.locations);
           setCategories(locationsAndCategories.categories);
           
           // Initialize form data
           setFormData({
             name: userGroupResult.name,
             description: userGroupResult.description || '',
             members: userGroupResult.members.map(member => ({
               userId: member.userId
             })),
             access: {
               locations: userGroupResult.access.locations.map(location => ({
                 locationId: location.locationId
               })),
               categories: userGroupResult.access.categories.map(category => ({
                 categoryId: category.categoryId
               })),
               hasGlobalAccess: userGroupResult.access.hasGlobalAccess
             }
           });
           
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load data');
           console.error(error);
         }
       }
       
       loadData();
     }, [companyId, userGroupId]);
     
     const handleInputChange = (field, value) => {
       setFormData({
         ...formData,
         [field]: value
       });
     };
     
     const handleMemberChange = (selectedUsers) => {
       setFormData({
         ...formData,
         members: selectedUsers.map(user => ({
           userId: user.userId
         }))
       });
     };
     
     const handleLocationChange = (selectedLocations) => {
       setFormData({
         ...formData,
         access: {
           ...formData.access,
           locations: selectedLocations.map(location => ({
             locationId: location.locationId
           }))
         }
       });
     };
     
     const handleCategoryChange = (selectedCategories) => {
       setFormData({
         ...formData,
         access: {
           ...formData.access,
           categories: selectedCategories.map(category => ({
             categoryId: category.categoryId
           }))
         }
       });
     };
     
     const handleGlobalAccessChange = (hasGlobalAccess) => {
       setFormData({
         ...formData,
         access: {
           ...formData.access,
           hasGlobalAccess,
           // Clear locations and categories if global access is enabled
           locations: hasGlobalAccess ? [] : formData.access.locations,
           categories: hasGlobalAccess ? [] : formData.access.categories
         }
       });
     };
     
     const handleSubmit = async (event) => {
       event.preventDefault();
       
       try {
         setSaving(true);
         
         await updateUserGroup(companyId, userGroupId, formData);
         
         setSaving(false);
         showSuccessNotification('User group updated successfully');
         
         // Navigate back to user group details
         navigate(`/user-groups/${userGroupId}`);
       } catch (error) {
         setSaving(false);
         showErrorNotification('Failed to update user group', error.message);
       }
     };
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     if (error) {
       return <ErrorMessage message={error} />;
     }
     
     if (!userGroup) {
       return <NotFoundMessage message="User group not found" />;
     }
     
     return (
       <div className="user-group-edit">
         <Breadcrumbs aria-label="breadcrumb">
           <Link color="inherit" to="/user-groups">
             User Groups
           </Link>
           <Link color="inherit" to={`/user-groups/${userGroupId}`}>
             {userGroup.name}
           </Link>
           <Typography color="textPrimary">Edit</Typography>
         </Breadcrumbs>
         
         <Typography variant="h4" gutterBottom>
           Edit User Group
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
             <CardHeader title="Members" />
             <CardContent>
               <Autocomplete
                 multiple
                 options={users}
                 getOptionLabel={(option) => `${option.name} (${option.email})`}
                 value={users.filter(user => 
                   formData.members.some(member => member.userId === user.userId)
                 )}
                 onChange={(_, newValue) => handleMemberChange(newValue)}
                 renderInput={(params) => (
                   <TextField
                     {...params}
                     label="Select Members"
                     placeholder="Search for users"
                   />
                 )}
                 renderTags={(value, getTagProps) =>
                   value.map((option, index) => (
                     <Chip
                       label={option.name}
                       {...getTagProps({ index })}
                     />
                   ))
                 }
               />
             </CardContent>
           </Card>
           
           <Card sx={{ mb: 2 }}>
             <CardHeader title="Access Permissions" />
             <CardContent>
               <FormControlLabel
                 control={
                   <Switch
                     checked={formData.access.hasGlobalAccess}
                     onChange={(e) => handleGlobalAccessChange(e.target.checked)}
                     color="primary"
                   />
                 }
                 label="Global Access (access to all locations and categories)"
               />
               
               {!formData.access.hasGlobalAccess && (
                 <Grid container spacing={3} sx={{ mt: 2 }}>
                   <Grid item xs={12} md={6}>
                     <Autocomplete
                       multiple
                       options={locations}
                       getOptionLabel={(option) => option.name}
                       value={locations.filter(location => 
                         formData.access.locations.some(l => l.locationId === location.locationId)
                       )}
                       onChange={(_, newValue) => handleLocationChange(newValue)}
                       renderInput={(params) => (
                         <TextField
                           {...params}
                           label="Select Locations"
                           placeholder="Search for locations"
                         />
                       )}
                       renderTags={(value, getTagProps) =>
                         value.map((option, index) => (
                           <Chip
                             label={option.name}
                             {...getTagProps({ index })}
                           />
                         ))
                       }
                     />
                   </Grid>
                   
                   <Grid item xs={12} md={6}>
                     <Autocomplete
                       multiple
                       options={categories}
                       getOptionLabel={(option) => option.name}
                       value={categories.filter(category => 
                         formData.access.categories.some(c => c.categoryId === category.categoryId)
                       )}
                       onChange={(_, newValue) => handleCategoryChange(newValue)}
                       renderInput={(params) => (
                         <TextField
                           {...params}
                           label="Select Categories"
                           placeholder="Search for categories"
                         />
                       )}
                       renderTags={(value, getTagProps) =>
                         value.map((option, index) => (
                           <Chip
                             label={option.name}
                             {...getTagProps({ index })}
                           />
                         ))
                       }
                     />
                   </Grid>
                 </Grid>
               )}
             </CardContent>
           </Card>
           
           <Box sx={{ mt: 2 }}>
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
               onClick={() => navigate(`/user-groups/${userGroupId}`)}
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

2. Implement user group deletion:
   ```typescript
   function UserGroupDeleteButton({ userGroupId, onDeleted }) {
     const [open, setOpen] = useState(false);
     const [loading, setLoading] = useState(false);
     const [canDelete, setCanDelete] = useState(null);
     
     const { companyId } = useCompany();
     
     const handleOpen = async () => {
       try {
         setLoading(true);
         
         const result = await canDeleteUserGroup(companyId, userGroupId);
         
         setCanDelete(result);
         setOpen(true);
         setLoading(false);
       } catch (error) {
         setLoading(false);
         showErrorNotification('Failed to check if user group can be deleted', error.message);
       }
     };
     
     const handleClose = () => {
       setOpen(false);
     };
     
     const handleDelete = async () => {
       try {
         setLoading(true);
         
         await deleteUserGroup(companyId, userGroupId);
         
         setLoading(false);
         setOpen(false);
         
         showSuccessNotification('User group deleted successfully');
         
         if (onDeleted) {
           onDeleted();
         }
         
         // Navigate back to user group list
         navigate('/user-groups');
       } catch (error) {
         setLoading(false);
         showErrorNotification('Failed to delete user group', error.message);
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
           <DialogTitle>Delete User Group</DialogTitle>
           <DialogContent>
             {canDelete && !canDelete.canDelete ? (
               <>
                 <DialogContentText>
                   This user group cannot be deleted because it is in use.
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
                 Are you sure you want to delete this user group? This action cannot be undone.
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
- User Group creation functionality must be implemented (US-SCH-MD-05)
- User Group viewing functionality must be implemented (US-SCH-MD-06)
- User management system must be in place
- Location and Category management must be in place
- User authentication and authorization system must be in place
- Permission system must be in place to control access to user groups

### Cross-team Dependencies
- UI/UX team must provide design mockups for the user group edit form and delete confirmation
- Database team must ensure proper indexing for efficient user group queries
- Integration with schedule and activity systems to check for usage before deletion
- Integration with user management system for member selection
- Integration with location and category management systems for access permissions