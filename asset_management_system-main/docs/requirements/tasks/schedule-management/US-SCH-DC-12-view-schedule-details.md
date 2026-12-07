# US-SCH-DC-12: View Schedule Details - Task Breakdown

## User Story
**As a** user,  
**I want to** view detailed information for a specific schedule,  
**So that** I can understand its configuration.

## Acceptance Criteria
- Given I am logged in as a user with schedule viewing permissions
- When I select a schedule from the list
- Then I should see all details of the schedule including:
  - Basic information (name, description, activity type, asset, location)
  - Timing settings (start date, frequency, end date, active status)
  - Assignment settings (user group)
  - Execution and reminder settings
  - Template associations (cost template, checklist template)
  - File attachments
- And I should be able to navigate back to the schedule list

## Backend Tasks

### API Endpoints

1. Create an API endpoint to retrieve detailed schedule information:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/schedules/{schedule_id}`
   - **Response Schema**:
     ```json
     {
       "scheduleId": "uuid",
       "name": "string",
       "description": "string",
       "activityType": {
         "activityTypeId": "uuid",
         "name": "string",
         "requiresPayment": "boolean",
         "requiresChecklist": "boolean",
         "requiresFileUpload": "boolean"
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
       "executionBeforeDays": "integer",
       "reminderBeforeDays": "integer",
       "costTemplate": {
         "costTemplateId": "uuid",
         "name": "string"
       },
       "checklistTemplate": {
         "checklistTemplateId": "uuid",
         "name": "string"
       },
       "attachedFiles": [
         {
           "fileId": "uuid",
           "fileName": "string",
           "fileSize": "integer",
           "uploadedBy": {
             "userId": "uuid",
             "name": "string"
           },
           "uploadedAt": "datetime",
           "downloadUrl": "string"
         }
       ],
       "activityCount": {
         "total": "integer",
         "pending": "integer",
         "inProgress": "integer",
         "completed": "integer"
       },
       "nextActivityDate": "date",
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

2. Create an API endpoint to retrieve activities for a schedule:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/schedules/{schedule_id}/activities`
   - **Query Parameters**:
     ```
     status (optional): Filter by activity status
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
           "status": "string",
           "dueDate": "date",
           "assignedTo": {
             "userId": "uuid",
             "name": "string"
           },
           "startTime": "datetime",
           "completionTime": "datetime",
           "slaStatus": "string"
         }
       ]
     }
     ```

### Business Logic

1. Implement schedule detail retrieval service:
   ```python
   def get_schedule_by_id(company_id, schedule_id):
       # Get schedule details
       schedule_query = """
       SELECT s.scheduleId, s.name, s.description, 
              s.activityTypeId, at.name as activityTypeName, 
              at.requiresPayment, at.requiresChecklist, at.requiresFileUpload,
              s.assetId, a.name as assetName, a.locationId, l.name as locationName,
              s.userGroupId, ug.name as userGroupName,
              s.startDate, s.frequency, s.endDate, s.isActive,
              s.executionBeforeDays, s.reminderBeforeDays,
              s.costTemplateId, ct.name as costTemplateName,
              s.checklistTemplateId, clt.name as checklistTemplateName,
              s.createdAt, s.createdBy as createdByUserId, cu.name as createdByName,
              s.updatedAt, s.updatedBy as updatedByUserId, uu.name as updatedByName
       FROM Schedule s
       JOIN ActivityType at ON s.activityTypeId = at.activityTypeId
       JOIN Asset a ON s.assetId = a.assetId
       JOIN Location l ON a.locationId = l.locationId
       LEFT JOIN UserGroup ug ON s.userGroupId = ug.userGroupId
       LEFT JOIN CostTemplate ct ON s.costTemplateId = ct.costTemplateId
       LEFT JOIN ChecklistTemplate clt ON s.checklistTemplateId = clt.checklistTemplateId
       LEFT JOIN User cu ON s.createdBy = cu.userId
       LEFT JOIN User uu ON s.updatedBy = uu.userId
       WHERE s.scheduleId = %s AND s.companyId = %s
       """
       
       schedules = db.execute_query(schedule_query, [schedule_id, company_id])
       
       if not schedules:
           raise NotFoundError("Schedule not found")
       
       schedule = schedules[0]
       
       # Get attached files
       files_query = """
       SELECT f.fileId, f.fileName, f.fileSize,
              f.uploadedBy as uploadedByUserId, u.name as uploadedByName,
              f.uploadedAt
       FROM File f
       JOIN User u ON f.uploadedBy = u.userId
       WHERE f.entityId = %s
       ORDER BY f.uploadedAt DESC
       """
       
       attached_files = db.execute_query(files_query, [schedule_id])
       
       # Get activity counts
       activity_counts_query = """
       SELECT 
           COUNT(*) as total,
           SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) as pending,
           SUM(CASE WHEN status IN ('Started', 'Paused') THEN 1 ELSE 0 END) as inProgress,
           SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) as completed
       FROM Activity
       WHERE scheduleId = %s
       """
       
       activity_counts_result = db.execute_query(activity_counts_query, [schedule_id])
       activity_counts = activity_counts_result[0] if activity_counts_result else {
           'total': 0,
           'pending': 0,
           'inProgress': 0,
           'completed': 0
       }
       
       # Get next activity date
       next_activity_query = """
       SELECT MIN(dueDate) as nextActivityDate
       FROM Activity
       WHERE scheduleId = %s AND status = 'Pending'
       """
       
       next_activity_result = db.execute_query(next_activity_query, [schedule_id])
       next_activity_date = next_activity_result[0]['nextActivityDate'] if next_activity_result and next_activity_result[0]['nextActivityDate'] else None
       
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
       
       # Format the result
       result = {
           'scheduleId': schedule['scheduleId'],
           'name': schedule['name'],
           'description': schedule['description'],
           'activityType': {
               'activityTypeId': schedule['activityTypeId'],
               'name': schedule['activityTypeName'],
               'requiresPayment': schedule['requiresPayment'],
               'requiresChecklist': schedule['requiresChecklist'],
               'requiresFileUpload': schedule['requiresFileUpload']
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
           'executionBeforeDays': schedule['executionBeforeDays'],
           'reminderBeforeDays': schedule['reminderBeforeDays'],
           'activityCount': activity_counts,
           'nextActivityDate': next_activity_date,
           'createdAt': schedule['createdAt'],
           'updatedAt': schedule['updatedAt']
       }
       
       if schedule['userGroupId']:
           result['userGroup'] = {
               'userGroupId': schedule['userGroupId'],
               'name': schedule['userGroupName']
           }
       
       if schedule['costTemplateId']:
           result['costTemplate'] = {
               'costTemplateId': schedule['costTemplateId'],
               'name': schedule['costTemplateName']
           }
       
       if schedule['checklistTemplateId']:
           result['checklistTemplate'] = {
               'checklistTemplateId': schedule['checklistTemplateId'],
               'name': schedule['checklistTemplateName']
           }
       
       if schedule['createdByUserId']:
           result['createdBy'] = {
               'userId': schedule['createdByUserId'],
               'name': schedule['createdByName']
           }
       
       if schedule['updatedByUserId']:
           result['updatedBy'] = {
               'userId': schedule['updatedByUserId'],
               'name': schedule['updatedByName']
           }
       
       if attached_files:
           result['attachedFiles'] = []
           for file in attached_files:
               result['attachedFiles'].append({
                   'fileId': file['fileId'],
                   'fileName': file['fileName'],
                   'fileSize': file['fileSize'],
                   'uploadedBy': {
                       'userId': file['uploadedByUserId'],
                       'name': file['uploadedByName']
                   },
                   'uploadedAt': file['uploadedAt'],
                   'downloadUrl': f"/api/files/{file['fileId']}/download"
               })
       
       return result
   ```

2. Implement schedule activities retrieval service:
   ```python
   def get_schedule_activities(company_id, schedule_id, query_params):
       # Build query conditions
       conditions = ["scheduleId = %s"]
       params = [schedule_id]
       
       # Filter by status
       if query_params.get('status'):
           conditions.append("status = %s")
           params.append(query_params['status'])
       
       # Build the query
       conditions_str = ' AND '.join(conditions)
       
       # Count query
       count_query = f"""
       SELECT COUNT(*) as total
       FROM Activity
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
       
       valid_sort_fields = ['taskId', 'dueDate', 'status', 'startTime', 'completionTime']
       if sort_by not in valid_sort_fields:
           sort_by = 'dueDate'
       
       if sort_order.lower() not in ['asc', 'desc']:
           sort_order = 'asc'
       
       # Main query
       activities_query = f"""
       SELECT a.activityId, a.taskId, a.status, a.dueDate,
              a.assignedToUserId, u.name as assignedToName,
              a.startTime, a.completionTime,
              CASE
                WHEN a.dueDate < CURDATE() THEN 'Breached'
                WHEN a.dueDate = CURDATE() THEN 'AtRisk'
                ELSE 'OnTrack'
              END as slaStatus
       FROM Activity a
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
               'status': activity['status'],
               'dueDate': activity['dueDate'],
               'startTime': activity['startTime'],
               'completionTime': activity['completionTime'],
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

## Frontend Tasks

### UI Components

1. Create Schedule Detail component:
   - Implement a detailed view with sections for all schedule information
   - Create header with schedule name, status, and action buttons
   - Implement tabs for different sections (Details, Activities, Files)
   - Add breadcrumb navigation to return to schedule list

2. Create Schedule Details Section component:
   - Display basic information (name, description, activity type, asset, location)
   - Show timing settings (start date, frequency, end date, active status)
   - Display assignment settings (user group)
   - Show execution and reminder settings
   - Display template associations (cost template, checklist template)

3. Create Schedule Activities Section component:
   - Implement a data table with columns for all activity fields
   - Add sorting functionality for each column
   - Implement pagination controls
   - Add status indicators with appropriate colors
   - Add action buttons for viewing activity details

4. Create Schedule Files Section component:
   - Display list of attached files with download links
   - Show file metadata (size, uploaded by, upload date)
   - Implement file preview for common file types

### API Integration

1. Implement service for fetching schedule details:
   ```typescript
   async function getScheduleById(companyId, scheduleId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching schedule details:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching schedule activities:
   ```typescript
   async function getScheduleActivities(companyId, scheduleId, queryParams) {
     try {
       const queryString = new URLSearchParams(queryParams).toString();
       const response = await api.get(
         `/api/schedule/companies/${companyId}/schedules/${scheduleId}/activities?${queryString}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching schedule activities:', error);
       throw error;
     }
   }
   ```

3. Implement service for downloading attached files:
   ```typescript
   function getFileDownloadUrl(fileId) {
     return `/api/files/${fileId}/download`;
   }
   ```

### User Flows

1. Implement schedule details loading:
   ```typescript
   function ScheduleDetail() {
     const { scheduleId } = useParams();
     const [schedule, setSchedule] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     const [activeTab, setActiveTab] = useState('details');
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadScheduleDetails() {
         try {
           setLoading(true);
           setError(null);
           
           const result = await getScheduleById(companyId, scheduleId);
           
           setSchedule(result);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load schedule details');
           console.error(error);
         }
       }
       
       loadScheduleDetails();
     }, [companyId, scheduleId]);
     
     const handleTabChange = (event, newValue) => {
       setActiveTab(newValue);
     };
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     if (error) {
       return <ErrorMessage message={error} />;
     }
     
     if (!schedule) {
       return <NotFoundMessage message="Schedule not found" />;
     }
     
     return (
       <div className="schedule-detail">
         <Breadcrumbs aria-label="breadcrumb">
           <Link color="inherit" to="/schedules">
             Schedules
           </Link>
           <Typography color="textPrimary">{schedule.name}</Typography>
         </Breadcrumbs>
         
         <div className="schedule-header">
           <div className="schedule-title">
             <Typography variant="h4">{schedule.name}</Typography>
             <Chip label={schedule.status} color={getStatusColor(schedule.status)} />
           </div>
           
           <div className="schedule-actions">
             {hasEditPermission && (
               <Button 
                 variant="contained" 
                 color="primary" 
                 onClick={() => navigate(`/schedules/${scheduleId}/edit`)}
               >
                 Edit
               </Button>
             )}
             {hasDeletePermission && (
               <Button 
                 variant="contained" 
                 color="error" 
                 onClick={handleDeleteClick}
                 disabled={schedule.activityCount.total > 0}
               >
                 Delete
               </Button>
             )}
           </div>
         </div>
         
         <Tabs value={activeTab} onChange={handleTabChange}>
           <Tab value="details" label="Details" />
           <Tab value="activities" label="Activities" />
           {schedule.attachedFiles?.length > 0 && <Tab value="files" label="Files" />}
         </Tabs>
         
         <div className="tab-content">
           {activeTab === 'details' && (
             <ScheduleDetailsSection schedule={schedule} />
           )}
           
           {activeTab === 'activities' && (
             <ScheduleActivitiesSection scheduleId={scheduleId} />
           )}
           
           {activeTab === 'files' && schedule.attachedFiles && (
             <ScheduleFilesSection files={schedule.attachedFiles} />
           )}
         </div>
       </div>
     );
   }
   ```

2. Implement schedule details section:
   ```typescript
   function ScheduleDetailsSection({ schedule }) {
     const getStatusColor = (status) => {
       switch (status) {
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
       <div className="schedule-details-section">
         <Grid container spacing={3}>
           <Grid item xs={12} md={6}>
             <Card>
               <CardHeader title="Basic Information" />
               <CardContent>
                 <List>
                   <ListItem>
                     <ListItemText 
                       primary="Description" 
                       secondary={schedule.description || 'No description'} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Activity Type" 
                       secondary={schedule.activityType.name} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Asset" 
                       secondary={schedule.asset.name} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Location" 
                       secondary={schedule.asset.location.name} 
                     />
                   </ListItem>
                 </List>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12} md={6}>
             <Card>
               <CardHeader title="Timing Settings" />
               <CardContent>
                 <List>
                   <ListItem>
                     <ListItemText 
                       primary="Start Date" 
                       secondary={new Date(schedule.startDate).toLocaleDateString()} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Frequency" 
                       secondary={`${schedule.frequency} days`} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="End Date" 
                       secondary={new Date(schedule.endDate).toLocaleDateString()} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Status" 
                       secondary={
                         <Chip 
                           label={schedule.status} 
                           color={getStatusColor(schedule.status)} 
                           size="small" 
                         />
                       } 
                     />
                   </ListItem>
                 </List>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12} md={6}>
             <Card>
               <CardHeader title="Assignment Settings" />
               <CardContent>
                 <List>
                   <ListItem>
                     <ListItemText 
                       primary="User Group" 
                       secondary={schedule.userGroup ? schedule.userGroup.name : 'Not assigned'} 
                     />
                   </ListItem>
                 </List>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12} md={6}>
             <Card>
               <CardHeader title="Execution Settings" />
               <CardContent>
                 <List>
                   <ListItem>
                     <ListItemText 
                       primary="Execution Before" 
                       secondary={`${schedule.executionBeforeDays} days`} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Reminder Before" 
                       secondary={`${schedule.reminderBeforeDays} days`} 
                     />
                   </ListItem>
                 </List>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12} md={6}>
             <Card>
               <CardHeader title="Template Associations" />
               <CardContent>
                 <List>
                   <ListItem>
                     <ListItemText 
                       primary="Cost Template" 
                       secondary={schedule.costTemplate ? schedule.costTemplate.name : 'None'} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Checklist Template" 
                       secondary={schedule.checklistTemplate ? schedule.checklistTemplate.name : 'None'} 
                     />
                   </ListItem>
                 </List>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12} md={6}>
             <Card>
               <CardHeader title="Activity Statistics" />
               <CardContent>
                 <List>
                   <ListItem>
                     <ListItemText 
                       primary="Total Activities" 
                       secondary={schedule.activityCount.total} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Pending Activities" 
                       secondary={schedule.activityCount.pending} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="In Progress Activities" 
                       secondary={schedule.activityCount.inProgress} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Completed Activities" 
                       secondary={schedule.activityCount.completed} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Next Activity Due" 
                       secondary={schedule.nextActivityDate ? new Date(schedule.nextActivityDate).toLocaleDateString() : 'None'} 
                     />
                   </ListItem>
                 </List>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12}>
             <Card>
               <CardHeader title="Audit Information" />
               <CardContent>
                 <Grid container spacing={2}>
                   <Grid item xs={12} md={6}>
                     <Typography variant="subtitle1">Created By</Typography>
                     <Typography>
                       {schedule.createdBy ? schedule.createdBy.name : 'System'}
                     </Typography>
                     <Typography variant="caption">
                       {new Date(schedule.createdAt).toLocaleString()}
                     </Typography>
                   </Grid>
                   
                   <Grid item xs={12} md={6}>
                     <Typography variant="subtitle1">Last Updated By</Typography>
                     <Typography>
                       {schedule.updatedBy ? schedule.updatedBy.name : 'System'}
                     </Typography>
                     <Typography variant="caption">
                       {new Date(schedule.updatedAt).toLocaleString()}
                     </Typography>
                   </Grid>
                 </Grid>
               </CardContent>
             </Card>
           </Grid>
         </Grid>
       </div>
     );
   }
   ```

3. Implement schedule activities section:
   ```typescript
   function ScheduleActivitiesSection({ scheduleId }) {
     const [activities, setActivities] = useState([]);
     const [loading, setLoading] = useState(false);
     const [error, setError] = useState(null);
     const [totalCount, setTotalCount] = useState(0);
     const [page, setPage] = useState(1);
     const [pageSize, setPageSize] = useState(10);
     const [sortBy, setSortBy] = useState('dueDate');
     const [sortOrder, setSortOrder] = useState('asc');
     const [statusFilter, setStatusFilter] = useState('');
     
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
             status: statusFilter
           };
           
           const result = await getScheduleActivities(companyId, scheduleId, queryParams);
           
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
     }, [companyId, scheduleId, page, pageSize, sortBy, sortOrder, statusFilter]);
     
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
     
     const handleStatusFilterChange = (event) => {
       setStatusFilter(event.target.value);
       setPage(1); // Reset to first page when changing filter
     };
     
     const handleViewActivity = (activityId) => {
       navigate(`/activities/${activityId}`);
     };
     
     return (
       <div className="schedule-activities-section">
         <div className="activities-filter">
           <FormControl variant="outlined" size="small">
             <InputLabel>Status</InputLabel>
             <Select
               value={statusFilter}
               onChange={handleStatusFilterChange}
               label="Status"
             >
               <MenuItem value="">All Statuses</MenuItem>
               <MenuItem value="Pending">Pending</MenuItem>
               <MenuItem value="Started">Started</MenuItem>
               <MenuItem value="Paused">Paused</MenuItem>
               <MenuItem value="Completed">Completed</MenuItem>
             </Select>
           </FormControl>
         </div>
         
         {loading ? (
           <CircularProgress />
         ) : error ? (
           <Alert severity="error">{error}</Alert>
         ) : activities.length === 0 ? (
           <Typography>No activities found</Typography>
         ) : (
           <>
             <TableContainer component={Paper}>
               <Table>
                 <TableHead>
                   <TableRow>
                     <TableCell>Task ID</TableCell>
                     <TableCell>Status</TableCell>
                     <TableCell>Due Date</TableCell>
                     <TableCell>Assigned To</TableCell>
                     <TableCell>SLA Status</TableCell>
                     <TableCell>Actions</TableCell>
                   </TableRow>
                 </TableHead>
                 <TableBody>
                   {activities.map(activity => (
                     <TableRow key={activity.activityId}>
                       <TableCell>{activity.taskId}</TableCell>
                       <TableCell>
                         <Chip label={activity.status} color={getStatusColor(activity.status)} />
                       </TableCell>
                       <TableCell>{new Date(activity.dueDate).toLocaleDate