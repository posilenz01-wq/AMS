# Backend Tasks for One-Off Activity Implementation

## API Endpoints

1. **Create a new endpoint for one-off activity creation**
   - Add a new endpoint to `ActivityViewSet` in `apps/schedule/views.py`
   - Method: POST
   - URL: `/api/v1/schedule/activities/create-one-off/`
   - Permissions: Authenticated users only

2. **Modify existing activity retrieval endpoints**
   - Update the activity list endpoint to include one-off activities
   - Update the pending activities endpoint to include one-off activities
   - Ensure proper filtering and sorting for one-off activities

## Database Changes

1. **Update Activity model**
   - Modify the `Activity` model in `apps/schedule/models.py` to make the `schedule` field optional (nullable)
   - Add a `is_one_off` boolean field to distinguish one-off activities from scheduled activities
   - Add appropriate database index for the new field

2. **Create database migration**
   - Generate migration file for the model changes
   - Test migration on development environment

## Business Logic

1. **Create ActivityOneOffSerializer**
   - Create a new serializer in `apps/schedule/serializers.py` for one-off activity creation
   - Include validation for required fields:
     - Activity Name (must be unique)
     - Asset ID (multi-select)
     - Activity Type
     - User Group
     - Start Date (must not be an older date)
     - Execution before (number of days)
     - Cost template (optional)
     - Checklist template (optional)

2. **Implement validation service**
   - Create or update validation service to validate one-off activity data
   - Ensure activity name uniqueness
   - Validate that start date is not in the past
   - Validate that referenced entities (assets, activity type, user group, templates) exist

3. **Update activity service**
   - Modify `ActivityService` in `apps/schedule/services/activity_service.py` to handle one-off activities
   - Add method for creating one-off activities
   - Ensure proper task ID generation for one-off activities
   - Handle multiple assets selection (create separate activities for each asset)

4. **Implement notification service integration**
   - Update notification creation for one-off activities
   - Ensure proper notification routing to user group members

## Dependencies & Assumptions

1. **Prerequisites**
   - Existing Activity model and related models (ActivityCost, ActivityChecklist, etc.)
   - Existing activity lifecycle management (status transitions, etc.)
   - Existing notification system

2. **Cross-team needs**
   - Coordination with frontend team for API contract
   - Coordination with QA team for testing scenarios