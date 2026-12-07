# Asset Status Visualization API

This document describes the Asset Status Visualization API endpoints in the Asset Management System.

## Overview

The Asset Status Visualization API provides data for visualizing asset status, condition, location, category, and status trends. These endpoints allow the frontend to display various charts and graphs showing the distribution and status of assets in the system.

## API Endpoints

### 1. Asset Status Chart

```
GET /api/v1/reporting/dashboard/charts/asset-status/
```

Provides data about the distribution of assets by their status (e.g., Pending Approval, Approved, Active, Maintenance).

### 2. Asset Condition Chart

```
GET /api/v1/reporting/dashboard/charts/asset-condition/
```

Provides data about the distribution of assets by their condition (e.g., Excellent, Good, Fair, Poor, Unknown).

### 3. Asset Location Chart

```
GET /api/v1/reporting/dashboard/charts/asset-location/
```

Provides data about the distribution of assets by their physical location.

### 4. Asset Category Chart

```
GET /api/v1/reporting/dashboard/charts/asset-category/
```

Provides data about the distribution of assets by their category.

### 5. Asset Status Trend Chart

```
GET /api/v1/reporting/dashboard/charts/asset-status-trend/
```

Provides historical data showing how asset statuses have changed over time.

## Request Parameters

All endpoints support the following query parameters:

```
?filters={"key1":"value1","key2":"value2"}
```

The filters parameter is a JSON object that can include:

- `company_id`: Filter by company ID
- `department_id`: Filter by department ID
- `asset_type_id`: Filter by asset type ID
- `acquisition_date_from`: Filter by acquisition date (start)
- `acquisition_date_to`: Filter by acquisition date (end)
- `value_from`: Filter by asset value (minimum)
- `value_to`: Filter by asset value (maximum)
- `limit`: Maximum number of results to return (for location and category charts)
- `period`: Time period for trend data ('monthly', 'quarterly', 'yearly')
- `timeRange`: Number of periods to include in trend data

## Response Format

### Common Response Structure

All chart endpoints return data in the following format:

```json
{
  "chartType": "string",
  "lastUpdated": "ISO-8601 timestamp",
  "data": [object or array]
}
```

### Asset Status Chart Response

```json
{
  "chartType": "assetStatus",
  "lastUpdated": "2025-08-29T04:31:07.079943Z",
  "data": [
    {
      "label": "Pending Approval",
      "value": 4,
      "color": "#607D8B"
    },
    {
      "label": "Approved",
      "value": 4,
      "color": "#607D8B"
    }
  ]
}
```

### Asset Condition Chart Response

```json
{
  "chartType": "assetCondition",
  "lastUpdated": "2025-08-29T04:31:36.527556Z",
  "data": [
    {
      "label": "Unknown",
      "value": 8,
      "color": "#9E9E9E"
    }
  ]
}
```

### Asset Location Chart Response

```json
{
  "chartType": "assetLocation",
  "lastUpdated": "2025-08-29T04:30:09.910402Z",
  "data": {
    "data": [
      {
        "label": "Bangalore",
        "value": 2
      },
      {
        "label": "Headquarters",
        "value": 2
      },
      {
        "label": "Research Lab",
        "value": 2
      },
      {
        "label": "Chennai",
        "value": 2
      }
    ],
    "totalLocations": 4,
    "totalAssetsIncluded": 8,
    "totalAssetsExcluded": 0
  }
}
```

### Asset Category Chart Response

Similar to the Location Chart, but with category data.

### Asset Status Trend Chart Response

```json
{
  "chartType": "assetStatusTrend",
  "lastUpdated": "2025-08-29T04:32:15.123456Z",
  "data": {
    "period": "monthly",
    "data": [
      {
        "date": "2025-01",
        "statuses": [
          {
            "label": "Pending Approval",
            "value": 3
          },
          {
            "label": "Approved",
            "value": 2
          }
        ]
      },
      {
        "date": "2025-02",
        "statuses": [
          {
            "label": "Pending Approval",
            "value": 4
          },
          {
            "label": "Approved",
            "value": 4
          }
        ]
      }
    ],
    "milestones": []
  }
}
```

## Implementation Details

### Authentication and Authorization

- All endpoints require authentication via JWT token
- Users must have the appropriate role permission to access the charts
- The required permission for all asset visualization charts is "admin"

### URL Parameter Conversion

The API supports both hyphenated and camelCase chart types:

- Hyphenated in URL: `/api/v1/reporting/dashboard/charts/asset-status/`
- Converted internally to camelCase: `assetStatus`

### Filtering

The API supports filtering assets based on various criteria:

- Company
- Department
- Acquisition Date Range
- Value Range

### Data Aggregation

The API aggregates asset data to provide counts and distributions:

- Status counts
- Condition counts
- Location distribution
- Category distribution
- Historical trends

## Error Handling

The API handles various error scenarios:

- Invalid filters format (400 Bad Request)
- Insufficient permissions (403 Forbidden)
- Unknown chart type (400 Bad Request)

## Security Considerations

- All endpoints require authentication
- Role-based access control is implemented
- Input validation is performed on all parameters
- Rate limiting is applied to prevent abuse