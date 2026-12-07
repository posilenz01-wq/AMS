# US-SCH-AM-08: Pause Activity - Task Breakdown

## User Story
**As a** user,  
**I want to** pause an activity I'm working on,  
**So that** I can continue it later and accurately track time spent.

## Acceptance Criteria
- Given I am viewing an activity in "Started" status that is assigned to me
- When I click the "Pause" button
- Then the activity status should change to "Paused"
- And the system should record the pause timestamp
- And the activity should remain assigned to me
- And the system should stop counting time for SLA tracking

## Backend Tasks

### Database Changes
1. Update the `Activity` table to include fields for tracking paused activities:
   ```sql
   ALTER TABLE Activity
   ADD COLUMN pauseTime TIMESTAMP,
   ADD COLUMN totalPausedDuration INT DEFAULT 0;
   ```

2. Ensure the `ActivityStatusHistory` table created in US-SCH-AM-07 can track pause events.

### API Endpoints

1. Create an API endpoint to pause an activity:
   - **Endpoint**: `POST /api/schedule/companies/{company_id}/activities/{activity_id}/pause`
   - **Request Schema**:
     ```json
     {
       "comments": "string (optional)"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "taskId": "string",
       "scheduleName": "string",
       "status": "string",
       "assignedToUserId": "uuid",
       "assignedTo": {
         "userId": "uuid",
         "name": "string",
         "email": "string"
       },
       "startTime": "datetime",
       "pauseTime": "datetime",
       "totalPausedDuration": "integer (seconds)",
       "lastStatusChangeTime": "datetime",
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

### Business Logic

1. Implement activity pause service:
   ```python
   def pause_activity(company_id, activity_id, pause_data, current_user):
       # Check if activity exists and belongs to the company
       activity = db.get_one('Activity', {
           'activityId': activity_id,
           'companyId': company_id
       })
       
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Check if activity is in Started status
       if activity['status'] != 'Started':
           raise ValidationError(f"Cannot pause activity in {activity['status']} status")
       
       # Check if activity is assigned to the current user
       if activity['assignedToUserId'] != current_user.id:
           raise ValidationError("You cannot pause an activity that is not assigned to you")
       
       # Start transaction
       with db.transaction():
           # Update activity status
           now = datetime.now()
           update_data = {
               'status': 'Paused',
               'pauseTime': now,
               'lastStatusChangeTime': now,
               'updatedBy': current_user.id,
               'updatedAt': now
           }
           
           db.update('Activity', {'activityId': activity_id}, update_data)
           
           # Create status history record
           status_history_id = generate_uuid()
           db.insert('ActivityStatusHistory', {
               'activityStatusHistoryId': status_history_id,
               'activityId': activity_id,
               'status': 'Paused',
               'changedByUserId': current_user.id,
               'changedAt': now,
               'comments': pause_data.get('comments', '')
           })
       
       # Return updated activity with status history
       return get_activity_with_status_history(company_id, activity_id)
   ```

2. Implement time tracking logic:
   ```python
   def calculate_active_duration(activity):
       """
       Calculate the active duration of an activity (excluding paused time).
       
       Args:
           activity: The activity object with start, pause, and resume timestamps
           
       Returns:
           The active duration in seconds
       """
       if not activity['startTime']:
           return 0
           
       # If activity is currently paused, calculate duration up to pause time
       if activity['status'] == 'Paused' and activity['pauseTime']:
           active_duration = (activity['pauseTime'] - activity['startTime']).total_seconds()
           return active_duration - activity['totalPausedDuration']
           
       # If activity is started or completed, calculate duration up to now or completion time
       end_time = activity['completionTime'] if activity['status'] == 'Completed' else datetime.now()
       active_duration = (end_time - activity['startTime']).total_seconds()
       return active_duration - activity['totalPausedDuration']
   ```

## Frontend Tasks

### UI Components

1. Create Activity Pause button component:
   - Implement a button that is only visible for activities in "Started" status assigned to the current user
   - Add confirmation dialog with optional comments field
   - Include loading state during API call
   - Handle success and error states with appropriate feedback

2. Update Activity Detail component:
   - Add pause time information to the activity details
   - Display active duration excluding paused time
   - Update status indicator to show paused state

3. Update Activity List component:
   - Add visual indicator for paused activities
   - Include pause information in the activity list

### API Integration

1. Implement service for pausing an activity:
   ```typescript
   async function pauseActivity(companyId, activityId, pauseData) {
     try {
       const response = await api.post(
         `/api/schedule/companies/${companyId}/activities/${activityId}/pause`,
         pauseData
       );
       return response.data;
     } catch (error) {
       console.error('Error pausing activity:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement activity pause handling:
   ```typescript
   function handlePauseActivity() {
     // Show confirmation dialog
     setShowPauseConfirmation(true);
   }
   
   async function confirmPauseActivity(comments) {
     setShowPauseConfirmation(false);
     
     try {
       setSubmitting(true);
       
       // Get company ID from context
       const { companyId } = useCompany();
       
       const pauseData = {
         comments: comments || ''
       };
       
       const result = await pauseActivity(companyId, activityId, pauseData);
       
       setSubmitting(false);
       showSuccessNotification('Activity paused successfully');
       
       // Update activity data in state
       setActivity(result);
       
       // Refresh activity list if in list view
       if (refreshActivityList) {
         refreshActivityList();
       }
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to pause activity', error.message);
     }
   }
   ```

2. Implement pause confirmation dialog:
   ```typescript
   function PauseConfirmationDialog({ isOpen, onClose, onConfirm }) {
     const [comments, setComments] = useState('');
     
     const handleConfirm = () => {
       onConfirm(comments);
     };
     
     return (
       <Dialog open={isOpen} onClose={onClose}>
         <DialogTitle>Pause Activity</DialogTitle>
         <DialogContent>
           <DialogContentText>
             Are you sure you want to pause this activity? You can resume it later.
           </DialogContentText>
           <TextField
             autoFocus
             margin="dense"
             id="comments"
             label="Reason for pausing (optional)"
             type="text"
             fullWidth
             multiline
             rows={3}
             value={comments}
             onChange={(e) => setComments(e.target.value)}
           />
         </DialogContent>
         <DialogActions>
           <Button onClick={onClose}>Cancel</Button>
           <Button onClick={handleConfirm} color="primary">Pause Activity</Button>
         </DialogActions>
       </Dialog>
     );
   }
   ```

3. Implement active duration display:
   ```typescript
   function formatActiveDuration(activity) {
     if (!activity.startTime) {
       return 'Not started';
     }
     
     let durationInSeconds;
     
     if (activity.status === 'Paused' && activity.pauseTime) {
       const pauseTime = new Date(activity.pauseTime);
       const startTime = new Date(activity.startTime);
       durationInSeconds = (pauseTime.getTime() - startTime.getTime()) / 1000;
       durationInSeconds -= activity.totalPausedDuration || 0;
     } else {
       const endTime = activity.completionTime 
         ? new Date(activity.completionTime) 
         : new Date();
       const startTime = new Date(activity.startTime);
       durationInSeconds = (endTime.getTime() - startTime.getTime()) / 1000;
       durationInSeconds -= activity.totalPausedDuration || 0;
     }
     
     // Format duration as HH:MM:SS
     const hours = Math.floor(durationInSeconds / 3600);
     const minutes = Math.floor((durationInSeconds % 3600) / 60);
     const seconds = Math.floor(durationInSeconds % 60);
     
     return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Activity Start functionality must be implemented (US-SCH-AM-07)
- Activity status tracking system must be in place
- User authentication and authorization system must be in place
- Activity detail view must be implemented to show activity status and actions

### Cross-team Dependencies
- UI/UX team must provide design mockups for the paused activity state
- Database team must update the Activity table schema
- Integration with SLA tracking system to handle paused time