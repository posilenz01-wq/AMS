# US-SCH-AM-04: Activity Notifications - Task Breakdown

## User Story
**As a** user,  
**I want to** receive notifications about new activities assigned to my user group,  
**So that** I am aware of new responsibilities.

## Acceptance Criteria
- Given I am a member of a user group
- When a new activity is generated and assigned to my user group
- Then I should receive an in-app notification
- And the notification should include basic information about the activity
- And clicking the notification should take me to the activity details
- And I should also receive a notification before the activity due date based on the reminder before value

## Backend Tasks

### Database Changes
1. Create the `Notification` table for storing user notifications:
   ```sql
   CREATE TABLE IF NOT EXISTS Notification (
     notificationId UUID PRIMARY KEY,
     companyId UUID NOT NULL REFERENCES Company(companyId),
     userId UUID NOT NULL REFERENCES User(userId),
     entityType VARCHAR(50) NOT NULL,
     entityId UUID NOT NULL,
     title VARCHAR(100) NOT NULL,
     message TEXT NOT NULL,
     isRead BOOLEAN NOT NULL DEFAULT FALSE,
     createdAt TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
     expiresAt TIMESTAMP,
     INDEX idx_notification_user (userId),
     INDEX idx_notification_entity (entityType, entityId),
     INDEX idx_notification_read (isRead),
     INDEX idx_notification_created (createdAt)
   );
   ```

2. Create the `NotificationPreference` table for user notification preferences:
   ```sql
   CREATE TABLE IF NOT EXISTS NotificationPreference (
     notificationPreferenceId UUID PRIMARY KEY,
     userId UUID NOT NULL REFERENCES User(userId),
     notificationType VARCHAR(50) NOT NULL,
     emailEnabled BOOLEAN NOT NULL DEFAULT TRUE,
     pushEnabled BOOLEAN NOT NULL DEFAULT TRUE,
     inAppEnabled BOOLEAN NOT NULL DEFAULT TRUE,
     UNIQUE(userId, notificationType)
   );
   ```

### API Endpoints

1. Create an API endpoint to retrieve user notifications:
   - **Endpoint**: `GET /api/schedule/companies/{company_id}/notifications`
   - **Query Parameters**:
     ```
     isRead (optional): Filter by read status
     limit (optional): Maximum number of notifications to return
     offset (optional): Offset for pagination
     ```
   - **Response Schema**:
     ```json
     {
       "totalCount": "integer",
       "notifications": [
         {
           "notificationId": "uuid",
           "entityType": "string",
           "entityId": "uuid",
           "title": "string",
           "message": "string",
           "isRead": "boolean",
           "createdAt": "datetime",
           "expiresAt": "datetime"
         }
       ]
     }
     ```

2. Create an API endpoint to mark notifications as read:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/notifications/{notification_id}/read`
   - **Response Schema**:
     ```json
     {
       "notificationId": "uuid",
       "isRead": "boolean"
     }
     ```

3. Create an API endpoint to manage notification preferences:
   - **Endpoint**: `PUT /api/schedule/companies/{company_id}/notification-preferences`
   - **Request Schema**:
     ```json
     {
       "notificationType": "string",
       "emailEnabled": "boolean",
       "pushEnabled": "boolean",
       "inAppEnabled": "boolean"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "notificationPreferenceId": "uuid",
       "notificationType": "string",
       "emailEnabled": "boolean",
       "pushEnabled": "boolean",
       "inAppEnabled": "boolean"
     }
     ```

### Business Logic

1. Implement notification creation service:
   ```python
   def create_notification(company_id, user_id, entity_type, entity_id, title, message, expires_at=None):
       """
       Create a notification for a user.
       
       Args:
           company_id: The company ID
           user_id: The user ID to notify
           entity_type: The type of entity (e.g., 'Activity')
           entity_id: The ID of the entity
           title: The notification title
           message: The notification message
           expires_at: When the notification expires (optional)
           
       Returns:
           The created notification
       """
       # Check if user has preferences for this notification type
       preference = db.get_one('NotificationPreference', {
           'userId': user_id,
           'notificationType': entity_type
       })
       
       # If no preference exists, create default
       if not preference:
           preference_id = generate_uuid()
           preference = {
               'notificationPreferenceId': preference_id,
               'userId': user_id,
               'notificationType': entity_type,
               'emailEnabled': True,
               'pushEnabled': True,
               'inAppEnabled': True
           }
           db.insert('NotificationPreference', preference)
       
       # Check if in-app notifications are enabled
       if preference['inAppEnabled']:
           notification_id = generate_uuid()
           notification = {
               'notificationId': notification_id,
               'companyId': company_id,
               'userId': user_id,
               'entityType': entity_type,
               'entityId': entity_id,
               'title': title,
               'message': message,
               'isRead': False,
               'createdAt': datetime.now(),
               'expiresAt': expires_at
           }
           
           db.insert('Notification', notification)
           
           # Return the created notification
           return notification
       
       return None
   ```

2. Implement activity notification service:
   ```python
   def notify_activity_assignment(activity_id):
       """
       Send notifications to all users in the assigned user group when an activity is created.
       
       Args:
           activity_id: The ID of the created activity
       """
       # Get activity details
       activity = db.get_one('Activity', {
           'activityId': activity_id
       })
       
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Get user group members
       members_query = """
       SELECT ugm.userId
       FROM UserGroupMember ugm
       WHERE ugm.userGroupId = %s
       """
       
       members = db.execute_query(members_query, [activity['userGroupId']])
       
       # Get user group name
       user_group = db.get_one('UserGroup', {
           'userGroupId': activity['userGroupId']
       })
       
       user_group_name = user_group['name'] if user_group else 'Unknown Group'
       
       # Create notifications for each member
       for member in members:
           title = f"New Activity Assigned: {activity['taskId']}"
           message = f"A new activity '{activity['scheduleName']}' has been assigned to your group '{user_group_name}'. Due date: {activity['dueDate']}."
           
           create_notification(
               activity['companyId'],
               member['userId'],
               'Activity',
               activity_id,
               title,
               message
           )
       
       # Schedule reminder notifications
       schedule_activity_reminder(activity_id)
   ```

3. Implement activity reminder service:
   ```python
   def schedule_activity_reminder(activity_id):
       """
       Schedule a reminder notification for an activity based on its reminder before value.
       
       Args:
           activity_id: The ID of the activity
       """
       # Get activity details
       activity = db.get_one('Activity', {
           'activityId': activity_id
       })
       
       if not activity:
           raise NotFoundError("Activity not found")
       
       # Get schedule details to get reminder before days
       schedule = db.get_one('Schedule', {
           'scheduleId': activity['scheduleId']
       })
       
       if not schedule or not schedule.get('reminderBeforeDays'):
           return
       
       # Calculate reminder date
       due_date = datetime.strptime(activity['dueDate'], '%Y-%m-%d').date()
       reminder_date = due_date - timedelta(days=schedule['reminderBeforeDays'])
       
       # If reminder date is in the past, don't schedule
       if reminder_date <= datetime.now().date():
           return
       
       # Schedule the reminder job
       job_data = {
           'activityId': activity_id,
           'reminderDate': reminder_date.isoformat()
       }
       
       schedule_job('activity_reminder', job_data, reminder_date)
   ```

4. Implement reminder job handler:
   ```python
   def handle_activity_reminder_job(job_data):
       """
       Handle an activity reminder job.
       
       Args:
           job_data: The job data containing activityId and reminderDate
       """
       activity_id = job_data['activityId']
       
       # Get activity details
       activity = db.get_one('Activity', {
           'activityId': activity_id
       })
       
       if not activity:
           return
       
       # Skip if activity is already completed
       if activity['status'] == 'Completed':
           return
       
       # Get user group members
       members_query = """
       SELECT ugm.userId
       FROM UserGroupMember ugm
       WHERE ugm.userGroupId = %s
       """
       
       members = db.execute_query(members_query, [activity['userGroupId']])
       
       # Create reminder notifications for each member
       for member in members:
           title = f"Activity Due Soon: {activity['taskId']}"
           message = f"Activity '{activity['scheduleName']}' is due on {activity['dueDate']}."
           
           create_notification(
               activity['companyId'],
               member['userId'],
               'ActivityReminder',
               activity_id,
               title,
               message
           )
   ```

5. Implement notification retrieval service:
   ```python
   def get_user_notifications(company_id, user_id, query_params):
       """
       Get notifications for a user.
       
       Args:
           company_id: The company ID
           user_id: The user ID
           query_params: Query parameters for filtering and pagination
           
       Returns:
           List of notifications
       """
       # Build query conditions
       conditions = ["companyId = %s", "userId = %s"]
       params = [company_id, user_id]
       
       # Filter by read status
       if 'isRead' in query_params:
           is_read = query_params['isRead'].lower() == 'true'
           conditions.append("isRead = %s")
           params.append(is_read)
       
       # Build the query
       conditions_str = ' AND '.join(conditions)
       
       # Count query
       count_query = f"""
       SELECT COUNT(*) as total
       FROM Notification
       WHERE {conditions_str}
       """
       
       count_result = db.execute_query(count_query, params)
       total_count = count_result[0]['total'] if count_result else 0
       
       # Pagination
       limit = int(query_params.get('limit', 10))
       offset = int(query_params.get('offset', 0))
       
       # Main query
       notifications_query = f"""
       SELECT notificationId, entityType, entityId, title, message, isRead, createdAt, expiresAt
       FROM Notification
       WHERE {conditions_str}
       ORDER BY createdAt DESC
       LIMIT %s OFFSET %s
       """
       
       params.append(limit)
       params.append(offset)
       
       notifications = db.execute_query(notifications_query, params)
       
       return {
           'totalCount': total_count,
           'notifications': notifications
       }
   ```

6. Implement mark notification as read service:
   ```python
   def mark_notification_read(company_id, notification_id, user_id):
       """
       Mark a notification as read.
       
       Args:
           company_id: The company ID
           notification_id: The notification ID
           user_id: The user ID
           
       Returns:
           The updated notification
       """
       # Check if notification exists and belongs to the user
       notification = db.get_one('Notification', {
           'notificationId': notification_id,
           'companyId': company_id,
           'userId': user_id
       })
       
       if not notification:
           raise NotFoundError("Notification not found")
       
       # Update notification
       db.update('Notification', 
                {'notificationId': notification_id}, 
                {'isRead': True})
       
       return {
           'notificationId': notification_id,
           'isRead': True
       }
   ```

7. Implement notification preferences service:
   ```python
   def update_notification_preferences(user_id, preference_data):
       """
       Update notification preferences for a user.
       
       Args:
           user_id: The user ID
           preference_data: The preference data
           
       Returns:
           The updated preference
       """
       # Validate required fields
       if 'notificationType' not in preference_data:
           raise ValidationError("Notification type is required")
       
       # Check if preference exists
       preference = db.get_one('NotificationPreference', {
           'userId': user_id,
           'notificationType': preference_data['notificationType']
       })
       
       if preference:
           # Update existing preference
           update_data = {}
           
           if 'emailEnabled' in preference_data:
               update_data['emailEnabled'] = preference_data['emailEnabled']
               
           if 'pushEnabled' in preference_data:
               update_data['pushEnabled'] = preference_data['pushEnabled']
               
           if 'inAppEnabled' in preference_data:
               update_data['inAppEnabled'] = preference_data['inAppEnabled']
           
           if update_data:
               db.update('NotificationPreference', 
                        {'notificationPreferenceId': preference['notificationPreferenceId']}, 
                        update_data)
           
           # Get updated preference
           preference = db.get_one('NotificationPreference', {
               'notificationPreferenceId': preference['notificationPreferenceId']
           })
       else:
           # Create new preference
           preference_id = generate_uuid()
           
           new_preference = {
               'notificationPreferenceId': preference_id,
               'userId': user_id,
               'notificationType': preference_data['notificationType'],
               'emailEnabled': preference_data.get('emailEnabled', True),
               'pushEnabled': preference_data.get('pushEnabled', True),
               'inAppEnabled': preference_data.get('inAppEnabled', True)
           }
           
           db.insert('NotificationPreference', new_preference)
           
           preference = new_preference
       
       return preference
   ```

## Frontend Tasks

### UI Components

1. Create Notification Bell component:
   - Implement a notification icon in the app header
   - Add badge showing unread notification count
   - Create dropdown menu to show recent notifications
   - Add "View All" link to navigate to notifications page

2. Create Notifications Page component:
   - Implement a list view of all notifications
   - Add filters for read/unread status
   - Implement pagination for large numbers of notifications
   - Add ability to mark notifications as read

3. Create Notification Item component:
   - Display notification title, message, and timestamp
   - Add visual indicator for unread notifications
   - Implement click handler to navigate to the related entity
   - Add button to mark as read

4. Create Notification Preferences component:
   - Implement settings page for notification preferences
   - Add toggles for different notification types
   - Add toggles for different delivery methods (in-app, email, push)
   - Implement save functionality

### API Integration

1. Implement service for fetching notifications:
   ```typescript
   async function getUserNotifications(companyId, queryParams) {
     try {
       const queryString = new URLSearchParams(queryParams).toString();
       const response = await api.get(
         `/api/schedule/companies/${companyId}/notifications?${queryString}`
       );
       return response.data;
     } catch (error) {
       console.error('Error fetching notifications:', error);
       throw error;
     }
   }
   ```

2. Implement service for marking notifications as read:
   ```typescript
   async function markNotificationRead(companyId, notificationId) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/notifications/${notificationId}/read`
       );
       return response.data;
     } catch (error) {
       console.error('Error marking notification as read:', error);
       throw error;
     }
   }
   ```

3. Implement service for updating notification preferences:
   ```typescript
   async function updateNotificationPreferences(companyId, preferenceData) {
     try {
       const response = await api.put(
         `/api/schedule/companies/${companyId}/notification-preferences`,
         preferenceData
       );
       return response.data;
     } catch (error) {
       console.error('Error updating notification preferences:', error);
       throw error;
     }
   }
   ```

4. Implement WebSocket connection for real-time notifications:
   ```typescript
   function setupNotificationWebSocket(userId, onNotificationReceived) {
     const socket = new WebSocket(`${WS_BASE_URL}/notifications?userId=${userId}`);
     
     socket.onmessage = (event) => {
       const notification = JSON.parse(event.data);
       onNotificationReceived(notification);
     };
     
     socket.onclose = () => {
       // Attempt to reconnect after a delay
       setTimeout(() => setupNotificationWebSocket(userId, onNotificationReceived), 5000);
     };
     
     return socket;
   }
   ```

### User Flows

1. Implement notification bell with unread count:
   ```typescript
   function NotificationBell() {
     const [unreadCount, setUnreadCount] = useState(0);
     const [notifications, setNotifications] = useState([]);
     const [loading, setLoading] = useState(false);
     const [open, setOpen] = useState(false);
     
     const { companyId } = useCompany();
     const { currentUser } = useAuth();
     
     useEffect(() => {
       // Load initial unread count
       loadUnreadCount();
       
       // Set up WebSocket for real-time notifications
       const socket = setupNotificationWebSocket(currentUser.id, handleNewNotification);
       
       return () => {
         socket.close();
       };
     }, [companyId, currentUser.id]);
     
     const loadUnreadCount = async () => {
       try {
         const result = await getUserNotifications(companyId, { isRead: false, limit: 0 });
         setUnreadCount(result.totalCount);
       } catch (error) {
         console.error('Error loading unread count:', error);
       }
     };
     
     const loadRecentNotifications = async () => {
       try {
         setLoading(true);
         const result = await getUserNotifications(companyId, { limit: 5 });
         setNotifications(result.notifications);
         setLoading(false);
       } catch (error) {
         setLoading(false);
         console.error('Error loading notifications:', error);
       }
     };
     
     const handleNewNotification = (notification) => {
       // Update unread count
       setUnreadCount(prev => prev + 1);
       
       // Add to recent notifications if dropdown is open
       if (open) {
         setNotifications(prev => [notification, ...prev].slice(0, 5));
       }
     };
     
     const handleToggle = () => {
       const newOpen = !open;
       setOpen(newOpen);
       
       if (newOpen) {
         loadRecentNotifications();
       }
     };
     
     const handleNotificationClick = async (notification) => {
       // Mark as read
       try {
         await markNotificationRead(companyId, notification.notificationId);
         
         // Update unread count
         setUnreadCount(prev => Math.max(0, prev - 1));
         
         // Update notification in list
         setNotifications(prev => 
           prev.map(n => 
             n.notificationId === notification.notificationId 
               ? { ...n, isRead: true } 
               : n
           )
         );
         
         // Navigate to entity
         navigateToEntity(notification.entityType, notification.entityId);
       } catch (error) {
         console.error('Error handling notification click:', error);
       }
     };
     
     const navigateToEntity = (entityType, entityId) => {
       switch (entityType) {
         case 'Activity':
           navigate(`/activities/${entityId}`);
           break;
         case 'ActivityReminder':
           navigate(`/activities/${entityId}`);
           break;
         default:
           console.warn(`Unknown entity type: ${entityType}`);
       }
       
       // Close dropdown
       setOpen(false);
     };
     
     return (
       <div className="notification-bell">
         <IconButton onClick={handleToggle}>
           <Badge badgeContent={unreadCount} color="error">
             <NotificationsIcon />
           </Badge>
         </IconButton>
         
         <Popover
           open={open}
           anchorEl={document.getElementById('notification-bell')}
           onClose={() => setOpen(false)}
         >
           <div className="notification-dropdown">
             <Typography variant="h6" className="notification-header">
               Notifications
             </Typography>
             
             {loading ? (
               <CircularProgress size={24} />
             ) : notifications.length === 0 ? (
               <Typography className="no-notifications">
                 No notifications
               </Typography>
             ) : (
               <List>
                 {notifications.map(notification => (
                   <NotificationItem
                     key={notification.notificationId}
                     notification={notification}
                     onClick={() => handleNotificationClick(notification)}
                   />
                 ))}
               </List>
             )}
             
             <Divider />
             <Button
               fullWidth
               onClick={() => {
                 navigate('/notifications');
                 setOpen(false);
               }}
             >
               View All
             </Button>
           </div>
         </Popover>
       </div>
     );
   }
   ```

2. Implement notification item component:
   ```typescript
   function NotificationItem({ notification, onClick }) {
     const formatTime = (timestamp) => {
       const date = new Date(timestamp);
       const now = new Date();
       
       // If today, show time
       if (date.toDateString() === now.toDateString()) {
         return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
       }
       
       // If this year, show month and day
       if (date.getFullYear() === now.getFullYear()) {
         return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
       }
       
       // Otherwise show full date
       return date.toLocaleDateString();
     };
     
     return (
       <ListItem
         button
         onClick={onClick}
         className={notification.isRead ? 'notification-read' : 'notification-unread'}
       >
         <ListItemIcon>
           {notification.entityType === 'Activity' ? (
             <AssignmentIcon color="primary" />
           ) : notification.entityType === 'ActivityReminder' ? (
             <AlarmIcon color="warning" />
           ) : (
             <InfoIcon />
           )}
         </ListItemIcon>
         <ListItemText
           primary={notification.title}
           secondary={notification.message}
         />
         <ListItemSecondaryAction>
           <Typography variant="caption" color="textSecondary">
             {formatTime(notification.createdAt)}
           </Typography>
         </ListItemSecondaryAction>
       </ListItem>
     );
   }
   ```

3. Implement notifications page:
   ```typescript
   function NotificationsPage() {
     const [notifications, setNotifications] = useState([]);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     const [totalCount, setTotalCount] = useState(0);
     const [page, setPage] = useState(0);
     const [rowsPerPage, setRowsPerPage] = useState(10);
     const [filter, setFilter] = useState('all'); // 'all', 'read', 'unread'
     
     const { companyId } = useCompany();
     
     useEffect(() => {
       loadNotifications();
     }, [companyId, page, rowsPerPage, filter]);
     
     const loadNotifications = async () => {
       try {
         setLoading(true);
         setError(null);
         
         const queryParams = {
           offset: page * rowsPerPage,
           limit: rowsPerPage
         };
         
         if (filter === 'read') {
           queryParams.isRead = true;
         } else if (filter === 'unread') {
           queryParams.isRead = false;
         }
         
         const result = await getUserNotifications(companyId, queryParams);
         
         setNotifications(result.notifications);
         setTotalCount(result.totalCount);
         setLoading(false);
       } catch (error) {
         setLoading(false);
         setError('Failed to load notifications');
         console.error(error);
       }
     };
     
     const handleChangePage = (event, newPage) => {
       setPage(newPage);
     };
     
     const handleChangeRowsPerPage = (event) => {
       setRowsPerPage(parseInt(event.target.value, 10));
       setPage(0);
     };
     
     const handleFilterChange = (event) => {
       setFilter(event.target.value);
       setPage(0);
     };
     
     const handleNotificationClick = async (notification) => {
       if (!notification.isRead) {
         try {
           await markNotificationRead(companyId, notification.notificationId);
           
           // Update notification in list
           setNotifications(prev => 
             prev.map(n => 
               n.notificationId === notification.notificationId 
                 ? { ...n, isRead: true } 
                 : n
             )
           );
         } catch (error) {
           console.error('Error marking notification as read:', error);
         }
       }
       
       // Navigate to entity
       navigateToEntity(notification.entityType, notification.entityId);
     };
     
     const navigateToEntity = (entityType, entityId) => {
       switch (entityType) {
         case 'Activity':
           navigate(`/activities/${entityId}`);
           break;
         case 'ActivityReminder':
           navigate(`/activities/${entityId}`);
           break;
         default:
           console.warn(`Unknown entity type: ${entityType}`);
       }
     };
     
     return (
       <div className="notifications-page">
         <Typography variant="h4" gutterBottom>
           Notifications
         </Typography>
         
         <div className="notifications-filter">
           <FormControl variant="outlined" size="small">
             <InputLabel>Filter</InputLabel>
             <Select
               value={filter}
               onChange={handleFilterChange}
               label="Filter"
             >
               <MenuItem value="all">All Notifications</MenuItem>
               <MenuItem value="unread">Unread</MenuItem>
               <MenuItem value="read">Read</MenuItem>
             </Select>
           </FormControl>
         </div>
         
         {loading ? (
           <CircularProgress />
         ) : error ? (
           <Alert severity="error">{error}</Alert>
         ) : notifications.length === 0 ? (
           <Typography className="no-notifications">
             No notifications found
           </Typography>
         ) : (
           <>
             <List>
               {notifications.map(notification => (
                 <NotificationItem
                   key={notification.notificationId}
                   notification={notification}
                   onClick={() => handleNotificationClick(notification)}
                 />
               ))}
             </List>
             
             <TablePagination
               component="div"
               count={totalCount}
               page={page}
               onPageChange={handleChangePage}
               rowsPerPage={rowsPerPage}
               onRowsPerPageChange={handleChangeRowsPerPage}
               rowsPerPageOptions={[5, 10, 25]}
             />
           </>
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
- Job scheduling system must be in place for reminder notifications

### Cross-team Dependencies
- UI/UX team must provide design mockups for the notification components
- Database team must create the necessary tables for notifications
- Integration with email and push notification services (if applicable)
- WebSocket infrastructure for real-time notifications