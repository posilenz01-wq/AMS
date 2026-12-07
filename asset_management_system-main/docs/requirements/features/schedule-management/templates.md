# Schedule Template Management Features

This document contains the features related to Schedule Template Management in the Asset Management System.

## Feature Overview

Schedule Template Management provides a flexible system for creating standardized cost structures and checklists that can be reused across multiple schedules, ensuring consistency and reducing redundant data entry.

## Features

### [F-SCH-TM-01]: Cost Template Management

**Description:** Implement a comprehensive cost template management system that allows administrators to create, view, edit, and delete cost templates with custom cost labels that can be applied to schedules.

**User Story:** As an admin user, I want to create and manage cost templates with custom cost labels so that I can standardize cost tracking for scheduled activities.

**Acceptance Criteria:**
- Admin users can create new cost templates with the following fields:
  - Template Name (text, mandatory)
  - Cost Labels (dynamic fields that can be added as needed)
  - Mandatory Flag for each cost label (yes/no)
- Admin users can add as many cost placeholders/labels as needed for each template
- Admin users can specify which cost fields are mandatory for data entry
- Admin users can view a list of all cost templates
- Admin users can edit existing cost templates
- Admin users can delete cost templates that are not in use
- Cost templates can be selected when creating schedules
- When a cost template is applied to a schedule, all defined cost fields appear in the activity screen
- Mandatory cost fields must be completed before an activity can be closed

**Dependencies:** None

**Priority:** M - Important for standardized cost tracking across scheduled activities

### [F-SCH-TM-02]: Checklist Template Management

**Description:** Implement a comprehensive checklist template management system that allows administrators to create, view, edit, and delete checklist templates with custom checklist items that can be applied to schedules.

**User Story:** As an admin user, I want to create and manage checklist templates with custom checklist items so that I can standardize procedures for scheduled activities.

**Acceptance Criteria:**
- Admin users can create new checklist templates with the following fields:
  - Template Name (text, mandatory)
  - Checklist Questions/Items (dynamic fields that can be added as needed)
- Admin users can add as many checklist questions/items as needed for each template
- Admin users can view a list of all checklist templates
- Admin users can edit existing checklist templates
- Admin users can delete checklist templates that are not in use
- Checklist templates can be selected when creating schedules
- When a checklist template is applied to a schedule, all defined checklist items appear in the activity screen
- Users can mark checklist items as completed (yes/no) during activity execution
- The system should support a flexible number of checklist items per template

**Dependencies:** None

**Priority:** M - Important for standardized procedures across scheduled activities

### [F-SCH-TM-03]: Template Selection and Application

**Description:** Implement functionality that allows users to select and apply existing cost and checklist templates when creating or editing schedules.

**User Story:** As a user, I want to select from existing templates when creating schedules so that I can quickly apply standardized costs and checklists.

**Acceptance Criteria:**
- Users can select from a list of existing cost templates when creating or editing a schedule
- Users can select from a list of existing checklist templates when creating or editing a schedule
- The selected templates are automatically applied to all activities generated from the schedule
- The system validates that appropriate templates are selected based on the activity type requirements (e.g., if payment is required for an activity type, a cost template must be selected)
- Users can change template selections when editing a schedule
- Template changes apply to future activities but not to activities that have already been generated

**Dependencies:** 
- Cost Template Management (F-SCH-TM-01)
- Checklist Template Management (F-SCH-TM-02)
- Schedule Definition and Configuration (F-SCH-DC-01)

**Priority:** M - Important for efficient schedule creation and standardization