# Asset Transfer Reports Tasks

## User Story
As a user, I want to view predefined reports with live data related to asset transfers so that I can analyze transfer patterns, track costs, and make informed decisions without having to manually create reports.

## Acceptance Criteria
- Users can access reports from a dedicated 'Reports' menu option in the left sidebar
- The Reports landing page displays multiple report category cards
- One of these cards is 'Asset Transfer Report'
- Clicking on the 'Asset Transfer Report' card navigates to a page with multiple asset transfer reports
- Each report is displayed in its own card with predefined fields and live data charts
- Common export options (PDF, Excel, CSV) are available for each report
- Reports can be filtered by date range, location, department, and status
- The reporting page structure is reusable and can accommodate additional report types in the future

## Backend Tasks

### API Endpoints

1. Define Report Categories
   - Define a set of report categories (Asset Transfer, Asset Disposal, Audit, etc.)
   - Create configuration for each report category with name, description, and icon
   - Store category configurations in code rather than database

2. Define Static Report Types
   - Define a set of predefined report types for asset transfers (status report, location report, department report, etc.)
   - Create configuration for each report type with specific fields and charts
   - Store configurations in code rather than database

3. Implement Report Data Services
   - Create service for transfer status report data with live querying
   - Create service for transfer by location report data with live querying
   - Create service for transfer by department report data with live querying
   - Create service for transfer by reason report data with live querying
   - Create service for transfer cost report data with live querying
   - Create service for transfer timeline report data with live querying

4. Implement API Endpoints
   - Add GET `/api/reports/categories` endpoint to list available report categories
   - Add GET `/api/reports/asset-transfers/types` endpoint to list available transfer report types
   - Add GET `/api/reports/asset-transfers/data/{report_type}` endpoint to get live data for a specific report type
   - Add GET `/api/reports/asset-transfers/export/{report_type}` endpoint to export report in different formats

4. Implement Data Aggregation Logic
   - Create data aggregation service for each report type
   - Implement filtering logic based on user parameters
   - Add data calculation functions for metrics and KPIs
   - Implement export functionality for different formats (PDF, Excel, CSV)

5. Update Permissions
   - Add report-specific permissions to role-based access control
   - Ensure only authorized users can access reports

### Database Queries

1. Transfer Status Report Query
   ```sql
   SELECT status, COUNT(*) as count
   FROM asset_transfer_request
   WHERE created_at BETWEEN :start_date AND :end_date
   [AND from_location_id = :location_id]
   [AND current_department_id = :department_id]
   GROUP BY status
   ORDER BY count DESC;
   ```

2. Transfer by Location Report Query
   ```sql
   SELECT
     from_loc.name as from_location,
     to_loc.name as to_location,
     COUNT(*) as transfer_count,
     SUM(transfer_cost) as total_cost
   FROM asset_transfer_history
   JOIN master_location from_loc ON from_location_id = from_loc.id
   JOIN master_location to_loc ON to_location_id = to_loc.id
   WHERE transfer_date BETWEEN :start_date AND :end_date
   GROUP BY from_location, to_location
   ORDER BY transfer_count DESC;
   ```

3. Transfer by Department Report Query
   ```sql
   SELECT
     curr_dept.name as current_department,
     target_dept.name as target_department,
     COUNT(*) as transfer_count
   FROM asset_transfer_request
   JOIN company_department curr_dept ON current_department_id = curr_dept.id
   JOIN company_department target_dept ON target_department_id = target_dept.id
   WHERE created_at BETWEEN :start_date AND :end_date
   GROUP BY current_department, target_department
   ORDER BY transfer_count DESC;
   ```

4. Transfer by Reason Report Query
   ```sql
   SELECT
     reason,
     COUNT(*) as count,
     COUNT(*) * 100.0 / (SELECT COUNT(*) FROM asset_transfer_history WHERE transfer_date BETWEEN :start_date AND :end_date) as percentage
   FROM asset_transfer_history
   WHERE transfer_date BETWEEN :start_date AND :end_date
   GROUP BY reason
   ORDER BY count DESC;
   ```

5. Transfer Cost Report Query
   ```sql
   SELECT
     DATE_TRUNC('month', transfer_date) as month,
     SUM(transfer_cost) as total_cost,
     COUNT(*) as transfer_count,
     AVG(transfer_cost) as avg_cost
   FROM asset_transfer_history
   WHERE transfer_date BETWEEN :start_date AND :end_date
   GROUP BY month
   ORDER BY month;
   ```

6. Transfer Timeline Report Query
   ```sql
   SELECT
     DATE_TRUNC(:time_period, transfer_date) as period,
     COUNT(*) as transfer_count
   FROM asset_transfer_history
   WHERE transfer_date BETWEEN :start_date AND :end_date
   GROUP BY period
   ORDER BY period;
   ```

### Dependencies & Assumptions

- Requires existing asset transfer data models
- Assumes workflow integration is already implemented
- Requires permission framework to be in place
- Export functionality depends on PDF and Excel generation libraries

## Frontend Tasks

### UI Components

1. Create Reports Menu Item
   - Add 'Reports' menu item to the left sidebar navigation
   - Create icon for the Reports menu item
   - Implement navigation to Reports landing page

2. Create Report Category Card Component
   - Design card component for report categories (Asset Transfer, Asset Disposal, etc.)
   - Add title, description, and icon for each category
   - Implement navigation to specific report category pages

3. Create Report Card Component
   - Design reusable card component for displaying static reports with live data
   - Add header with report title and export options
   - Add content area for charts and data tables
   - Add footer with timestamp and filtering options

4. Create Reports Landing Page
   - Implement responsive grid layout for report category cards
   - Add page header with title and description
   - Create container for report category cards

5. Create Asset Transfer Reports Page
   - Implement responsive grid layout for asset transfer report cards
   - Add page header with title and global filtering options
   - Create container for multiple report cards

6. Create Export Controls Component
   - Implement dropdown menu for export options (PDF, Excel, CSV)
   - Add loading indicators for export operations
   - Implement download functionality

7. Create Report Filter Components
   - Implement date range picker
   - Create location selector
   - Create department selector
   - Add status filter checkboxes
   - Implement filter reset functionality

8. Create Data Visualization Components
   - Implement bar charts for status and reason reports
   - Create line charts for timeline reports
   - Implement pie charts for distribution reports
   - Create data tables for detailed information

### API Calls

1. Implement Report Categories API
   - Call GET `/api/reports/categories` to fetch available report categories
   - Handle loading and error states
   - Store report categories in state

2. Implement Report Types API
   - Call GET `/api/reports/asset-transfers/types` to fetch available report types
   - Handle loading and error states
   - Store report types in state

3. Implement Report Data Fetching
   - Call GET `/api/reports/asset-transfers/data/{report_type}` with filter parameters
   - Handle loading and error states
   - Transform API response for visualization components
   - Implement auto-refresh functionality for live data updates

4. Implement Report Export
   - Call GET `/api/reports/asset-transfers/export/{report_type}` with format parameter
   - Handle file download
   - Show success/error notifications

### User Flows

1. Main Reports Navigation Flow
   - User clicks on 'Reports' menu item in the left sidebar
   - System navigates to the Reports landing page
   - System displays report category cards (Asset Transfer, Asset Disposal, etc.)
   - User clicks on 'Asset Transfer Report' card
   - System navigates to the Asset Transfer Reports page
   - System displays all predefined asset transfer report cards with live data

2. Report Filtering Flow
   - User selects filtering options (date range, location, etc.)
   - System applies filters to all reports on the page
   - Reports update to show filtered live data
   - Filter selections are preserved during the session

3. Report Export Flow
   - User clicks export button on a report card
   - System displays export format options
   - User selects desired format
   - System generates and downloads the report file
   - System shows success notification

4. Report Refresh Flow
   - Reports automatically refresh at regular intervals to show latest data
   - User can manually trigger refresh by clicking refresh button
   - System fetches latest data for all reports
   - System shows timestamp of last update