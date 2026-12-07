# Schedule Master Data Management User Stories

This document contains user stories for the Schedule Master Data Management features in the Asset Management System.

## [F-SCH-MD-01]: Activity Type Management

### User Story 1: Create Activity Type
**As an** admin user,  
**I want to** create new activity types with specific attributes,  
**So that** I can define what types of activities can be scheduled in the system.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Activity Type management screen
- Then I should be able to create a new activity type with the following fields:
  - Activity Type name
  - Description
  - Payment Required flag (yes/no)
  - Checklist Required flag (yes/no)
  - File Upload Required flag (yes/no)
- And the system should validate that all required fields are completed
- And the new activity type should be saved to the system
- And the new activity type should be available for selection when creating schedules

### User Story 2: View Activity Types
**As an** admin user,  
**I want to** view a list of all activity types,  
**So that** I can see what activity types are available in the system.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Activity Type management screen
- Then I should see a list of all activity types with the following information:
  - Activity Type name
  - Description
  - Payment Required flag
  - Checklist Required flag
  - File Upload Required flag
  - Created by
  - Created Date
- And I should be able to sort and filter the list
- And I should be able to search for specific activity types

### User Story 3: Edit Activity Type
**As an** admin user,  
**I want to** edit existing activity types,  
**So that** I can update their attributes as requirements change.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Activity Type management screen
- And I select an existing activity type to edit
- Then I should be able to modify all attributes of the activity type
- And the system should validate that all required fields are completed
- And the changes should be saved to the system
- And the updated activity type should be reflected in all relevant parts of the system

### User Story 4: Delete Activity Type
**As an** admin user,  
**I want to** delete activity types that are no longer needed,  
**So that** I can keep the system clean and organized.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the Activity Type management screen
- And I select an existing activity type to delete
- Then the system should check if the activity type is in use
- And if the activity type is not in use, I should be able to delete it
- And if the activity type is in use, the system should prevent deletion and display an appropriate message
- And deleted activity types should no longer appear in the system

## [F-SCH-MD-02]: User Group Management

### User Story 1: Create User Group
**As an** admin user,  
**I want to** create new user groups with specific users and asset access,  
**So that** I can assign schedules to appropriate teams.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the User Group management screen
- Then I should be able to create a new user group with the following fields:
  - User Group Name (mandatory)
  - Description (mandatory)
  - User List (multi-select dropdown of users, mandatory)
  - Is External flag (yes/no, mandatory)
  - Asset Locations (multi-select list of locations)
  - Asset Categories (multi-select list of categories)
- And the system should validate that all mandatory fields are completed
- And the new user group should be saved to the system
- And the new user group should be available for selection when creating schedules

### User Story 2: View User Groups
**As an** admin user,  
**I want to** view a list of all user groups,  
**So that** I can see what user groups are available in the system.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the User Group management screen
- Then I should see a list of all user groups with the following information:
  - Group name
  - Description
  - Is External flag
  - Locations
  - Categories
  - Created by
  - Created On
- And I should be able to sort and filter the list
- And I should be able to search for specific user groups

### User Story 3: Edit User Group
**As an** admin user,  
**I want to** edit existing user groups,  
**So that** I can update their membership and access as requirements change.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the User Group management screen
- And I select an existing user group to edit
- Then I should be able to modify all attributes of the user group
- And the system should validate that all mandatory fields are completed
- And the changes should be saved to the system
- And the updated user group should be reflected in all relevant parts of the system

### User Story 4: Delete User Group
**As an** admin user,  
**I want to** delete user groups that are no longer needed,  
**So that** I can keep the system clean and organized.

**Acceptance Criteria:**
- Given I am logged in as an admin user
- When I navigate to the User Group management screen
- And I select an existing user group to delete
- Then the system should check if the user group is assigned to any schedules
- And if the user group is not assigned to any schedules, I should be able to delete it
- And if the user group is assigned to schedules, the system should prevent deletion and display an appropriate message
- And deleted user groups should no longer appear in the system