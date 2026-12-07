# Schedule Master Data Management Features

This document contains the features related to Schedule Master Data Management in the Asset Management System.

## Feature Overview

Schedule Master Data Management provides the foundation for creating and managing schedules by defining the types of activities that can be scheduled and the groups of users who can be assigned to these activities.

## Features

### [F-SCH-MD-01]: Activity Type Management

**Description:** Implement a comprehensive activity type management system that allows administrators to create, view, edit, and delete activity types that will be used in schedules.

**User Story:** As an admin user, I want to manage activity types with specific attributes so that I can define what activities can be scheduled.

**Acceptance Criteria:**
- Admin users can create new activity types with the following fields:
  - Activity Type (text)
  - Description (text)
  - Payment Required (yes/no)
  - Checklist Required (yes/no)
  - File Upload Required (yes/no)
- Admin users can view a list of all activity types with all attributes
- Admin users can edit existing activity types
- Admin users can delete activity types that are not in use
- Only activity types defined in this master will be available for selection when creating schedules
- The activity type list displays created by and created date information

**Dependencies:** User Management system for admin access control

**Priority:** H - Critical for schedule definition as activity types are mandatory for schedules

### [F-SCH-MD-02]: User Group Management

**Description:** Implement a comprehensive user group management system that allows administrators to create, view, edit, and delete user groups that will be assigned to schedules.

**User Story:** As an admin user, I want to manage user groups with specific users and asset access so that I can assign schedules to appropriate teams.

**Acceptance Criteria:**
- Admin users can create new user groups with the following fields:
  - User Group Name (text, mandatory)
  - Description (text, mandatory)
  - User List (multi-select dropdown of users, mandatory)
  - Is External (yes/no, mandatory)
  - Asset Locations (multi-select list of locations)
  - Asset Categories (multi-select list of categories)
- Admin users can view a list of all user groups with key attributes
- The user group list displays:
  - Group name
  - Description
  - Is External flag
  - Locations
  - Categories
  - Created by
  - Created On
- Admin users can edit existing user groups
- Admin users can delete user groups that are not assigned to any schedules
- Only user groups defined in this master will be available for assignment when creating schedules

**Dependencies:** 
- User Management system for user selection
- Asset Management system for location and category selection

**Priority:** H - Critical for schedule assignment as user groups are mandatory for schedules