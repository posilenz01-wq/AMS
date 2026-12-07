# Schedule Activity Management Features

This document contains the features related to Schedule Activity Management in the Asset Management System.

## Feature Overview

Schedule Activity Management handles the generation, assignment, execution, and tracking of scheduled activities, providing tools for users to start, pause, resume, and complete activities while tracking time spent against SLAs.

## Features

### [F-SCH-AM-01]: Automatic Activity Generation

**Description:** Implement functionality that automatically generates activities based on schedule definitions, creating new activities at the defined frequency during the schedule's active period.

**User Story:** As a system, I want to automatically generate activities based on schedule definitions so that activities occur at the defined frequency without manual intervention.

**Acceptance Criteria:**
- The system automatically generates activities based on active schedules
- The first activity is generated on the schedule start date
- Subsequent activities are generated based on the defined frequency (e.g., every 7 days)
- Activities are only generated while the schedule is active (between start and end dates)
- Generated activities are assigned to the user group specified in the schedule
- Generated activities include all information from the schedule, including templates
- The system applies the execution before and reminder before values to calculate due dates and notification times
- No activities are generated after the schedule end date
- Activities cannot be manually created outside of the automatic generation process

**Dependencies:** 
- Schedule Definition and Configuration (F-SCH-DC-01, F-SCH-DC-02, F-SCH-DC-03)

**Priority:** H - Critical for the core functionality of schedule-based activity generation

### [F-SCH-AM-02]: Activity List and Visibility

**Description:** Implement functionality that displays pending activities to users in the assigned user group, providing clear visibility into activities that need to be executed.

**User Story:** As a user, I want to see pending activities assigned to my user group so that I can plan and execute them efficiently.

**Acceptance Criteria:**
- The system displays a "Pending Activities" screen showing all activities not yet completed
- The pending activity list shows the following information for each activity:
  - Task ID
  - Schedule Name
  - Activity Type
  - Due Date
  - Assigned User Group
  - Assigned To (if started)
  - Activity Status
  - Time Taken
  - SLA Status
- Activities past their due date are highlighted in red
- Users can sort and filter the activity list
- Users can search for specific activities
- The list only shows activities assigned to user groups that the current user belongs to
- The system provides in-app notifications to all users in the assigned group when new activities are generated
- The activity list is updated in real-time as activities are started, paused, resumed, or completed

**Dependencies:** Automatic Activity Generation (F-SCH-AM-01)

**Priority:** H - Critical for users to identify and manage their pending activities

### [F-SCH-AM-03]: Activity Detail View

**Description:** Implement functionality that allows users to view detailed information about an activity, including schedule details, assignment information, task details, costs, and checklists.

**User Story:** As a user, I want to view activity details including costs and checklists so that I can understand what needs to be done.

**Acceptance Criteria:**
- Users can view detailed information for a specific activity by selecting it from the activity list
- The activity detail view shows the following sections:
  - Task ID
  - Schedule details (Name, Description, Activity Type)
  - Assignment Details (Assigned User Group, Assigned To)
  - Task Details (Due Date, Start Date if started, Status)
  - Cost section with fields from the associated cost template
  - Checklist section with items from the associated checklist template
  - Action buttons appropriate to the current status (Start, Pause, Resume, Close)
- The view adapts based on the activity's current status, showing only relevant action buttons
- Users can see SLA information for the activity
- The system displays any attached files from the schedule
- The view is read-only for users who are not in the assigned user group

**Dependencies:** 
- Activity List and Visibility (F-SCH-AM-02)
- Template Selection and Application (F-SCH-TM-03)

**Priority:** H - Critical for users to understand activity requirements

### [F-SCH-AM-04]: Activity Lifecycle Management

**Description:** Implement functionality that allows users to manage the lifecycle of activities, including starting, pausing, resuming, and completing activities.

**User Story:** As a user, I want to start, pause, resume, and complete activities so that I can manage the work process effectively.

**Acceptance Criteria:**
- Users can start an activity, which assigns it to them and changes its status to "Started"
- Users can pause an activity they have started, which changes its status to "Paused"
- Users can resume a paused activity, which changes its status to "Started" again
- Users can complete an activity they have started or resumed, which changes its status to "Completed"
- Only users in the assigned user group can perform these actions
- Only one user can work on an activity at a time
- Once an activity is started by a user, other users cannot make any actions on it
- A paused activity can be resumed by the same user or a different user from the same group
- The system records timestamps for each status change
- The system calculates time taken as the difference between completion time and start time, excluding paused periods
- Users must enter appropriate comments when completing an activity
- Users must complete all mandatory cost fields before an activity can be completed
- Users must complete the checklist before an activity can be completed

**Dependencies:** 
- Activity Detail View (F-SCH-AM-03)
- Cost Template Management (F-SCH-TM-01)
- Checklist Template Management (F-SCH-TM-02)

**Priority:** H - Critical for executing and tracking scheduled activities

### [F-SCH-AM-05]: Activity Time and SLA Tracking

**Description:** Implement functionality that tracks the time spent on activities and compares it against SLAs, providing visibility into performance metrics.

**User Story:** As a user, I want to see SLA information for activities so that I can prioritize work appropriately and track performance.

**Acceptance Criteria:**
- The system calculates time taken for each activity as the difference between completion time and start time, excluding paused periods
- The system compares time taken against the SLA for the activity
- The system flags activities that breach SLAs
- The activity list shows SLA status for each activity
- The activity detail view shows detailed SLA information
- Managers can view reports of activities that have breached SLAs
- The system provides visual indicators for activities approaching their SLA limits
- Time tracking starts when an activity is first started and ends when it is completed
- Paused time is not counted in the total time taken

**Dependencies:** Activity Lifecycle Management (F-SCH-AM-04)

**Priority:** M - Important for performance tracking and accountability

### [F-SCH-AM-06]: Activity Cost and Checklist Management

**Description:** Implement functionality that allows users to complete cost and checklist information during activity execution, ensuring all required data is captured.

**User Story:** As a user, I want to update cost and checklist information during activity execution so that all required data is captured accurately.

**Acceptance Criteria:**
- Users can enter values for cost fields defined in the associated cost template
- Users can mark checklist items as completed (yes/no)
- The system enforces completion of mandatory cost fields
- The system validates that all checklist items are addressed
- Cost and checklist fields are only editable when an activity is in "Started" status
- The system saves entered data even if the activity is paused
- Users can upload files to activities if required by the activity type
- The system prevents activity completion until all required fields are completed
- The system provides clear validation messages for incomplete fields

**Dependencies:** 
- Activity Lifecycle Management (F-SCH-AM-04)
- Cost Template Management (F-SCH-TM-01)
- Checklist Template Management (F-SCH-TM-02)

**Priority:** H - Critical for capturing required information during activity execution