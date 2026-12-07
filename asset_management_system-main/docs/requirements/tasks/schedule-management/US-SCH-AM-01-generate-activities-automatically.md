# US-SCH-AM-01: Generate Activities Automatically - Task Breakdown

## User Story
**As a** system,  
**I want to** automatically generate activities based on schedule definitions,  
**So that** activities occur at the defined frequency without manual intervention.

## Acceptance Criteria
- Given a schedule is active
- When the schedule start date is reached or a new frequency cycle begins
- Then the system should automatically generate a new activity
- And the activity should be assigned to the user group specified in the schedule
- And the activity should include all information from the schedule, including templates
- And the system should calculate the due date based on the activity generation date plus the execution before value
- And the system should schedule notifications based on the reminder before value

## Backend Tasks

### Database Changes
1. Create the `Activity` table with all required fields:
   ```sql
   CREATE TABLE IF NOT EXISTS Activity (
     activityId UUID PRIMARY KEY,
     scheduleId UUID REFERENCES Schedule(scheduleId),
     activityTypeId UUID REFERENCES ActivityType(activityTypeId),
     assetId UUID REFERENCES Asset(assetId),
     locationId UUID REFERENCES Location(locationId),
     userGroupId UUID REFERENCES UserGroup(userGroupId),
     assignedUserId UUID REFERENCES User(userId),
     costTemplateId UUID REFERENCES CostTemplate(costTemplateId),
     checklistTemplateId UUID REFERENCES ChecklistTemplate(checklistTemplateId),
     generationDate DATE NOT NULL,
     dueDate DATE NOT NULL,
     startDate TIMESTAMP,
     pauseDate TIMESTAMP,
     resumeDate TIMESTAMP,
     completionDate TIMESTAMP,
     status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
     comments TEXT,
     timeTaken INTEGER,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

2. Create the `ActivityCost` table for cost entries:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityCost (
     activityCostId UUID PRIMARY KEY,
     activityId UUID REFERENCES Activity(activityId) ON DELETE CASCADE,
     costTemplateItemId UUID REFERENCES CostTemplateItem(costTemplateItemId),
     label VARCHAR(100) NOT NULL,
     value DECIMAL(15, 2),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedBy UUID REFERENCES User(userId)
   );
   ```

3. Create the `ActivityChecklist` table for checklist entries:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityChecklist (
     activityChecklistId UUID PRIMARY KEY,
     activityId UUID REFERENCES Activity(activityId) ON DELETE CASCADE,
     checklistTemplateItemId UUID REFERENCES ChecklistTemplateItem(checklistTemplateItemId),
     label VARCHAR(100) NOT NULL,
     isCompleted BOOLEAN NOT NULL DEFAULT FALSE,
     completedAt TIMESTAMP,
     completedBy UUID REFERENCES User(userId),
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updatedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

4. Create the `ActivityAttachment` table for file attachments:
   ```sql
   CREATE TABLE IF NOT EXISTS ActivityAttachment (
     attachmentId UUID PRIMARY KEY,
     activityId UUID REFERENCES Activity(activityId) ON DELETE CASCADE,
     fileName VARCHAR(255) NOT NULL,
     fileSize INTEGER NOT NULL,
     fileType VARCHAR(100) NOT NULL,
     filePath VARCHAR(500) NOT NULL,
     uploadedAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     uploadedBy UUID REFERENCES User(userId)
   );
   ```

5. Create the `Notification` table for activity notifications:
   ```sql
   CREATE TABLE IF NOT EXISTS Notification (
     notificationId UUID PRIMARY KEY,
     userId UUID REFERENCES User(userId),
     activityId UUID REFERENCES Activity(activityId) ON DELETE CASCADE,
     message TEXT NOT NULL,
     isRead BOOLEAN NOT NULL DEFAULT FALSE,
     createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

6. Create necessary indexes for performance optimization:
   ```sql
   CREATE INDEX idx_activity_schedule ON Activity(scheduleId);
   CREATE INDEX idx_activity_asset ON Activity(assetId);
   CREATE INDEX idx_activity_user_group ON Activity(userGroupId);
   CREATE INDEX idx_activity_assigned_user ON Activity(assignedUserId);
   CREATE INDEX idx_activity_status ON Activity(status);
   CREATE INDEX idx_activity_due_date ON Activity(dueDate);
   CREATE INDEX idx_activity_cost_activity ON ActivityCost(activityId);
   CREATE INDEX idx_activity_checklist_activity ON ActivityChecklist(activityId);
   CREATE INDEX idx_activity_attachment_activity ON ActivityAttachment(activityId);
   CREATE INDEX idx_notification_user ON Notification(userId);
   CREATE INDEX idx_notification_activity ON Notification(activityId);
   CREATE INDEX idx_notification_read ON Notification(isRead);
   ```

### API Endpoints

1. Create a new API endpoint for manual activity generation (for testing):
   - **Endpoint**: `POST /api/schedule/generate-activities`
   - **Request Schema**:
     ```json
     {
       "scheduleId": "uuid"
     }
     ```
   - **Response Schema**:
     ```json
     {
       "activityId": "uuid",
       "scheduleId": "uuid",
       "activityType": {
         "activityTypeId": "uuid",
         "name": "string"
       },
       "asset": {
         "assetId": "uuid",
         "assetTag": "string",
         "assetName": "string"
       },
       "location": {
         "locationId": "uuid",
         "name": "string"
       },
       "userGroup": {
         "userGroupId": "uuid",
         "name": "string"
       },
       "generationDate": "date",
       "dueDate": "date",
       "status": "string"
     }
     ```

### Business Logic

1. Implement scheduled job for activity generation:
   ```python
   def generate_activities_job():
       """
       Daily job to generate activities for active schedules.
       """
       today = datetime.now().date()
       
       # Get all active schedules that need activity generation
       active_schedules = db.query("""
           SELECT s.* FROM Schedule s
           WHERE s.isActive = TRUE
           AND s.status = 'ACTIVE'
           AND s.startDate <= %s
           AND (s.endDate IS NULL OR s.endDate >= %s)
           AND NOT EXISTS (
               -- Check if activity already generated for this cycle
               SELECT 1 FROM Activity a
               WHERE a.scheduleId = s.scheduleId
               AND a.generationDate = %s
           )
           AND (
               -- First activity of the schedule
               NOT EXISTS (
                   SELECT 1 FROM Activity a
                   WHERE a.scheduleId = s.scheduleId
               )
               OR
               -- Or due for next cycle based on frequency
               EXISTS (
                   SELECT 1 FROM Activity a
                   WHERE a.scheduleId = s.scheduleId
                   ORDER BY a.generationDate DESC
                   LIMIT 1
                   HAVING DATEDIFF(%s, MAX(a.generationDate)) >= s.frequency
               )
           )
       """, [today, today, today, today])
       
       for schedule in active_schedules:
           try:
               generate_activity_for_schedule(schedule)
           except Exception as e:
               log_error(f"Failed to generate activity for schedule {schedule['scheduleId']}: {str(e)}")
   ```

2. Implement activity generation for a schedule:
   ```python
   def generate_activity_for_schedule(schedule):
       """
       Generate a new activity for the given schedule.
       """
       today = datetime.now().date()
       
       # Calculate due date
       due_date = today + timedelta(days=schedule['executionBefore'])
       
       # Generate unique activity ID
       activity_id = generate_uuid()
       
       # Create activity record
       activity = {
           'activityId': activity_id,
           'scheduleId': schedule['scheduleId'],
           'activityTypeId': schedule['activityTypeId'],
           'assetId': schedule['assetId'],
           'locationId': schedule['locationId'],
           'userGroupId': schedule['userGroupId'],
           'costTemplateId': schedule['costTemplateId'],
           'checklistTemplateId': schedule['checklistTemplateId'],
           'generationDate': today,
           'dueDate': due_date,
           'status': 'PENDING'
       }
       
       # Start transaction
       with db.transaction():
           # Insert activity
           db.insert('Activity', activity)
           
           # Create cost entries if cost template is assigned
           if schedule['costTemplateId']:
               create_cost_entries(activity_id, schedule['costTemplateId'])
           
           # Create checklist entries if checklist template is assigned
           if schedule['checklistTemplateId']:
               create_checklist_entries(activity_id, schedule['checklistTemplateId'])
           
           # Copy schedule attachments to activity
           copy_schedule_attachments(activity_id, schedule['scheduleId'])
           
           # Create notifications
           create_activity_notifications(activity_id, schedule['userGroupId'], due_date, schedule['reminderBefore'])
       
       return get_activity_by_id(activity_id)
   ```

3. Implement cost entries creation:
   ```python
   def create_cost_entries(activity_id, cost_template_id):
       """
       Create cost entries for an activity based on the cost template.
       """
       # Get cost template items
       cost_items = db.query("""
           SELECT * FROM CostTemplateItem
           WHERE costTemplateId = %s
           ORDER BY displayOrder
       """, [cost_template_id])
       
       for item in cost_items:
           cost_entry = {
               'activityCostId': generate_uuid(),
               'activityId': activity_id,
               'costTemplateItemId': item['costTemplateItemId'],
               'label': item['label']
           }
           db.insert('ActivityCost', cost_entry)
   ```

4. Implement checklist entries creation:
   ```python
   def create_checklist_entries(activity_id, checklist_template_id):
       """
       Create checklist entries for an activity based on the checklist template.
       """
       # Get checklist template items
       checklist_items = db.query("""
           SELECT * FROM ChecklistTemplateItem
           WHERE checklistTemplateId = %s
           ORDER BY displayOrder
       """, [checklist_template_id])
       
       for item in checklist_items:
           checklist_entry = {
               'activityChecklistId': generate_uuid(),
               'activityId': activity_id,
               'checklistTemplateItemId': item['checklistTemplateItemId'],
               'label': item['label'],
               'isCompleted': False
           }
           db.insert('ActivityChecklist', checklist_entry)
   ```

5. Implement schedule attachments copying:
   ```python
   def copy_schedule_attachments(activity_id, schedule_id):
       """
       Copy attachments from schedule to activity.
       """
       # Get schedule attachments
       attachments = db.query("""
           SELECT * FROM ScheduleAttachment
           WHERE scheduleId = %s
       """, [schedule_id])
       
       for attachment in attachments:
           # Copy file to new location if needed
           new_file_path = copy_file_for_activity(attachment['filePath'], activity_id)
           
           activity_attachment = {
               'attachmentId': generate_uuid(),
               'activityId': activity_id,
               'fileName': attachment['fileName'],
               'fileSize': attachment['fileSize'],
               'fileType': attachment['fileType'],
               'filePath': new_file_path,
               'uploadedBy': attachment['uploadedBy']
           }
           db.insert('ActivityAttachment', activity_attachment)
   ```

6. Implement notification creation:
   ```python
   def create_activity_notifications(activity_id, user_group_id, due_date, reminder_before):
       """
       Create notifications for users in the assigned group.
       """
       # Get users in the group
       users = db.query("""
           SELECT u.* FROM User u
           JOIN UserGroupMember ugm ON u.userId = ugm.userId
           WHERE ugm.userGroupId = %s
       """, [user_group_id])
       
       activity = get_activity_by_id(activity_id)
       
       # Create immediate notification for new activity
       for user in users:
           notification = {
               'notificationId': generate_uuid(),
               'userId': user['userId'],
               'activityId': activity_id,
               'message': f"New activity assigned: {activity['activityType']['name']} for {activity['asset']['assetName']}"
           }
           db.insert('Notification', notification)
       
       # Schedule reminder notification
       reminder_date = due_date - timedelta(days=reminder_before)
       schedule_reminder_notification(activity_id, user_group_id, reminder_date)
   ```

7. Implement reminder notification scheduling:
   ```python
   def schedule_reminder_notification(activity_id, user_group_id, reminder_date):
       """
       Schedule a reminder notification for the specified date.
       """
       # Store in a scheduled notifications table or use a job scheduler
       # This implementation will depend on the specific job scheduling system used
       job_scheduler.schedule_job(
           'create_reminder_notifications',
           args=[activity_id, user_group_id],
           trigger='date',
           run_date=reminder_date
       )
   ```

8. Implement reminder notification creation:
   ```python
   def create_reminder_notifications(activity_id, user_group_id):
       """
       Create reminder notifications for users in the assigned group.
       """
       # Get users in the group
       users = db.query("""
           SELECT u.* FROM User u
           JOIN UserGroupMember ugm ON u.userId = ugm.userId
           WHERE ugm.userGroupId = %s
       """, [user_group_id])
       
       activity = get_activity_by_id(activity_id)
       
       # Skip if activity is already completed
       if activity['status'] == 'COMPLETED':
           return
       
       # Create reminder notification
       for user in users:
           notification = {
               'notificationId': generate_uuid(),
               'userId': user['userId'],
               'activityId': activity_id,
               'message': f"Reminder: Activity due soon - {activity['activityType']['name']} for {activity['asset']['assetName']}"
           }
           db.insert('Notification', notification)
   ```

## Frontend Tasks

### UI Components

1. Create Activity List component:
   - Display generated activities in a list or table
   - Show key information like activity type, asset, due date, and status
   - Implement sorting and filtering options
   - Add visual indicators for approaching or overdue activities

2. Create Activity Dashboard component:
   - Display summary of pending activities
   - Group activities by status, due date, or asset
   - Show charts or graphs of activity distribution

### API Integration

1. Implement service for fetching activities:
   ```typescript
   async function fetchActivities(filters = {}) {
     try {
       const response = await api.get('/api/schedule/activities', {
         params: filters
       });
       return response.data;
     } catch (error) {
       console.error('Error fetching activities:', error);
       throw error;
     }
   }
   ```

2. Implement service for fetching notifications:
   ```typescript
   async function fetchNotifications() {
     try {
       const response = await api.get('/api/notifications');
       return response.data;
     } catch (error) {
       console.error('Error fetching notifications:', error);
       throw error;
     }
   }
   ```

### User Flows

1. Implement notification display:
   ```typescript
   function displayNotifications(notifications) {
     // Update notification badge count
     setNotificationCount(notifications.filter(n => !n.isRead).length);
     
     // Update notification list
     setNotifications(notifications);
   }
   ```

2. Implement notification polling:
   ```typescript
   function startNotificationPolling() {
     // Poll for new notifications every minute
     const intervalId = setInterval(async () => {
       try {
         const notifications = await fetchNotifications();
         displayNotifications(notifications);
       } catch (error) {
         console.error('Error polling notifications:', error);
       }
     }, 60000);
     
     return () => clearInterval(intervalId);
   }
   ```

## Dependencies & Assumptions

### Prerequisites
- Schedule management system must be implemented
- Activity Type management must be implemented
- User Group management must be implemented
- Cost Template management must be implemented
- Checklist Template management must be implemented
- Job scheduling system must be in place for running daily jobs and scheduling reminders

### Cross-team Dependencies
- Database team must create the necessary tables and relationships
- DevOps team must set up scheduled job execution
- Notification system must be implemented