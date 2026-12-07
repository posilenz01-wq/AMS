# RFID Integration and Mislocated Assets - Development Tasks

This document breaks down the RFID integration and mislocated asset detection user stories into specific, actionable tasks for frontend and backend developers.

## Overview

**Epic**: Floor Plan Integration - RFID and Mislocation Detection  
**User Stories**: US-FPI-09, US-FPI-10, US-FPI-11, US-FPI-12  
**Priority**: Medium to High  
**Estimated Effort**: 3-4 sprints

---

## US-FPI-09: Highlight Mislocated Assets

### Backend Tasks

#### Database Changes
- Create [`asset_mislocation_events`](backend/models/asset_mislocation.py:1) table:
  ```sql
  CREATE TABLE asset_mislocation_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id UUID NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    expected_location_id UUID NOT NULL REFERENCES locations(id),
    detected_location_id UUID REFERENCES locations(id),
    rfid_reader_id UUID REFERENCES rfid_readers(id),
    detection_timestamp TIMESTAMP NOT NULL,
    resolved_timestamp TIMESTAMP NULL,
    resolution_method VARCHAR(50), -- 'location_updated', 'asset_moved', 'manual_override'
    resolution_notes TEXT,
    severity_level VARCHAR(20) DEFAULT 'medium', -- 'low', 'medium', 'high', 'critical'
    is_resolved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    resolved_by UUID REFERENCES users(id),
    INDEX idx_asset_mislocation_asset_id (asset_id),
    INDEX idx_asset_mislocation_unresolved (is_resolved, detection_timestamp),
    INDEX idx_asset_mislocation_timestamp (detection_timestamp)
  );
  ```

- Create [`mislocation_highlighting_rules`](backend/models/mislocation_rules.py:1) table:
  ```sql
  CREATE TABLE mislocation_highlighting_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_type VARCHAR(100),
    location_type VARCHAR(100),
    severity_level VARCHAR(20) NOT NULL,
    highlight_color VARCHAR(7) NOT NULL, -- Hex color
    blink_enabled BOOLEAN DEFAULT FALSE,
    blink_interval_ms INTEGER DEFAULT 1000,
    warning_icon VARCHAR(50),
    tolerance_minutes INTEGER DEFAULT 30, -- Grace period before marking as mislocated
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
  );
  ```

#### API Endpoints
- **GET** [`/api/v1/floor-plans/{id}/mislocated-assets`](backend/api/mislocated_assets.py:1)
  - Get all mislocated assets for a floor plan
  - Include highlighting rules and severity levels
  - Support filtering by severity, asset type, detection time
  - Return asset positions and highlighting configuration

- **GET** [`/api/v1/assets/{id}/mislocation-status`](backend/api/mislocated_assets.py:50)
  - Get detailed mislocation information for specific asset
  - Include detection history, expected vs actual location
  - Return highlighting configuration and resolution options

- **POST** [`/api/v1/assets/{id}/resolve-mislocation`](backend/api/mislocated_assets.py:100)
  - Mark mislocation as resolved
  - Request schema: `{ resolution_method: string, notes?: string }`
  - Update asset location if needed
  - Log resolution action

- **GET** [`/api/v1/mislocation-highlighting-rules`](backend/api/mislocation_rules.py:1)
  - Get highlighting rules configuration
  - Support filtering by asset type, location type
  - Include default rules and custom overrides

- **PUT** [`/api/v1/mislocation-highlighting-rules/{id}`](backend/api/mislocation_rules.py:50)
  - Update highlighting rules
  - Request schema: `{ highlight_color?: string, blink_enabled?: boolean, severity_level?: string }`
  - Validate color codes and configuration

#### Business Logic
- **Mislocation Detection Service** [`detect_asset_mislocations()`](backend/services/mislocation_detection.py:1)
  - Process RFID detection events
  - Compare detected location with expected location from AMS
  - Apply tolerance rules and grace periods
  - Create mislocation events for discrepancies
  - Handle multiple simultaneous detections

- **Highlighting Rules Engine** [`apply_highlighting_rules()`](backend/services/highlighting_rules.py:1)
  - Determine highlighting configuration for mislocated assets
  - Apply rules based on asset type, location, severity
  - Handle custom rules and overrides
  - Calculate visual indicators (color, blink, icons)

- **Mislocation Resolution Service** [`resolve_mislocation()`](backend/services/mislocation_resolution.py:1)
  - Handle different resolution methods
  - Update asset locations in AMS if needed
  - Log resolution actions for audit
  - Notify relevant stakeholders

#### Dependencies & Assumptions
- **Prerequisites**: 
  - RFID integration system operational
  - Asset management system with location tracking
  - Real-time event processing capability
  - User notification system
- **Cross-team needs**: 
  - RFID team to provide detection event format
  - Asset management team to confirm location update procedures
  - Operations team to define severity levels and rules

### Frontend Tasks

#### UI Components
- **MislocatedAssetMarker Component** [`MislocatedAssetMarker.tsx`](frontend/components/FloorPlan/MislocatedAssetMarker.tsx:1)
  - Enhanced asset marker with highlighting capabilities
  - Support for colored borders, blinking animations, warning icons
  - Configurable highlighting based on severity level
  - Smooth animations and transitions
  - Performance optimization for multiple highlighted assets

- **MislocationHighlightingEngine Component** [`MislocationHighlightingEngine.tsx`](frontend/components/FloorPlan/MislocationHighlightingEngine.tsx:1)
  - Manage highlighting state for all assets on floor plan
  - Apply highlighting rules based on backend configuration
  - Handle animation timing and synchronization
  - Optimize performance for large numbers of highlighted assets

- **MislocationStatusPopup Component** [`MislocationStatusPopup.tsx`](frontend/components/FloorPlan/MislocationStatusPopup.tsx:1)
  - Enhanced asset popup with mislocation information
  - Show expected vs detected location
  - Display detection timestamp and duration
  - Provide resolution actions
  - Show mislocation history

- **MislocationLegend Component** [`MislocationLegend.tsx`](frontend/components/FloorPlan/MislocationLegend.tsx:1)
  - Visual legend explaining highlighting colors and symbols
  - Show severity levels and their meanings
  - Toggle highlighting on/off
  - Filter by severity level

#### API Calls
- **getMislocatedAssets()** [`mislocationApi.ts`](frontend/services/mislocationApi.ts:1)
  - GET request for mislocated assets on floor plan
  - Real-time updates via WebSocket or polling
  - Handle highlighting rule configuration

- **getAssetMislocationStatus()** [`mislocationApi.ts`](frontend/services/mislocationApi.ts:30)
  - GET detailed mislocation information for asset
  - Cache frequently accessed data
  - Handle loading and error states

- **resolveMislocation()** [`mislocationApi.ts`](frontend/services/mislocationApi.ts:60)
  - POST request to resolve mislocation
  - Update UI immediately on success
  - Handle different resolution methods

#### User Flows
- **Mislocation Visualization Flow**:
  1. Floor plan loads with assets
  2. System fetches mislocation data
  3. Mislocated assets appear with highlighting (colors, blinking, icons)
  4. User can see severity levels through visual indicators
  5. Legend explains highlighting meaning
  6. Real-time updates show new mislocations

- **Mislocation Investigation Flow**:
  1. User notices highlighted asset
  2. User hovers/clicks on mislocated asset
  3. Popup shows detailed mislocation information
  4. User sees expected vs detected location
  5. User can access resolution options
  6. User can view mislocation history

---

## US-FPI-10: RFID-Based Location Detection

### Backend Tasks

#### Database Changes
- Extend existing [`rfid_readers`](backend/apps/rfid/models.py:15) table:
  ```sql
  ALTER TABLE rfid_readers ADD COLUMN IF NOT EXISTS floor_plan_id UUID REFERENCES floor_plans(id);
  ALTER TABLE rfid_readers ADD COLUMN IF NOT EXISTS detection_zone_polygon JSONB;
  ALTER TABLE rfid_readers ADD COLUMN IF NOT EXISTS location_mapping_id UUID REFERENCES locations(id);
  ```

- Create [`rfid_detection_rules`](backend/models/rfid_detection_rules.py:1) table:
  ```sql
  CREATE TABLE rfid_detection_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    asset_type VARCHAR(100),
    location_type VARCHAR(100),
    tolerance_zone_meters DECIMAL(5,2) DEFAULT 5.0,
    detection_threshold_seconds INTEGER DEFAULT 30,
    grace_period_minutes INTEGER DEFAULT 5,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
  );
  ```

#### API Endpoints
- **GET** [`/api/v1/floor-plans/{id}/rfid-readers`](backend/api/rfid_floor_plan.py:1)
  - Get RFID readers mapped to floor plan
  - Include detection zones and status
  - Show connectivity status and last detection

- **PUT** [`/api/v1/rfid-readers/{id}/floor-plan-mapping`](backend/api/rfid_floor_plan.py:50)
  - Map RFID reader to floor plan location
  - Request schema: `{ floor_plan_id: string, detection_zone: Polygon, location_id: string }`
  - Validate detection zone coordinates

- **GET** [`/api/v1/rfid-detection-rules`](backend/api/rfid_detection_rules.py:1)
  - Get detection rules configuration
  - Support filtering by asset type, location type
  - Include tolerance and threshold settings

- **POST** [`/api/v1/rfid-detection-rules`](backend/api/rfid_detection_rules.py:50)
  - Create new detection rule
  - Request schema: `{ name: string, asset_type?: string, tolerance_zone_meters: number, detection_threshold_seconds: number }`

- **GET** [`/api/v1/rfid-readers/{id}/diagnostics`](backend/api/rfid_diagnostics.py:1)
  - Get RFID reader diagnostic information
  - Include connectivity status, last heartbeat, error logs
  - Show detection statistics and performance metrics

#### Business Logic
- **RFID Location Mapping Service** [`map_rfid_to_floor_plan()`](backend/services/rfid_location_mapping.py:1)
  - Associate RFID readers with floor plan locations
  - Validate detection zone polygons
  - Handle reader location updates
  - Maintain mapping consistency

- **Detection Rules Engine** [`apply_detection_rules()`](backend/services/rfid_detection_rules.py:1)
  - Process RFID detection events against configured rules
  - Apply tolerance zones and time thresholds
  - Handle different asset types and location types
  - Generate mislocation events based on rule violations

- **RFID Connectivity Monitor** [`monitor_rfid_connectivity()`](backend/services/rfid_connectivity.py:1)
  - Monitor RFID reader connectivity status
  - Detect communication failures
  - Generate alerts for offline readers
  - Provide diagnostic information

- **EPC Asset Matching Service** [`match_epc_to_asset()`](backend/services/epc_matching.py:1)
  - Match RFID EPC IDs to assets using [`rfid_epc_id`](backend/apps/assets/models.py:195) field
  - Handle multiple EPC IDs per asset
  - Validate EPC format and checksums
  - Cache EPC-to-asset mappings for performance

#### Dependencies & Assumptions
- **Prerequisites**: 
  - RFID middleware system operational
  - RFID readers deployed and configured
  - Network connectivity to all readers
  - Asset EPC ID data populated in AMS
- **Cross-team needs**: 
  - RFID infrastructure team for reader deployment
  - Network team for connectivity requirements
  - Asset management team for EPC ID data quality

### Frontend Tasks

#### UI Components
- **RFIDReaderMap Component** [`RFIDReaderMap.tsx`](frontend/components/FloorPlan/RFIDReaderMap.tsx:1)
  - Visual representation of RFID readers on floor plan
  - Show detection zones as overlays
  - Display reader status (online/offline/error)
  - Interactive configuration of detection zones

- **RFIDReaderStatus Component** [`RFIDReaderStatus.tsx`](frontend/components/FloorPlan/RFIDReaderStatus.tsx:1)
  - Status panel showing all RFID readers
  - Connectivity indicators and last heartbeat
  - Error alerts and diagnostic information
  - Quick actions for reader management

- **DetectionRulesManager Component** [`DetectionRulesManager.tsx`](frontend/components/RFID/DetectionRulesManager.tsx:1)
  - Interface for managing detection rules
  - Form for creating/editing rules
  - Preview of rule effects
  - Bulk operations for multiple rules

- **RFIDDiagnostics Component** [`RFIDDiagnostics.tsx`](frontend/components/RFID/RFIDDiagnostics.tsx:1)
  - Diagnostic dashboard for RFID system
  - Reader performance metrics
  - Detection statistics and trends
  - Troubleshooting tools and guides

#### API Calls
- **getRFIDReaders()** [`rfidApi.ts`](frontend/services/rfidApi.ts:1)
  - GET request for RFID readers on floor plan
  - Include status and diagnostic information
  - Real-time updates for connectivity status

- **updateReaderMapping()** [`rfidApi.ts`](frontend/services/rfidApi.ts:30)
  - PUT request to update reader floor plan mapping
  - Handle detection zone configuration
  - Validate mapping data

- **getDetectionRules()** [`rfidApi.ts`](frontend/services/rfidApi.ts:60)
  - GET request for detection rules
  - Cache rules configuration
  - Handle rule updates and notifications

#### User Flows
- **RFID Configuration Flow**:
  1. Administrator opens floor plan with RFID configuration mode
  2. System shows available RFID readers
  3. Administrator drags readers to floor plan positions
  4. Administrator draws detection zones for each reader
  5. System validates configuration and saves mapping
  6. Administrator tests connectivity and detection

- **Detection Rules Management Flow**:
  1. Administrator opens detection rules interface
  2. System shows current rules and their effects
  3. Administrator creates/modifies rules
  4. System previews rule impact on current assets
  5. Administrator saves rules and monitors results

---

## US-FPI-11: Mislocated Asset Management

### Backend Tasks

#### API Endpoints
- **GET** [`/api/v1/mislocated-assets`](backend/api/mislocation_management.py:1)
  - Get all mislocated assets across system
  - Support filtering by location, asset type, severity, time range
  - Include resolution status and assignment information
  - Pagination and sorting support

- **GET** [`/api/v1/mislocated-assets/analytics`](backend/api/mislocation_analytics.py:1)
  - Get mislocation analytics and trends
  - Include frequency analysis, pattern detection
  - Asset and location-based statistics
  - Resolution time metrics

- **POST** [`/api/v1/mislocated-assets/bulk-resolve`](backend/api/mislocation_management.py:100)
  - Bulk resolve multiple mislocations
  - Request schema: `{ asset_ids: string[], resolution_method: string, notes?: string }`
  - Handle batch processing and error reporting

- **PUT** [`/api/v1/mislocated-assets/{id}/assign`](backend/api/mislocation_management.py:150)
  - Assign mislocation resolution to personnel
  - Request schema: `{ assigned_to: string, priority: string, due_date?: string }`
  - Send notifications to assigned personnel

#### Business Logic
- **Mislocation Analytics Service** [`analyze_mislocation_patterns()`](backend/services/mislocation_analytics.py:1)
  - Analyze mislocation trends and patterns
  - Identify frequently mislocated assets
  - Calculate resolution time metrics
  - Generate insights and recommendations

- **Resolution Workflow Service** [`manage_resolution_workflow()`](backend/services/resolution_workflow.py:1)
  - Handle mislocation resolution assignments
  - Track resolution progress and deadlines
  - Send notifications and reminders
  - Escalate overdue resolutions

- **Prevention Service** [`implement_prevention_measures()`](backend/services/mislocation_prevention.py:1)
  - Implement preventive measures based on patterns
  - Configure alerts for high-risk assets/locations
  - Set up approval workflows for asset movements
  - Monitor compliance with location policies

#### Dependencies & Assumptions
- **Prerequisites**: 
  - Workflow management system
  - Notification system (email, SMS, in-app)
  - Analytics and reporting infrastructure
  - User assignment and role management
- **Cross-team needs**: 
  - Operations team to define resolution workflows
  - Management team for escalation procedures
  - Analytics team for reporting requirements

### Frontend Tasks

#### UI Components
- **MislocationDashboard Component** [`MislocationDashboard.tsx`](frontend/components/Mislocation/MislocationDashboard.tsx:1)
  - Overview dashboard for all mislocations
  - Key metrics and trends visualization
  - Quick actions and filters
  - Real-time updates and alerts

- **MislocationList Component** [`MislocationList.tsx`](frontend/components/Mislocation/MislocationList.tsx:1)
  - Tabular list of mislocated assets
  - Advanced filtering and sorting
  - Bulk selection and actions
  - Export functionality

- **MislocationAnalytics Component** [`MislocationAnalytics.tsx`](frontend/components/Mislocation/MislocationAnalytics.tsx:1)
  - Charts and graphs for mislocation trends
  - Pattern analysis visualization
  - Asset and location performance metrics
  - Drill-down capabilities

- **ResolutionWorkflow Component** [`ResolutionWorkflow.tsx`](frontend/components/Mislocation/ResolutionWorkflow.tsx:1)
  - Workflow interface for resolution management
  - Assignment and tracking functionality
  - Progress indicators and status updates
  - Communication tools

#### API Calls
- **getMislocatedAssets()** [`mislocationManagementApi.ts`](frontend/services/mislocationManagementApi.ts:1)
  - GET request for mislocated assets list
  - Advanced filtering and pagination
  - Real-time updates

- **getMislocationAnalytics()** [`mislocationManagementApi.ts`](frontend/services/mislocationManagementApi.ts:30)
  - GET request for analytics data
  - Cache analytics results
  - Handle data visualization requirements

- **bulkResolveMislocations()** [`mislocationManagementApi.ts`](frontend/services/mislocationManagementApi.ts:60)
  - POST request for bulk resolution
  - Progress tracking for batch operations
  - Error handling and reporting

#### User Flows
- **Mislocation Management Flow**:
  1. Manager opens mislocation dashboard
  2. System shows overview of current mislocations
  3. Manager filters by priority or location
  4. Manager selects assets for resolution
  5. Manager assigns resolution tasks to personnel
  6. System tracks progress and sends notifications

- **Analytics and Prevention Flow**:
  1. Manager reviews mislocation analytics
  2. System identifies patterns and trends
  3. Manager implements preventive measures
  4. System monitors effectiveness of measures
  5. Manager adjusts policies based on results

---

## US-FPI-12: Entitlements and Access Control

### Backend Tasks

#### Database Changes
- Create [`floor_plan_permissions`](backend/models/floor_plan_permissions.py:1) table:
  ```sql
  CREATE TABLE floor_plan_permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    permission_type VARCHAR(50) NOT NULL, -- 'view', 'upload', 'mark_sublocations', 'manage_rfid'
    location_id UUID REFERENCES locations(id), -- NULL for global permissions
    floor_plan_id UUID REFERENCES floor_plans(id), -- NULL for location-level permissions
    granted_by UUID REFERENCES users(id),
    granted_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP NULL,
    is_active BOOLEAN DEFAULT TRUE,
    UNIQUE(user_id, permission_type, location_id, floor_plan_id)
  );
  ```

- Create [`floor_plan_access_logs`](backend/models/floor_plan_access_logs.py:1) table:
  ```sql
  CREATE TABLE floor_plan_access_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    floor_plan_id UUID REFERENCES floor_plans(id),
    action VARCHAR(100) NOT NULL, -- 'view', 'upload', 'edit', 'delete', 'mark_sublocation'
    location_id UUID REFERENCES locations(id),
    ip_address INET,
    user_agent TEXT,
    success BOOLEAN NOT NULL,
    failure_reason TEXT,
    timestamp TIMESTAMP DEFAULT NOW(),
    INDEX idx_floor_plan_access_logs_user_id (user_id),
    INDEX idx_floor_plan_access_logs_timestamp (timestamp),
    INDEX idx_floor_plan_access_logs_action (action)
  );
  ```

#### API Endpoints
- **GET** [`/api/v1/floor-plans/permissions/check`](backend/api/floor_plan_permissions.py:1)
  - Check user permissions for floor plan operations
  - Query params: `action`, `floor_plan_id`, `location_id`
  - Return permission status and required permissions

- **POST** [`/api/v1/floor-plans/permissions/grant`](backend/api/floor_plan_permissions.py:50)
  - Grant floor plan permissions to user
  - Request schema: `{ user_id: string, permission_type: string, location_id?: string, expires_at?: string }`
  - Validate granting user has permission to grant

- **GET** [`/api/v1/floor-plans/access-logs`](backend/api/floor_plan_access_logs.py:1)
  - Get access logs for audit purposes
  - Support filtering by user, action, time range
  - Include success/failure statistics

- **GET** [`/api/v1/users/{id}/floor-plan-permissions`](backend/api/floor_plan_permissions.py:100)
  - Get all floor plan permissions for a user
  - Include inherited permissions from roles
  - Show effective permissions with location hierarchy

#### Business Logic
- **Permission Validation Service** [`validate_floor_plan_permission()`](backend/services/floor_plan_permissions.py:1)
  - Check if user has required permission for action
  - Handle location-based access control
  - Consider asset visibility permissions for sub-location marking
  - Validate permission hierarchy and inheritance

- **Access Control Middleware** [`floor_plan_access_control()`](backend/middleware/floor_plan_access.py:1)
  - Intercept floor plan API requests
  - Validate permissions before processing
  - Log access attempts for audit
  - Handle permission errors gracefully

- **Permission Inheritance Service** [`calculate_effective_permissions()`](backend/services/permission_inheritance.py:1)
  - Calculate effective permissions from roles and direct grants
  - Handle location hierarchy permissions
  - Consider time-based permission expiration
  - Cache permission calculations for performance

#### Dependencies & Assumptions
- **Prerequisites**: 
  - Existing user management and role system
  - Location-based access control system
  - Asset visibility permission system
  - Audit logging infrastructure
- **Cross-team needs**: 
  - Security team to define permission model
  - User management team for role integration
  - Compliance team for audit requirements

### Frontend Tasks

#### UI Components
- **PermissionGuard Component** [`PermissionGuard.tsx`](frontend/components/FloorPlan/PermissionGuard.tsx:1)
  - Wrapper component to check permissions before rendering
  - Handle different permission types and levels
  - Show appropriate error messages for denied access
  - Graceful degradation for limited permissions

- **FloorPlanPermissionManager Component** [`FloorPlanPermissionManager.tsx`](frontend/components/Admin/FloorPlanPermissionManager.tsx:1)
  - Interface for managing floor plan permissions
  - User search and selection
  - Permission type selection and configuration
  - Bulk permission operations

- **AccessDeniedMessage Component** [`AccessDeniedMessage.tsx`](frontend/components/FloorPlan/AccessDeniedMessage.tsx:1)
  - User-friendly access denied messages
  - Explain required permissions
  - Provide contact information for access requests
  - Suggest alternative actions if available

- **PermissionIndicator Component** [`PermissionIndicator.tsx`](frontend/components/FloorPlan/PermissionIndicator.tsx:1)
  - Visual indicators for user's current permissions
  - Show available actions based on permissions
  - Disable/hide restricted functionality
  - Tooltip explanations for permission requirements

#### API Calls
- **checkPermission()** [`permissionApi.ts`](frontend/services/permissionApi.ts:1)
  - GET request to check specific permissions
  - Cache permission results for performance
  - Handle permission changes and updates

- **getUserPermissions()** [`permissionApi.ts`](frontend/services/permissionApi.ts:30)
  - GET request for user's floor plan permissions
  - Include effective permissions calculation
  - Real-time updates for permission changes

#### User Flows
- **Permission-Based Access Flow**:
  1. User attempts to access floor plan feature
  2. System checks user permissions
  3. If authorized: feature loads normally
  4. If denied: system shows appropriate error message
  5. User can request access or contact administrator
  6. All attempts logged for audit

- **Permission Management Flow**:
  1. Administrator opens permission management interface
  2. Administrator searches for user
  3. Administrator selects permission types and scope
  4. System validates administrator's authority to grant
  5. Permissions granted and user notified
  6. Changes logged for audit trail

---

## Implementation Dependencies

### Prerequisites
1. **RFID Infrastructure**: Deployed RFID readers with network connectivity
2. **Real-time Processing**: Event streaming system for RFID detections
3. **Notification System**: Email, SMS, and in-app notification capabilities
4. **Analytics Platform**: Data warehouse and reporting infrastructure
5. **Permission System**: Existing user management and role-based access control

### Cross-team Dependencies
1. **RFID Infrastructure Team**: 
   - Reader deployment and configuration
   - Network connectivity and security
   - Hardware maintenance and support

2. **Security Team**: 
   - Permission model design and approval
   - Access control policies
   - Audit logging requirements

3. **Operations Team**: 
   - Mislocation resolution workflows
   - Escalation procedures and responsibilities
   - Performance metrics and SLAs

4. **Analytics Team**: 
   - Reporting requirements and formats
   - Data retention policies
   - Performance monitoring and alerting

### Technical Assumptions
1. RFID readers will have reliable network connectivity
2. Asset EPC ID data is accurate and up-to-date in AMS
3. Real-time processing can handle expected detection volume
4. Users will primarily manage mislocations on desktop interfaces
5. Permission changes will be infrequent and can use cached data

---

## Testing Strategy

### Backend Testing
- **Unit Tests**: Permission validation, RFID detection processing, mislocation algorithms
- **Integration Tests**: RFID reader communication, permission enforcement, notification delivery
- **Performance Tests**: High-volume RFID detection processing, permission checking at scale
- **Security Tests**: Permission bypass attempts, access control validation

### Frontend Testing
- **Component Tests**: Permission guards, highlighting components, management interfaces
- **Integration Tests**: Permission-based feature access, RFID status monitoring
- **Performance Tests**: Real-time highlighting updates, large-scale asset visualization
- **Accessibility Tests**: Screen reader support for alerts and status indicators

### End-to-End Testing
- **RFID Integration**: Complete detection-to-highlighting workflow
- **Permission Enforcement**: Access control across all floor plan features
- **Mislocation Management**: Detection, highlighting, resolution, and analytics
- **Multi-user Scenarios**: Concurrent access with different permission levels

---

## Deployment Considerations

### RFID Integration
- Coordinate with RFID infrastructure team for reader configuration
- Test connectivity and data flow before production deployment
- Plan for gradual rollout to validate detection accuracy
- Monitor performance impact of real-time processing

### Permission System
- Migrate existing permissions to new floor plan permission model
- Test permission inheritance and hierarchy calculations
- Validate integration with existing user management system
- Plan for permission data migration and cleanup

### Performance and Monitoring
- Set up monitoring for RFID detection processing
- Monitor permission checking performance and caching effectiveness
- Implement alerting for system failures and connectivity issues
- Plan for scaling based on number of readers and detection volume

### Security and Compliance
- Implement audit logging for all floor plan access and modifications
- Ensure compliance with data retention and privacy policies
- Test security controls and access restrictions
- Plan for regular security reviews and permission audits