# US-SCH-AM-05: View Activity Details - Task Breakdown

## User Story
**As a** user,  
**I want to** view detailed information about an activity,  
**So that** I can understand what needs to be done.

## Acceptance Criteria
- Given I am logged in as a user
- When I select an activity from the activity list
- Then I should see detailed information for the activity including:
  - Task ID
  - Schedule details (Name, Description, Activity Type)
  - Assignment Details (Assigned User Group, Assigned To)
  - Task Details (Due Date, Start Date if started, Status)
  - Cost section with fields from the associated cost template
  - Checklist section with items from the associated checklist template
  - Action buttons appropriate to the current status (Start, Pause, Resume, Close)
- And the view should adapt based on the activity's current status, showing only relevant action buttons
- And I should be able to see any files attached to the schedule

## Backend Tasks

### API Endpoints

1. Create an API endpoint to retrieve detailed activity information:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/activities/{activity_id}`
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "taskId": "string",
       "schedule": {
         "scheduleId": "uuid",
         "name": "string",
         "description": "string"
       },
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
       "assignedTo": {
         "userId": "uuid",
         "name": "string",
         "email": "string"
       },
       "dueDate": "date",
       "startTime": "datetime",
       "pauseTime": "datetime",
       "resumeTime": "datetime",
       "completionTime": "datetime",
       "status": "string",
       "timeTaken": "integer (seconds)",
       "totalPausedDuration": "integer (seconds)",
       "slaStatus": "string (OnTrack, AtRisk, Breached)",
       "costTemplate": {
         "costTemplateId": "uuid",
         "name": "string",
         "items": [
           {
             "costTemplateItemId": "uuid",
             "label": "string",
             "isMandatory": "boolean",
             "value": "number"
           }
         ]
       },
       "checklistTemplate": {
         "checklistTemplateId": "uuid",
         "name": "string",
         "items": [
           {
             "checklistTemplateItemId": "uuid",
             "question": "string",
             "isCompleted": "boolean"
           }
         ]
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
       "statusHistory": [
         {
           "status": "string",
           "changedAt": "datetime",
           "changedBy": {
             "userId": "uuid",
             "name": "string"
           },
           "comments": "string"
         }
       ]
     }
     ```

2. Create an API endpoint to check if a user has access to an activity:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/activities/{activity_id}/access`
   - **Response Schema**:
     ```json
     {
       "hasAccess": "boolean",
       "canStart": "boolean",
       "canPause": "boolean",
       "canResume": "boolean",
       "canComplete": "boolean"
     }
     ```

### Business Logic

1. Implement activity details retrieval service:
   ```python
   def get_activity_details(company_id, activity_id, current_user):
       # Check if activity exists and belongs to the company
       activity = db.get_one('Activity', {
           'activityId': activity_id,
           'companyId': company_id
       })
       
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Check if user has access to the activity
       user_in_group = db.exists('UserGroupMember', {
           'userGroupId': activity['userGroupId'],
           'userId': current_user.id
       })
       
       if not user_in_group and not current_user.is_admin:
           raise ValidationError("You do not have access to this activity")
       
       # Get schedule details
       schedule = db.get_one('Schedule', {
           'scheduleId': activity['scheduleId']
       })
       
       # Get activity type details
       activity_type = db.get_one('ActivityType', {
           'activityTypeId': activity['activityTypeId']
       })
       
       # Get asset details
       asset = db.get_one('Asset', {
           'assetId': activity['assetId']
       })
       
       # Get location details
       location = db.get_one('Location', {
           'locationId': asset['locationId']
       }) if asset else None
       
       # Get user group details
       user_group = db.get_one('UserGroup', {
           'userGroupId': activity['userGroupId']
       })
       
       # Get assigned user details
       assigned_user = None
       if activity['assignedToUserId']:
           assigned_user = db.get_one('User', {
               'userId': activity['assignedToUserId']
           })
       
       # Get cost template details
       cost_template = None
       cost_items = []
       if activity['costTemplateId']:
           cost_template = db.get_one('CostTemplate', {
               'costTemplateId': activity['costTemplateId']
           })
           
           if cost_template:
               # Get cost template items
               cost_items_query = """
               SELECT cti.costTemplateItemId, cti.label, cti.isMandatory,
                      acv.value
               FROM CostTemplateItem cti
               LEFT JOIN ActivityCostValue acv ON cti.costTemplateItemId = acv.costTemplateItemId
                                              AND acv.activityId = %s
               WHERE cti.costTemplateId = %s
               ORDER BY cti.displayOrder
               """
               
               cost_items = db.execute_query(cost_items_query, [activity_id, activity['costTemplateId']])
       
       # Get checklist template details
       checklist_template = None
       checklist_items = []
       if activity['checklistTemplateId']:
           checklist_template = db.get_one('ChecklistTemplate', {
               'checklistTemplateId': activity['checklistTemplateId']
           })
           
           if checklist_template:
               # Get checklist template items
               checklist_items_query = """
               SELECT cti.checklistTemplateItemId, cti.question,
                      aci.isCompleted
               FROM ChecklistTemplateItem cti
               LEFT JOIN ActivityChecklistItem aci ON cti.checklistTemplateItemId = aci.checklistTemplateItemId
                                                  AND aci.activityId = %s
               WHERE cti.checklistTemplateId = %s
               ORDER BY cti.displayOrder
               """
               
               checklist_items = db.execute_query(checklist_items_query, [activity_id, activity['checklistTemplateId']])
       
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
       
       attached_files = db.execute_query(files_query, [activity['scheduleId']])
       
       # Get status history
       status_history_query = """
       SELECT ash.status, ash.changedAt, ash.comments,
              ash.changedByUserId, u.name as changedByName
       FROM ActivityStatusHistory ash
       LEFT JOIN User u ON ash.changedByUserId = u.userId
       WHERE ash.activityId = %s
       ORDER BY ash.changedAt DESC
       """
       
       status_history = db.execute_query(status_history_query, [activity_id])
       
       # Calculate SLA status
       sla_status = calculate_sla_status(activity['dueDate'])
       
       # Calculate time taken
       time_taken = calculate_active_duration(activity)
       
       # Format the result
       result = {
           'activityId': activity['activityId'],
           'taskId': activity['taskId'],
           'schedule': {
               'scheduleId': schedule['scheduleId'],
               'name': schedule['name'],
               'description': schedule['description']
           },
           'activityType': {
               'activityTypeId': activity_type['activityTypeId'],
               'name': activity_type['name'],
               'requiresPayment': activity_type['requiresPayment'],
               'requiresChecklist': activity_type['requiresChecklist'],
               'requiresFileUpload': activity_type['requiresFileUpload']
           },
           'asset': {
               'assetId': asset['assetId'],
               'name': asset['name'],
               'location': {
                   'locationId': location['locationId'],
                   'name': location['name']
               } if location else None
           } if asset else None,
           'userGroup': {
               'userGroupId': user_group['userGroupId'],
               'name': user_group['name']
           } if user_group else None,
           'dueDate': activity['dueDate'],
           'startTime': activity['startTime'],
           'pauseTime': activity['pauseTime'],
           'resumeTime': activity['resumeTime'],
           'completionTime': activity['completionTime'],
           'status': activity['status'],
           'timeTaken': time_taken,
           'totalPausedDuration': activity['totalPausedDuration'],
           'slaStatus': sla_status,
           'statusHistory': [
               {
                   'status': history['status'],
                   'changedAt': history['changedAt'],
                   'changedBy': {
                       'userId': history['changedByUserId'],
                       'name': history['changedByName']
                   } if history['changedByUserId'] else None,
                   'comments': history['comments']
               }
               for history in status_history
           ]
       }
       
       if assigned_user:
           result['assignedTo'] = {
               'userId': assigned_user['userId'],
               'name': assigned_user['name'],
               'email': assigned_user['email']
           }
       
       if cost_template:
           result['costTemplate'] = {
               'costTemplateId': cost_template['costTemplateId'],
               'name': cost_template['name'],
               'items': [
                   {
                       'costTemplateItemId': item['costTemplateItemId'],
                       'label': item['label'],
                       'isMandatory': item['isMandatory'],
                       'value': item['value']
                   }
                   for item in cost_items
               ]
           }
       
       if checklist_template:
           result['checklistTemplate'] = {
               'checklistTemplateId': checklist_template['checklistTemplateId'],
               'name': checklist_template['name'],
               'items': [
                   {
                       'checklistTemplateItemId': item['checklistTemplateItemId'],
                       'question': item['question'],
                       'isCompleted': item['isCompleted']
                   }
                   for item in checklist_items
               ]
           }
       
       if attached_files:
           result['attachedFiles'] = [
               {
                   'fileId': file['fileId'],
                   'fileName': file['fileName'],
                   'fileSize': file['fileSize'],
                   'uploadedBy': {
                       'userId': file['uploadedByUserId'],
                       'name': file['uploadedByName']
                   },
                   'uploadedAt': file['uploadedAt'],
                   'downloadUrl': f"/api/files/{file['fileId']}/download"
               }
               for file in attached_files
           ]
       
       return result
   ```

2. Implement access check service:
   ```python
   def check_activity_access(company_id, activity_id, current_user):
       # Check if activity exists and belongs to the company
       activity = db.get_one('Activity', {
           'activityId': activity_id,
           'companyId': company_id
       })
       
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Check if user has access to the activity
       user_in_group = db.exists('UserGroupMember', {
           'userGroupId': activity['userGroupId'],
           'userId': current_user.id
       })
       
       has_access = user_in_group or current_user.is_admin
       
       if not has_access:
           return {
               'hasAccess': False,
               'canStart': False,
               'canPause': False,
               'canResume': False,
               'canComplete': False
           }
       
       # Check action permissions
       can_start = (
           activity['status'] == 'Pending' and
           user_in_group
       )
       
       can_pause = (
           activity['status'] == 'Started' and
           activity['assignedToUserId'] == current_user.id
       )
       
       can_resume = (
           activity['status'] == 'Paused' and
           user_in_group
       )
       
       can_complete = (
           activity['status'] == 'Started' and
           activity['assignedToUserId'] == current_user.id
       )
       
       return {
           'hasAccess': True,
           'canStart': can_start,
           'canPause': can_pause,
           'canResume': can_resume,
           'canComplete': can_complete
       }
   ```

## Frontend Tasks

### UI Components

1. Create Activity Detail Page component:
   - Implement a detailed view with sections for all activity information
   - Create header with activity ID, name, and status
   - Add action buttons based on activity status and user permissions
   - Implement tabs for different sections (Details, Cost, Checklist, Files, History)

2. Create Activity Details Section component:
   - Display schedule, asset, and assignment information
   - Show due date and time information
   - Add status indicators with appropriate colors
   - Display SLA status and time tracking information

3. Create Cost Template Section component:
   - Display cost template items in a form layout
   - Show mandatory indicators for required fields
   - Implement read-only view for completed activities
   - Add editable fields for activities in progress

4. Create Checklist Section component:
   - Display checklist items with checkboxes
   - Implement read-only view for completed activities
   - Add interactive checkboxes for activities in progress

5. Create Files Section component:
   - Display list of attached files with download links
   - Show file metadata (size, uploaded by, upload date)
   - Implement file preview for common file types

6. Create Activity History Section component:
   - Implement timeline view of status changes
   - Show who made each change and when
   - Display comments for each status change

### API Integration

1. Implement service for fetching activity details:
   ```typescript
   async function getActivityDetails(companyId, activityId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/activities/${activityId}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching activity details:', error);
       throw error;
     }
   }
   ```

2. Implement service for checking activity access:
   ```typescript
   async function checkActivityAccess(companyId, activityId) {
     try {
       const response = await api.get(
         `/api/schedule/companies/${companyId}/activities/${activityId}/access`
       );
       return response.data;
     } catch (error) {
       console.error('Error checking activity access:', error);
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

1. Implement activity details loading:
   ```typescript
   function ActivityDetailPage() {
     const { activityId } = useParams();
     const [activity, setActivity] = useState(null);
     const [access, setAccess] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     const [activeTab, setActiveTab] = useState('details');
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       async function loadActivityDetails() {
         try {
           setLoading(true);
           setError(null);
           
           // Load activity details and access permissions in parallel
           const [activityData, accessData] = await Promise.all([
             getActivityDetails(companyId, activityId),
             checkActivityAccess(companyId, activityId)
           ]);
           
           setActivity(activityData);
           setAccess(accessData);
           setLoading(false);
         } catch (error) {
           setLoading(false);
           setError('Failed to load activity details');
           console.error(error);
         }
       }
       
       loadActivityDetails();
     }, [companyId, activityId]);
     
     const handleTabChange = (event, newValue) => {
       setActiveTab(newValue);
     };
     
     if (loading) {
       return <LoadingSpinner />;
     }
     
     if (error) {
       return <ErrorMessage message={error} />;
     }
     
     if (!activity) {
       return <NotFoundMessage message="Activity not found" />;
     }
     
     if (!access?.hasAccess) {
       return <AccessDeniedMessage message="You do not have access to this activity" />;
     }
     
     return (
       <div className="activity-detail-page">
         <ActivityHeader 
           activity={activity} 
           access={access}
           onActionClick={handleActionClick}
         />
         
         <Tabs value={activeTab} onChange={handleTabChange}>
           <Tab value="details" label="Details" />
           {activity.costTemplate && <Tab value="cost" label="Cost" />}
           {activity.checklistTemplate && <Tab value="checklist" label="Checklist" />}
           {activity.attachedFiles?.length > 0 && <Tab value="files" label="Files" />}
           <Tab value="history" label="History" />
         </Tabs>
         
         <div className="tab-content">
           {activeTab === 'details' && (
             <ActivityDetailsSection activity={activity} />
           )}
           
           {activeTab === 'cost' && activity.costTemplate && (
             <CostTemplateSection 
               costTemplate={activity.costTemplate}
               readOnly={activity.status === 'Completed'}
               onValueChange={handleCostValueChange}
             />
           )}
           
           {activeTab === 'checklist' && activity.checklistTemplate && (
             <ChecklistSection 
               checklist={activity.checklistTemplate}
               readOnly={activity.status === 'Completed'}
               onItemToggle={handleChecklistItemToggle}
             />
           )}
           
           {activeTab === 'files' && activity.attachedFiles && (
             <FilesSection files={activity.attachedFiles} />
           )}
           
           {activeTab === 'history' && (
             <ActivityHistorySection history={activity.statusHistory} />
           )}
         </div>
       </div>
     );
   }
   ```

2. Implement activity header with action buttons:
   ```typescript
   function ActivityHeader({ activity, access, onActionClick }) {
     const getStatusColor = () => {
       switch (activity.status) {
         case 'Pending':
           return 'info';
         case 'Started':
           return 'primary';
         case 'Paused':
           return 'warning';
         case 'Completed':
           return 'success';
         default:
           return 'default';
       }
     };
     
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
     
     return (
       <div className="activity-header">
         <div className="activity-title">
           <Typography variant="h4">
             {activity.taskId}: {activity.schedule.name}
           </Typography>
           <div className="activity-status">
             <Chip label={activity.status} color={getStatusColor()} />
             <Chip label={activity.slaStatus} color={getSlaStatusColor()} />
           </div>
         </div>
         
         <div className="activity-actions">
           {access.canStart && (
             <Button 
               variant="contained" 
               color="primary" 
               onClick={() => onActionClick('start')}
             >
               Start Activity
             </Button>
           )}
           
           {access.canPause && (
             <Button 
               variant="contained" 
               color="warning" 
               onClick={() => onActionClick('pause')}
             >
               Pause Activity
             </Button>
           )}
           
           {access.canResume && (
             <Button 
               variant="contained" 
               color="primary" 
               onClick={() => onActionClick('resume')}
             >
               Resume Activity
             </Button>
           )}
           
           {access.canComplete && (
             <Button 
               variant="contained" 
               color="success" 
               onClick={() => onActionClick('complete')}
             >
               Complete Activity
             </Button>
           )}
         </div>
       </div>
     );
   }
   ```

3. Implement activity details section:
   ```typescript
   function ActivityDetailsSection({ activity }) {
     const formatDateTime = (dateTime) => {
       if (!dateTime) return '-';
       return new Date(dateTime).toLocaleString();
     };
     
     const formatDuration = (seconds) => {
       if (!seconds) return '0:00:00';
       
       const hours = Math.floor(seconds / 3600);
       const minutes = Math.floor((seconds % 3600) / 60);
       const secs = seconds % 60;
       
       return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
     };
     
     return (
       <div className="activity-details-section">
         <Grid container spacing={3}>
           <Grid item xs={12} md={6}>
             <Card>
               <CardHeader title="Schedule Information" />
               <CardContent>
                 <List>
                   <ListItem>
                     <ListItemText 
                       primary="Schedule Name" 
                       secondary={activity.schedule.name} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Description" 
                       secondary={activity.schedule.description} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Activity Type" 
                       secondary={activity.activityType.name} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Asset" 
                       secondary={activity.asset ? activity.asset.name : '-'} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Location" 
                       secondary={activity.asset?.location ? activity.asset.location.name : '-'} 
                     />
                   </ListItem>
                 </List>
               </CardContent>
             </Card>
           </Grid>
           
           <Grid item xs={12} md={6}>
             <Card>
               <CardHeader title="Activity Information" />
               <CardContent>
                 <List>
                   <ListItem>
                     <ListItemText 
                       primary="Assigned Group" 
                       secondary={activity.userGroup ? activity.userGroup.name : '-'} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Assigned To" 
                       secondary={activity.assignedTo ? activity.assignedTo.name : '-'} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Due Date" 
                       secondary={new Date(activity.dueDate).toLocaleDateString()} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Start Time" 
                       secondary={formatDateTime(activity.startTime)} 
                     />
                   </ListItem>
                   <ListItem>
                     <ListItemText 
                       primary="Time Taken" 
                       secondary={formatDuration(activity.timeTaken)} 
                     />
                   </ListItem>
                 </List>
               </CardContent>
             </Card>
           </Grid>
         </Grid>
       </div>
     );
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Activity lifecycle management functionality must be implemented (US-SCH-AM-07/08/09/10)
- Cost Template creation functionality must be implemented (US-SCH-TM-01)
- Checklist Template creation functionality must be implemented (US-SCH-TM-05)
- User authentication and authorization system must be in place
- File storage system must be in place for attached files

### Cross-team Dependencies
- UI/UX team must provide design mockups for the activity detail view
- Database team must ensure proper indexing for efficient activity queries
- Integration with file storage system for downloading attached files