# US-SCH-AM-03: View Pending Activities - Task Breakdown

## User Story
**As a** user,  
**I want to** see pending activities assigned to my user group,  
**So that** I can plan and execute them efficiently.

## Acceptance Criteria
- Given I am logged in as a user
- When I navigate to the Pending Activities screen
- Then I should see a list of all activities not yet completed that are assigned to user groups I belong to
- And the list should show the following information for each activity:
  - Task ID
  - Schedule Name
  - Activity Type
  - Due Date
  - Assigned User Group
  - Assigned To (if started)
  - Activity Status
  - Time Taken
  - SLA Status
- And activities past their due date should be highlighted in red
- And I should be able to sort and filter the list
- And I should be able to search for specific activities

## Backend Tasks

### API Endpoints

1. Create an API endpoint to retrieve pending activities for a user:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/activities/pending`
   - **Query Parameters**:
     ```
     userGroupId (optional): Filter by specific user group
     status (optional): Filter by activity status (Pending, Started, Paused)
     dueDate (optional): Filter by due date range
     search (optional): Search by task ID or schedule name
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
       "activities": [
         {
           "activityId": "uuid",
           "taskId": "string",
           "scheduleName": "string",
           "activityType": {
             "activityTypeId": "uuid",
             "name": "string"
           },
           "dueDate": "date",
           "userGroup": {
             "userGroupId": "uuid",
             "name": "string"
           },
           "assignedTo": {
             "userId": "uuid",
             "name": "string"
           },
           "status": "string",
           "timeTaken": "integer (seconds)",
           "slaStatus": "string (OnTrack, AtRisk, Breached)"
         }
       ]
     }
     ```

### Business Logic

1. Implement pending activities retrieval service:
   ```python
   def get_pending_activities(company_id, current_user, query_params):
       # Get user groups that the current user belongs to
       user_groups_query = """
       SELECT userGroupId FROM UserGroupMember
       WHERE userId = %s
       """
       
       user_groups = db.execute_query(user_groups_query, [current_user.id])
       user_group_ids = [ug['userGroupId'] for ug in user_groups]
       
       if not user_group_ids:
           return {
               'totalCount': 0,
               'page': 1,
               'pageSize': query_params.get('pageSize', 10),
               'activities': []
           }
       
       # Build query conditions
       conditions = ["a.companyId = %s"]
       params = [company_id]
       
       # Filter by user groups
       if query_params.get('userGroupId'):
           if query_params['userGroupId'] in user_group_ids:
               conditions.append("a.userGroupId = %s")
               params.append(query_params['userGroupId'])
           else:
               raise ValidationError("You do not have access to this user group")
       else:
           user_groups_str = ','.join(['%s'] * len(user_group_ids))
           conditions.append(f"a.userGroupId IN ({user_groups_str})")
           params.extend(user_group_ids)
       
       # Filter by status
       if query_params.get('status'):
           valid_statuses = ['Pending', 'Started', 'Paused']
           if query_params['status'] in valid_statuses:
               conditions.append("a.status = %s")
               params.append(query_params['status'])
           else:
               raise ValidationError(f"Invalid status. Must be one of: {', '.join(valid_statuses)}")
       else:
           conditions.append("a.status != 'Completed'")
       
       # Filter by due date
       if query_params.get('dueDate'):
           due_date_parts = query_params['dueDate'].split(',')
           if len(due_date_parts) == 2:
               conditions.append("a.dueDate BETWEEN %s AND %s")
               params.append(due_date_parts[0])
               params.append(due_date_parts[1])
       
       # Search by task ID or schedule name
       if query_params.get('search'):
           search_term = f"%{query_params['search']}%"
           conditions.append("(a.taskId LIKE %s OR a.scheduleName LIKE %s)")
           params.append(search_term)
           params.append(search_term)
       
       # Build the query
       conditions_str = ' AND '.join(conditions)
       
       # Count query
       count_query = f"""
       SELECT COUNT(*) as total
       FROM Activity a
       WHERE {conditions_str}
       """
       
       count_result = db.execute_query(count_query, params)
       total_count = count_result[0]['total'] if count_result else 0
       
       # Pagination
       page = int(query_params.get('page', 1))
       page_size = int(query_params.get('pageSize', 10))
       offset = (page - 1) * page_size
       
       # Sorting
       sort_by = query_params.get('sortBy', 'dueDate')
       sort_order = query_params.get('sortOrder', 'asc')
       
       valid_sort_fields = ['taskId', 'scheduleName', 'dueDate', 'status', 'timeTaken']
       if sort_by not in valid_sort_fields:
           sort_by = 'dueDate'
       
       if sort_order.lower() not in ['asc', 'desc']:
           sort_order = 'asc'
       
       # Main query
       activities_query = f"""
       SELECT a.activityId, a.taskId, a.scheduleName, 
              a.activityTypeId, at.name as activityTypeName,
              a.dueDate, a.userGroupId, ug.name as userGroupName,
              a.assignedToUserId, u.name as assignedToName,
              a.status, 
              CASE 
                WHEN a.status = 'Paused' THEN 
                  TIMESTAMPDIFF(SECOND, a.startTime, a.pauseTime) - a.totalPausedDuration
                WHEN a.status = 'Completed' THEN 
                  TIMESTAMPDIFF(SECOND, a.startTime, a.completionTime) - a.totalPausedDuration
                WHEN a.startTime IS NOT NULL THEN 
                  TIMESTAMPDIFF(SECOND, a.startTime, NOW()) - a.totalPausedDuration
                ELSE 0
              END as timeTaken,
              CASE
                WHEN a.dueDate < CURDATE() THEN 'Breached'
                WHEN a.dueDate = CURDATE() THEN 'AtRisk'
                ELSE 'OnTrack'
              END as slaStatus
       FROM Activity a
       LEFT JOIN ActivityType at ON a.activityTypeId = at.activityTypeId
       LEFT JOIN UserGroup ug ON a.userGroupId = ug.userGroupId
       LEFT JOIN User u ON a.assignedToUserId = u.userId
       WHERE {conditions_str}
       ORDER BY {sort_by} {sort_order}
       LIMIT %s OFFSET %s
       """
       
       params.append(page_size)
       params.append(offset)
       
       activities = db.execute_query(activities_query, params)
       
       # Format the results
       formatted_activities = []
       for activity in activities:
           formatted_activity = {
               'activityId': activity['activityId'],
               'taskId': activity['taskId'],
               'scheduleName': activity['scheduleName'],
               'activityType': {
                   'activityTypeId': activity['activityTypeId'],
                   'name': activity['activityTypeName']
               },
               'dueDate': activity['dueDate'],
               'userGroup': {
                   'userGroupId': activity['userGroupId'],
                   'name': activity['userGroupName']
               },
               'status': activity['status'],
               'timeTaken': activity['timeTaken'],
               'slaStatus': activity['slaStatus']
           }
           
           if activity['assignedToUserId']:
               formatted_activity['assignedTo'] = {
                   'userId': activity['assignedToUserId'],
                   'name': activity['assignedToName']
               }
           
           formatted_activities.append(formatted_activity)
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'activities': formatted_activities
       }
   ```

2. Implement SLA status calculation:
   ```python
   def calculate_sla_status(due_date):
       """
       Calculate the SLA status based on the due date.
       
       Args:
           due_date: The due date of the activity
           
       Returns:
           The SLA status (OnTrack, AtRisk, Breached)
       """
       today = datetime.now().date()
       
       if due_date < today:
           return 'Breached'
       elif due_date == today:
           return 'AtRisk'
       else:
           return 'OnTrack'
   ```

## Frontend Tasks

### UI Components

1. Create Pending Activities List component:
   - Implement a data table with columns for all required fields
   - Add sorting functionality for each column
   - Implement pagination controls
   - Add status indicators with appropriate colors
   - Highlight overdue activities in red
   - Add action buttons based on activity status

2. Create Activity Filters component:
   - Implement filter controls for user group, status, and due date
   - Add search input for task ID and schedule name
   - Implement filter application and reset functionality

3. Create Activity Dashboard component:
   - Implement summary cards showing counts by status
   - Add SLA compliance indicators
   - Create quick access to filtered views (e.g., "My Activities", "Overdue", "Due Today")

### API Integration

1. Implement service for fetching pending activities:
   ```typescript
   async function getPendingActivities(companyId, queryParams) {
     try {
       const queryString = new URLSearchParams(queryParams).toString();
       const response = await api.get(
         `/api/schedule/companies/${companyId}/activities/pending?${queryString}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching pending activities:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement activities list loading and pagination:
   ```typescript
   function PendingActivitiesList() {
     const [activities, setActivities] = useState([]);
     const [loading, setLoading] = useState(false);
     const [error, setError] = useState(null);
     const [totalCount, setTotalCount] = useState(0);
     const [page, setPage] = useState(1);
     const [pageSize, setPageSize] = useState(10);
     const [sortBy, setSortBy] = useState('dueDate');
     const [sortOrder, setSortOrder] = useState('asc');
     const [filters, setFilters] = useState({});
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadActivities() {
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
           
           const result = await getPendingActivities(companyId, queryParams);
           
           setActivities(result.activities);
           setTotalCount(result.totalCount);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load activities');
           console.error(error);
         }
       }
       
       loadActivities();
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
     
     // Render the component...
   }
   ```

2. Implement activity row rendering with status indicators:
   ```typescript
   function ActivityRow({ activity, onActionClick }) {
     const getSlaStatusColor = () => {
       switch (activity.slaStatus) {
         case 'Breached':
           return 'error';
         case 'AtRisk':
           return 'warning';
         case 'OnTrack':
           return 'success';
         default:
           return 'default';
       }
     };
     
     const getStatusColor = () => {
       switch (activity.status) {
         case 'Pending':
           return 'info';
         case 'Started':
           return 'primary';
         case 'Paused':
           return 'warning';
         default:
           return 'default';
       }
     };
     
     const formatDuration = (seconds) => {
       if (!seconds) return '0:00:00';
       
       const hours = Math.floor(seconds / 3600);
       const minutes = Math.floor((seconds % 3600) / 60);
       const secs = seconds % 60;
       
       return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
     };
     
     const isOverdue = activity.slaStatus === 'Breached';
     
     return (
       <TableRow className={isOverdue ? 'overdue-activity' : ''}>
         <TableCell>{activity.taskId}</TableCell>
         <TableCell>{activity.scheduleName}</TableCell>
         <TableCell>{activity.activityType.name}</TableCell>
         <TableCell>{new Date(activity.dueDate).toLocaleDateString()}</TableCell>
         <TableCell>{activity.userGroup.name}</TableCell>
         <TableCell>{activity.assignedTo ? activity.assignedTo.name : '-'}</TableCell>
         <TableCell>
           <Chip label={activity.status} color={getStatusColor()} />
         </TableCell>
         <TableCell>{formatDuration(activity.timeTaken)}</TableCell>
         <TableCell>
           <Chip label={activity.slaStatus} color={getSlaStatusColor()} />
         </TableCell>
         <TableCell>
           <ActivityActions 
             activity={activity} 
             onActionClick={onActionClick} 
           />
         </TableCell>
       </TableRow>
     );
   }
   ```

3. Implement activity filters:
   ```typescript
   function ActivityFilters({ onFilterChange, userGroups }) {
     const [filters, setFilters] = useState({
       userGroupId: '',
       status: '',
       dueDate: '',
       search: ''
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
         userGroupId: '',
         status: '',
         dueDate: '',
         search: ''
       });
       
       onFilterChange({});
     };
     
     return (
       <div className="activity-filters">
         <Grid container spacing={2}>
           <Grid item xs={12} md={3}>
             <FormControl fullWidth>
               <InputLabel>User Group</InputLabel>
               <Select
                 value={filters.userGroupId}
                 onChange={(e) => handleFilterChange('userGroupId', e.target.value)}
               >
                 <MenuItem value="">All User Groups</MenuItem>
                 {userGroups.map(group => (
                   <MenuItem key={group.userGroupId} value={group.userGroupId}>
                     {group.name}
                   </MenuItem>
                 ))}
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} md={2}>
             <FormControl fullWidth>
               <InputLabel>Status</InputLabel>
               <Select
                 value={filters.status}
                 onChange={(e) => handleFilterChange('status', e.target.value)}
               >
                 <MenuItem value="">All Statuses</MenuItem>
                 <MenuItem value="Pending">Pending</MenuItem>
                 <MenuItem value="Started">Started</MenuItem>
                 <MenuItem value="Paused">Paused</MenuItem>
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} md={3}>
             <FormControl fullWidth>
               <DateRangePicker
                 startText="Due From"
                 endText="Due To"
                 value={filters.dueDate ? filters.dueDate.split(',').map(d => new Date(d)) : [null, null]}
                 onChange={(dates) => {
                   if (dates[0] && dates[1]) {
                     const dateRange = `${dates[0].toISOString().split('T')[0]},${dates[1].toISOString().split('T')[0]}`;
                     handleFilterChange('dueDate', dateRange);
                   } else {
                     handleFilterChange('dueDate', '');
                   }
                 }}
               />
             </FormControl>
           </Grid>
           
           <Grid item xs={12} md={2}>
             <TextField
               fullWidth
               label="Search"
               value={filters.search}
               onChange={(e) => handleFilterChange('search', e.target.value)}
               placeholder="Task ID or Schedule Name"
             />
           </Grid>
           
           <Grid item xs={12} md={2}>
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
- Activity lifecycle management functionality must be implemented (US-SCH-AM-07/08/09/10)
- User Group creation functionality must be implemented (US-SCH-MD-05)
- User authentication and authorization system must be in place
- SLA calculation logic must be defined

### Cross-team Dependencies
- UI/UX team must provide design mockups for the pending activities list
- Database team must ensure proper indexing for efficient activity queries
- Integration with user group access control system to filter activities