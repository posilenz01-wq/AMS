# Schedule Definition and Configuration Features

This document contains the features related to Schedule Definition and Configuration in the Asset Management System.

## Feature Overview

Schedule Definition and Configuration enables users to create, configure, and manage schedules with specific frequencies, date ranges, and assignments to user groups, providing a comprehensive system for planning recurring activities.

## Features

### [F-SCH-DC-01]: Schedule Creation and Basic Configuration

**Description:** Implement functionality that allows users to create new schedules with basic configuration parameters including name, description, activity type, and asset assignment.

**User Story:** As a user, I want to create schedules with specific names, descriptions, activity types, and asset assignments so that I can define what activities will be performed on which assets.

**Acceptance Criteria:**
- Users can create new schedules with the following basic fields:
  - Name (text, mandatory)
  - Description (text, mandatory)
  - Activity Type (dropdown from Activity Type master, mandatory)
  - Asset (searchable list of assets, mandatory)
  - Location (auto-populated based on selected asset, read-only)
- The system validates that all mandatory fields are completed
- Users can save a schedule as a draft before completing all configuration
- The system displays appropriate error messages for validation failures
- Users can view a list of all schedules they have created or have access to
- The schedule creation interface is intuitive and user-friendly

**Dependencies:** 
- Activity Type Management (F-SCH-MD-01)
- Asset Management system for asset selection

**Priority:** H - Critical for schedule management as this is the foundation for all schedule functionality

### [F-SCH-DC-02]: Schedule Frequency and Date Range Configuration

**Description:** Implement functionality that allows users to define when schedules will run by configuring start dates, frequencies, and end dates.

**User Story:** As a user, I want to define schedule frequencies and date ranges so that activities occur at regular intervals during a specified period.

**Acceptance Criteria:**
- Users can configure schedule timing with the following fields:
  - Schedule Start Date (date picker, mandatory)
  - Schedule Frequency (numeric input for number of days, mandatory)
  - Schedule End Date (date picker, mandatory)
  - Active Status (toggle, mandatory)
- The system validates that the end date is after the start date
- The system validates that the frequency is a positive number
- The schedule is only active between the start date and end date
- Activities are generated based on the defined frequency, starting from the start date
- The system provides clear visual indication of the schedule's active status
- Users can modify the frequency and date range of existing schedules
- Changes to frequency and date range only affect future activity generation

**Dependencies:** Schedule Creation and Basic Configuration (F-SCH-DC-01)

**Priority:** H - Critical for defining when scheduled activities will occur

### [F-SCH-DC-03]: Schedule Assignment Configuration

**Description:** Implement functionality that allows users to assign schedules to specific user groups who will be responsible for executing the scheduled activities.

**User Story:** As a user, I want to assign schedules to user groups so that the right teams are responsible for the activities.

**Acceptance Criteria:**
- Users can assign schedules to user groups with the following field:
  - User Group (dropdown from User Group master, mandatory)
- Only user groups that have access to the selected asset's location and category can be selected
- The system validates that a user group is selected
- All users in the assigned group receive notifications about activities generated from the schedule
- Any user in the assigned group can start activities generated from the schedule
- Users can change the assigned user group for existing schedules
- Changes to user group assignment only affect future activity generation

**Dependencies:** 
- User Group Management (F-SCH-MD-02)
- Schedule Creation and Basic Configuration (F-SCH-DC-01)

**Priority:** H - Critical for assigning responsibility for scheduled activities

### [F-SCH-DC-04]: Schedule Execution and Reminder Configuration

**Description:** Implement functionality that allows users to configure execution periods and reminder notifications for schedules.

**User Story:** As a user, I want to configure execution and reminder periods so that teams have sufficient notice of upcoming activities and clear deadlines.

**Acceptance Criteria:**
- Users can configure execution and reminder settings with the following fields:
  - Execution Before (number of days, mandatory) - defines the period within which the activity must be completed
  - Reminder Before (number of days, mandatory) - defines when notifications should be sent before the activity due date
- The system validates that both values are positive numbers
- The system calculates due dates for activities based on the activity generation date plus the execution before value
- The system sends notifications to the assigned user group based on the reminder before value
- Activities not completed by their due date are highlighted in red in the activity list
- Users can modify these settings for existing schedules
- Changes to these settings only affect future activity generation

**Dependencies:** Schedule Creation and Basic Configuration (F-SCH-DC-01)

**Priority:** M - Important for ensuring timely execution of scheduled activities

### [F-SCH-DC-05]: Schedule Template Association

**Description:** Implement functionality that allows users to associate cost and checklist templates with schedules.

**User Story:** As a user, I want to associate cost and checklist templates with schedules so that standardized processes are followed for all activities generated from the schedule.

**Acceptance Criteria:**
- Users can associate templates with schedules using the following fields:
  - Cost Template (dropdown from Cost Template master, conditional based on activity type)
  - Checklist Template (dropdown from Checklist Template master, conditional based on activity type)
- The system enforces template selection based on activity type requirements:
  - If the activity type requires payment, a cost template must be selected
  - If the activity type requires a checklist, a checklist template must be selected
- The system validates that appropriate templates are selected based on activity type requirements
- The selected templates are applied to all activities generated from the schedule
- Users can change template associations for existing schedules
- Changes to template associations only affect future activity generation
- Users can optionally attach files to schedules that will be available in all generated activities

**Dependencies:** 
- Cost Template Management (F-SCH-TM-01)
- Checklist Template Management (F-SCH-TM-02)
- Schedule Creation and Basic Configuration (F-SCH-DC-01)

**Priority:** M - Important for standardized processes across scheduled activities

### [F-SCH-DC-06]: Schedule Management

**Description:** Implement functionality that allows users to view, edit, and delete schedules.

**User Story:** As a user, I want to view, edit, and delete schedules so that I can manage the schedule catalog effectively.

**Acceptance Criteria:**
- Users can view a list of all schedules with the following information:
  - Schedule name
  - Description
  - Activity Type
  - Start Date
  - Frequency
  - End date
- Users can search and filter the schedule list
- Users can view detailed information for a specific schedule
- Users can edit existing schedules if they have appropriate permissions
- Users can delete schedules if they have appropriate permissions and the schedule has no active activities
- The system confirms deletion actions with the user before proceeding
- The system prevents deletion of schedules with active activities
- Editing a schedule only affects future activity generation

**Dependencies:** Schedule Creation and Basic Configuration (F-SCH-DC-01)

**Priority:** H - Critical for ongoing management of schedules