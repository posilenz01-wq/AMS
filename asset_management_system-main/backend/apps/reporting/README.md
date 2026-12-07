# Reporting App

This Django app provides reporting and dashboard functionality for the Asset Management System.

## Dashboard Visualization Framework

The Dashboard Visualization Framework provides a flexible and permission-based system for displaying charts and metrics related to assets, activities, disposals, and transfers.

### Features

- **Permission-based chart visibility**: Charts are only visible to users with the appropriate permissions
- **User preferences**: Users can customize their dashboard layout and visible charts
- **Auto-refresh**: Dashboard automatically refreshes data at configurable intervals
- **Export functionality**: Charts and dashboards can be exported in various formats (PNG, JPG, PDF, CSV, Excel)

### API Endpoints

- `GET /api/v1/reporting/dashboard/config/`: Retrieve dashboard configuration based on user permissions
- `GET /api/v1/reporting/dashboard/charts/:chartType/`: Retrieve data for a specific chart type
- `GET /api/v1/reporting/dashboard/export/`: Generate exportable version of dashboard or specific chart
- `GET /api/v1/reporting/dashboard/preferences/`: Get user dashboard preferences
- `POST /api/v1/reporting/dashboard/preferences/`: Update user dashboard preferences

### Models

#### UserDashboardPreferences

Stores user-specific dashboard preferences:

- Layout type (grid or list)
- Visible charts
- Refresh interval

#### DashboardChartConfig

Defines available chart types and their configuration:

- Chart type identifier
- Display name
- Description
- Required permission
- Default visibility
- Chart order

#### DashboardExport

Tracks dashboard and chart exports:

- User
- Export format
- Chart type (if specific chart)
- Filters applied
- File path

### Scripts

#### initialize_dashboard_charts.py

A script to initialize the default dashboard chart configurations:

```bash
python backend/scripts/initialize_dashboard_charts.py
```

### Chart Types

The following chart types are available:

1. **assetStatus**: Distribution of assets by their current status
2. **activitySLA**: SLA compliance metrics for asset-related activities
3. **disposalMetrics**: Metrics related to asset disposals
4. **transferMetrics**: Metrics related to asset transfers

### Permissions

The `HasDashboardAccess` permission class controls access to dashboard functionality. Users must have one of the following roles to access the dashboard:

- Superuser
- Dashboard Viewer
- Admin
- Manager

The permission class now properly handles role names by looking up the corresponding role IDs in the database.

### Recent Fixes

The following issues have been fixed in the dashboard visualization framework:

1. **Permission Handling**: Fixed the `HasDashboardAccess` permission class to properly handle role names by looking up the corresponding role IDs in the database.

2. **Chart Permission Check**: Updated the `user_has_permission_for_chart` method in the `ChartDataAPIView` class to handle role names correctly.

3. **Visible Charts for User**: Fixed the `get_visible_charts_for_user` method in the `DashboardConfigAPIView` class to handle role names correctly.

4. **Activity SLA Data**: Updated the `get_activity_sla_data` method in the `ChartDataAPIView` class to handle the Transaction model correctly, removing references to non-existent fields.

5. **URL Structure**: Updated the URL structure in the reporting app's urls.py file to match the expected structure.