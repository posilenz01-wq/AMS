# Audit Request Management Features

This document outlines the features related to creating and managing audit requests within the Audit Management epic.

## Feature List

### [F-ADM-01]: Audit Request Creation
**Description:** Functionality to create new audit requests with specific parameters for asset verification.
**User Story:** As an audit manager, I want to create new audit requests so that I can initiate structured asset verification processes.
**Acceptance Criteria:**
- System provides a dedicated interface for creating audit requests
- System allows users to navigate to Audit -> Audit request -> Create option
- System captures all required audit parameters (name, dates, type, scope)
- System validates input data for completeness and correctness
- System confirms successful creation with a unique audit identifier
**Dependencies:** None
**Priority:** H - Critical for initiating the audit process

### [F-ADM-02]: Audit Type Configuration
**Description:** Functionality to configure audit types (Self/Aided) to determine assignment and access rules.
**User Story:** As an audit manager, I want to specify audit types so that I can assign appropriate responsibility for audit execution.
**Acceptance Criteria:**
- System supports two audit types: Self and Aided
- Self audit option allows any user with asset access to complete the audit
- Aided audit option requires assignment to a specific user
- System enforces appropriate access controls based on audit type
- System clearly indicates audit type in all relevant interfaces
**Dependencies:** F-ADM-01
**Priority:** H - Critical for proper audit assignment and access control

### [F-ADM-03]: Audit Scope Definition
**Description:** Functionality to define the scope of an audit by selecting specific assets or using filters.
**User Story:** As an audit manager, I want to define audit scope by selecting specific assets or using filters so that I can focus on relevant asset groups.
**Acceptance Criteria:**
- System supports two scope types: Specific Asset and Detailed Audit
- For Specific Asset option, system allows upload of file with asset identifiers or manual selection
- For Detailed Audit option, system provides filters for category, location, department, status, and condition
- System displays selected fields for audit in a multi-select dropdown
- System validates scope selection to ensure at least one asset is included
**Dependencies:** F-ADM-01
**Priority:** H - Critical for defining what assets will be audited

### [F-ADM-04]: Audit Request Management
**Description:** Functionality to view, edit, and delete audit requests.
**User Story:** As an audit manager, I want to view, edit, and delete audit requests so that I can manage the audit lifecycle.
**Acceptance Criteria:**
- System displays all created audit requests in Audit -> Audit Request page
- System shows key information (ID, name, type, dates, status, creator, creation date)
- System provides view option to see audit details in non-editable mode
- System provides edit option to update audit parameters before start date
- System provides delete option to remove audits that haven't started
- System prevents editing or deletion of audits that have started verification
**Dependencies:** F-ADM-01
**Priority:** H - Critical for managing audit requests throughout their lifecycle

### [F-ADM-05]: Re-verifier Assignment
**Description:** Functionality to assign re-verifiers to audit requests for secondary validation.
**User Story:** As an audit manager, I want to assign re-verifiers to audits so that I can implement dual control for critical asset verification.
**Acceptance Criteria:**
- System allows assignment of a re-verifier during audit request creation
- System displays list of eligible users for re-verifier selection
- System clearly indicates when a re-verifier is assigned to an audit
- System enforces re-verification workflow when a re-verifier is assigned
- System prevents audit completion until re-verification is complete
**Dependencies:** F-ADM-01
**Priority:** M - Important for governance but not required for all audits