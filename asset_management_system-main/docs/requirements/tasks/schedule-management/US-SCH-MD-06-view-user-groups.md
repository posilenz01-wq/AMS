# US-SCH-MD-06: View User Groups - Task Breakdown

## User Story
**As a** user,  
**I want to** view a list of all user groups,  
**So that** I can see what user groups are available in the system.

## Acceptance Criteria
- Given I am logged in as a user with user group viewing permissions
- When I navigate to the User Group management screen
- Then I should see a list of all user groups
- And I should be able to view the details of each user group
- And I should be able to sort and filter the list
- And I should be able to search for specific user groups

## Backend Tasks

### API Endpoints

1. Create an API endpoint to retrieve user groups:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/user-groups`
   - **Query Parameters**:
     ```
     search (optional): Search term for name or description
     locationId (optional): Filter by location access
     categoryId (optional): Filter by category access
     sortBy (optional): Field to sort by
     sortOrder (optional): asc or desc
     page (optional): Page number for pagination
     pageSize (optional): Number of items per page
     ```
   - **Response Schema**:
     ```json
     {
       "totalCount": "integer",
       "page": "integer",
       "pageSize": "integer",
       "userGroups": [
         {
           "userGroupId": "uuid",
           "name": "string",
           "description": "string",
           "memberCount": "integer",
           "createdAt": "datetime",
           "createdBy": {
             "userId": "uuid",
             "name": "string"
           },
           "updatedAt": "datetime",
           "updatedBy": {
             "userId": "uuid",
             "name": "string"
           }
         }
       ]
     }
     ```

2. Create an API endpoint to retrieve a specific user group:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/user-groups/{user_group_id}`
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
       "scheduleCount": "integer",
       "activityCount": "integer",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       },
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       }
     }
     ```

### Business Logic

1. Implement user group retrieval service:
   ```python
   def get_user_groups(company_id, query_params):
       # Build query conditions
       conditions = ["ug.companyId = %s"]
       params = [company_id]
       
       # Filter by search term
       if query_params.get('search'):
           search_term = f"%{query_params['search']}%"
           conditions.append("(ug.name LIKE %s OR ug.description LIKE %s)")
           params.append(search_term)
           params.append(search_term)
       
       # Filter by location access
       if query_params.get('locationId'):
           conditions.append("""
           EXISTS (
               SELECT 1 FROM UserGroupAccess uga 
               WHERE uga.userGroupId = ug.userGroupId 
               AND (uga.locationId = %s OR uga.locationId IS NULL)
           )
           """)
           params.append(query_params['locationId'])
       
       # Filter by category access
       if query_params.get('categoryId'):
           conditions.append("""
           EXISTS (
               SELECT 1 FROM UserGroupAccess uga 
               WHERE uga.userGroupId = ug.userGroupId 
               AND (uga.categoryId = %s OR uga.categoryId IS NULL)
           )
           """)
           params.append(query_params['categoryId'])
       
       # Build the query
       conditions_str = ' AND '.join(conditions)
       
       # Count query
       count_query = f"""
       SELECT COUNT(*) as total
       FROM UserGroup ug
       WHERE {conditions_str}
       """
       
       count_result = db.execute_query(count_query, params)
       total_count = count_result[0]['total'] if count_result else 0
       
       # Pagination
       page = int(query_params.get('page', 1))
       page_size = int(query_params.get('pageSize', 10))
       offset = (page - 1) * page_size
       
       # Sorting
       sort_by = query_params.get('sortBy', 'name')
       sort_order = query_params.get('sortOrder', 'asc')
       
       valid_sort_fields = ['name', 'createdAt', 'updatedAt']
       if sort_by not in valid_sort_fields:
           sort_by = 'name'
       
       if sort_order.lower() not in ['asc', 'desc']:
           sort_order = 'asc'
       
       # Main query
       user_groups_query = f"""
       SELECT ug.userGroupId, ug.name, ug.description, 
              (SELECT COUNT(*) FROM UserGroupMember WHERE userGroupId = ug.userGroupId) as memberCount,
              ug.createdAt, ug.createdBy as createdByUserId, cu.name as createdByName,
              ug.updatedAt, ug.updatedBy as updatedByUserId, uu.name as updatedByName
       FROM UserGroup ug
       LEFT JOIN User cu ON ug.createdBy = cu.userId
       LEFT JOIN User uu ON ug.updatedBy = uu.userId
       WHERE {conditions_str}
       ORDER BY {sort_by} {sort_order}
       LIMIT %s OFFSET %s
       """
       
       params.append(page_size)
       params.append(offset)
       
       user_groups = db.execute_query(user_groups_query, params)
       
       # Format the results
       formatted_user_groups = []
       for user_group in user_groups:
           formatted_user_group = {
               'userGroupId': user_group['userGroupId'],
               'name': user_group['name'],
               'description': user_group['description'],
               'memberCount': user_group['memberCount'],
               'createdAt': user_group['createdAt'],
               'updatedAt': user_group['updatedAt']
           }
           
           if user_group['createdByUserId']:
               formatted_user_group['createdBy'] = {
                   'userId': user_group['createdByUserId'],
                   'name': user_group['createdByName']
               }
           
           if user_group['updatedByUserId']:
               formatted_user_group['updatedBy'] = {
                   'userId': user_group['updatedByUserId'],
                   'name': user_group['updatedByName']
               }
           
           formatted_user_groups.append(formatted_user_group)
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'userGroups': formatted_user_groups
       }
   ```

2. Implement specific user group retrieval service:
   ```python
   def get_user_group_by_id(company_id, user_group_id):
       # Get user group details
       user_group_query = """
       SELECT ug.userGroupId, ug.name, ug.description, 
              ug.createdAt, ug.createdBy as createdByUserId, cu.name as createdByName,
              ug.updatedAt, ug.updatedBy as updatedByUserId, uu.name as updatedByName
       FROM UserGroup ug
       LEFT JOIN User cu ON ug.createdBy = cu.userId
       LEFT JOIN User uu ON ug.updatedBy = uu.userId
       WHERE ug.userGroupId = %s AND ug.companyId = %s
       """
       
       user_groups = db.execute_query(user_group_query, [user_group_id, company_id])
       
       if not user_groups:
           raise NotFoundError("User group not found")
       
       user_group = user_groups[0]
       
       # Get members
       members_query = """
       SELECT u.userId, u.name, u.email, u.role
       FROM UserGroupMember ugm
       JOIN User u ON ugm.userId = u.userId
       WHERE ugm.userGroupId = %s
       ORDER BY u.name
       """
       
       members = db.execute_query(members_query, [user_group_id])
       
       # Get location access
       locations_query = """
       SELECT DISTINCT l.locationId, l.name
       FROM UserGroupAccess uga
       JOIN Location l ON uga.locationId = l.locationId
       WHERE uga.userGroupId = %s AND uga.locationId IS NOT NULL
       ORDER BY l.name
       """
       
       locations = db.execute_query(locations_query, [user_group_id])
       
       # Get category access
       categories_query = """
       SELECT DISTINCT c.categoryId, c.name
       FROM UserGroupAccess uga
       JOIN Category c ON uga.categoryId = c.categoryId
       WHERE uga.userGroupId = %s AND uga.categoryId IS NOT NULL
       ORDER BY c.name
       """
       
       categories = db.execute_query(categories_query, [user_group_id])
       
       # Check for global access
       global_access_query = """
       SELECT COUNT(*) as count
       FROM UserGroupAccess
       WHERE userGroupId = %s AND locationId IS NULL AND categoryId IS NULL
       """
       
       global_access_result = db.execute_query(global_access_query, [user_group_id])
       has_global_access = global_access_result[0]['count'] > 0 if global_access_result else False
       
       # Get schedule count
       schedule_count_query = """
       SELECT COUNT(*) as count
       FROM Schedule
       WHERE userGroupId = %s
       """
       
       schedule_count_result = db.execute_query(schedule_count_query, [user_group_id])
       schedule_count = schedule_count_result[0]['count'] if schedule_count_result else 0
       
       # Get activity count
       activity_count_query = """
       SELECT COUNT(*) as count
       FROM Activity
       WHERE userGroupId = %s
       """
       
       activity_count_result = db.execute_query(activity_count_query, [user_group_id])
       activity_count = activity_count_result[0]['count'] if activity_count_result else 0
       
       # Format the result
       result = {
           'userGroupId': user_group['userGroupId'],
           'name': user_group['name'],
           'description': user_group['description'],
           'members': members,
           'access': {
               'locations': locations,
               'categories': categories,
               'hasGlobalAccess': has_global_access
           },
           'scheduleCount': schedule_count,
           'activityCount': activity_count,
           'createdAt': user_group['createdAt'],
           'updatedAt': user_group['updatedAt']
       }
       
       if user_group['createdByUserId']:
           result['createdBy'] = {
               'userId': user_group['createdByUserId'],
               'name': user_group['createdByName']
           }
       
       if user_group['updatedByUserId']:
           result['updatedBy'] = {
               'userId': user_group['updatedByUserId'],
               'name': user_group['updatedByName']
           }
       
       return result
   ```

## Frontend Tasks

### UI Components

1. Create User Group List component:
   - Implement a data table with columns for all required fields
   - Add sorting functionality for each column
   - Implement pagination controls
   - Add member count indicator
   - Add action buttons for viewing details

2. Create User Group Filters component:
   - Implement filter controls for locations and categories
   - Add search input for name and description
   - Implement filter application and reset functionality

3. Create User Group Detail component:
   - Implement a detailed view of a user group with all attributes
   - Show member list with roles
   - Display location and category access
   - Show usage statistics (number of schedules and activities)
   - Add action buttons for edit and delete (if user has permissions)

### API Integration

1. Implement service for fetching user groups:
   ```typescript
   async function getUserGroups(companyId, queryParams) {
     try {
       const queryString = new URLSearchParams(queryParams).toString();
       const response = await api.get(
         `/api/schedule/companies/${companyId}/user-groups?${queryString}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching user groups:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching a specific user group:
   ```typescript
   async function getUserGroupById(companyId, userGroupId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/user-groups/${userGroupId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching user group:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement user group list loading and pagination:
   ```typescript
   function UserGroupList() {
     const [userGroups, setUserGroups] = useState([]);
     const [loading, setLoading] = useState(false);
     const [error, setError] = useState(null);
     const [totalCount, setTotalCount] = useState(0);
     const [page, setPage] = useState(1);
     const [pageSize, setPageSize] = useState(10);
     const [sortBy, setSortBy] = useState('name');
     const [sortOrder, setSortOrder] = useState('asc');
     const [filters, setFilters] = useState({});
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadUserGroups() {
         try {
           setLoading(true);
           setError(null);
           
           const queryParams = {
             page,
             pageSize,
             sortBy,
             sortOrder,
             ...filters
           };
           
           const result = await getUserGroups(companyId, queryParams);
           
           setUserGroups(result.userGroups);
           setTotalCount(result.totalCount);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load user groups');
           console.error(error);
         }
       }
       
       loadUserGroups();
     }, [companyId, page, pageSize, sortBy, sortOrder, filters]);
     
     const handlePageChange = (newPage) => {
       setPage(newPage);
     };
     
     const handlePageSizeChange = (newPageSize) => {
       setPageSize(newPageSize);
       setPage(1); // Reset to first page when changing page size
     };
     
     const handleSort = (column) => {
       if (sortBy === column) {
         // Toggle sort order if clicking the same column
         setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
       } else {
         // Default to ascending order for a new column
         setSortBy(column);
         setSortOrder('asc');
       }
     };
     
     const handleFilterChange = (newFilters) => {
       setFilters(newFilters);
       setPage(1); // Reset to first page when changing filters
     };
     
     const handleViewDetails = (userGroupId) => {
       navigate(`/user-groups/${userGroupId}`);
     };
     
     // Render the component...
   }
   ```

2. Implement user group detail view:
   ```typescript
   function UserGroupDetail() {
     const { userGroupId } = useParams();
     const [userGroup, setUserGroup] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadUserGroupDetails() {
         try {
           setLoading(true);
           setError(null);
           
           const result = await getUserGroupById(companyId, userGroupId);
           
           setUserGroup(result);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load user group details');
           console.error(error);
         }
       }
       
       loadUserGroupDetails();
     }, [companyId, userGroupId]);
     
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
       <div className="user-group-detail">
         <div className="user-group-header">
           <Typography variant="h4">{userGroup.name}</Typography>
           <div className="user-group-actions">
             {hasEditPermission && (
               <Button 
                 variant="contained" 
                 color="primary" 
                 onClick={() => navigate(`/user-groups/${userGroupId}/edit`)}
               >
                 Edit
               </Button>
             )}
             {hasDeletePermission && (
               <Button 
                 variant="contained" 
                 color="error" 
                 onClick={handleDeleteClick}
                 disabled={userGroup.scheduleCount > 0 || userGroup.activityCount > 0}
               >
                 Delete
               </Button>
             )}
           </div>
         </div>
         
         <Card>
           <CardContent>
             <Typography variant="h6">Details</Typography>
             <Typography variant="subtitle1">Description</Typography>
             <Typography>{userGroup.description || 'No description'}</Typography>
           </CardContent>
         </Card>
         
         <Card sx={{ mt: 2 }}>
           <CardContent>
             <Typography variant="h6">Members ({userGroup.members.length})</Typography>
             <List>
               {userGroup.members.map(member => (
                 <ListItem key={member.userId}>
                   <ListItemAvatar>
                     <Avatar>{member.name.charAt(0)}</Avatar>
                   </ListItemAvatar>
                   <ListItemText
                     primary={member.name}
                     secondary={member.email}
                   />
                   <Chip label={member.role} color="primary" size="small" />
                 </ListItem>
               ))}
             </List>
           </CardContent>
         </Card>
         
         <Card sx={{ mt: 2 }}>
           <CardContent>
             <Typography variant="h6">Access</Typography>
             
             {userGroup.access.hasGlobalAccess && (
               <Alert severity="info" sx={{ mb: 2 }}>
                 This group has global access to all locations and categories.
               </Alert>
             )}
             
             <Grid container spacing={2}>
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Locations</Typography>
                 {userGroup.access.locations.length > 0 ? (
                   <List dense>
                     {userGroup.access.locations.map(location => (
                       <ListItem key={location.locationId}>
                         <ListItemText primary={location.name} />
                       </ListItem>
                     ))}
                   </List>
                 ) : (
                   <Typography color="textSecondary">
                     {userGroup.access.hasGlobalAccess ? 'All locations' : 'No locations'}
                   </Typography>
                 )}
               </Grid>
               
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Categories</Typography>
                 {userGroup.access.categories.length > 0 ? (
                   <List dense>
                     {userGroup.access.categories.map(category => (
                       <ListItem key={category.categoryId}>
                         <ListItemText primary={category.name} />
                       </ListItem>
                     ))}
                   </List>
                 ) : (
                   <Typography color="textSecondary">
                     {userGroup.access.hasGlobalAccess ? 'All categories' : 'No categories'}
                   </Typography>
                 )}
               </Grid>
             </Grid>
           </CardContent>
         </Card>
         
         <Card sx={{ mt: 2 }}>
           <CardContent>
             <Typography variant="h6">Usage</Typography>
             <Grid container spacing={2}>
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Schedules</Typography>
                 <Typography>{userGroup.scheduleCount}</Typography>
               </Grid>
               
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Activities</Typography>
                 <Typography>{userGroup.activityCount}</Typography>
               </Grid>
             </Grid>
           </CardContent>
         </Card>
         
         <Card sx={{ mt: 2 }}>
           <CardContent>
             <Typography variant="h6">Audit Information</Typography>
             <Grid container spacing={2}>
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Created By</Typography>
                 <Typography>
                   {userGroup.createdBy ? userGroup.createdBy.name : 'System'}
                 </Typography>
                 <Typography variant="caption">
                   {new Date(userGroup.createdAt).toLocaleString()}
                 </Typography>
               </Grid>
               
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Last Updated By</Typography>
                 <Typography>
                   {userGroup.updatedBy ? userGroup.updatedBy.name : 'System'}
                 </Typography>
                 <Typography variant="caption">
                   {new Date(userGroup.updatedAt).toLocaleString()}
                 </Typography>
               </Grid>
             </Grid>
           </CardContent>
         </Card>
       </div>
     );
   }
   ```

3. Implement user group filters:
   ```typescript
   function UserGroupFilters({ onFilterChange, locations, categories }) {
     const [filters, setFilters] = useState({
       search: '',
       locationId: '',
       categoryId: ''
     });
     
     const handleFilterChange = (field, value) => {
       const newFilters = {
         ...filters,
         [field]: value
       };
       
       setFilters(newFilters);
     };
     
     const handleApplyFilters = () => {
       // Remove empty filters
       const appliedFilters = Object.entries(filters)
         .filter(([_, value]) => value !== '')
         .reduce((obj, [key, value]) => {
           obj[key] = value;
           return obj;
         }, {});
       
       onFilterChange(appliedFilters);
     };
     
     const handleResetFilters = () => {
       setFilters({
         search: '',
         locationId: '',
         categoryId: ''
       });
       
       onFilterChange({});
     };
     
     return (
       <div className="user-group-filters">
         <Grid container spacing={2}>
           <Grid item xs={12} md={3}>
             <TextField
               fullWidth
               label="Search"
               value={filters.search}
               onChange={(e) => handleFilterChange('search', e.target.value)}
               placeholder="Name or Description"
             />
           </Grid>
           
           <Grid item xs={12} md={3}>
             <FormControl fullWidth>
               <InputLabel>Location</InputLabel>
               <Select
                 value={filters.locationId}
                 onChange={(e) => handleFilterChange('locationId', e.target.value)}
               >
                 <MenuItem value="">All Locations</MenuItem>
                 {locations.map(location => (
                   <MenuItem key={location.locationId} value={location.locationId}>
                     {location.name}
                   </MenuItem>
                 ))}
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} md={3}>
             <FormControl fullWidth>
               <InputLabel>Category</InputLabel>
               <Select
                 value={filters.categoryId}
                 onChange={(e) => handleFilterChange('categoryId', e.target.value)}
               >
                 <MenuItem value="">All Categories</MenuItem>
                 {categories.map(category => (
                   <MenuItem key={category.categoryId} value={category.categoryId}>
                     {category.name}
                   </MenuItem>
                 ))}
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} md={3}>
             <Button 
               variant="contained" 
               color="primary" 
               onClick={handleApplyFilters}
               fullWidth
             >
               Apply Filters
             </Button>
             <Button 
               variant="outlined" 
               onClick={handleResetFilters}
               fullWidth
               sx={{ mt: 1 }}
             >
               Reset
             </Button>
           </Grid>
         </Grid>
       </div>
     );
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- User Group creation functionality must be implemented (US-SCH-MD-05)
- User authentication and authorization system must be in place
- Permission system must be in place to control access to user groups
- Location and Category management systems must be in place

### Cross-team Dependencies
- UI/UX team must provide design mockups for the user group list and detail views
- Database team must ensure proper indexing for efficient user group queries
- Integration with user management system for member information