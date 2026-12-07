# Schedule Template Management User Stories

This document contains user stories for the Schedule Template Management features in the Asset Management System.

## [F-SCH-TM-01]: Cost Template Management

### User Story 1: Create Cost Template
**As an** admin user,  
**I want to** create cost templates with custom cost labels,  
**So that** I can standardize cost tracking for scheduled activities.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Cost Template management screen
- Then I should be able to create a new cost template with the following fields:
  - Template Name (mandatory)
  - Cost Labels (dynamic fields that can be added as needed)
  - Mandatory Flag for each cost label (yes/no)
- And I should be able to add as many cost placeholders/labels as needed
- And I should be able to specify which cost fields are mandatory for data entry
- And the system should validate that all required fields are completed
- And the new cost template should be saved to the system

### User Story 2: View Cost Templates
**As an** admin user,  
**I want to** view a list of all cost templates,  
**So that** I can see what cost templates are available in the system.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Cost Template management screen
- Then I should see a list of all cost templates
- And I should be able to view the details of each template including all cost labels
- And I should be able to sort and filter the list
- And I should be able to search for specific cost templates

### User Story 3: Edit Cost Template
**As an** admin user,  
**I want to** edit existing cost templates,  
**So that** I can update their structure as requirements change.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Cost Template management screen
- And I select an existing cost template to edit
- Then I should be able to modify all attributes of the cost template
- And I should be able to add, edit, or remove cost labels
- And I should be able to change which cost fields are mandatory
- And the system should validate that all required fields are completed
- And the changes should be saved to the system
- And the updated cost template should be reflected in all relevant parts of the system

### User Story 4: Delete Cost Template
**As an** admin user,  
**I want to** delete cost templates that are no longer needed,  
**So that** I can keep the system clean and organized.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Cost Template management screen
- And I select an existing cost template to delete
- Then the system should check if the cost template is in use
- And if the cost template is not in use, I should be able to delete it
- And if the cost template is in use, the system should prevent deletion and display an appropriate message
- And deleted cost templates should no longer appear in the system

## [F-SCH-TM-02]: Checklist Template Management

### User Story 1: Create Checklist Template
**As an** admin user,  
**I want to** create checklist templates with custom checklist items,  
**So that** I can standardize procedures for scheduled activities.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Checklist Template management screen
- Then I should be able to create a new checklist template with the following fields:
  - Template Name (mandatory)
  - Checklist Questions/Items (dynamic fields that can be added as needed)
- And I should be able to add as many checklist questions/items as needed
- And the system should validate that all required fields are completed
- And the new checklist template should be saved to the system

### User Story 2: View Checklist Templates
**As an** admin user,  
**I want to** view a list of all checklist templates,  
**So that** I can see what checklist templates are available in the system.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Checklist Template management screen
- Then I should see a list of all checklist templates
- And I should be able to view the details of each template including all checklist items
- And I should be able to sort and filter the list
- And I should be able to search for specific checklist templates

### User Story 3: Edit Checklist Template
**As an** admin user,  
**I want to** edit existing checklist templates,  
**So that** I can update their structure as requirements change.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Checklist Template management screen
- And I select an existing checklist template to edit
- Then I should be able to modify all attributes of the checklist template
- And I should be able to add, edit, or remove checklist items
- And the system should validate that all required fields are completed
- And the changes should be saved to the system
- And the updated checklist template should be reflected in all relevant parts of the system

### User Story 4: Delete Checklist Template
**As an** admin user,  
**I want to** delete checklist templates that are no longer needed,  
**So that** I can keep the system clean and organized.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Checklist Template management screen
- And I select an existing checklist template to delete
- Then the system should check if the checklist template is in use
- And if the checklist template is not in use, I should be able to delete it
- And if the checklist template is in use, the system should prevent deletion and display an appropriate message
- And deleted checklist templates should no longer appear in the system

## [F-SCH-TM-03]: Template Selection and Application

### User Story 1: Select Templates for Schedule
**As a** user,  
**I want to** select from existing cost and checklist templates when creating schedules,  
**So that** I can quickly apply standardized costs and checklists.

**Acceptance Criteria:**
- Given I am logged in as a user with schedule creation permissions
- When I am creating or editing a schedule
- Then I should be able to select from a list of existing cost templates
- And I should be able to select from a list of existing checklist templates
- And the system should validate that appropriate templates are selected based on the activity type requirements
- And if payment is required for the activity type, a cost template must be selected
- And if a checklist is required for the activity type, a checklist template must be selected
- And the selected templates should be saved with the schedule

### User Story 2: Apply Templates to Activities
**As a** system,  
**I want to** automatically apply selected templates to activities generated from a schedule,  
**So that** all activities follow the standardized structure.

**Acceptance Criteria:**
- Given a schedule has been created with selected cost and checklist templates
- When activities are generated from the schedule
- Then the selected templates should be automatically applied to all activities
- And all cost fields from the cost template should appear in the activity screen
- And all checklist items from the checklist template should appear in the activity screen
- And mandatory cost fields should be enforced during activity completion

### User Story 3: Update Template Selection
**As a** user,  
**I want to** change template selections when editing a schedule,  
**So that** I can update standardized processes as requirements change.

**Acceptance Criteria:**
- Given I am logged in as a user with schedule editing permissions
- When I am editing an existing schedule
- Then I should be able to change the selected cost template
- And I should be able to change the selected checklist template
- And the system should validate that appropriate templates are selected based on the activity type requirements
- And the updated template selections should be saved with the schedule
- And the changes should only apply to future activities generated from the schedule
- And activities that have already been generated should retain their original templates