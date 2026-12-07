# US-SCH-AM-07: Start Activity - Task Breakdown

## User Story
**As a** user,  
**I want to** start an activity,  
**So that** I can begin working on it and indicate to others that it's in progress.

## Acceptance Criteria
- Given I am viewing an activity in "Pending" status
- When I click the "Start" button
- Then the activity should be assigned to me
- And the activity status should change to "Started"
- And the system should record the start timestamp
- And other users should no longer be able to start the activity
- And the activity should appear in the list with my name in the "Assigned To" field

## Backend Tasks

### Database Changes
1. Update the `Activity` table to include fields for tracking activity status and assignment:
   ```sql
   ALTER TABLE Activity
   ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'Pending',
   ADD COLUMN assignedToUserId UUID REFERENCES User(userId),
   ADD COLUMN startTime TIMESTAMP,
   ADD COLUMN lastStatusChangeTime TIMESTAMP;
   ```

2. Create the `ActivityStatusHistory` table to track status changes:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityStatusHistory (
     activityStatusHistoryId UUID PRIMARY KEY,
     activityId UUID NOT NULL REFERENCES Activity(activityId) ON DELETE CASCADE,
     status VARCHAR(20) NOT NULL,
     changedByUserId UUID REFERENCES User(userId),
     changedAt TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
     comments TEXT
   );
   ```

3. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_activity_status ON Activity(status);
   CREATE INDEX idx_activity_assigned_to ON Activity(assignedToUserId);
   CREATE INDEX idx_activity_status_history_activity ON ActivityStatusHistory(activityId);
   ```

### API Endpoints

1. Create an API endpoint to start an activity:
   - **Endpoint**: `POST /api/schedule/companies/{company_id}/activities/{activity_id}/start`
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

1. Implement activity start service:
   ```python
   def start_activity(company_id, activity_id, start_data, current_user):
       # Check if activity exists and belongs to the company
       activity = db.get_one('Activity', {
           'activityId': activity_id,
           'companyId': company_id
       })
       
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Check if activity is in Pending status
       if activity['status'] != 'Pending':
           raise ValidationError(f"Cannot start activity in {activity['status']} status")
       
       # Check if user belongs to the assigned user group
       user_in_group = db.exists('UserGroupMember', {
           'userGroupId': activity['userGroupId'],
           'userId': current_user.id
       })
       
       if not user_in_group:
           raise ValidationError("You are not a member of the assigned user group")
       
       # Start transaction
       with db.transaction():
           # Update activity status
           now = datetime.now()
           update_data = {
               'status': 'Started',
               'assignedToUserId': current_user.id,
               'startTime': now,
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
               'comments': start_data.get('comments', '')
           })
       
       # Return updated activity with status history
       return get_activity_with_status_history(company_id, activity_id)
   ```

2. Implement helper function to get activity with status history:
   ```python
   def get_activity_with_status_history(company_id, activity_id):
       # Get activity details
       activity = db.get_one('Activity', {
           'activityId': activity_id,
           'companyId': company_id
       })
       
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Get status history
       status_history_query = """
       SELECT ash.status, ash.changedAt, ash.comments,
              u.userId, u.name
       FROM ActivityStatusHistory ash
       LEFT JOIN User u ON ash.changedByUserId = u.userId
       WHERE ash.activityId = %s
       ORDER BY ash.changedAt DESC
       """
       
       status_history = db.execute_query(status_history_query, [activity_id])
       
       # Format status history
       formatted_history = []
       for history in status_history:
           formatted_history.append({
               'status': history['status'],
               'changedAt': history['changedAt'],
               'changedBy': {
                   'userId': history['userId'],
                   'name': history['name']
               },
               'comments': history['comments']
           })
       
       # Get assigned user details
       assigned_user = None
       if activity['assignedToUserId']:
           user = db.get_one('User', {
               'userId': activity['assignedToUserId']
           })
           
           if user:
               assigned_user = {
                   'userId': user['userId'],
                   'name': user['name'],
                   'email': user['email']
               }
       
       # Return activity with status history
       result = {
           'activityId': activity['activityId'],
           'taskId': activity['taskId'],
           'scheduleName': activity['scheduleName'],
           'status': activity['status'],
           'assignedToUserId': activity['assignedToUserId'],
           'assignedTo': assigned_user,
           'startTime': activity['startTime'],
           'lastStatusChangeTime': activity['lastStatusChangeTime'],
           'statusHistory': formatted_history
       }
       
       return result
   ```

## Frontend Tasks

### UI Components

1. Create Activity Detail component:
   - Create a detailed view of an activity with all relevant information
   - Implement status-based action buttons (Start, Pause, Resume, Close)
   - Add status indicator with clear visual differentiation between statuses
   - Include assignment information showing who is working on the activity

2. Create Activity Start button component:
   - Implement a button that is only visible for activities in "Pending" status
   - Add confirmation dialog with optional comments field
   - Include loading state during API call
   - Handle success and error states with appropriate feedback

3. Update Activity List component:
   - Add status column with visual indicators
   - Add assigned to column showing the user working on the activity
   - Implement filtering by status and assignment

### API Integration

1. Implement service for starting an activity:
   ```typescript
   async function startActivity(companyId, activityId, startData) {
     try {
       const response = await api.post(
         `/api/schedule/companies/${companyId}/activities/${activityId}/start`,
         startData
       );
       return response.data;
     } catch (error) {
       console.error('Error starting activity:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement activity start handling:
   ```typescript
   function handleStartActivity() {
     // Show confirmation dialog
     setShowStartConfirmation(true);
   }
   
   async function confirmStartActivity(comments) {
     setShowStartConfirmation(false);
     
     try {
       setSubmitting(true);
       
       // Get company ID from context
       const { companyId } = useCompany();
       
       const startData = {
         comments: comments || ''
       };
       
       const result = await startActivity(companyId, activityId, startData);
       
       setSubmitting(false);
       showSuccessNotification('Activity started successfully');
       
       // Update activity data in state
       setActivity(result);
       
       // Refresh activity list if in list view
       if (refreshActivityList) {
         refreshActivityList();
       }
     } catch (error) {
       setSubmitting(false);
       showErrorNotification('Failed to start activity', error.message);
     }
   }
   ```

2. Implement start confirmation dialog:
   ```typescript
   function StartConfirmationDialog({ isOpen, onClose, onConfirm }) {
     const [comments, setComments] = useState('');
     
     const handleConfirm = () => {
       onConfirm(comments);
     };
     
     return (
       <Dialog open={isOpen} onClose={onClose}>
         <DialogTitle>Start Activity</DialogTitle>
         <DialogContent>
           <DialogContentText>
             Are you sure you want to start this activity? Once started, the activity will be assigned to you.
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
           <Button onClick={handleConfirm} color="primary">Start Activity</Button>
         </DialogActions>
       </Dialog>
     );
   }
   ```

3. Implement activity status display:
   ```typescript
   function ActivityStatusBadge({ status }) {
     const getStatusColor = () => {
       switch (status) {
         case 'Pending':
           return 'gray';
         case 'Started':
           return 'blue';
         case 'Paused':
           return 'orange';
         case 'Completed':
           return 'green';
         default:
           return 'gray';
       }
     };
     
     return (
       <div className={`status-badge ${status.toLowerCase()}`} style={{ backgroundColor: getStatusColor() }}>
         {status}
       </div>
     );
   }
   ```

4. Implement conditional action buttons:
   ```typescript
   function ActivityActionButtons({ activity, onStart, onPause, onResume, onComplete }) {
     const { currentUser } = useAuth();
     const isAssignedToCurrentUser = activity.assignedToUserId === currentUser.id;
     
     // Only show buttons if user is in the assigned user group
     const userInGroup = useUserInGroup(activity.userGroupId);
     
     if (!userInGroup) {
       return null;
     }
     
     return (
       <div className="activity-actions">
         {activity.status === 'Pending' && (
           <Button 
             variant="contained" 
             color="primary" 
             onClick={onStart}
           >
             Start
           </Button>
         )}
         
         {activity.status === 'Started' && isAssignedToCurrentUser && (
           <>
             <Button 
               variant="contained" 
               color="warning" 
               onClick={onPause}
             >
               Pause
             </Button>
             <Button 
               variant="contained" 
               color="success" 
               onClick={onComplete}
             >
               Complete
             </Button>
           </>
         )}
         
         {activity.status === 'Paused' && (
           <Button 
             variant="contained" 
             color="primary" 
             onClick={onResume}
           >
             Resume
           </Button>
         )}
       </div>
     );
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Activity generation functionality must be implemented (US-SCH-AM-01)
- User Group creation functionality must be implemented (US-SCH-MD-05)
- User authentication and authorization system must be in place
- Activity list view must be implemented to show pending activities

### Cross-team Dependencies
- UI/UX team must provide design mockups for the activity detail view and action buttons
- Database team must update the Activity table schema and create the ActivityStatusHistory table
- Integration with notification system to notify other users when an activity is started