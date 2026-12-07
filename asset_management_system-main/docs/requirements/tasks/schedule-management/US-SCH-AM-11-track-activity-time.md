# US-SCH-AM-11: Track Activity Time - Task Breakdown

## User Story
**As a** schedule manager,  
**I want to** track time spent on activities,  
**So that** I can measure performance and identify bottlenecks.

## Acceptance Criteria
- Given I am logged in as a schedule manager
- When I view an activity
- Then I should see the total time spent on the activity
- And I should see a breakdown of time by status (active, paused)
- And I should see when the activity was started, paused, resumed, and completed
- And the system should automatically calculate time metrics
- And I should be able to view time metrics in reports

## Backend Tasks

### Database Changes
1. Create a new table for activity time tracking:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityTimeTracking (
     trackingId UUID PRIMARY KEY,
     activityId UUID NOT NULL REFERENCES Activity(activityId) ON DELETE CASCADE,
     startTime TIMESTAMP NOT NULL,
     endTime TIMESTAMP,
     status VARCHAR(20) NOT NULL,
     createdBy UUID REFERENCES User(userId),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

2. Update the Activity table to include time tracking fields:
   ```sql
   ALTER TABLE Activity
   ADD COLUMN totalActiveTime INT DEFAULT 0,
   ADD COLUMN totalPausedTime INT DEFAULT 0,
   ADD COLUMN lastStatusChangeTime TIMESTAMP;
   ```

3. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_activity_time_tracking_activity ON ActivityTimeTracking(activityId);
   CREATE INDEX idx_activity_time_tracking_status ON ActivityTimeTracking(status);
   CREATE INDEX idx_activity_time_tracking_start ON ActivityTimeTracking(startTime);
   CREATE INDEX idx_activity_time_tracking_end ON ActivityTimeTracking(endTime);
   ```

### API Endpoints

1. Create an API endpoint to get activity time tracking details:
   - **Endpoint**: `GET /api/schedule/activities/{activity_id}/time-tracking`
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "totalActiveTime": "integer",
       "totalPausedTime": "integer",
       "totalTime": "integer",
       "currentStatus": "string",
       "lastStatusChangeTime": "datetime",
       "timeEntries": [
         {
           "trackingId": "uuid",
           "startTime": "datetime",
           "endTime": "datetime",
           "status": "string",
           "duration": "integer",
           "createdBy": {
             "userId": "uuid",
             "name": "string"
           }
         }
       ]
     }
     ```

2. Update the activity status change endpoints to include time tracking:
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/start`
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/pause`
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/resume`
   - **Endpoint**: `POST /api/schedule/activities/{activity_id}/complete`

### Business Logic

1. Implement time tracking service:
   ```python
   def track_activity_time(activity_id, new_status, current_user):
       # Get activity details
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       current_status = activity.get('status')
       current_time = datetime.now()
       last_status_change_time = activity.get('lastStatusChangeTime')
       
       # Start transaction
       with db.transaction():
           # If there's a previous status, close that time entry
           if current_status and last_status_change_time:
               # Calculate time spent in previous status
               time_diff_seconds = (current_time - last_status_change_time).total_seconds()
               
               # Find the open time tracking entry
               open_entry = db.get_one(
                   'ActivityTimeTracking',
                   {
                       'activityId': activity_id,
                       'endTime': None
                   }
               )
               
               if open_entry:
                   # Close the entry
                   db.update(
                       'ActivityTimeTracking',
                       {'trackingId': open_entry['trackingId']},
                       {'endTime': current_time}
                   )
                   
                   # Update activity time totals
                   if current_status == 'ACTIVE':
                       total_active_time = activity.get('totalActiveTime', 0) + int(time_diff_seconds)
                       db.update(
                           'Activity',
                           {'activityId': activity_id},
                           {'totalActiveTime': total_active_time}
                       )
                   elif current_status == 'PAUSED':
                       total_paused_time = activity.get('totalPausedTime', 0) + int(time_diff_seconds)
                       db.update(
                           'Activity',
                           {'activityId': activity_id},
                           {'totalPausedTime': total_paused_time}
                       )
           
           # Create a new time tracking entry for the new status
           # Only create entries for ACTIVE and PAUSED statuses
           if new_status in ['ACTIVE', 'PAUSED']:
               tracking_id = generate_uuid()
               db.insert('ActivityTimeTracking', {
                   'trackingId': tracking_id,
                   'activityId': activity_id,
                   'startTime': current_time,
                   'status': new_status,
                   'createdBy': current_user.id
               })
           
           # Update activity with new status and timestamp
           db.update(
               'Activity',
               {'activityId': activity_id},
               {
                   'status': new_status,
                   'lastStatusChangeTime': current_time,
                   'updatedBy': current_user.id,
                   'updatedAt': current_time
               }
           )
           
           # If completing the activity, close all time tracking
           if new_status == 'COMPLETED':
               db.update(
                   'Activity',
                   {'activityId': activity_id},
                   {'completedAt': current_time}
               )
       
       # Return updated activity with time tracking
       return get_activity_time_tracking(activity_id)
   ```

2. Implement service to get activity time tracking:
   ```python
   def get_activity_time_tracking(activity_id):
       # Get activity details
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Get all time tracking entries
       time_entries = db.query(
           """
           SELECT 
               t.trackingId,
               t.startTime,
               t.endTime,
               t.status,
               t.createdBy,
               u.name as createdByName
           FROM 
               ActivityTimeTracking t
           LEFT JOIN 
               User u ON t.createdBy = u.userId
           WHERE 
               t.activityId = %s
           ORDER BY 
               t.startTime
           """,
           [activity_id]
       )
       
       # Calculate duration for each entry
       for entry in time_entries:
           if entry['endTime']:
               duration = (entry['endTime'] - entry['startTime']).total_seconds()
               entry['duration'] = int(duration)
           else:
               # For open entries, calculate duration up to now
               duration = (datetime.now() - entry['startTime']).total_seconds()
               entry['duration'] = int(duration)
           
           # Format user info
           entry['createdBy'] = {
               'userId': entry['createdBy'],
               'name': entry['createdByName']
           }
       
       # Calculate total time
       total_active_time = activity.get('totalActiveTime', 0)
       total_paused_time = activity.get('totalPausedTime', 0)
       
       # If there's an open entry, add its time to the total
       current_status = activity.get('status')
       last_status_change_time = activity.get('lastStatusChangeTime')
       
       if current_status in ['ACTIVE', 'PAUSED'] and last_status_change_time:
           current_time = datetime.now()
           time_diff_seconds = (current_time - last_status_change_time).total_seconds()
           
           if current_status == 'ACTIVE':
               total_active_time += int(time_diff_seconds)
           elif current_status == 'PAUSED':
               total_paused_time += int(time_diff_seconds)
       
       # Prepare response
       return {
           'activityId': activity_id,
           'totalActiveTime': total_active_time,
           'totalPausedTime': total_paused_time,
           'totalTime': total_active_time + total_paused_time,
           'currentStatus': current_status,
           'lastStatusChangeTime': last_status_change_time,
           'timeEntries': time_entries
       }
   ```

3. Update activity status change services to include time tracking:
   ```python
   def start_activity(activity_id, current_user):
       # Validate activity exists and can be started
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       if activity.get('status') not in [None, 'PENDING']:
           raise ValidationError("Activity is already started")
       
       # Track time and update status
       return track_activity_time(activity_id, 'ACTIVE', current_user)
   
   def pause_activity(activity_id, current_user):
       # Validate activity exists and can be paused
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       if activity.get('status') != 'ACTIVE':
           raise ValidationError("Only active activities can be paused")
       
       # Track time and update status
       return track_activity_time(activity_id, 'PAUSED', current_user)
   
   def resume_activity(activity_id, current_user):
       # Validate activity exists and can be resumed
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       if activity.get('status') != 'PAUSED':
           raise ValidationError("Only paused activities can be resumed")
       
       # Track time and update status
       return track_activity_time(activity_id, 'ACTIVE', current_user)
   
   def complete_activity(activity_id, completion_data, current_user):
       # Validate activity exists and can be completed
       activity = get_activity_by_id(activity_id)
       if not activity:
           raise NotFoundError("Activity not found")
       
       if activity.get('status') not in ['ACTIVE', 'PAUSED']:
           raise ValidationError("Only active or paused activities can be completed")
       
       # Validate completion requirements
       validate_activity_completion_requirements(activity_id)
       
       # Process completion data
       process_activity_completion_data(activity_id, completion_data, current_user)
       
       # Track time and update status
       return track_activity_time(activity_id, 'COMPLETED', current_user)
   ```

## Frontend Tasks

### UI Components

1. Create Activity Time Tracking component:
   - Display total time spent on the activity
   - Show breakdown of active and paused time
   - Display a timeline of status changes
   - Implement time formatting utilities
   - Add visual indicators for different statuses

2. Create Time Tracking Timeline component:
   - Display a chronological timeline of activity status changes
   - Show duration for each status period
   - Include user information for each status change
   - Add visual indicators for different statuses
   - Implement collapsible sections for detailed view

3. Update Activity Detail page:
   - Add a section for time tracking information
   - Display time metrics prominently
   - Include the timeline component
   - Update status change buttons to reflect time tracking

4. Create Time Metrics Dashboard component:
   - Display time metrics for multiple activities
   - Implement filtering and sorting options
   - Add charts and graphs for visual representation
   - Include export functionality for reports

### API Integration

1. Implement service to get activity time tracking:
   ```typescript
   async function getActivityTimeTracking(activityId) {
     try {
       const response = await api.get(`/api/schedule/activities/${activityId}/time-tracking`);
       return response.data;
     } catch (error) {
       console.error('Error fetching activity time tracking:', error);
       throw error;
     }
   }
   ```

2. Update activity status change services to handle time tracking:
   ```typescript
   async function startActivity(activityId) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/start`);
       return response.data;
     } catch (error) {
       console.error('Error starting activity:', error);
       throw error;
     }
   }
   
   async function pauseActivity(activityId) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/pause`);
       return response.data;
     } catch (error) {
       console.error('Error pausing activity:', error);
       throw error;
     }
   }
   
   async function resumeActivity(activityId) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/resume`);
       return response.data;
     } catch (error) {
       console.error('Error resuming activity:', error);
       throw error;
     }
   }
   
   async function completeActivity(activityId, completionData) {
     try {
       const response = await api.post(`/api/schedule/activities/${activityId}/complete`, completionData);
       return response.data;
     } catch (error) {
       console.error('Error completing activity:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement time tracking display:
   ```typescript
   function ActivityTimeTracker({ activityId }) {
     const [timeTracking, setTimeTracking] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     const [refreshInterval, setRefreshInterval] = useState(null);
     
     const loadTimeTracking = async () => {
       try {
         const data = await getActivityTimeTracking(activityId);
         setTimeTracking(data);
         setLoading(false);
       } catch (err) {
         setError('Failed to load time tracking data');
         setLoading(false);
       }
     };
     
     useEffect(() => {
       loadTimeTracking();
       
       // Set up auto-refresh for active or paused activities
       return () => {
         if (refreshInterval) {
           clearInterval(refreshInterval);
         }
       };
     }, [activityId]);
     
     useEffect(() => {
       // Set up auto-refresh for active or paused activities
       if (timeTracking && ['ACTIVE', 'PAUSED'].includes(timeTracking.currentStatus)) {
         const interval = setInterval(loadTimeTracking, 30000); // Refresh every 30 seconds
         setRefreshInterval(interval);
         
         return () => clearInterval(interval);
       } else if (refreshInterval) {
         clearInterval(refreshInterval);
         setRefreshInterval(null);
       }
     }, [timeTracking]);
     
     if (loading) {
       return <Skeleton height={200} />;
     }
     
     if (error) {
       return <Alert severity="error">{error}</Alert>;
     }
     
     if (!timeTracking) {
       return <Alert severity="info">No time tracking data available</Alert>;
     }
     
     // Format times for display
     const formatDuration = (seconds) => {
       const hours = Math.floor(seconds / 3600);
       const minutes = Math.floor((seconds % 3600) / 60);
       return `${hours}h ${minutes}m`;
     };
     
     const totalActiveTime = formatDuration(timeTracking.totalActiveTime);
     const totalPausedTime = formatDuration(timeTracking.totalPausedTime);
     const totalTime = formatDuration(timeTracking.totalTime);
     
     return (
       <Card variant="outlined">
         <CardHeader title="Time Tracking" />
         <CardContent>
           <Grid container spacing={2}>
             <Grid item xs={4}>
               <Paper sx={{ p: 2, textAlign: 'center', bgcolor: 'primary.light', color: 'white' }}>
                 <Typography variant="h6">{totalTime}</Typography>
                 <Typography variant="body2">Total Time</Typography>
               </Paper>
             </Grid>
             <Grid item xs={4}>
               <Paper sx={{ p: 2, textAlign: 'center', bgcolor: 'success.light', color: 'white' }}>
                 <Typography variant="h6">{totalActiveTime}</Typography>
                 <Typography variant="body2">Active Time</Typography>
               </Paper>
             </Grid>
             <Grid item xs={4}>
               <Paper sx={{ p: 2, textAlign: 'center', bgcolor: 'warning.light', color: 'white' }}>
                 <Typography variant="h6">{totalPausedTime}</Typography>
                 <Typography variant="body2">Paused Time</Typography>
               </Paper>
             </Grid>
           </Grid>
           
           <Box sx={{ mt: 3 }}>
             <Typography variant="subtitle1" gutterBottom>
               Status Timeline
             </Typography>
             <TimelineComponent entries={timeTracking.timeEntries} />
           </Box>
         </CardContent>
       </Card>
     );
   }
   ```

2. Implement timeline component:
   ```typescript
   function TimelineComponent({ entries }) {
     if (!entries || entries.length === 0) {
       return <Alert severity="info">No timeline entries available</Alert>;
     }
     
     // Format date for display
     const formatDate = (date) => {
       return new Date(date).toLocaleString();
     };
     
     // Format duration for display
     const formatDuration = (seconds) => {
       const hours = Math.floor(seconds / 3600);
       const minutes = Math.floor((seconds % 3600) / 60);
       return `${hours}h ${minutes}m`;
     };
     
     // Get icon for status
     const getStatusIcon = (status) => {
       switch (status) {
         case 'ACTIVE':
           return <PlayArrowIcon color="success" />;
         case 'PAUSED':
           return <PauseIcon color="warning" />;
         case 'COMPLETED':
           return <CheckCircleIcon color="info" />;
         default:
           return <HourglassEmptyIcon />;
       }
     };
     
     // Get color for status
     const getStatusColor = (status) => {
       switch (status) {
         case 'ACTIVE':
           return 'success.main';
         case 'PAUSED':
           return 'warning.main';
         case 'COMPLETED':
           return 'info.main';
         default:
           return 'grey.500';
       }
     };
     
     return (
       <Timeline position="alternate">
         {entries.map((entry, index) => (
           <TimelineItem key={entry.trackingId || index}>
             <TimelineOppositeContent color="text.secondary">
               {formatDate(entry.startTime)}
               {entry.endTime && (
                 <>
                   <br />
                   to {formatDate(entry.endTime)}
                   <br />
                   <Chip 
                     label={formatDuration(entry.duration)} 
                     size="small" 
                     color="primary" 
                     variant="outlined" 
                   />
                 </>
               )}
             </TimelineOppositeContent>
             <TimelineSeparator>
               <TimelineDot sx={{ bgcolor: getStatusColor(entry.status) }}>
                 {getStatusIcon(entry.status)}
               </TimelineDot>
               {index < entries.length - 1 && <TimelineConnector />}
             </TimelineSeparator>
             <TimelineContent>
               <Paper elevation={3} sx={{ p: 2, mb: 2 }}>
                 <Typography variant="h6" component="span">
                   {entry.status}
                 </Typography>
                 <Typography variant="body2" color="text.secondary">
                   By: {entry.createdBy.name}
                 </Typography>
               </Paper>
             </TimelineContent>
           </TimelineItem>
         ))}
       </Timeline>
     );
   }
   ```

3. Update activity status buttons to reflect time tracking:
   ```typescript
   function ActivityStatusButtons({ activity, onStatusChange }) {
     const [loading, setLoading] = useState(false);
     const [error, setError] = useState(null);
     
     const handleStatusChange = async (action) => {
       try {
         setLoading(true);
         setError(null);
         
         let result;
         
         switch (action) {
           case 'start':
             result = await startActivity(activity.activityId);
             break;
           case 'pause':
             result = await pauseActivity(activity.activityId);
             break;
           case 'resume':
             result = await resumeActivity(activity.activityId);
             break;
           case 'complete':
             result = await completeActivity(activity.activityId, {});
             break;
           default:
             throw new Error('Invalid action');
         }
         
         setLoading(false);
         
         if (onStatusChange) {
           onStatusChange(result);
         }
       } catch (err) {
         setLoading(false);
         setError(err.message || `Failed to ${action} activity`);
       }
     };
     
     return (
       <Box>
         {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
         
         <ButtonGroup variant="contained" disabled={loading}>
           {(!activity.status || activity.status === 'PENDING') && (
             <Button
               color="success"
               startIcon={<PlayArrowIcon />}
               onClick={() => handleStatusChange('start')}
             >
               Start
             </Button>
           )}
           
           {activity.status === 'ACTIVE' && (
             <>
               <Button
                 color="warning"
                 startIcon={<PauseIcon />}
                 onClick={() => handleStatusChange('pause')}
               >
                 Pause
               </Button>
               
               <Button
                 color="info"
                 startIcon={<CheckCircleIcon />}
                 onClick={() => handleStatusChange('complete')}
               >
                 Complete
               </Button>
             </>
           )}
           
           {activity.status === 'PAUSED' && (
             <>
               <Button
                 color="success"
                 startIcon={<PlayArrowIcon />}
                 onClick={() => handleStatusChange('resume')}
               >
                 Resume
               </Button>
               
               <Button
                 color="info"
                 startIcon={<CheckCircleIcon />}
                 onClick={() => handleStatusChange('complete')}
               >
                 Complete
               </Button>
             </>
           )}
         </ButtonGroup>
         
         {loading && <LinearProgress sx={{ mt: 2 }} />}
       </Box>
     );
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Activity management system must be in place
- Activity status change functionality must be implemented
- User authentication and authorization system must be implemented
- API framework must support validation and error handling

### Cross-team Dependencies
- UI/UX team must provide design mockups for the time tracking interface
- Database team must implement the necessary table changes
- Integration with the activity lifecycle management system is required
- Reporting team must be consulted for time metrics reporting requirements