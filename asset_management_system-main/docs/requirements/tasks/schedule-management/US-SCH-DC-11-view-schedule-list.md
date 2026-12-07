# US-SCH-DC-11: View Schedule List - Task Breakdown

## User Story
**As a** user,  
**I want to** view a list of all schedules,  
**So that** I can see what schedules are available in the system.

## Acceptance Criteria
- Given I am logged in as a user with schedule viewing permissions
- When I navigate to the Schedule management screen
- Then I should see a list of all schedules with the following information:
  - Schedule name
  - Description
  - Activity Type
  - Start Date
  - Frequency
  - End date
- And I should be able to sort and filter the list
- And I should be able to search for specific schedules

## Backend Tasks

### API Endpoints

1. Create an API endpoint to retrieve schedules:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/schedules`
   - **Query Parameters**:
     ```
     search (optional): Search term for name or description
     activityTypeId (optional): Filter by activity type
     assetId (optional): Filter by asset
     locationId (optional): Filter by location
     userGroupId (optional): Filter by assigned user group
     isActive (optional): Filter by active status
     startDateFrom (optional): Filter by start date range (from)
     startDateTo (optional): Filter by start date range (to)
     endDateFrom (optional): Filter by end date range (from)
     endDateTo (optional): Filter by end date range (to)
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
       "schedules": [
         {
           "scheduleId": "uuid",
           "name": "string",
           "description": "string",
           "activityType": {
             "activityTypeId": "uuid",
             "name": "string"
           },
           "asset": {
             "assetId": "uuid",
             "name": "string",
             "location": {
               "locationId": "uuid",
               "name": "string"
             }
           },
           "userGroup": {
             "userGroupId": "uuid",
             "name": "string"
           },
           "startDate": "date",
           "frequency": "integer",
           "endDate": "date",
           "isActive": "boolean",
           "status": "string",
           "activityCount": "integer",
           "nextActivityDate": "date",
           "createdAt": "datetime",
           "updatedAt": "datetime"
         }
       ]
     }
     ```

### Business Logic

1. Implement schedule retrieval service:
   ```python
   def get_schedules(company_id, query_params):
       # Build query conditions
       conditions = ["s.companyId = %s"]
       params = [company_id]
       
       # Filter by search term
       if query_params.get('search'):
           search_term = f"%{query_params['search']}%"
           conditions.append("(s.name LIKE %s OR s.description LIKE %s)")
           params.append(search_term)
           params.append(search_term)
       
       # Filter by activity type
       if query_params.get('activityTypeId'):
           conditions.append("s.activityTypeId = %s")
           params.append(query_params['activityTypeId'])
       
       # Filter by asset
       if query_params.get('assetId'):
           conditions.append("s.assetId = %s")
           params.append(query_params['assetId'])
       
       # Filter by location
       if query_params.get('locationId'):
           conditions.append("a.locationId = %s")
           params.append(query_params['locationId'])
       
       # Filter by user group
       if query_params.get('userGroupId'):
           conditions.append("s.userGroupId = %s")
           params.append(query_params['userGroupId'])
       
       # Filter by active status
       if 'isActive' in query_params:
           is_active = query_params['isActive'].lower() == 'true'
           conditions.append("s.isActive = %s")
           params.append(is_active)
       
       # Filter by start date range
       if query_params.get('startDateFrom'):
           conditions.append("s.startDate >= %s")
           params.append(query_params['startDateFrom'])
       
       if query_params.get('startDateTo'):
           conditions.append("s.startDate <= %s")
           params.append(query_params['startDateTo'])
       
       # Filter by end date range
       if query_params.get('endDateFrom'):
           conditions.append("s.endDate >= %s")
           params.append(query_params['endDateFrom'])
       
       if query_params.get('endDateTo'):
           conditions.append("s.endDate <= %s")
           params.append(query_params['endDateTo'])
       
       # Build the query
       conditions_str = ' AND '.join(conditions)
       
       # Count query
       count_query = f"""
       SELECT COUNT(*) as total
       FROM Schedule s
       JOIN Asset a ON s.assetId = a.assetId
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
       
       valid_sort_fields = ['name', 'startDate', 'endDate', 'frequency', 'createdAt', 'updatedAt']
       if sort_by not in valid_sort_fields:
           sort_by = 'name'
       
       if sort_order.lower() not in ['asc', 'desc']:
           sort_order = 'asc'
       
       # Main query
       schedules_query = f"""
       SELECT s.scheduleId, s.name, s.description, 
              s.activityTypeId, at.name as activityTypeName,
              s.assetId, a.name as assetName, a.locationId, l.name as locationName,
              s.userGroupId, ug.name as userGroupName,
              s.startDate, s.frequency, s.endDate, s.isActive,
              (SELECT COUNT(*) FROM Activity WHERE scheduleId = s.scheduleId) as activityCount,
              (SELECT MIN(dueDate) FROM Activity WHERE scheduleId = s.scheduleId AND status = 'Pending') as nextActivityDate,
              s.createdAt, s.updatedAt
       FROM Schedule s
       JOIN ActivityType at ON s.activityTypeId = at.activityTypeId
       JOIN Asset a ON s.assetId = a.assetId
       JOIN Location l ON a.locationId = l.locationId
       LEFT JOIN UserGroup ug ON s.userGroupId = ug.userGroupId
       WHERE {conditions_str}
       ORDER BY {sort_by} {sort_order}
       LIMIT %s OFFSET %s
       """
       
       params.append(page_size)
       params.append(offset)
       
       schedules = db.execute_query(schedules_query, params)
       
       # Format the results
       formatted_schedules = []
       for schedule in schedules:
           # Determine schedule status
           today = datetime.now().date()
           if not schedule['isActive']:
               status = 'Inactive'
           elif schedule['startDate'] > today:
               status = 'Pending'
           elif schedule['endDate'] < today:
               status = 'Expired'
           else:
               status = 'Active'
           
           formatted_schedule = {
               'scheduleId': schedule['scheduleId'],
               'name': schedule['name'],
               'description': schedule['description'],
               'activityType': {
                   'activityTypeId': schedule['activityTypeId'],
                   'name': schedule['activityTypeName']
               },
               'asset': {
                   'assetId': schedule['assetId'],
                   'name': schedule['assetName'],
                   'location': {
                       'locationId': schedule['locationId'],
                       'name': schedule['locationName']
                   }
               },
               'startDate': schedule['startDate'],
               'frequency': schedule['frequency'],
               'endDate': schedule['endDate'],
               'isActive': schedule['isActive'],
               'status': status,
               'activityCount': schedule['activityCount'],
               'nextActivityDate': schedule['nextActivityDate'],
               'createdAt': schedule['createdAt'],
               'updatedAt': schedule['updatedAt']
           }
           
           if schedule['userGroupId']:
               formatted_schedule['userGroup'] = {
                   'userGroupId': schedule['userGroupId'],
                   'name': schedule['userGroupName']
               }
           
           formatted_schedules.append(formatted_schedule)
       
       return {
           'totalCount': total_count,
           'page': page,
           'pageSize': page_size,
           'schedules': formatted_schedules
       }
   ```

## Frontend Tasks

### UI Components

1. Create Schedule List component:
   - Implement a data table with columns for all required fields
   - Add sorting functionality for each column
   - Implement pagination controls
   - Add status indicators with appropriate colors
   - Add action buttons for viewing details

2. Create Schedule Filters component:
   - Implement filter controls for activity type, asset, location, user group, and active status
   - Add date range pickers for start and end dates
   - Add search input for name and description
   - Implement filter application and reset functionality

3. Create Schedule Dashboard component:
   - Implement summary cards showing counts by status
   - Add quick access to filtered views (e.g., "Active", "Pending", "Expired")
   - Display upcoming activities from active schedules

### API Integration

1. Implement service for fetching schedules:
   ```typescript
   async function getSchedules(companyId, queryParams) {
     try {
       const queryString = new URLSearchParams(queryParams).toString();
       const response = await api.get(
         `/api/schedule/companies/${companyId}/schedules?${queryString}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching schedules:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching activity types (for filters):
   ```typescript
   async function getActivityTypes(companyId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/activity-types?pageSize=100`
       );
       return response.data.activityTypes;
     } catch (error) {
       console.error('Error fetching activity types:', error);
       throw error;
     }
   }
   ```

3. Implement service for fetching user groups (for filters):
   ```typescript
   async function getUserGroups(companyId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/user-groups?pageSize=100`
       );
       return response.data.userGroups;
     } catch (error) {
       console.error('Error fetching user groups:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement schedule list loading and pagination:
   ```typescript
   function ScheduleList() {
     const [schedules, setSchedules] = useState([]);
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
       async function loadSchedules() {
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
           
           const result = await getSchedules(companyId, queryParams);
           
           setSchedules(result.schedules);
           setTotalCount(result.totalCount);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load schedules');
           console.error(error);
         }
       }
       
       loadSchedules();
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
     
     const handleViewDetails = (scheduleId) => {
       navigate(`/schedules/${scheduleId}`);
     };
     
     // Render the component...
   }
   ```

2. Implement schedule row rendering with status indicators:
   ```typescript
   function ScheduleRow({ schedule, onViewDetails }) {
     const getStatusColor = () => {
       switch (schedule.status) {
         case 'Active':
           return 'success';
         case 'Pending':
           return 'info';
         case 'Expired':
           return 'error';
         case 'Inactive':
           return 'default';
         default:
           return 'default';
       }
     };
     
     return (
       <TableRow>
         <TableCell>{schedule.name}</TableCell>
         <TableCell>{schedule.description}</TableCell>
         <TableCell>{schedule.activityType.name}</TableCell>
         <TableCell>{new Date(schedule.startDate).toLocaleDateString()}</TableCell>
         <TableCell>{schedule.frequency} days</TableCell>
         <TableCell>{new Date(schedule.endDate).toLocaleDateString()}</TableCell>
         <TableCell>
           <Chip label={schedule.status} color={getStatusColor()} />
         </TableCell>
         <TableCell>
           <IconButton onClick={() => onViewDetails(schedule.scheduleId)}>
             <VisibilityIcon />
           </IconButton>
         </TableCell>
       </TableRow>
     );
   }
   ```

3. Implement schedule filters:
   ```typescript
   function ScheduleFilters({ onFilterChange, activityTypes, userGroups, locations }) {
     const [filters, setFilters] = useState({
       search: '',
       activityTypeId: '',
       locationId: '',
       userGroupId: '',
       isActive: '',
       startDateFrom: '',
       startDateTo: '',
       endDateFrom: '',
       endDateTo: ''
     });
     
     const handleFilterChange = (field, value) => {
       const newFilters = {
         ...filters,
         [field]: value
       };
       
       setFilters(newFilters);
     };
     
     const handleDateRangeChange = (field, dates) => {
       if (field === 'startDate') {
         setFilters({
           ...filters,
           startDateFrom: dates[0] ? dates[0].toISOString().split('T')[0] : '',
           startDateTo: dates[1] ? dates[1].toISOString().split('T')[0] : ''
         });
       } else if (field === 'endDate') {
         setFilters({
           ...filters,
           endDateFrom: dates[0] ? dates[0].toISOString().split('T')[0] : '',
           endDateTo: dates[1] ? dates[1].toISOString().split('T')[0] : ''
         });
       }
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
         activityTypeId: '',
         locationId: '',
         userGroupId: '',
         isActive: '',
         startDateFrom: '',
         startDateTo: '',
         endDateFrom: '',
         endDateTo: ''
       });
       
       onFilterChange({});
     };
     
     return (
       <div className="schedule-filters">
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
               <InputLabel>Activity Type</InputLabel>
               <Select
                 value={filters.activityTypeId}
                 onChange={(e) => handleFilterChange('activityTypeId', e.target.value)}
               >
                 <MenuItem value="">All Activity Types</MenuItem>
                 {activityTypes.map(type => (
                   <MenuItem key={type.activityTypeId} value={type.activityTypeId}>
                     {type.name}
                   </MenuItem>
                 ))}
               </Select>
             </FormControl>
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
           
           <Grid item xs={12} md={3}>
             <FormControl fullWidth>
               <InputLabel>Status</InputLabel>
               <Select
                 value={filters.isActive}
                 onChange={(e) => handleFilterChange('isActive', e.target.value)}
               >
                 <MenuItem value="">All Statuses</MenuItem>
                 <MenuItem value="true">Active</MenuItem>
                 <MenuItem value="false">Inactive</MenuItem>
               </Select>
             </FormControl>
           </Grid>
           
           <Grid item xs={12} md={3}>
             <DateRangePicker
               startText="Start Date From"
               endText="Start Date To"
               value={[
                 filters.startDateFrom ? new Date(filters.startDateFrom) : null,
                 filters.startDateTo ? new Date(filters.startDateTo) : null
               ]}
               onChange={(dates) => handleDateRangeChange('startDate', dates)}
             />
           </Grid>
           
           <Grid item xs={12} md={3}>
             <DateRangePicker
               startText="End Date From"
               endText="End Date To"
               value={[
                 filters.endDateFrom ? new Date(filters.endDateFrom) : null,
                 filters.endDateTo ? new Date(filters.endDateTo) : null
               ]}
               onChange={(dates) => handleDateRangeChange('endDate', dates)}
             />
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

4. Implement schedule dashboard:
   ```typescript
   function ScheduleDashboard({ schedules }) {
     // Count schedules by status
     const statusCounts = schedules.reduce((counts, schedule) => {
       counts[schedule.status] = (counts[schedule.status] || 0) + 1;
       return counts;
     }, {});
     
     // Get upcoming activities
     const upcomingActivities = schedules
       .filter(schedule => schedule.status === 'Active' && schedule.nextActivityDate)
       .sort((a, b) => new Date(a.nextActivityDate) - new Date(b.nextActivityDate))
       .slice(0, 5);
     
     return (
       <div className="schedule-dashboard">
         <Grid container spacing={2}>
           <Grid item xs={12} md={3}>
             <Card>
               <CardContent>
                 <Typography variant="h6">Active Schedules</Typography>
                 <Typography variant="h3">{statusCounts['Active'] || 0}</Typography>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12} md={3}>
             <Card>
               <CardContent>
                 <Typography variant="h6">Pending Schedules</Typography>
                 <Typography variant="h3">{statusCounts['Pending'] || 0}</Typography>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12} md={3}>
             <Card>
               <CardContent>
                 <Typography variant="h6">Expired Schedules</Typography>
                 <Typography variant="h3">{statusCounts['Expired'] || 0}</Typography>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12} md={3}>
             <Card>
               <CardContent>
                 <Typography variant="h6">Inactive Schedules</Typography>
                 <Typography variant="h3">{statusCounts['Inactive'] || 0}</Typography>
               </CardContent>
             </Card>
           </Grid>
         </Grid>
         
         <Card sx={{ mt: 2 }}>
           <CardContent>
             <Typography variant="h6">Upcoming Activities</Typography>
             {upcomingActivities.length > 0 ? (
               <List>
                 {upcomingActivities.map(schedule => (
                   <ListItem 
                     key={schedule.scheduleId}
                     button
                     onClick={() => navigate(`/schedules/${schedule.scheduleId}`)}
                   >
                     <ListItemText
                       primary={schedule.name}
                       secondary={`Due: ${new Date(schedule.nextActivityDate).toLocaleDateString()}`}
                     />
                     <ListItemSecondaryAction>
                       <IconButton edge="end" onClick={() => navigate(`/schedules/${schedule.scheduleId}`)}>
                         <ChevronRightIcon />
                       </IconButton>
                     </ListItemSecondaryAction>
                   </ListItem>
                 ))}
               </List>
             ) : (
               <Typography color="textSecondary">No upcoming activities</Typography>
             )}
           </CardContent>
         </Card>
       </div>
     );
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Schedule creation functionality must be implemented (US-SCH-DC-01)
- Activity Type management must be in place
- User Group management must be in place
- Asset and Location management must be in place
- User authentication and authorization system must be in place

### Cross-team Dependencies
- UI/UX team must provide design mockups for the schedule list and dashboard
- Database team must ensure proper indexing for efficient schedule queries
- Integration with activity management system to show upcoming activities