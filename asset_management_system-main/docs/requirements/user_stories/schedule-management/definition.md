# Schedule Definition and Configuration User Stories

This document contains user stories for the Schedule Definition and Configuration features in the Asset Management System.

## [F-SCH-DC-01]: Schedule Creation and Basic Configuration

### User Story 1: Create New Schedule
**As a** user,  
**I want to** create new schedules with basic information,  
**So that** I can define what activities will be performed on which assets.

**Acceptance Criteria:**
- Given I am logged in as a user with schedule creation permissions
- When I navigate to the Schedule management screen
- Then I should be able to create a new schedule with the following basic fields:
  - Name (mandatory)
  - Description (mandatory)
  - Activity Type (dropdown from Activity Type master, mandatory)
  - Asset (searchable list of assets, mandatory)
  - Location (auto-populated based on selected asset, read-only)
- And the system should validate that all mandatory fields are completed
- And the new schedule should be saved to the system

### User Story 2: Save Schedule as Draft
**As a** user,  
**I want to** save a schedule as a draft before completing all configuration,  
**So that** I can continue configuration later without losing my work.

**Acceptance Criteria:**
- Given I am creating a new schedule
- When I have entered some but not all required information
- Then I should be able to save the schedule as a draft
- And the system should indicate that the schedule is in draft status
- And I should be able to return to the draft schedule later to complete configuration
- And the system should prevent activation of draft schedules

## [F-SCH-DC-02]: Schedule Frequency and Date Range Configuration

### User Story 1: Configure Schedule Timing
**As a** user,  
**I want to** define schedule frequencies and date ranges,  
**So that** activities occur at regular intervals during a specified period.

**Acceptance Criteria:**
- Given I am creating or editing a schedule
- When I configure the timing settings
- Then I should be able to set the following fields:
  - Schedule Start Date (date picker, mandatory)
  - Schedule Frequency (numeric input for number of days, mandatory)
  - Schedule End Date (date picker, mandatory)
  - Active Status (toggle, mandatory)
- And the system should validate that the end date is after the start date
- And the system should validate that the frequency is a positive number
- And the schedule should only be active between the start date and end date
- And the system should provide clear visual indication of the schedule's active status

### User Story 2: Modify Schedule Timing
**As a** user,  
**I want to** modify the frequency and date range of existing schedules,  
**So that** I can adjust the timing of activities as requirements change.

**Acceptance Criteria:**
- Given I am logged in as a user with schedule editing permissions
- When I edit an existing schedule
- Then I should be able to modify the start date, frequency, end date, and active status
- And the system should validate all changes according to the same rules as for new schedules
- And the changes should be saved to the system
- And the changes should only affect future activity generation
- And activities that have already been generated should not be affected

## [F-SCH-DC-03]: Schedule Assignment Configuration

### User Story 1: Assign Schedule to User Group
**As a** user,  
**I want to** assign schedules to specific user groups,  
**So that** the right teams are responsible for the activities.

**Acceptance Criteria:**
- Given I am creating or editing a schedule
- When I configure the assignment settings
- Then I should be able to select a user group from a dropdown list
- And the dropdown should only show user groups that have access to the selected asset's location and category
- And the system should validate that a user group is selected
- And the assignment should be saved with the schedule

### User Story 2: Change Schedule Assignment
**As a** user,  
**I want to** change the user group assigned to an existing schedule,  
**So that** I can reassign responsibilities as team structures change.

**Acceptance Criteria:**
- Given I am logged in as a user with schedule editing permissions
- When I edit an existing schedule
- Then I should be able to change the assigned user group
- And the dropdown should only show user groups that have access to the selected asset's location and category
- And the changes should be saved to the system
- And the changes should only affect future activity generation
- And activities that have already been generated should retain their original assignments

## [F-SCH-DC-04]: Schedule Execution and Reminder Configuration

### User Story 1: Configure Execution and Reminder Periods
**As a** user,  
**I want to** configure execution and reminder periods for schedules,  
**So that** teams have sufficient notice of upcoming activities and clear deadlines.

**Acceptance Criteria:**
- Given I am creating or editing a schedule
- When I configure the execution and reminder settings
- Then I should be able to set the following fields:
  - Execution Before (number of days, mandatory) - defines the period within which the activity must be completed
  - Reminder Before (number of days, mandatory) - defines when notifications should be sent before the activity due date
- And the system should validate that both values are positive numbers
- And the settings should be saved with the schedule

### User Story 2: Understand Due Date Calculation
**As a** user,  
**I want to** understand how due dates are calculated for activities,  
**So that** I can set appropriate execution periods.

**Acceptance Criteria:**
- Given I am configuring execution periods for a schedule
- When I enter an execution before value
- Then the system should provide clear information about how this affects due dates
- And the system should explain that the due date is calculated as the activity generation date plus the execution before value
- And the system should provide examples of how this calculation works

## [F-SCH-DC-05]: Schedule Template Association

### User Story 1: Associate Templates with Schedule
**As a** user,  
**I want to** associate cost and checklist templates with schedules,  
**So that** standardized processes are followed for all activities.

**Acceptance Criteria:**
- Given I am creating or editing a schedule
- When I configure the template settings
- Then I should be able to select from the following fields:
  - Cost Template (dropdown from Cost Template master, conditional based on activity type)
  - Checklist Template (dropdown from Checklist Template master, conditional based on activity type)
- And if the activity type requires payment, a cost template must be selected
- And if the activity type requires a checklist, a checklist template must be selected
- And the system should validate that appropriate templates are selected based on activity type requirements
- And the selected templates should be saved with the schedule

### User Story 2: Attach Files to Schedule
**As a** user,  
**I want to** attach files to schedules,  
**So that** important documents are available to all activities generated from the schedule.

**Acceptance Criteria:**
- Given I am creating or editing a schedule
- When I configure the file attachments
- Then I should be able to upload one or more files
- And the system should validate that the file types and sizes are acceptable
- And the attached files should be saved with the schedule
- And the attached files should be available in all activities generated from the schedule

## [F-SCH-DC-06]: Schedule Management

### User Story 1: View Schedule List
**As a** user,  
**I want to** view a list of all schedules,  
**So that** I can see what schedules are available in the system.

**Acceptance Criteria:**
- Given I am logged in as a user with schedule viewing permissions
- When I navigate to the Schedule management screen
- Then I should see a list of all schedules with the following information:
  - Schedule name
  - Description
  - Activity Type
  - Start Date
  - Frequency
  - End date
- And I should be able to sort and filter the list
- And I should be able to search for specific schedules

### User Story 2: View Schedule Details
**As a** user,  
**I want to** view detailed information for a specific schedule,  
**So that** I can understand its configuration.

**Acceptance Criteria:**
- Given I am logged in as a user with schedule viewing permissions
- When I select a schedule from the list
- Then I should see all details of the schedule including:
  - Basic information (name, description, activity type, asset, location)
  - Timing settings (start date, frequency, end date, active status)
  - Assignment settings (user group)
  - Execution and reminder settings
  - Template associations (cost template, checklist template)
  - File attachments
- And I should be able to navigate back to the schedule list

### User Story 3: Edit Schedule
**As a** user,  
**I want to** edit existing schedules,  
**So that** I can update their configuration as requirements change.

**Acceptance Criteria:**
- Given I am logged in as a user with schedule editing permissions
- When I select a schedule to edit
- Then I should be able to modify all aspects of the schedule
- And the system should validate all changes according to the same rules as for new schedules
- And the changes should be saved to the system
- And the changes should only affect future activity generation
- And activities that have already been generated should not be affected by the changes

### User Story 4: Delete Schedule
**As a** user,  
**I want to** delete schedules that are no longer needed,  
**So that** I can keep the system clean and organized.

**Acceptance Criteria:**
- Given I am logged in as a user with schedule deletion permissions
- When I select a schedule to delete
- Then the system should check if the schedule has any active activities
- And if the schedule has no active activities, I should be able to delete it after confirmation
- And if the schedule has active activities, the system should prevent deletion and display an appropriate message
- And deleted schedules should no longer appear in the system
- And the system should confirm successful deletion