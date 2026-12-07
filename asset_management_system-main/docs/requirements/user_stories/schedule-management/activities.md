# Schedule Activity Management User Stories

This document contains user stories for the Schedule Activity Management features in the Asset Management System.

## [F-SCH-AM-01]: Automatic Activity Generation

### User Story 1: Generate Activities Automatically
**As a** system,  
**I want to** automatically generate activities based on schedule definitions,  
**So that** activities occur at the defined frequency without manual intervention.

**Acceptance Criteria:**
- Given a schedule is active
- When the schedule start date is reached or a new frequency cycle begins
- Then the system should automatically generate a new activity
- And the activity should be assigned to the user group specified in the schedule
- And the activity should include all information from the schedule, including templates
- And the system should calculate the due date based on the activity generation date plus the execution before value
- And the system should schedule notifications based on the reminder before value

### User Story 2: Respect Schedule Active Period
**As a** system,  
**I want to** only generate activities while a schedule is active,  
**So that** activities are not created outside the intended period.

**Acceptance Criteria:**
- Given a schedule has a defined start date and end date
- When the current date is before the start date or after the end date
- Then the system should not generate any activities for the schedule
- And when the current date is between the start date and end date
- Then the system should generate activities according to the defined frequency
- And the system should stop generating activities after the end date is reached

## [F-SCH-AM-02]: Activity List and Visibility

### User Story 1: View Pending Activities
**As a** user,  
**I want to** see pending activities assigned to my user group,  
**So that** I can plan and execute them efficiently.

**Acceptance Criteria:**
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

### User Story 2: Receive Activity Notifications
**As a** user,  
**I want to** receive notifications about new activities assigned to my user group,  
**So that** I am aware of new responsibilities.

**Acceptance Criteria:**
- Given I am a member of a user group
- When a new activity is generated and assigned to my user group
- Then I should receive an in-app notification
- And the notification should include basic information about the activity
- And clicking the notification should take me to the activity details
- And I should also receive a notification before the activity due date based on the reminder before value

## [F-SCH-AM-03]: Activity Detail View

### User Story 1: View Activity Details
**As a** user,  
**I want to** view detailed information about an activity,  
**So that** I can understand what needs to be done.

**Acceptance Criteria:**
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

### User Story 2: Access Activity Actions
**As a** user,  
**I want to** see appropriate action buttons based on the activity status,  
**So that** I can take the next appropriate action.

**Acceptance Criteria:**
- Given I am viewing an activity detail
- When the activity is in "Pending" status
- Then I should see a "Start" button
- And when the activity is in "Started" status
- Then I should see "Pause" and "Close" buttons
- And when the activity is in "Paused" status
- Then I should see a "Resume" button
- And I should only see these buttons if I am a member of the assigned user group
- And the buttons should be disabled if another user is currently working on the activity

## [F-SCH-AM-04]: Activity Lifecycle Management

### User Story 1: Start Activity
**As a** user,  
**I want to** start an activity,  
**So that** I can begin working on it and indicate to others that it's in progress.

**Acceptance Criteria:**
- Given I am viewing an activity in "Pending" status
- When I click the "Start" button
- Then the activity should be assigned to me
- And the activity status should change to "Started"
- And the system should record the start timestamp
- And other users should no longer be able to start the activity
- And the activity should appear in the list with my name in the "Assigned To" field

### User Story 2: Pause Activity
**As a** user,  
**I want to** pause an activity I'm working on,  
**So that** I can continue it later and accurately track time spent.

**Acceptance Criteria:**
- Given I am viewing an activity in "Started" status that is assigned to me
- When I click the "Pause" button
- Then the activity status should change to "Paused"
- And the system should record the pause timestamp
- And the activity should remain assigned to me
- And the system should stop counting time for SLA tracking

### User Story 3: Resume Activity
**As a** user,  
**I want to** resume a paused activity,  
**So that** I can continue working on it.

**Acceptance Criteria:**
- Given I am viewing an activity in "Paused" status
- When I click the "Resume" button
- Then the activity status should change to "Started"
- And the system should record the resume timestamp
- And the activity should be assigned to me (even if it was paused by another user)
- And the system should resume counting time for SLA tracking
- And other users should no longer be able to resume the activity

### User Story 4: Complete Activity
**As a** user,  
**I want to** complete an activity I'm working on,  
**So that** I can mark it as finished and record all required information.

**Acceptance Criteria:**
- Given I am viewing an activity in "Started" status that is assigned to me
- When I click the "Close" button
- Then I should be prompted to enter completion comments
- And I should be required to complete all mandatory cost fields
- And I should be required to complete the checklist
- And if any required information is missing, I should see validation messages
- And when all required information is provided, the activity status should change to "Completed"
- And the system should record the completion timestamp
- And the system should calculate the total time taken, excluding paused periods
- And the completed activity should no longer appear in the pending activities list

## [F-SCH-AM-05]: Activity Time and SLA Tracking

### User Story 1: Track Activity Time
**As a** system,  
**I want to** track the time spent on activities,  
**So that** performance can be measured against SLAs.

**Acceptance Criteria:**
- Given an activity has been started
- When the activity status changes
- Then the system should record timestamps for each status change
- And the system should calculate time taken as the difference between completion time and start time, excluding paused periods
- And the calculated time should be displayed in the activity list and detail view

### User Story 2: Monitor SLA Compliance
**As a** user,  
**I want to** see SLA information for activities,  
**So that** I can prioritize work appropriately and track performance.

**Acceptance Criteria:**
- Given an activity has an associated SLA
- When viewing the activity in the list or detail view
- Then I should see the SLA status
- And activities that have breached their SLA should be clearly marked
- And activities approaching their SLA limits should have visual indicators
- And managers should be able to view reports of activities that have breached SLAs

## [F-SCH-AM-06]: Activity Cost and Checklist Management

### User Story 1: Complete Cost Information
**As a** user,  
**I want to** enter values for cost fields during activity execution,  
**So that** all required cost data is captured accurately.

**Acceptance Criteria:**
- Given I am working on an activity with an associated cost template
- When I view the activity details
- Then I should see all cost fields defined in the template
- And I should be able to enter values for each cost field
- And mandatory cost fields should be clearly marked
- And the system should validate that all mandatory cost fields are completed before allowing activity completion
- And the system should save entered data even if the activity is paused

### User Story 2: Complete Checklist Items
**As a** user,  
**I want to** mark checklist items as completed during activity execution,  
**So that** I can ensure all required procedures are followed.

**Acceptance Criteria:**
- Given I am working on an activity with an associated checklist template
- When I view the activity details
- Then I should see all checklist items defined in the template
- And I should be able to mark each item as completed (yes/no)
- And the system should validate that all checklist items are addressed before allowing activity completion
- And the system should save checklist progress even if the activity is paused

### User Story 3: Upload Files to Activity
**As a** user,  
**I want to** upload files to activities when required,  
**So that** I can provide documentation of the work performed.

**Acceptance Criteria:**
- Given I am working on an activity that requires file uploads
- When I view the activity details
- Then I should see an option to upload files
- And I should be able to upload one or more files
- And the system should validate that the file types and sizes are acceptable
- And the system should save uploaded files with the activity
- And the system should require file uploads before allowing activity completion if the activity type requires it