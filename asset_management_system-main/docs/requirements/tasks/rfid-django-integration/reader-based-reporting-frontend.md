# Reader-Based Reporting - Frontend Tasks

## Overview

This document outlines the frontend tasks required to implement the Reader-Based Reporting functionality as described in the user story US-RFID-DJANGO-27. The implementation will allow Asset Managers to generate reports showing all vehicles and assets scanned by each reader, with filtering, sorting, and export capabilities.

## User Story Reference

**US-RFID-DJANGO-27: Reader-wise Asset Report**

As an Asset Manager, I want to generate reports showing all vehicles and assets scanned by each reader, so that I can analyze movement patterns and verify proper system operation.

## Frontend Tasks

### API Services

1. **Asset Scan Service**
   - Create a service for interacting with the Asset Scan API endpoints:
     - getAssetScans(params) - Get asset scans with optional filtering
     - getReaderScanStatistics(readerId, params) - Get statistics for a specific reader
     - exportAssetScans(format, params) - Export asset scans in various formats

2. **Reader Service Integration**
   - Update the Reader API service to include scan-related methods:
     - getReadersByType(readerType) - Get readers filtered by type

### Redux Integration (if applicable)

1. **Asset Scan Actions**
   - Create Redux actions for asset scan data:
     - fetchAssetScans(params) - Get asset scans with optional filtering
     - fetchReaderStatistics(readerId, params) - Get statistics for a specific reader
     - exportAssetScansReport(format, params) - Export asset scans in various formats

2. **Asset Scan Reducer**
   - Create a Redux reducer for asset scan state:
     - Store asset scans
     - Store reader statistics
     - Handle loading and error states

### UI Components

1. **Asset Scan Filter Component**
   - Create a component for filtering asset scans:
     - Date range selection (start/end date)
     - Reader selection dropdown
     - Reader type selection dropdown
     - Asset selection dropdown
     - Vehicle filter options
     - Apply/reset filter buttons

2. **Asset Scan Table Component**
   - Create a component for displaying asset scans in a table:
     - Columns for reader, location, reader type, asset ID, asset name, EPC ID, timestamp, vehicle status, vehicle type
     - Pagination controls
     - Loading state handling
     - Empty state handling

3. **Export Options Component**
   - Create a component for exporting asset scan data:
     - Export buttons for different formats (CSV, Excel, PDF)
     - Disabled state when no data is available

4. **Reader Statistics Component**
   - Create a component for displaying reader statistics:
     - Summary metrics (total scans, unique assets, unique vehicles)
     - Charts for scans by hour of day
     - Charts for scans by day
     - Loading state handling

### Page Components

1. **Asset Scan Report Page**
   - Create a page component for the asset scan report:
     - Integration of filter, table, and export components
     - Tab navigation between scan data and statistics
     - Default filtering for Entry/Exit readers
     - Data loading and error handling

2. **Reader Detail Report Page**
   - Create a page component for detailed reader reports:
     - Reader information display
     - Reader-specific statistics
     - Recent scans table
     - Export options for reader-specific data
     - Navigation back to main report

### Navigation and Routing

1. **Route Configuration**
   - Add routes for report pages:
     - /reports/asset-scans - Main asset scan report page
     - /reports/readers/:id - Reader detail report page

2. **Navigation Integration**
   - Add report pages to the main navigation menu
   - Add breadcrumb navigation for report pages

### Real-time Updates (optional)

1. **WebSocket Integration**
   - Implement real-time updates for asset scan data:
     - Connect to WebSocket for scan events
     - Update scan data when new scans occur
     - Update statistics when new scans occur

2. **Notification Component**
   - Create a component for displaying real-time scan notifications:
     - Toast notifications for new scans
     - Option to enable/disable notifications

### Mobile Implementation

1. **Mobile-Optimized Filter Component**
   - Create a mobile-friendly version of the filter component:
     - Collapsible filter sections
     - Full-width inputs
     - Touch-friendly date pickers

2. **Mobile-Optimized Table Component**
   - Create a mobile-friendly version of the table component:
     - Responsive table layout
     - Horizontal scrolling for wide tables
     - Card-based layout for very small screens

3. **Mobile-Optimized Charts**
   - Create mobile-friendly versions of the chart components:
     - Responsive chart sizing
     - Touch-friendly tooltips
     - Simplified legends

### Testing

1. **Unit Tests**
   - Write unit tests for:
     - API service functions
     - Redux actions and reducers
     - UI components

2. **Integration Tests**
   - Write integration tests for:
     - Filter and table interaction
     - Export functionality
     - Navigation between pages

## Dependencies

- RFID reader infrastructure must be implemented
- Asset and Vehicle Master must be implemented
- RFID integration with asset transfers must be implemented
- Backend API endpoints for asset scans must be implemented

## Assumptions

- The system uses React for the frontend
- The system uses Redux for state management (optional)
- The system uses a component library (like Material-UI)
- The system uses a charting library (like Recharts)

## Notes

- The report is focused on entry/exit readers and movement tracking
- The report helps verify that readers are functioning correctly
- The report can be used to analyze traffic patterns and optimize reader placement
- Consider implementing real-time updates for live reporting
- The report should be available in the web interface only (not mobile)