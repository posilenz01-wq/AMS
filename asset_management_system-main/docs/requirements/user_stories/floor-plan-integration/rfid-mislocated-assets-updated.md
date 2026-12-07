# RFID Integration and Mislocated Assets User Stories (Updated)

This document contains updated user stories for RFID integration focused on highlighting mislocated assets based on the new functional requirements v0.3.

## US-FPI-09: Highlight Mislocated Assets

**As an** operations manager,  
**I want to** visually identify assets that are placed in incorrect physical locations on floor plans,  
**So that** I can quickly spot and correct location discrepancies.

### Acceptance Criteria

**Given** the AMS system has identified assets in incorrect physical locations  
**When** I view the floor plan  
**Then** I should be able to see:
- Mislocated assets highlighted with special visual indicators
- Clear distinction between correctly located and mislocated assets
- Visual highlighting that draws attention to problem assets
- Consistent highlighting behavior across all floor plans

**Given** assets are identified as mislocated  
**When** the system applies visual highlighting  
**Then** the highlighting should include:
- **Special color border**: Assets with colored borders (e.g., red) to indicate incorrect location
- **Blinking icon**: Animated indicators to draw immediate attention
- **Warning indicator overlay**: Warning symbols or icons overlaid on asset markers
- Customizable highlighting options for different severity levels

**Given** I want to understand why an asset is marked as mislocated  
**When** I interact with a highlighted asset  
**Then** I should be able to:
- Hover over the asset to see mislocated status information
- View the expected location vs. actual detected location
- See when the mislocation was first detected
- Access additional details about the location discrepancy
- Understand the source of the mislocation detection (e.g., RFID readers)

**Given** mislocated assets are corrected  
**When** the asset location is updated or physically moved  
**Then** the system should:
- Remove the highlighting once the location is corrected
- Update the visual display in real-time or near real-time
- Log the correction action and timestamp
- Maintain history of mislocation events for analysis

### Dependencies
- Integration with RFID detection system
- Asset location validation algorithms
- Real-time or near real-time data updates
- Visual highlighting components

### Priority
**High** - Critical for maintaining location accuracy

---

## US-FPI-10: RFID-Based Location Detection

**As a** system administrator,  
**I want to** integrate RFID readers with the floor plan system to detect asset mislocations,  
**So that** the system can automatically identify when assets are not in their expected locations.

### Acceptance Criteria

**Given** RFID readers are deployed throughout the facility  
**When** I configure RFID integration  
**Then** I should be able to:
- Map RFID reader locations to specific areas on floor plans
- Configure detection zones for each RFID reader
- Set up communication between RFID readers and the floor plan system
- Define rules for determining when an asset is mislocated
- Test RFID reader connectivity and data flow

**Given** RFID readers detect asset tags  
**When** tag data is received  
**Then** the system should:
- Match EPC IDs to assets in the database using the [`rfid_epc_id`](../../../../backend/apps/assets/models.py:195) field
- Compare detected location with expected location from AMS
- Determine if the asset is in the correct location based on configured rules
- Flag assets as mislocated when discrepancies are detected
- Process multiple simultaneous tag detections efficiently

**Given** I want to configure mislocation detection rules  
**When** I set up location validation  
**Then** I should be able to:
- Define tolerance zones around expected locations
- Set up time-based rules (e.g., how long before marking as mislocated)
- Configure different rules for different asset types
- Set up exceptions for assets that are allowed to move freely
- Adjust sensitivity to reduce false positives

**Given** RFID readers experience connectivity issues  
**When** communication problems occur  
**Then** the system should:
- Detect reader connectivity problems automatically
- Alert administrators to hardware or network issues
- Continue operating with available readers
- Provide diagnostic information for troubleshooting
- Log reader status and connectivity events

### Dependencies
- RFID hardware infrastructure
- RFID middleware integration
- Network connectivity to readers
- Asset database with RFID EPC IDs

### Priority
**Medium** - Important for automated detection but requires RFID infrastructure

---

## US-FPI-11: Mislocated Asset Management

**As a** facility manager,  
**I want to** manage and resolve mislocated asset situations,  
**So that** I can maintain accurate asset location data and improve operational efficiency.

### Acceptance Criteria

**Given** I have mislocated assets displayed on the floor plan  
**When** I need to resolve mislocation issues  
**Then** I should be able to:
- View a list of all currently mislocated assets
- Filter mislocated assets by location, type, or severity
- Sort mislocated assets by detection time or priority
- Access detailed information about each mislocation
- Initiate corrective actions directly from the floor plan interface

**Given** I want to correct a mislocated asset  
**When** I take corrective action  
**Then** I should be able to:
- Update the asset's expected location in AMS to match its physical location
- Physically move the asset and update its location accordingly
- Mark the mislocation as resolved with notes about the action taken
- Assign responsibility for resolving the mislocation to specific personnel
- Set up follow-up actions or reminders if needed

**Given** I need to analyze mislocation patterns  
**When** I review mislocation data  
**Then** I should be able to:
- View historical mislocation trends and patterns
- Identify assets that are frequently mislocated
- Analyze common causes of mislocations
- Generate reports on mislocation resolution times
- Track improvement in location accuracy over time

**Given** I want to prevent future mislocations  
**When** I implement preventive measures  
**Then** I should be able to:
- Set up alerts for specific assets or locations prone to mislocations
- Configure automatic notifications to relevant personnel
- Implement approval workflows for asset movements
- Create location-specific rules and restrictions
- Monitor compliance with location management policies

### Dependencies
- Asset management system integration
- Workflow and notification systems
- Reporting and analytics capabilities
- User permission and role management

### Priority
**Medium** - Important for operational efficiency but dependent on core functionality

---

## US-FPI-12: Entitlements and Access Control

**As a** system administrator,  
**I want to** control access to floor plan features based on user permissions and location access,  
**So that** I can ensure proper security and data protection.

### Acceptance Criteria

**Given** I am configuring user access to floor plan features  
**When** I set up permissions  
**Then** I should be able to:
- Define permission levels for different floor plan operations
- Control who can upload floor plans (Permission + Location access)
- Control who can view floor plans (Permission + Location access)
- Control who can mark sub-locations (Permission + Location access + Asset visibility)
- Integrate with existing AMS permission system

**Given** a user attempts to access floor plan features  
**When** the system checks permissions  
**Then** it should:
- Verify the user has the required functional permission
- Check if the user has access to the specific location
- For sub-location marking: Verify asset visibility permissions
- Allow or deny access based on all required permissions
- Log access attempts for audit purposes

**Given** users have different roles and responsibilities  
**When** I configure role-based access  
**Then** I should be able to:
- Set up different permission combinations for different user roles
- Ensure facility managers have appropriate access to manage floor plans
- Restrict sensitive location information based on security requirements
- Allow read-only access for users who only need to view information
- Implement hierarchical permissions based on organizational structure

**Given** I need to maintain security and compliance  
**When** managing floor plan access  
**Then** the system should:
- Maintain audit logs of all floor plan access and modifications
- Ensure sensitive location information is protected
- Support compliance with organizational security policies
- Provide reporting on user access patterns and permissions
- Enable quick revocation of access when needed

### Dependencies
- Integration with AMS user management and permission system
- Location-based access control
- Audit logging system
- Role-based access control framework

### Priority
**Medium** - Important for security but dependent on existing permission systems