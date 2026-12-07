# Depreciation Module

The Depreciation Module provides functionality for managing asset depreciation, including calculating depreciation, tracking Net Book Value (NBV), and generating depreciation reports.

## Features

- Depreciation parameter management
- Depreciation calculation engine
- Net Book Value (NBV) calculation
- Depreciation reporting and analytics

## API Endpoints

### Depreciation Reports

#### Generate Depreciation Schedule Report

Generates a report showing projected depreciation over assets' useful life.

- **URL**: `/api/assets/depreciations/reports/depreciation-schedule/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**:
  ```json
  {
    "asset_ids": ["uuid1", "uuid2"],  // Optional: List of asset IDs to include
    "filters": {  // Optional: Filters to apply when selecting assets
      "categories": ["category1", "category2"],
      "departments": ["department1", "department2"],
      "locations": ["location1", "location2"],
      "acquisitionDateFrom": "2023-01-01",
      "acquisitionDateTo": "2023-12-31"
    },
    "report_period": {  // Optional: Start and end dates for the report period
      "startDate": "2023-01-01",
      "endDate": "2023-12-31"
    },
    "interval": "monthly",  // Optional: Reporting interval (monthly, quarterly, yearly)
    "include_fully_depreciated": false  // Optional: Whether to include fully depreciated assets
  }
  ```
- **Success Response**:
  - **Code**: 200 OK
  - **Content**:
    ```json
    {
      "success": true,
      "message": "Depreciation schedule report generated successfully",
      "data": {
        "reportId": "12345",
        "reportName": "Depreciation Schedule Report",
        "reportPeriod": {
          "startDate": "2023-01-01",
          "endDate": "2023-12-31"
        },
        "interval": "monthly",
        "generatedAt": "2023-01-15T12:00:00Z",
        "assets": [
          {
            "assetId": "uuid1",
            "assetName": "Asset 1",
            "assetCategory": "Category 1",
            "assetCost": 10000.00,
            "residualValue": 1000.00,
            "depreciationRate": 10.00,
            "depreciationStartDate": "2022-01-01",
            "expectedEndDate": "2032-01-01",
            "accumulatedDepreciationToDate": 1000.00,
            "netBookValueToDate": 9000.00,
            "schedulePoints": [
              {
                "periodEndDate": "2023-01-31",
                "periodDepreciation": 83.33,
                "accumulatedDepreciation": 1083.33,
                "netBookValue": 8916.67,
                "residualValueReached": false
              },
              // Additional schedule points...
            ]
          },
          // Additional assets...
        ],
        "summary": {
          "totalAssets": 1,
          "totalAssetCost": 10000.00,
          "totalResidualValue": 1000.00,
          "totalAccumulatedDepreciationToDate": 1000.00,
          "totalNetBookValueToDate": 9000.00,
          "periodTotals": [
            {
              "periodEndDate": "2023-01-31",
              "totalPeriodDepreciation": 83.33,
              "totalAccumulatedDepreciation": 1083.33,
              "totalNetBookValue": 8916.67
            },
            // Additional period totals...
          ]
        }
      }
    }
    ```

#### Export Depreciation Schedule Report

Generates and exports a depreciation schedule report in the specified format.

- **URL**: `/api/assets/depreciations/reports/depreciation-schedule/export/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**: Same as Generate Depreciation Schedule Report, plus:
  ```json
  {
    // Same parameters as Generate Depreciation Schedule Report
    "export_format": "excel"  // Format to export the report in (csv, excel, json)
  }
  ```
- **Success Response**: File download in the specified format

#### Generate Accumulated Depreciation Report

Generates a report showing accumulated depreciation as of a specific date.

- **URL**: `/api/assets/depreciations/reports/accumulated-depreciation/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**:
  ```json
  {
    "report_date": "2023-12-31",  // Optional: The date for which to generate the report (default: today)
    "asset_ids": ["uuid1", "uuid2"],  // Optional: List of asset IDs to include
    "filters": {  // Optional: Filters to apply when selecting assets
      "categories": ["category1", "category2"],
      "departments": ["department1", "department2"],
      "locations": ["location1", "location2"],
      "acquisitionDateFrom": "2023-01-01",
      "acquisitionDateTo": "2023-12-31"
    },
    "group_by": ["assetCategory", "department", "location"],  // Optional: List of fields to group by
    "include_fully_depreciated": true,  // Optional: Whether to include fully depreciated assets
    "include_zero_depreciation": false  // Optional: Whether to include assets with zero depreciation
  }
  ```
- **Success Response**:
  - **Code**: 200 OK
  - **Content**:
    ```json
    {
      "success": true,
      "message": "Accumulated depreciation report generated successfully",
      "data": {
        "reportId": "12345",
        "reportName": "Accumulated Depreciation Report",
        "reportDate": "2023-12-31",
        "generatedAt": "2023-12-31T12:00:00Z",
        "assets": [
          {
            "assetId": "uuid1",
            "assetName": "Asset 1",
            "assetCategory": "Category 1",
            "department": "Department 1",
            "location": "Location 1",
            "acquisitionDate": "2022-01-01",
            "assetCost": 10000.00,
            "residualValue": 1000.00,
            "depreciationStartDate": "2022-01-01",
            "expectedEndDate": "2032-01-01",
            "accumulatedDepreciation": 1000.00,
            "netBookValue": 9000.00,
            "depreciationPercentage": 11.11,
            "fullyDepreciated": false
          },
          // Additional assets...
        ],
        "groupings": [
          {
            "groupName": "assetCategory",
            "groupValue": "Category 1",
            "assetCount": 1,
            "totalAssetCost": 10000.00,
            "totalResidualValue": 1000.00,
            "totalAccumulatedDepreciation": 1000.00,
            "totalNetBookValue": 9000.00,
            "averageDepreciationPercentage": 11.11
          },
          // Additional groupings...
        ],
        "summary": {
          "totalAssets": 1,
          "totalAssetCost": 10000.00,
          "totalResidualValue": 1000.00,
          "totalAccumulatedDepreciation": 1000.00,
          "totalNetBookValue": 9000.00,
          "overallDepreciationPercentage": 11.11
        }
      }
    }
    ```

#### Export Accumulated Depreciation Report

Generates and exports an accumulated depreciation report in the specified format.

- **URL**: `/api/assets/depreciations/reports/accumulated-depreciation/export/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**: Same as Generate Accumulated Depreciation Report, plus:
  ```json
  {
    // Same parameters as Generate Accumulated Depreciation Report
    "export_format": "excel"  // Format to export the report in (csv, excel, json)
  }
  ```
- **Success Response**: File download in the specified format

#### Generate Depreciation Forecast Report

Generates a report showing projected depreciation expenses for future periods.

- **URL**: `/api/assets/depreciations/reports/depreciation-forecast/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**:
  ```json
  {
    "forecast_period": {  // Optional: Start and end dates for the forecast period
      "startDate": "2023-01-01",
      "endDate": "2027-12-31"
    },
    "asset_ids": ["uuid1", "uuid2"],  // Optional: List of asset IDs to include
    "filters": {  // Optional: Filters to apply when selecting assets
      "categories": ["category1", "category2"],
      "departments": ["department1", "department2"],
      "locations": ["location1", "location2"],
      "acquisitionDateFrom": "2023-01-01",
      "acquisitionDateTo": "2023-12-31"
    },
    "group_by": ["assetCategory", "department", "location"],  // Optional: List of fields to group by
    "planned_acquisitions": [  // Optional: List of planned acquisitions
      {
        "name": "New Server",
        "category": "IT Equipment",
        "department": "IT",
        "location": "Headquarters",
        "acquisitionDate": "2023-06-01",
        "cost": 50000.00,
        "residualValue": 5000.00,
        "depreciationRate": 20.00,
        "usefulLifeYears": 5
      }
    ],
    "include_planned_acquisitions": true,  // Optional: Whether to include planned acquisitions
    "confidence_interval": 10,  // Optional: Confidence interval percentage for sensitivity analysis
    "interval": "monthly"  // Optional: Forecast interval (monthly, quarterly, yearly)
  }
  ```
- **Success Response**:
  - **Code**: 200 OK
  - **Content**:
    ```json
    {
      "success": true,
      "message": "Depreciation forecast report generated successfully",
      "data": {
        "reportId": "12345",
        "reportName": "Depreciation Forecast Report",
        "forecastPeriod": {
          "startDate": "2023-01-01",
          "endDate": "2027-12-31"
        },
        "interval": "monthly",
        "generatedAt": "2023-01-15T12:00:00Z",
        "includePlannedAcquisitions": true,
        "assets": [
          {
            "assetId": "uuid1",
            "assetName": "Existing Asset",
            "assetCategory": "IT Equipment",
            "department": "IT",
            "location": "Headquarters",
            "acquisitionDate": "2022-01-01",
            "assetCost": 10000.00,
            "residualValue": 1000.00,
            "depreciationRate": 20.00,
            "usefulLifeYears": 5,
            "isPlannedAcquisition": false,
            "forecastPeriods": [
              {
                "periodEndDate": "2023-01-31",
                "existingAssetsDepreciation": 150.00,
                "plannedAcquisitionsDepreciation": 0.00,
                "totalDepreciation": 150.00
              },
              // Additional forecast periods...
            ]
          },
          {
            "assetId": "planned-0",
            "assetName": "New Server",
            "assetCategory": "IT Equipment",
            "department": "IT",
            "location": "Headquarters",
            "acquisitionDate": "2023-06-01",
            "assetCost": 50000.00,
            "residualValue": 5000.00,
            "depreciationRate": 20.00,
            "usefulLifeYears": 5,
            "isPlannedAcquisition": true,
            "forecastPeriods": [
              {
                "periodEndDate": "2023-06-30",
                "existingAssetsDepreciation": 0.00,
                "plannedAcquisitionsDepreciation": 750.00,
                "totalDepreciation": 750.00
              },
              // Additional forecast periods...
            ]
          }
        ],
        "groupings": [
          {
            "groupName": "assetCategory",
            "groupValue": "IT Equipment",
            "assetCount": 2,
            "existingAssetsCount": 1,
            "plannedAcquisitionsCount": 1,
            "totalAssetCost": 60000.00,
            "forecastPeriods": [
              {
                "periodEndDate": "2023-01-31",
                "existingAssetsDepreciation": 150.00,
                "plannedAcquisitionsDepreciation": 0.00,
                "totalDepreciation": 150.00
              },
              // Additional forecast periods...
            ]
          },
          // Additional groupings...
        ],
        "summary": {
          "totalAssets": 2,
          "existingAssetsCount": 1,
          "plannedAcquisitionsCount": 1,
          "totalAssetCost": 60000.00,
          "existingAssetsCost": 10000.00,
          "plannedAcquisitionsCost": 50000.00,
          "forecastPeriods": [
            {
              "periodEndDate": "2023-01-31",
              "existingAssetsDepreciation": 150.00,
              "plannedAcquisitionsDepreciation": 0.00,
              "totalDepreciation": 150.00,
              "confidenceLowerBound": 135.00,
              "confidenceUpperBound": 165.00
            },
            // Additional forecast periods...
          ],
          "confidenceInterval": 10
        }
      }
    }
    ```

#### Export Depreciation Forecast Report

Generates and exports a depreciation forecast report in the specified format.

- **URL**: `/api/assets/depreciations/reports/depreciation-forecast/export/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**: Same as Generate Depreciation Forecast Report, plus:
  ```json
  {
    // Same parameters as Generate Depreciation Forecast Report
    "export_format": "excel"  // Format to export the report in (csv, excel, json)
  }
  ```
- **Success Response**: File download in the specified format

#### Generate Depreciation Analytics Dashboard

Generates a dashboard with various metrics and visualizations for depreciation data.

- **URL**: `/api/assets/depreciations/reports/analytics-dashboard/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**:
  ```json
  {
    "time_period": {  // Optional: Start and end dates for the dashboard data
      "startDate": "2023-01-01",
      "endDate": "2023-12-31"
    },
    "filters": {  // Optional: Filters to apply when selecting assets
      "categories": ["category1", "category2"],
      "departments": ["department1", "department2"],
      "locations": ["location1", "location2"],
      "acquisitionDateFrom": "2023-01-01",
      "acquisitionDateTo": "2023-12-31"
    },
    "metrics": [  // Optional: List of metrics to include in the dashboard
      "monthly_expense", "quarterly_expense", "yearly_expense",
      "by_category", "by_department", "by_location",
      "approaching_full_depreciation", "nbv_percentage",
      "actual_vs_projected"
    ]
  }
  ```
- **Success Response**:
  - **Code**: 200 OK
  - **Content**:
    ```json
    {
      "success": true,
      "message": "Depreciation analytics dashboard generated successfully",
      "data": {
        "dashboardId": "12345",
        "dashboardName": "Depreciation Analytics Dashboard",
        "timePeriod": {
          "startDate": "2023-01-01",
          "endDate": "2023-12-31"
        },
        "generatedAt": "2023-01-15T12:00:00Z",
        "monthlyExpenseTrend": [
          {
            "period": "2023-01",
            "value": 1000.00
          },
          // Additional monthly expense data...
        ],
        "quarterlyExpenseTrend": [
          {
            "period": "2023-Q1",
            "value": 3000.00
          },
          // Additional quarterly expense data...
        ],
        "yearlyExpenseTrend": [
          {
            "period": "2023",
            "value": 12000.00
          },
          // Additional yearly expense data...
        ],
        "byCategory": [
          {
            "label": "Category 1",
            "value": 5000.00,
            "count": 10,
            "percentage": 50.00
          },
          // Additional category data...
        ],
        "byDepartment": [
          {
            "label": "Department 1",
            "value": 3000.00,
            "count": 5,
            "percentage": 30.00
          },
          // Additional department data...
        ],
        "byLocation": [
          {
            "label": "Location 1",
            "value": 2000.00,
            "count": 3,
            "percentage": 20.00
          },
          // Additional location data...
        ],
        "approachingFullDepreciation": [
          {
            "assetId": "uuid1",
            "assetName": "Asset 1",
            "assetCategory": "Category 1",
            "department": "Department 1",
            "expectedEndDate": "2023-12-31",
            "remainingValue": 100.00,
            "remainingPercentage": 5.00
          },
          // Additional assets approaching full depreciation...
        ],
        "nbvPercentageDistribution": [
          {
            "range": "0-25%",
            "count": 5,
            "totalValue": 1000.00,
            "percentage": 10.00
          },
          // Additional NBV percentage distribution data...
        ],
        "actualVsProjected": [
          {
            "period": "2023-01",
            "actual": 1000.00,
            "projected": 950.00,
            "variance": 50.00,
            "variancePercentage": 5.26
          },
          // Additional actual vs projected data...
        ],
        "summary": {
          "totalAssets": 20,
          "totalAssetCost": 100000.00,
          "totalAccumulatedDepreciation": 20000.00,
          "totalNetBookValue": 80000.00,
          "averageDepreciationRate": 10.00,
          "fullyDepreciatedAssets": 2,
          "approachingFullDepreciationAssets": 3
        }
      }
    }
    ```

#### Export Depreciation Analytics Dashboard

Generates and exports a depreciation analytics dashboard in the specified format.

- **URL**: `/api/assets/depreciations/reports/analytics-dashboard/export/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**: Same as Generate Depreciation Analytics Dashboard, plus:
  ```json
  {
    // Same parameters as Generate Depreciation Analytics Dashboard
    "export_format": "excel"  // Format to export the dashboard in (csv, excel, json)
  }
  ```
- **Success Response**: File download in the specified format

#### Generate Financial Impact Analysis

Generates an analysis showing the financial impact of changes to depreciation parameters.

- **URL**: `/api/assets/depreciations/reports/financial-impact-analysis/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**:
  ```json
  {
    "asset_ids": ["uuid1", "uuid2"],  // Optional: List of asset IDs to include in the analysis
    "filters": {  // Optional: Filters to apply when selecting assets
      "categories": ["category1", "category2"],
      "departments": ["department1", "department2"],
      "locations": ["location1", "location2"],
      "acquisitionDateFrom": "2023-01-01",
      "acquisitionDateTo": "2023-12-31"
    },
    "alternative_parameters": {  // Required: Alternative depreciation parameters to analyze
      "depreciation_rate": 15.00,  // Optional: New depreciation rate
      "residual_value_percentage": 10.00,  // Optional: New residual value as percentage of asset cost
      "useful_life_years": 8  // Optional: New useful life in years
    },
    "analysis_period": {  // Optional: Start and end dates for the analysis period
      "startDate": "2023-01-01",
      "endDate": "2024-12-31"
    },
    "interval": "monthly"  // Optional: Analysis interval (monthly, quarterly, yearly)
  }
  ```
- **Success Response**:
  - **Code**: 200 OK
  - **Content**:
    ```json
    {
      "success": true,
      "message": "Financial impact analysis generated successfully",
      "data": {
        "analysisId": "12345",
        "analysisName": "Financial Impact Analysis",
        "analysisPeriod": {
          "startDate": "2023-01-01",
          "endDate": "2024-12-31"
        },
        "interval": "monthly",
        "generatedAt": "2023-01-15T12:00:00Z",
        "currentParameters": {
          "description": "Current depreciation parameters"
        },
        "alternativeParameters": {
          "description": "Alternative depreciation parameters",
          "depreciation_rate": 15.00,
          "residual_value_percentage": 10.00,
          "useful_life_years": 8
        },
        "assets": [
          {
            "assetId": "uuid1",
            "assetName": "Asset 1",
            "assetCategory": "Category 1",
            "assetCost": 10000.00,
            "currentParameters": {
              "depreciation_rate": 10.00,
              "residual_value": 1000.00,
              "useful_life_years": 10
            },
            "alternativeParameters": {
              "depreciation_rate": 15.00,
              "residual_value": 1000.00,
              "useful_life_years": 8
            },
            "currentTotalDepreciation": 1800.00,
            "alternativeTotalDepreciation": 2700.00,
            "totalDifference": 900.00,
            "totalPercentageChange": 50.00,
            "impactPoints": [
              {
                "periodEndDate": "2023-01-31",
                "currentDepreciation": 75.00,
                "alternativeDepreciation": 112.50,
                "difference": 37.50,
                "percentageChange": 50.00
              },
              // Additional impact points...
            ]
          },
          // Additional assets...
        ],
        "summary": {
          "totalAssets": 2,
          "totalAssetCost": 20000.00,
          "currentTotalDepreciation": 3600.00,
          "alternativeTotalDepreciation": 5400.00,
          "totalDifference": 1800.00,
          "overallPercentageChange": 50.00,
          "periodTotals": [
            {
              "periodEndDate": "2023-01-31",
              "totalCurrentDepreciation": 150.00,
              "totalAlternativeDepreciation": 225.00,
              "totalDifference": 75.00,
              "averagePercentageChange": 50.00
            },
            // Additional period totals...
          ]
        }
      }
    }
    ```

#### Export Financial Impact Analysis

Generates and exports a financial impact analysis in the specified format.

- **URL**: `/api/assets/depreciations/reports/financial-impact-analysis/export/`
- **Method**: `POST`
- **Authentication**: Required
- **Request Body**: Same as Generate Financial Impact Analysis, plus:
  ```json
  {
    // Same parameters as Generate Financial Impact Analysis
    "export_format": "excel"  // Format to export the analysis in (csv, excel, json)
  }
  ```
- **Success Response**: File download in the specified format

## Error Responses

All endpoints may return the following error responses:

- **400 Bad Request**: Invalid request data
  ```json
  {
    "success": false,
    "message": "Invalid request data",
    "errors": {
      "field_name": ["Error message"]
    }
  }
  ```

- **500 Internal Server Error**: Server error
  ```json
  {
    "success": false,
    "message": "Error generating report",
    "error": "Error message"
  }
  ```

## Usage Examples

### Generate a Depreciation Schedule Report

```python
import requests
import json

url = "http://example.com/api/assets/depreciations/reports/depreciation-schedule/"
headers = {
    "Content-Type": "application/json",
    "Authorization": "Bearer YOUR_TOKEN"
}
data = {
    "report_period": {
        "startDate": "2023-01-01",
        "endDate": "2023-12-31"
    },
    "interval": "monthly"
}

response = requests.post(url, headers=headers, data=json.dumps(data))
print(response.json())
```

### Generate an Accumulated Depreciation Report

```python
import requests
import json

url = "http://example.com/api/assets/depreciations/reports/accumulated-depreciation/"
headers = {
    "Content-Type": "application/json",
    "Authorization": "Bearer YOUR_TOKEN"
}
data = {
    "report_date": "2023-12-31",
    "group_by": ["assetCategory", "department"]
}

response = requests.post(url, headers=headers, data=json.dumps(data))
print(response.json())