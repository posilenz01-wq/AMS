# Frontend Tasks for One-Off Activity Implementation

## UI Components

1. **Create OneOffActivityForm Component**
   - Create a new component in `frontend/src/components/activities/OneOffActivityForm/`
   - Implement form with the following fields:
     - Activity Name (text field, required, with uniqueness validation)
     - Asset ID (multi-select dropdown, required)
     - Activity Type (dropdown, required)
     - User Group (dropdown, required)
     - Start Date (date picker, required, with validation for future dates)
     - Execution before (number field, required)
     - Cost template (dropdown, optional)
     - Checklist template (dropdown, optional)
   - Add validation for all required fields
   - Implement form submission handling

2. **Update ActivityList Component**
   - Modify `frontend/src/components/activities/ActivityList.tsx` to handle one-off activities
   - Update the display to show "One-Off" instead of schedule name for one-off activities
   - Ensure proper sorting and filtering for one-off activities

3. **Update ActivityDetail Component**
   - Modify `frontend/src/components/activities/ActivityDetailsSection.tsx` to handle one-off activities
   - Update the display to show one-off activity specific information
   - Handle the case where schedule is null

4. **Add "Create One-Off Activity" Button**
   - Add button to the Activities list page
   - Add button to the Pending Activities page
   - Style and position the button consistently with other action buttons

## API Calls

1. **Update Activity Service**
   - Add method to `frontend/src/services/activityService.ts` for creating one-off activities
   - Implement proper error handling and response processing
   - Example:
   ```typescript
   createOneOffActivity: async (activityData: OneOffActivityData): Promise<ActivityDetail> => {
     const response = await api.post(
       ApiEndpoints.schedule.activities.createOneOff,
       activityData
     );
     return response.data;
   }
   ```

2. **Update API Endpoints**
   - Add new endpoint in `frontend/src/services/ApiUrls.ts` for one-off activity creation
   - Example:
   ```typescript
   activities: {
     // Existing endpoints...
     createOneOff: 'schedule/activities/create-one-off/',
   }
   ```

## User Flows

1. **Create New Page for One-Off Activity Creation**
   - Create a new page component in `frontend/src/pages/ScheduleManagement/OneOffActivityCreatePage.tsx`
   - Implement the page layout with the OneOffActivityForm component
   - Add navigation and routing in `App.tsx` or the router configuration
   - Add breadcrumbs and page title consistent with other pages

2. **Update Navigation**
   - Add menu item in the sidebar for creating one-off activities
   - Update `frontend/src/components/layout/Sidebar/Sidebar.tsx` to include the new menu item
   - Position it logically within the Schedule Management section

3. **Implement Form Submission and Feedback**
   - Handle form submission with loading state
   - Display success message on successful creation
   - Show validation errors for invalid inputs
   - Redirect to the activity detail page after successful creation

4. **Handle Multi-Asset Selection**
   - Implement UI for selecting multiple assets
   - Display confirmation if multiple assets are selected (will create multiple activities)
   - Show summary of created activities after submission

## Error Handling & Validation

1. **Implement Client-Side Validation**
   - Validate activity name uniqueness (may require API call)
   - Ensure start date is not in the past
   - Validate that all required fields are filled
   - Show appropriate error messages

2. **Handle API Errors**
   - Display meaningful error messages for API failures
   - Implement retry mechanism for transient errors
   - Preserve form data on failed submissions

## Dependencies & Assumptions

1. **Prerequisites**
   - Existing activity components and services
   - Backend API for one-off activity creation
   - Access to asset, activity type, and user group data

2. **Cross-team needs**
   - Coordination with backend team for API contract
   - Coordination with UX/UI team for design consistency