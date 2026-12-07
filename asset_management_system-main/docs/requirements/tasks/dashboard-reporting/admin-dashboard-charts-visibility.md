# Admin Dashboard Charts Visibility

## User Story
As an admin user, I want to see all dashboard charts by default so that I can monitor the system without additional configuration.

## Acceptance Criteria
- All dashboard charts should be visible by default for admin users
- No manual configuration should be required for admin users to see all charts
- The charts should display properly with correct data

## Problem Analysis
After analyzing the current dashboard implementation, several issues were identified that prevent charts from being displayed by default for admin users:

1. **Limited Default Visibility**: When a user first accesses the dashboard, the system creates default preferences showing only the first 4 charts.
2. **Permission Configuration**: The permission system might not correctly identify admin users in production mode.
3. **Frontend Filtering**: The frontend code further filters visible charts to only include specific types.

## Tasks

### Backend Tasks

#### 1. Ensure Chart Configurations Exist
- **API endpoints**: N/A (uses management command)
- **Database changes**: Ensure `DashboardChartConfig` records exist
- **Business logic**: 
  - Run the `initialize_dashboard_charts.py` management command
  - Verify all chart configurations have the correct `required_permission` values
- **Prerequisites**: None

#### 2. Modify Default User Preferences Logic
- **API endpoints**: `GET /reporting/dashboard/config/`
- **Database changes**: Update how `UserDashboardPreferences` are created
- **Business logic**:
  - Update `DashboardConfigAPIView.get` method to show all charts for admin users
  - Modify the line `visible_charts = [chart["chartType"] for chart in visible_charts[:4]]` to check if the user is an admin
  - If user is admin, use all charts instead of just the first 4
- **Prerequisites**: None

```python
# Pseudocode for the change
user_prefs, created = UserDashboardPreferences.objects.get_or_create(
    user=user,
    defaults={
        "layout_type": "grid",
        # If user is admin, use all charts, otherwise use first 4
        "visible_charts": [chart["chartType"] for chart in visible_charts] if user.is_admin() else [chart["chartType"] for chart in visible_charts[:4]],
        "refresh_interval": 300,
    }
)
```

#### 3. Update Permission Handling
- **API endpoints**: All dashboard endpoints
- **Database changes**: None
- **Business logic**:
  - Ensure `HasDashboardAccess` permission class works correctly in production mode
  - Modify the development mode override to ensure it still works for admin users
  - Verify the role checking logic properly identifies admin users
- **Prerequisites**: None

#### 4. Add Admin User Detection
- **API endpoints**: `GET /reporting/dashboard/charts/<chart_type>/`
- **Database changes**: None
- **Business logic**:
  - Add explicit admin user detection in the `get_visible_charts_for_user` method
  - Ensure admin users get all charts regardless of other permission checks
- **Prerequisites**: None

```python
# Pseudocode for the change
# In get_visible_charts_for_user method
if user.is_superuser or user.is_admin():
    # Add all charts for admin users
    visible_charts = [...]
    return visible_charts
```

### Frontend Tasks

#### 1. Update Dashboard Configuration Handling
- **UI components**: `DashboardContainer.tsx`
- **API calls**: `GET /reporting/dashboard/config/`
- **User flows**: Dashboard loading
- **Business logic**:
  - Review how the dashboard configuration is processed
  - Add logging to track what charts are being received from the backend
  - Ensure proper error handling for missing configuration
- **Prerequisites**: Backend changes completed

#### 2. Modify Chart Filtering Logic
- **UI components**: `DashboardContainer.tsx`
- **API calls**: None (internal logic)
- **User flows**: Chart display
- **Business logic**:
  - Update the filtering logic that currently limits charts to specific types
  - Modify to include all chart types for admin users
- **Prerequisites**: Backend changes to include user role information

```javascript
// Pseudocode for the change
// Current code:
const allowedChartTypes = ['assetStatus', 'activitySLA', 'disposalMetrics', 'transferMetrics'];
const filteredCharts = (config.userPreferences.visibleCharts || config.allowedCharts)
  .filter(chart => allowedChartTypes.includes(chart));

// Modified code:
let filteredCharts;
if (config.isAdminUser) {
  // For admin users, don't filter
  filteredCharts = config.userPreferences.visibleCharts || config.allowedCharts;
} else {
  // For regular users, apply filtering
  const allowedChartTypes = ['assetStatus', 'activitySLA', 'disposalMetrics', 'transferMetrics'];
  filteredCharts = (config.userPreferences.visibleCharts || config.allowedCharts)
    .filter(chart => allowedChartTypes.includes(chart));
}
```

#### 3. Enhance Chart Component Rendering
- **UI components**: `ChartComponent.tsx`
- **API calls**: `GET /reporting/dashboard/charts/<chart_type>/`
- **User flows**: Chart rendering
- **Business logic**:
  - Review the chart component to ensure it properly handles all chart types
  - Add additional error handling and fallback UI
  - Improve logging to help diagnose rendering issues
- **Prerequisites**: None

#### 4. Add Admin User Detection in Frontend
- **UI components**: `DashboardContainer.tsx`
- **API calls**: `GET /reporting/dashboard/config/`
- **User flows**: Dashboard loading
- **Business logic**:
  - Add logic to detect if the current user is an admin
  - Use this to bypass chart filtering restrictions
- **Prerequisites**: no Backend changes to role can get it from beaertoken

## Implementation Notes
- The backend changes should be implemented first, as they provide the necessary data for the frontend changes.
- Testing should verify that admin users see all charts by default, while regular users still see the filtered set.
- The changes should be backward compatible to avoid disrupting existing users.