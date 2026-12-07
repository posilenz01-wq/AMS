# US-ADM-02: Configure Disposal Parameters

**User Story**: As a system administrator, I want to configure disposal parameters and settings, so that proper governance and authorization are maintained.

## Backend Tasks

### API Endpoints

1. **Create Disposal Configuration Endpoint**
   - Create `GET /api/asset-disposal/config` endpoint to retrieve current configuration
   - Create `POST /api/asset-disposal/config` endpoint to save disposal configuration
   - Implement permission checking for system administrator access
   - Return appropriate HTTP status codes (200 for success, 403 for unauthorized)

2. **Create Approval Thresholds Endpoint**
   - Create `GET /api/asset-disposal/thresholds` endpoint to retrieve thresholds
   - Create `POST /api/asset-disposal/thresholds` endpoint to save threshold values
   - Include validation for threshold values (must be positive numbers)

3. **Create Notification Settings Endpoint**
   - Create `GET /api/asset-disposal/notifications` endpoint to retrieve notification settings
   - Create `POST /api/asset-disposal/notifications` endpoint to save notification settings
   - Include validation for notification parameters

### Database Changes

1. **Create Disposal Configuration Table**
   - Create table to store disposal configuration settings
   - Fields: id, config_name, description, is_active, created_by, created_at, updated_by, updated_at
   - Create migration script for the new table

2. **Create Approval Thresholds Table**
   - Create table to store approval thresholds based on asset value
   - Fields: id, config_id, min_value, max_value, approval_required, created_at, updated_at
   - Create migration script for the new table

3. **Create Notification Settings Table**
   - Create table to store notification settings for disposal events
   - Fields: id, config_id, event_type, notification_type, recipient_role_id, created_at, updated_at
   - Create migration script for the new table

### Business Logic

1. **Implement Configuration Logic**
   ```
   function saveDisposalConfiguration(config) {
     validateDisposalConfig(config);
     const configId = saveConfigSettings(config.settings);
     saveApprovalThresholds(configId, config.thresholds);
     saveNotificationSettings(configId, config.notifications);
     return getDisposalConfiguration(configId);
   }
   ```

2. **Implement Approval Requirement Logic**
   ```
   function isApprovalRequired(assetValue) {
     const thresholds = getApprovalThresholds();
     for (const threshold of thresholds) {
       if (assetValue >= threshold.min_value && assetValue <= threshold.max_value) {
         return threshold.approval_required;
       }
     }
     return getDefaultApprovalRequirement();
   }
   ```

3. **Implement Notification Logic**
   ```
   function getNotificationRecipients(eventType) {
     const notificationSettings = getNotificationSettingsByEvent(eventType);
     return getUsersByRoles(notificationSettings.map(setting => setting.recipient_role_id));
   }
   ```

## Frontend Tasks

### UI Components

1. **Create Configuration Screen**
   - Create new page component for disposal configuration
   - Implement tabs for different configuration sections (General, Thresholds, Notifications)
   - Add save, cancel, and reset buttons

2. **Create Approval Thresholds Component**
   - Create component for managing value-based approval thresholds
   - Implement add/edit/delete functionality for thresholds
   - Include validation for overlapping ranges and missing ranges

3. **Create Notification Settings Component**
   - Create component for configuring notifications
   - Implement event type selection
   - Add recipient role selection
   - Include notification type options (email, in-app, etc.)

### API Calls

1. **Implement Configuration Retrieval**
   - Create service function to call `GET /api/asset-disposal/config`
   - Handle loading states and error states
   - Implement data transformation for UI display

2. **Implement Configuration Saving**
   - Create service function to call `POST /api/asset-disposal/config`
   - Implement validation before submission
   - Handle success and error responses with appropriate user feedback

3. **Implement Threshold Management**
   - Create service functions for threshold CRUD operations
   - Implement client-side validation for threshold values
   - Handle optimistic updates for better user experience

4. **Implement Notification Settings Management**
   - Create service functions for notification settings CRUD operations
   - Implement validation for notification parameters
   - Handle success and error states

### User Flows

1. **Implement Configuration Navigation**
   - Add route configuration for the disposal configuration screen
   - Implement permission-based route guard for system administrators
   - Add breadcrumb navigation for easy access

2. **Implement Form Validation**
   - Create validation rules for all configuration forms
   - Implement inline error messages for validation failures
   - Add confirmation dialogs for potentially disruptive changes

3. **Implement Configuration Testing**
   - Create a "Test Configuration" feature to simulate disposal processes
   - Allow administrators to visualize the configuration effects before saving
   - Provide feedback on potential issues with the configuration

## Dependencies & Assumptions

### Prerequisites

- User authentication system must be in place
- Role-based permission system must be implemented

### Cross-team Dependencies

- UI/UX team must provide mockups for the configuration screens
- Security team must approve the permission structure

## Implementation Notes

1. The disposal configuration should be flexible enough to support different organizational structures.
2. Value-based thresholds should allow for different approval requirements based on the financial impact.
3. The system should prevent configuration changes that would break existing disposal processes.
4. All configuration changes should be logged for audit purposes.
5. The configuration should be versioned to allow for rollback if needed.