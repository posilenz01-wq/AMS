# Notification Module Separation Tasks

## Overview
This document outlines the tasks required to separate the notification module from the workflow module and update all references accordingly. The notification module is currently part of the workflow module but needs to be moved to its own dedicated module.

## Backend Tasks

### Database Changes
- [ ] Create migration to rename the notification tables:
  - Rename `workflows_notification` to `notifications_notification`
  - Rename `workflows_notificationpreference` to `notifications_notificationpreference`
  - Rename `workflows_notificationtemplate` to `notifications_notificationtemplate`
- [ ] Update related foreign key constraints in the database

### Model Changes
- [ ] Move notification models from `workflows/models_notification.py` to `notifications/models.py`:
  - `NotificationType` enum
  - `NotificationChannel` enum
  - `NotificationFrequency` enum
  - `NotificationStatus` enum
  - `NotificationPreference` model
  - `Notification` model
  - `NotificationTemplate` model
- [ ] Update model references in the notification models:
  - Update import statements
  - Update related_name attributes to avoid conflicts
  - Update Meta class attributes (app_label, etc.)

### Service Changes
- [ ] Move notification service from `workflows/services/notification_service.py` to `notifications/services.py`:
  - `NotificationService` class and all its methods
- [ ] Update import statements in the notification service
- [ ] Update references to workflow models in the notification service
- [ ] Add proper error handling for cross-module dependencies

### API Changes
- [ ] Move notification API views from `workflows/api/views/notifications.py` to `notifications/api/views.py`:
  - `NotificationListView`
  - `NotificationUnreadListView`
  - `NotificationUnreadCountView`
  - `NotificationMarkReadView`
  - `NotificationMarkAllReadView`
  - `NotificationPreferencesView`
  - `NotificationTestView`
- [ ] Update import statements in the notification API views
- [ ] Move notification URL patterns from `workflows/api/urls_notifications.py` to `notifications/api/urls.py`
- [ ] Update the main URLs configuration to use the new notification URLs
- [ ] Resolve URL routing conflict in `asset_management_system/urls.py`

### Workflow Module Updates
- [ ] Update import statements in workflow models to reference the new notification models
- [ ] Update references to notification models in workflow services
- [ ] Update references to notification models in workflow API views
- [ ] Add proper cross-module dependencies between workflows and notifications

### Schedule Module Updates
- [ ] Update import statements in schedule module to reference the new notification models
- [ ] Update references to notification models in schedule services
- [ ] Update references to notification service in schedule tasks
- [ ] Update deprecated notification endpoints in schedule views
- [ ] Ensure schedule-specific notification types are properly handled

### Signal Handlers
- [ ] Implement signal handlers in `notifications/signals.py` to handle workflow events
- [ ] Connect signal handlers to workflow models for notification generation

## Frontend Tasks

### API Integration
- [ ] Update API client to use the new notification endpoints
- [ ] Update notification service in the frontend to handle the new API structure
- [ ] Update notification-related components to use the new API endpoints
- [ ] Handle any changes in response format or authentication requirements

### UI Components
- [ ] Update notification list component to use the new API
- [ ] Update notification badge component to use the new API
- [ ] Update notification preferences component to use the new API
- [ ] Update any workflow components that interact with notifications
- [ ] Update schedule-related components that display notifications
- [ ] Ensure real-time notification updates continue to work

### Redux/State Management
- [ ] Update notification reducers to handle the new API responses
- [ ] Update notification actions to use the new API endpoints
- [ ] Ensure proper error handling for notification API calls

### Testing
- [ ] Test notification API endpoints
- [ ] Test notification UI components
- [ ] Test workflow integration with notifications
- [ ] Test schedule integration with notifications
- [ ] Verify that existing functionality is preserved
- [ ] Test notification preferences functionality

## Dependencies & Assumptions

### Prerequisites
- [ ] Backup the database before making any changes
- [ ] Create a feature branch for the notification module separation
- [ ] Ensure all tests are passing before starting the separation
- [ ] Document all modules that depend on the notification functionality (workflows, schedule, etc.)

### Cross-team Needs
- [ ] Coordinate with the frontend team for API endpoint changes
- [ ] Coordinate with the DevOps team for database migration planning
- [ ] Coordinate with the QA team for testing the changes
- [ ] Coordinate with the schedule module team to ensure their functionality is not disrupted

### Module Dependencies
- [ ] **Workflow Module**: Currently contains the notification models and services
- [ ] **Schedule Module**: Uses notification services for activity notifications and reminders
- [ ] **Frontend**: Uses notification APIs for displaying notifications and preferences

## Rollback Plan
- [ ] Document the current implementation for reference
- [ ] Create database snapshots before migrations
- [ ] Prepare rollback scripts for database changes
- [ ] Test the rollback procedure in a staging environment