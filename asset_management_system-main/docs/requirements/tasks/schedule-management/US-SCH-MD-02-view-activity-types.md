# US-SCH-MD-02: View Activity Types - Task Breakdown

## User Story
**As a** user,  
**I want to** view a list of all activity types,  
**So that** I can see what activity types are available in the system.

## Acceptance Criteria
- Given I am logged in as a user with activity type viewing permissions
- When I navigate to the Activity Type management screen
- Then I should see a list of all activity types
- And I should be able to view the details of each activity type
- And I should be able to sort and filter the list
- And I should be able to search for specific activity types

## Backend Tasks

### API Endpoints

1. Create an API endpoint to retrieve activity types:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/activity-types`
   - **Query Parameters**:
     ```
     search (optional): Search term for name or description
     requiresPayment (optional): Filter by payment requirement
     requiresChecklist (optional): Filter by checklist requirement
     requiresFileUpload (optional): Filter by file upload requirement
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
       "activityTypes": [
         {
           "activityTypeId": "uuid",
           "name": "string",
           "description": "string",
           "requiresPayment": "boolean",
           "requiresChecklist": "boolean",
           "requiresFileUpload": "boolean",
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

2. Create an API endpoint to retrieve a specific activity type:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/activity-types/{activity_type_id}`
   - **Response Schema**:
     ```json
     {
       "activityTypeId": "uuid",
       "name": "string",
       "description": "string",
       "requiresPayment": "boolean",
       "requiresChecklist": "boolean",
       "requiresFileUpload": "boolean",
       "createdAt": "datetime",
       "createdBy": {
         "userId": "uuid",
         "name": "string"
       },
       "updatedAt": "datetime",
       "updatedBy": {
         "userId": "uuid",
         "name": "string"
       },
       "scheduleCount": "integer",
       "activityCount": "integer"
     }
     ```

### Business Logic

1. Implement activity type retrieval service:
   ```python
   def get_activity_types(company_id, query_params):
       # Build query conditions
       conditions = ["companyId = %s"]
       params = [company_id]
       
       # Filter by search term
       if query_params.get('search'):
           search_term = f"%{query_params['search']}%"
           conditions.append("(name LIKE %s OR description LIKE %s)")
           params.append(search_term)
           params.append(search_term)
       
       # Filter by requirements
       if 'requiresPayment' in query_params:
           requires_payment = query_params['requiresPayment'].lower() == 'true'
           conditions.append("requiresPayment = %s")
           params.append(requires_payment)
       
       if 'requiresChecklist' in query_params:
           requires_checklist = query_params['requiresChecklist'].lower() == 'true'
           conditions.append("requiresChecklist = %s")
           params.append(requires_checklist)
       
       if 'requiresFileUpload' in query_params:
           requires_file_upload = query_params['requiresFileUpload'].lower() == 'true'
           conditions.append("requiresFileUpload = %s")
           params.append(requires_file_upload)
       
       # Build the query
       conditions_str = ' AND '.join(conditions)
       
       # Count query
       count_query = f"""
       SELECT COUNT(*) as total
       FROM ActivityType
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
       activity_types_query = f"""
       SELECT at.activityTypeId, at.name, at.description, 
              at.requiresPayment, at.requiresChecklist, at.requiresFileUpload,
              at.createdAt, at.createdBy as createdByUserId, cu.name as createdByName,
              at.updatedAt, at.updatedBy as updatedByUserId, uu.name as updatedByName
       FROM ActivityType at
       LEFT JOIN User cu ON at.createdBy = cu.userId
       LEFT JOIN User uu ON at.updatedBy = uu.userId
       WHERE {conditions_str}
       ORDER BY {sort_by} {sort_order}
       LIMIT %s OFFSET %s
       """
       
       params.append(page_size)
       params.append(offset)
       
       activity_types = db.execute_query(activity_types_query, params)
       
       # Format the results
       formatted_activity_types = []
       for activity_type in activity_types:
           formatted_activity_type = {
               'activityTypeId': activity_type['activityTypeId'],
               'name': activity_type['name'],
               'description': activity_type['description'],
               'requiresPayment': activity_type['requiresPayment'],
               'requiresChecklist': activity_type['requiresChecklist'],
               'requiresFileUpload': activity_type['requiresFileUpload'],
               'createdAt': activity_type['createdAt'],
               'updatedAt': activity_type['updatedAt']
           }
           
           if activity_type['createdByUserId']:
               formatted_activity_type['createdBy'] = {
                   'userId': activity_type['createdByUserId'],
                   'name': activity_type['createdByName']
               }
           
           if activity_type['updatedByUserId']:
               formatted_activity_type['updatedBy'] = {
                   'userId': activity_type['updatedByUserId'],
                   'name': activity_type['updatedByName']
               }
           
           formatted_activity_types.append(formatted_activity_type)
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'activityTypes': formatted_activity_types
       }
   ```

2. Implement specific activity type retrieval service:
   ```python
   def get_activity_type_by_id(company_id, activity_type_id):
       # Get activity type details
       activity_type_query = """
       SELECT at.activityTypeId, at.name, at.description, 
              at.requiresPayment, at.requiresChecklist, at.requiresFileUpload,
              at.createdAt, at.createdBy as createdByUserId, cu.name as createdByName,
              at.updatedAt, at.updatedBy as updatedByUserId, uu.name as updatedByName
       FROM ActivityType at
       LEFT JOIN User cu ON at.createdBy = cu.userId
       LEFT JOIN User uu ON at.updatedBy = uu.userId
       WHERE at.activityTypeId = %s AND at.companyId = %s
       """
       
       activity_types = db.execute_query(activity_type_query, [activity_type_id, company_id])
       
       if not activity_types:
           raise NotFoundError("Activity type not found")
       
       activity_type = activity_types[0]
       
       # Get schedule count
       schedule_count_query = """
       SELECT COUNT(*) as count
       FROM Schedule
       WHERE activityTypeId = %s
       """
       
       schedule_count_result = db.execute_query(schedule_count_query, [activity_type_id])
       schedule_count = schedule_count_result[0]['count'] if schedule_count_result else 0
       
       # Get activity count
       activity_count_query = """
       SELECT COUNT(*) as count
       FROM Activity
       WHERE activityTypeId = %s
       """
       
       activity_count_result = db.execute_query(activity_count_query, [activity_type_id])
       activity_count = activity_count_result[0]['count'] if activity_count_result else 0
       
       # Format the result
       result = {
           'activityTypeId': activity_type['activityTypeId'],
           'name': activity_type['name'],
           'description': activity_type['description'],
           'requiresPayment': activity_type['requiresPayment'],
           'requiresChecklist': activity_type['requiresChecklist'],
           'requiresFileUpload': activity_type['requiresFileUpload'],
           'createdAt': activity_type['createdAt'],
           'updatedAt': activity_type['updatedAt'],
           'scheduleCount': schedule_count,
           'activityCount': activity_count
       }
       
       if activity_type['createdByUserId']:
           result['createdBy'] = {
               'userId': activity_type['createdByUserId'],
               'name': activity_type['createdByName']
           }
       
       if activity_type['updatedByUserId']:
           result['updatedBy'] = {
               'userId': activity_type['updatedByUserId'],
               'name': activity_type['updatedByName']
           }
       
       return result
   ```

## Frontend Tasks

### UI Components

1. Create Activity Type List component:
   - Implement a data table with columns for all required fields
   - Add sorting functionality for each column
   - Implement pagination controls
   - Add requirement indicators with appropriate icons
   - Add action buttons for viewing details

2. Create Activity Type Filters component:
   - Implement filter controls for requirements (payment, checklist, file upload)
   - Add search input for name and description
   - Implement filter application and reset functionality

3. Create Activity Type Detail component:
   - Implement a detailed view of an activity type with all attributes
   - Show usage statistics (number of schedules and activities)
   - Add action buttons for edit and delete (if user has permissions)

### API Integration

1. Implement service for fetching activity types:
   ```typescript
   async function getActivityTypes(companyId, queryParams) {
     try {
       const queryString = new URLSearchParams(queryParams).toString();
       const response = await api.get(
         `/api/schedule/companies/${companyId}/activity-types?${queryString}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching activity types:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching a specific activity type:
   ```typescript
   async function getActivityTypeById(companyId, activityTypeId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/activity-types/${activityTypeId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching activity type:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement activity type list loading and pagination:
   ```typescript
   function ActivityTypeList() {
     const [activityTypes, setActivityTypes] = useState([]);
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
       async function loadActivityTypes() {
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
           
           const result = await getActivityTypes(companyId, queryParams);
           
           setActivityTypes(result.activityTypes);
           setTotalCount(result.totalCount);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load activity types');
           console.error(error);
         }
       }
       
       loadActivityTypes();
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
     
     const handleViewDetails = (activityTypeId) => {
       navigate(`/activity-types/${activityTypeId}`);
     };
     
     // Render the component...
   }
   ```

2. Implement activity type detail view:
   ```typescript
   function ActivityTypeDetail() {
     const { activityTypeId } = useParams();
     const [activityType, setActivityType] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadActivityTypeDetails() {
         try {
           setLoading(true);
           setError(null);
           
           const result = await getActivityTypeById(companyId, activityTypeId);
           
           setActivityType(result);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load activity type details');
           console.error(error);
         }
       }
       
       loadActivityTypeDetails();
     }, [companyId, activityTypeId]);
     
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
       <div className="activity-type-detail">
         <div className="activity-type-header">
           <Typography variant="h4">{activityType.name}</Typography>
           <div className="activity-type-actions">
             {hasEditPermission && (
               <Button 
                 variant="contained" 
                 color="primary" 
                 onClick={() => navigate(`/activity-types/${activityTypeId}/edit`)}
               >
                 Edit
               </Button>
             )}
             {hasDeletePermission && (
               <Button 
                 variant="contained" 
                 color="error" 
                 onClick={handleDeleteClick}
                 disabled={activityType.scheduleCount > 0 || activityType.activityCount > 0}
               >
                 Delete
               </Button>
             )}
           </div>
         </div>
         
         <Card>
           <CardContent>
             <Typography variant="h6">Details</Typography>
             <Grid container spacing={2}>
               <Grid item xs={12}>
                 <Typography variant="subtitle1">Description</Typography>
                 <Typography>{activityType.description || 'No description'}</Typography>
               </Grid>
               
               <Grid item xs={12} md={4}>
                 <Typography variant="subtitle1">Requires Payment</Typography>
                 <Typography>
                   {activityType.requiresPayment ? 'Yes' : 'No'}
                 </Typography>
               </Grid>
               
               <Grid item xs={12} md={4}>
                 <Typography variant="subtitle1">Requires Checklist</Typography>
                 <Typography>
                   {activityType.requiresChecklist ? 'Yes' : 'No'}
                 </Typography>
               </Grid>
               
               <Grid item xs={12} md={4}>
                 <Typography variant="subtitle1">Requires File Upload</Typography>
                 <Typography>
                   {activityType.requiresFileUpload ? 'Yes' : 'No'}
                 </Typography>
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
                 <Typography>{activityType.scheduleCount}</Typography>
               </Grid>
               
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Activities</Typography>
                 <Typography>{activityType.activityCount}</Typography>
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
                   {activityType.createdBy ? activityType.createdBy.name : 'System'}
                 </Typography>
                 <Typography variant="caption">
                   {new Date(activityType.createdAt).toLocaleString()}
                 </Typography>
               </Grid>
               
               <Grid item xs={12} md={6}>
                 <Typography variant="subtitle1">Last Updated By</Typography>
                 <Typography>
                   {activityType.updatedBy ? activityType.updatedBy.name : 'System'}
                 </Typography>
                 <Typography variant="caption">
                   {new Date(activityType.updatedAt).toLocaleString()}
                 </Typography>
               </Grid>
             </Grid>
           </CardContent>
         </Card>
       </div>
     );
   }
   ```

3. Implement activity type filters:
   ```typescript
   function ActivityTypeFilters({ onFilterChange }) {
     const [filters, setFilters] = useState({
       search: '',
       requiresPayment: '',
       requiresChecklist: '',
       requiresFileUpload: ''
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
         requiresPayment: '',
         requiresChecklist: '',
         requiresFileUpload: ''
       });
       
       onFilterChange({});
     };
     
     return (
       <div className="activity-type-filters">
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
           
           <Grid item xs={12} md={2}>
             <FormControl fullWidth>
               <InputLabel>Requires Payment</InputLabel>
               <Select
                 value={filters.requiresPayment}
                 onChange={(e) => handleFilterChange('requiresPayment', e.target.value)}
               >
                 <MenuItem value="">All</MenuItem>
                 <MenuItem value="true">Yes</MenuItem>
                 <MenuItem value="false">No</MenuItem>
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} md={2}>
             <FormControl fullWidth>
               <InputLabel>Requires Checklist</InputLabel>
               <Select
                 value={filters.requiresChecklist}
                 onChange={(e) => handleFilterChange('requiresChecklist', e.target.value)}
               >
                 <MenuItem value="">All</MenuItem>
                 <MenuItem value="true">Yes</MenuItem>
                 <MenuItem value="false">No</MenuItem>
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} md={2}>
             <FormControl fullWidth>
               <InputLabel>Requires File Upload</InputLabel>
               <Select
                 value={filters.requiresFileUpload}
                 onChange={(e) => handleFilterChange('requiresFileUpload', e.target.value)}
               >
                 <MenuItem value="">All</MenuItem>
                 <MenuItem value="true">Yes</MenuItem>
                 <MenuItem value="false">No</MenuItem>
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
- Activity Type creation functionality must be implemented (US-SCH-MD-01)
- User authentication and authorization system must be in place
- Permission system must be in place to control access to activity types

### Cross-team Dependencies
- UI/UX team must provide design mockups for the activity type list and detail views
- Database team must ensure proper indexing for efficient activity type queries