# US-SCH-AM-09: Resume Activity - Task Breakdown

## User Story
**As a** user,  
**I want to** resume a paused activity,  
**So that** I can continue working on it.

## Acceptance Criteria
- Given I am viewing an activity in "Paused" status
- When I click the "Resume" button
- Then the activity status should change to "Started"
- And the system should record the resume timestamp
- And the activity should be assigned to me (even if it was paused by another user)
- And the system should resume counting time for SLA tracking
- And other users should no longer be able to resume the activity

## Backend Tasks

### Database Changes
1. Update the `Activity` table to include fields for tracking resumed activities:
   ```sql
   ALTER TABLE Activity
   ADD COLUMN resumeTime TIMESTAMP;
   ```

2. Ensure the `ActivityStatusHistory` table created in US-SCH-AM-07 can track resume events.

### API Endpoints

1. Create an API endpoint to resume an activity:
   - **Endpoint**: `POST /api/schedule/companies/{company_id}/activities/{activity_id}/resume`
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
       "resumeTime": "datetime",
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

1. Implement activity resume service:
   ```python
   def resume_activity(company_id, activity_id, resume_data, current_user):
       # Check if activity exists and belongs to the company
       activity = db.get_one('Activity', {
           'activityId': activity_id,
           'companyId': company_id
       })
       
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Check if activity is in Paused status
       if activity['status'] != 'Paused':
           raise ValidationError(f"Cannot resume activity in {activity['status']} status")
       
       # Check if user belongs to the assigned user group
       user_in_group = db.exists('UserGroupMember', {
           'userGroupId': activity['userGroupId'],
           'userId': current_user.id
       })
       
       if not user_in_group:
           raise ValidationError("You are not a member of the assigned user group")
       
       # Start transaction
       with db.transaction():
           # Calculate paused duration
           now = datetime.now()
           paused_duration = 0
           
           if activity['pauseTime']:
               paused_duration = (now - activity['pauseTime']).total_seconds()
           
           # Update total paused duration
           total_paused_duration = activity['totalPausedDuration'] or 0
           total_paused_duration += paused_duration
           
           # Update activity status
           update_data = {
               'status': 'Started',
               'assignedToUserId': current_user.id,  # Reassign to current user
               'resumeTime': now,
               'pauseTime': None,  # Clear pause time
               'totalPausedDuration': total_paused_duration,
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
               'status': 'Started',
               'changedByUserId': current_user.id,
               'changedAt': now,
               'comments': resume_data.get('comments', '')
           })
       
       # Return updated activity with status history
       return get_activity_with_status_history(company_id, activity_id)
   ```

2. Update time tracking logic to account for resumed activities:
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

1. Create Activity Resume button component:
   - Implement a button that is only visible for activities in "Paused" status
   - Add confirmation dialog with optional comments field
   - Include loading state during API call
   - Handle success and error states with appropriate feedback

2. Update Activity Detail component:
   - Add resume time information to the activity details
   - Update status indicator to show resumed state
   - Display active duration excluding paused time

3. Update Activity List component:
   - Update visual indicators for resumed activities
   - Include resume information in the activity list

### API Integration

1. Implement service for resuming an activity:
   ```typescript
   async function resumeActivity(companyId, activityId, resumeData) {
     try {
       const response = await api.post(
         `/api/schedule/companies/${companyId}/activities/${activityId}/resume`,
         resumeData
       );
       return response.data;
     } catch (error) {
       console.error('Error resuming activity:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement activity resume handling:
   ```typescript
   function handleResumeActivity() {
     // Show confirmation dialog
     setShowResumeConfirmation(true);
   }
   
   async function confirmResumeActivity(comments) {
     setShowResumeConfirmation(false);
     
     try {
       setSubmitting(true);
       
       // Get company ID from context
       const { companyId } = useCompany();
       
       const resumeData = {
         comments: comments || ''
       };
       
       const result = await resumeActivity(companyId, activityId, resumeData);
       
       setSubmitting(false);
       showSuccessNotification('Activity resumed successfully');
       
       // Update activity data in state
       setActivity(result);
       
       // Refresh activity list if in list view
       if (refreshActivityList) {
         refreshActivityList();
       }
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to resume activity', error.message);
     }
   }
   ```

2. Implement resume confirmation dialog:
   ```typescript
   function ResumeConfirmationDialog({ isOpen, onClose, onConfirm, previousAssignee }) {
     const [comments, setComments] = useState('');
     
     const handleConfirm = () => {
       onConfirm(comments);
     };
     
     return (
       <Dialog open={isOpen} onClose={onClose}>
         <DialogTitle>Resume Activity</DialogTitle>
         <DialogContent>
           <DialogContentText>
             {previousAssignee 
               ? `This activity was previously assigned to ${previousAssignee}. By resuming, it will be reassigned to you.`
               : 'Are you sure you want to resume this activity? It will be assigned to you.'}
           </DialogContentText>
           <TextField
             autoFocus
             margin="dense"
             id="comments"
             label="Comments (optional)"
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
           <Button onClick={handleConfirm} color="primary">Resume Activity</Button>
         </DialogActions>
       </Dialog>
     );
   }
   ```

3. Implement activity status timeline:
   ```typescript
   function ActivityStatusTimeline({ statusHistory }) {
     if (!statusHistory || statusHistory.length === 0) {
       return null;
     }
     
     return (
       <div className="activity-status-timeline">
         <h4>Activity History</h4>
         <Timeline>
           {statusHistory.map((history, index) => (
             <TimelineItem key={index}>
               <TimelineOppositeContent>
                 {new Date(history.changedAt).toLocaleString()}
               </TimelineOppositeContent>
               <TimelineSeparator>
                 <TimelineDot color={getStatusColor(history.status)} />
                 {index < statusHistory.length - 1 && <TimelineConnector />}
               </TimelineSeparator>
               <TimelineContent>
                 <Typography variant="h6">{history.status}</Typography>
                 <Typography>
                   {history.changedBy ? `By: ${history.changedBy.name}` : ''}
                 </Typography>
                 {history.comments && (
                   <Typography variant="body2" color="textSecondary">
                     {history.comments}
                   </Typography>
                 )}
               </TimelineContent>
             </TimelineItem>
           ))}
         </Timeline>
       </div>
     );
   }
   
   function getStatusColor(status) {
     switch (status) {
       case 'Pending':
         return 'grey';
       case 'Started':
         return 'primary';
       case 'Paused':
         return 'warning';
       case 'Completed':
         return 'success';
       default:
         return 'grey';
     }
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Activity Start functionality must be implemented (US-SCH-AM-07)
- Activity Pause functionality must be implemented (US-SCH-AM-08)
- Activity status tracking system must be in place
- User authentication and authorization system must be in place
- Activity detail view must be implemented to show activity status and actions

### Cross-team Dependencies
- UI/UX team must provide design mockups for the resumed activity state
- Database team must update the Activity table schema
- Integration with SLA tracking system to handle resumed time