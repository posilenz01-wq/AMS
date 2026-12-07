# Workflow Definition Framework Features

This document outlines the features related to the Workflow Definition Framework, which enables users to create and configure workflow templates for various events in the AMS system.

## Feature List

### [F-WFM-101]: Workflow Template Creation
**Description:** Functionality to create and name workflow templates for different organizational processes.
**User Story:** As a user with "Workflow Definition" access, I want to create workflow templates with specific names so that I can identify and manage them easily.
**Acceptance Criteria:**
- System allows creation of named workflow templates
- System validates template names for uniqueness
- System provides fields for template description
- System tracks creation and modification timestamps
- System allows templates to be marked as active/inactive
**Dependencies:** None
**Priority:** H - Foundation for all workflow functionality

### [F-WFM-102]: Role-Based Workflow Assignment
**Description:** Capability to assign specific user roles to workflows to control who can initiate processes.
**User Story:** As a workflow designer, I want to assign user roles to workflows so that only authorized users can initiate specific processes.
**User Story:** As a workflow designer, I want to assign user roles to workflows so that only authorized users can initiate specific processes.
**Acceptance Criteria:**
- System allows selection of multiple user roles for a workflow
- System displays all user roles defined for the organization
- System validates role assignments
- System enforces role restrictions during workflow execution
- System allows updating role assignments for existing workflows
**Dependencies:** F-WFM-101
**Priority:** H - Critical for security and access control

### [F-WFM-103]: Screen Selection for Workflows
**Description:** Functionality to select specific screens for workflow application.
**User Story:** As a system administrator, I want to select specific screens for workflow application so that I can control which system areas use workflow processes.
**Acceptance Criteria:**
- System provides selection of available screens (Add Location, Add/Modify User, Add Asset, Asset Disposal Form, Asset Transfer Form)
- System validates screen selection
- System allows updating screen selection for existing workflows
- System prevents duplicate workflows for the same screen and event combination
**Dependencies:** F-WFM-101
**Priority:** H - Required for workflow scope definition

### [F-WFM-104]: Event Type Configuration
**Description:** Capability to configure workflows for different event types.
**User Story:** As a process owner, I want to configure workflows for different events (Add, Update, Delete) so that I can control various types of changes.
**Acceptance Criteria:**
- System allows selection of event types (Add, Update, Delete)
- System validates event type selection
- System prevents duplicate workflows for the same screen, role, and event combination
- System allows updating event type for existing workflows
**Dependencies:** F-WFM-101, F-WFM-103
**Priority:** H - Required for workflow trigger definition

### [F-WFM-105]: Workflow Priority Setting
**Description:** Functionality to set workflow priorities to manage execution order.
**User Story:** As a workflow designer, I want to set workflow priorities so that I can manage the execution order of multiple applicable workflows.
**Acceptance Criteria:**
- System provides numeric priority field
- System uses priority to determine execution order when multiple workflows apply
- System allows updating priority for existing workflows
- System provides clear indication of priority in workflow listings
**Dependencies:** F-WFM-101
**Priority:** M - Important for workflow management but not critical for basic functionality