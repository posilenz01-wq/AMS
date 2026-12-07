# Depreciation Module API Documentation

This document provides comprehensive API documentation for the Depreciation Module, including all endpoints and payload examples for manual testing.

## Base URL
All depreciation endpoints are prefixed with: `/api/assets/depreciations/`

## Authentication
All endpoints require authentication. Include the Authorization header:
```
Authorization: Bearer <your-jwt-token>
```

---

## 1. Asset Parameters Management (APM)

### 1.1 Get Asset Depreciation Parameters
**Endpoint**: `GET /api/assets/depreciations/assets/{pk}/depreciation-parameters/`

**Description**: Retrieve depreciation parameters for a specific asset.

**Response Example**:
```json
{
  "success": true,
  "message": "Depreciation parameters retrieved successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "depreciationRate": 10.00,
    "depreciationStartDate": "2025-01-01",
    "expectedEndDate": "2035-01-01",
    "residualValue": 1000.00,
    "accumulatedDepreciationOpeningBalance": 0.00,
    "updatedAt": "2025-01-07T10:30:00Z",
    "updatedBy": "john.doe"
  }
}
```

### 1.2 Update Asset Depreciation Parameters
**Endpoint**: `PUT /api/assets/depreciations/assets/{pk}/depreciation-parameters/`

**Description**: Update depreciation parameters for a specific asset.

**Request Payload** (supports both camelCase and snake_case):
```json
{
  "depreciationRate": 12.00,
  "depreciationStartDate": "2025-01-01",
  "expectedEndDate": "2033-01-01",
  "residualValue": 800.00,
  "accumulatedDepreciationOpeningBalance": 0.00,
  "changeReason": "Updated depreciation rate based on new assessment"
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Depreciation parameters updated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "depreciationRate": 12.00,
    "depreciationStartDate": "2025-01-01",
    "expectedEndDate": "2033-01-01",
    "residualValue": 800.00,
    "accumulatedDepreciationOpeningBalance": 0.00,
    "updatedAt": "2025-01-07T10:35:00Z",
    "updatedBy": "john.doe"
  }
}
```

### 1.3 Bulk Update Depreciation Parameters
**Endpoint**: `POST /api/assets/depreciations/assets/bulk/depreciation-parameters/`

**Description**: Update depreciation parameters for multiple assets at once.

**Request Payload**:
```json
{
  "assetIds": [
    "123e4567-e89b-12d3-a456-426614174000",
    "123e4567-e89b-12d3-a456-426614174001"
  ],
  "parameters": {
    "depreciationRate": 15.00,
    "residualValue": 500.00
  },
  "changeReason": "Bulk update for similar asset category"
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Bulk update completed",
  "data": {
    "updatedCount": 2,
    "failedCount": 0,
    "failedAssets": []
  }
}
```

### 1.4 Preview Bulk Update
**Endpoint**: `POST /api/assets/depreciations/assets/bulk/depreciation-parameters/preview/`

**Description**: Preview changes before bulk updating depreciation parameters.

**Request Payload**:
```json
{
  "assetIds": [
    "123e4567-e89b-12d3-a456-426614174000",
    "123e4567-e89b-12d3-a456-426614174001"
  ],
  "parameters": {
    "depreciationRate": 15.00,
    "residualValue": 500.00
  }
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Preview generated successfully",
  "data": {
    "assets": [
      {
        "assetId": "123e4567-e89b-12d3-a456-426614174000",
        "assetName": "Laptop Dell XPS",
        "currentParameters": {
          "depreciationRate": 10.00,
          "residualValue": 1000.00
        },
        "newParameters": {
          "depreciationRate": 15.00,
          "residualValue": 500.00
        },
        "validationIssues": []
      }
    ]
  }
}
```

### 1.5 Get Depreciation Parameters History
**Endpoint**: `GET /api/assets/depreciations/parameters/history/?asset_id={assetId}`

**Description**: Retrieve history of changes to depreciation parameters.

**Query Parameters**:
- `asset_id` (required): Asset UUID
- `page` (optional): Page number (default: 1)
- `pageSize` (optional): Records per page (default: 10)

**Response Example**:
```json
{
  "success": true,
  "message": "History retrieved successfully",
  "data": {
    "totalRecords": 5,
    "totalPages": 1,
    "currentPage": 1,
    "records": [
      {
        "id": "456e7890-e89b-12d3-a456-426614174000",
        "assetId": "123e4567-e89b-12d3-a456-426614174000",
        "previousValues": {
          "depreciationRate": 10.00,
          "depreciationStartDate": "2025-01-01",
          "expectedEndDate": "2035-01-01",
          "residualValue": 1000.00,
          "accumulatedDepreciationOpeningBalance": 0.00
        },
        "newValues": {
          "depreciationRate": 12.00,
          "depreciationStartDate": "2025-01-01",
          "expectedEndDate": "2033-01-01",
          "residualValue": 800.00,
          "accumulatedDepreciationOpeningBalance": 0.00
        },
        "changeReason": "Updated depreciation rate based on new assessment",
        "createdAt": "2025-01-07T10:35:00Z",
        "createdBy": {
          "id": "789e0123-e89b-12d3-a456-426614174000",
          "name": "john.doe"
        }
      }
    ]
  }
}
```

### 1.6 Export Depreciation Parameters History
**Endpoint**: `GET /api/assets/depreciations/parameters/history/export/?asset_id={assetId}`

**Description**: Export depreciation parameters history as CSV.

**Query Parameters**:
- `asset_id` (required): Asset UUID

**Response**: CSV file download

### 1.7 Download Import Template
**Endpoint**: `GET /api/assets/depreciations/parameters/import/template/`

**Description**: Download CSV template for importing depreciation parameters.

**Response**: CSV file download with headers and example data

### 1.8 Preview Import
**Endpoint**: `POST /api/assets/depreciations/parameters/import/preview/`

**Description**: Preview depreciation parameters import from CSV file.

**Request**: Multipart form data with CSV file

**Response Example**:
```json
{
  "success": true,
  "message": "Preview generated successfully",
  "data": {
    "preview": [
      {
        "assetId": "123e4567-e89b-12d3-a456-426614174000",
        "assetName": "Laptop Dell XPS",
        "currentParameters": {
          "depreciationRate": 10.00,
          "residualValue": 1000.00
        },
        "newParameters": {
          "depreciationRate": 15.00,
          "residualValue": 500.00
        },
        "changeReason": "Bulk import update"
      }
    ],
    "errors": [],
    "totalRows": 1,
    "validRows": 1,
    "invalidRows": 0
  }
}
```

### 1.9 Import Depreciation Parameters
**Endpoint**: `POST /api/assets/depreciations/parameters/import/`

**Description**: Import depreciation parameters from CSV file.

**Request**: Multipart form data with CSV file

**Response Example**:
```json
{
  "success": true,
  "message": "Import completed",
  "data": {
    "successCount": 10,
    "failedCount": 2,
    "failedAssets": [
      {
        "row": 5,
        "assetTag": "ASSET-005",
        "reason": "Asset with this tag does not exist"
      }
    ]
  }
}
```

---

## 2. Depreciation Calculation Engine (DCE)

### 2.1 Calculate Depreciable Amount
**Endpoint**: `GET /api/assets/depreciations/calculations/calculate-depreciable-amount/?asset_id={assetId}`

**Description**: Calculate the depreciable amount for an asset (Asset Cost - Residual Value).

**Query Parameters**:
- `asset_id` (required): Asset UUID
- `calculation_date` (optional): Date for calculation (default: today)

**Response Example**:
```json
{
  "success": true,
  "message": "Depreciable amount calculated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Office Computer",
    "calculationDate": "2025-01-07",
    "assetCost": "10000.00",
    "residualValue": "1000.00",
    "depreciableAmount": "9000.00"
  }
}
```

### 2.2 Calculate Annual Depreciation
**Endpoint**: `GET /api/assets/depreciations/calculations/annual-depreciation/?asset_id={assetId}`

**Description**: Calculate annual depreciation for an asset.

**Query Parameters**:
- `asset_id` (required): Asset UUID
- `calculation_date` (optional): Date for calculation (default: today)

**Response Example**:
```json
{
  "success": true,
  "message": "Annual depreciation calculated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Office Computer",
    "calculationDate": "2025-01-07",
    "depreciableAmount": "9000.00",
    "depreciationRate": "10.00",
    "annualDepreciation": "900.00",
    "depreciationMethod": "straight_line"
  }
}
```

### 2.3 Calculate Daily Depreciation Rate
**Endpoint**: `GET /api/assets/depreciations/assets/{asset_id}/depreciation/daily-rate/`

**Description**: Calculate daily depreciation rate for an asset.

**Query Parameters**:
- `calculation_date` (optional): Date for calculation (default: today)

**Response Example**:
```json
{
  "success": true,
  "message": "Daily depreciation rate calculated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Office Computer",
    "calculationDate": "2025-01-07",
    "annualDepreciationRate": "10.00",
    "dailyDepreciationRate": "0.0274",
    "dailyDepreciationAmount": "2.47",
    "depreciationMethod": "straight_line"
  }
}
```

### 2.4 Calculate Depreciation for Specific Date
**Endpoint**: `GET /api/assets/depreciations/assets/{asset_id}/depreciation/as-of-date/?report_date={date}`

**Description**: Calculate total depreciation for an asset up to a specific date.

**Query Parameters**:
- `report_date` (required): Date for calculation (YYYY-MM-DD)

**Response Example**:
```json
{
  "success": true,
  "message": "Depreciation calculated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Office Computer",
    "reportDate": "2026-01-01",
    "depreciationForDate": "900.00",
    "cumulativeDepreciation": "900.00",
    "netBookValue": "9100.00",
    "depreciationMethod": "straight_line"
  }
}
```

### 2.5 Preview Depreciation Recalculation
**Endpoint**: `POST /api/assets/depreciations/assets/{asset_id}/depreciation/recalculate/preview/`

**Description**: Preview depreciation recalculation after parameter changes.

**Request Payload**:
```json
{
  "depreciationRate": 15.00,
  "residualValue": 500.00,
  "reportDate": "2026-01-01"
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Recalculation preview generated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Office Computer",
    "reportDate": "2026-01-01",
    "oldCalculations": {
      "netBookValue": "9100.00",
      "totalDepreciation": "900.00"
    },
    "newCalculations": {
      "netBookValue": "8575.00",
      "totalDepreciation": "1425.00"
    },
    "impact": {
      "nbvDifference": "-525.00",
      "depreciationDifference": "525.00"
    }
  }
}
```

### 2.6 Confirm Depreciation Recalculation
**Endpoint**: `POST /api/assets/depreciations/assets/{asset_id}/depreciation/recalculate/confirm/`

**Description**: Confirm and apply depreciation recalculation.

**Request Payload**:
```json
{
  "depreciationRate": 15.00,
  "residualValue": 500.00,
  "reportDate": "2026-01-01",
  "changeReason": "Updated based on market analysis"
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Depreciation parameters updated and recalculated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "updatedParameters": {
      "depreciationRate": 15.00,
      "residualValue": 500.00
    },
    "updatedCalculations": {
      "netBookValue": "8575.00",
      "totalDepreciation": "1425.00"
    },
    "calculationDate": "2025-01-07T10:40:00Z"
  }
}
```

---

## 3. Net Book Value Calculation (NBV)

### 3.1 Calculate Net Book Value
**Endpoint**: `GET /api/assets/depreciations/assets/{asset_id}/nbv/?as_of_date={date}`

**Description**: Calculate Net Book Value for an asset as of a specific date.

**Query Parameters**:
- `as_of_date` (optional): Date for calculation (default: today)

**Response Example**:
```json
{
  "success": true,
  "message": "Net Book Value calculated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Office Computer",
    "asOfDate": "2026-01-01",
    "assetCost": "10000.00",
    "totalDepreciation": "900.00",
    "netBookValue": "9100.00",
    "residualValue": "1000.00",
    "residualValueReached": false,
    "depreciationMethod": "straight_line"
  }
}
```

### 3.2 Batch Calculate Net Book Value
**Endpoint**: `POST /api/assets/depreciations/assets/nbv/batch/`

**Description**: Calculate Net Book Value for multiple assets.

**Request Payload**:
```json
{
  "assetIds": [
    "123e4567-e89b-12d3-a456-426614174000",
    "123e4567-e89b-12d3-a456-426614174001"
  ],
  "asOfDate": "2026-01-01"
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Batch NBV calculated successfully",
  "data": {
    "results": [
      {
        "assetId": "123e4567-e89b-12d3-a456-426614174000",
        "assetName": "Office Computer",
        "asOfDate": "2026-01-01",
        "assetCost": "10000.00",
        "totalDepreciation": "900.00",
        "netBookValue": "9100.00",
        "residualValue": "1000.00",
        "residualValueReached": false
      }
    ],
    "summary": {
      "totalAssets": 2,
      "successfulCalculations": 2,
      "failedCalculations": 0
    }
  }
}
```

### 3.3 Get NBV History
**Endpoint**: `GET /api/assets/depreciations/nbv/history/?asset_id={assetId}`

**Description**: Retrieve NBV calculation history for an asset.

**Query Parameters**:
- `asset_id` (required): Asset UUID

**Response Example**:
```json
{
  "success": true,
  "message": "NBV history retrieved successfully",
  "data": {
    "records": [
      {
        "id": "789e0123-e89b-12d3-a456-426614174000",
        "assetId": "123e4567-e89b-12d3-a456-426614174000",
        "calculationDate": "2025-01-07T10:30:00Z",
        "asOfDate": "2026-01-01",
        "assetCost": 10000.00,
        "totalDepreciation": 900.00,
        "residualValue": 1000.00,
        "netBookValue": 9100.00,
        "residualValueReached": false,
        "createdAt": "2025-01-07T10:30:00Z",
        "createdBy": {
          "id": "789e0123-e89b-12d3-a456-426614174000",
          "name": "john.doe"
        }
      }
    ]
  }
}
```

### 3.4 Generate NBV Projection
**Endpoint**: `GET /api/assets/depreciations/nbv/projection/?asset_id={assetId}&interval={interval}`

**Description**: Generate NBV projection over asset's useful life.

**Query Parameters**:
- `asset_id` (required): Asset UUID
- `interval` (optional): Projection interval (monthly, quarterly, yearly)
- `start_date` (optional): Start date for projection
- `end_date` (optional): End date for projection

**Response Example**:
```json
{
  "success": true,
  "message": "NBV projection generated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Laptop Dell XPS",
    "interval": "monthly",
    "startDate": "2025-01-01",
    "endDate": "2035-01-01",
    "residualValue": 1000.00,
    "residualValueReachedDate": "2035-01-01",
    "projectionPoints": [
      {
        "date": "2025-01-31",
        "assetCost": 10000.00,
        "totalDepreciation": 76.44,
        "netBookValue": 9923.56,
        "residualValueReached": false
      },
      {
        "date": "2025-02-28",
        "assetCost": 10000.00,
        "totalDepreciation": 145.48,
        "netBookValue": 9854.52,
        "residualValueReached": false
      }
    ],
    "calculationDate": "2025-01-07T10:30:00Z"
  }
}
```

### 3.5 Compare Actual vs Projected NBV
**Endpoint**: `GET /api/assets/depreciations/nbv/comparison/?asset_id={assetId}&projection_date={date}&as_of_date={date}`

**Description**: Compare actual NBV against projected NBV.

**Query Parameters**:
- `asset_id` (required): Asset UUID
- `projection_date` (optional): Date when projection was made
- `as_of_date` (optional): Date for comparison (default: today)

**Response Example**:
```json
{
  "success": true,
  "message": "NBV comparison generated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Laptop Dell XPS",
    "projectionDate": "2025-01-01",
    "asOfDate": "2026-01-01",
    "comparisonData": [
      {
        "date": "2025-06-01",
        "projectedNBV": 9550.00,
        "actualNBV": 9600.00,
        "variance": 50.00,
        "variancePercentage": 0.52
      }
    ],
    "varianceAnalysis": [
      "No significant variances between actual and projected NBV."
    ],
    "calculationDate": "2025-01-07T10:30:00Z"
  }
}
```

---

## 4. Disposal Integration (DI)

### 4.1 Get Accumulated Depreciation for Disposal
**Endpoint**: `GET /api/assets/depreciations/assets/{asset_id}/disposal/accumulated-depreciation/?disposalDate={date}`

**Description**: Get accumulated depreciation for asset disposal.

**Query Parameters**:
- `disposalDate` (required): Date of disposal (YYYY-MM-DD)

**Response Example**:
```json
{
  "success": true,
  "message": "Accumulated depreciation calculated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Laptop Dell XPS",
    "assetCost": "1500.00",
    "disposalDate": "2024-01-15",
    "accumulatedDepreciation": "750.00",
    "netBookValue": "750.00",
    "calculationDate": "2024-01-15"
  }
}
```

### 4.2 Calculate Gain/Loss on Disposal
**Endpoint**: `GET /api/assets/depreciations/assets/{asset_id}/disposal/gain-loss/?disposalDate={date}&disposalProceeds={amount}`

**Description**: Calculate gain or loss on asset disposal.

**Query Parameters**:
- `disposalDate` (required): Date of disposal (YYYY-MM-DD)
- `disposalProceeds` (required): Amount received from disposal

**Response Example**:
```json
{
  "success": true,
  "message": "Gain/loss calculated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Laptop Dell XPS",
    "assetCost": "1500.00",
    "disposalDate": "2024-01-15",
    "disposalProceeds": "800.00",
    "accumulatedDepreciation": "750.00",
    "netBookValue": "750.00",
    "gainLoss": "50.00",
    "isGain": true,
    "calculationDate": "2024-01-15"
  }
}
```

### 4.3 Generate Disposal Financial Entries
**Endpoint**: `POST /api/assets/depreciations/assets/{asset_id}/disposal/financial-entries/`

**Description**: Generate financial entries for asset disposal.

**Request Payload**:
```json
{
  "disposalId": "DISPOSAL-001",
  "disposalDate": "2026-01-01",
  "disposalProceeds": 8500.00,
  "notes": "Asset sold to external party"
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Financial entries generated successfully",
  "data": {
    "disposalId": "DISPOSAL-001",
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Laptop Dell XPS",
    "financialEntries": [
      {
        "entryId": "ENTRY-DISPOSAL-001-001",
        "entryType": "ASSET_REMOVAL",
        "accountCode": "1500",
        "accountName": "Fixed Assets",
        "debit": 0.00,
        "credit": 10000.00,
        "description": "Remove asset Laptop Dell XPS from books due to disposal"
      },
      {
        "entryId": "ENTRY-DISPOSAL-001-002",
        "entryType": "DEPRECIATION_REMOVAL",
        "accountCode": "1510",
        "accountName": "Accumulated Depreciation",
        "debit": 900.00,
        "credit": 0.00,
        "description": "Remove accumulated depreciation for asset Laptop Dell XPS due to disposal"
      },
      {
        "entryId": "ENTRY-DISPOSAL-001-003",
        "entryType": "DISPOSAL_PROCEEDS",
        "accountCode": "1000",
        "accountName": "Cash/Bank",
        "debit": 8500.00,
        "credit": 0.00,
        "description": "Record proceeds from disposal of asset Laptop Dell XPS"
      },
      {
        "entryId": "ENTRY-DISPOSAL-001-004",
        "entryType": "GAIN_LOSS",
        "accountCode": "5100",
        "accountName": "Loss on Asset Disposal",
        "debit": 600.00,
        "credit": 0.00,
        "description": "Record loss on disposal of asset Laptop Dell XPS"
      }
    ],
    "summary": {
      "totalDebit": 10000.00,
      "totalCredit": 10000.00,
      "balanced": true
    },
    "generatedAt": "2025-01-07T10:30:00Z"
  }
}
```

### 4.4 Preview Disposal Financial Entries
**Endpoint**: `GET /api/assets/depreciations/assets/{asset_id}/disposal/financial-entries/preview/?disposalDate={date}&disposalProceeds={amount}`

**Description**: Preview financial entries for asset disposal.

**Query Parameters**:
- `disposalDate` (required): Date of disposal (YYYY-MM-DD)
- `disposalProceeds` (required): Amount received from disposal

**Response**: Same structure as Generate Disposal Financial Entries

### 4.5 Calculate Partial Disposal
**Endpoint**: `GET /api/assets/depreciations/assets/{asset_id}/disposal/partial/?disposalDate={date}&disposalProceeds={amount}&disposalPercentage={percentage}`

**Description**: Calculate values for partial asset disposal.

**Query Parameters**:
- `disposalDate` (required): Date of disposal (YYYY-MM-DD)
- `disposalProceeds` (required): Amount received from disposal
- `disposalPercentage` (required): Percentage of asset being disposed (0-100)
- `disposalMethod` (optional): Method of disposal (percentage or value)
- `disposalValue` (optional): Value of portion being disposed (if method is 'value')

**Response Example**:
```json
{
  "success": true,
  "message": "Partial disposal calculated successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Laptop Dell XPS",
    "disposalDate": "2026-01-01",
    "disposalMethod": "percentage",
    "disposalPercentage": 50.00,
    "disposalValue": 5000.00,
    "disposalProceeds": 4500.00,
    "originalValues": {
      "assetCost": 10000.00,
      "accumulatedDepreciation": 900.00,
      "netBookValue": 9100.00
    },
    "disposedPortion": {
      "assetCost": 5000.00,
      "accumulatedDepreciation": 450.00,
      "netBookValue": 4550.00,
      "gainLoss": -50.00,
      "isGain": false
    },
    "remainingPortion": {
      "assetCost": 5000.00,
      "accumulatedDepreciation": 450.00,
      "netBookValue": 4550.00
    },
    "calculationDate": "2025-01-07T10:30:00Z"
  }
}
```

### 4.6 Process Partial Disposal
**Endpoint**: `POST /api/assets/depreciations/assets/{asset_id}/disposal/partial/`

**Description**: Process partial disposal of an asset.

**Request Payload**:
```json
{
  "disposalDate": "2026-01-01",
  "disposalProceeds": 4500.00,
  "disposalPercentage": 50.00,
  "disposalMethod": "percentage",
  "notes": "Partial disposal - sold half of the equipment"
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Partial disposal processed successfully",
  "data": {
    "disposalId": "DISPOSAL-123e4567-e89b-12d3-a456-426614174000-20260101",
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "remainingAssetId": null,
    "financialEntriesGenerated": true
  }
}
```

### 4.7 Get Disposal Financial History
**Endpoint**: `GET /api/assets/depreciations/assets/{asset_id}/disposal/history/`

**Description**: Get disposal financial history for an asset.

**Response Example**:
```json
{
  "success": true,
  "message": "Disposal history retrieved successfully",
  "data": {
    "assetId": "123e4567-e89b-12d3-a456-426614174000",
    "assetName": "Laptop Dell XPS",
    "disposals": []
  }
}
```

### 4.8 Get Disposed Assets List
**Endpoint**: `GET /api/assets/depreciations/assets/disposed/`

**Description**: Get list of disposed assets with pagination and filtering.

**Query Parameters**:
- `page` (optional): Page number (default: 1)
- `pageSize` (optional): Records per page (default: 10)
- `startDate` (optional): Filter by disposal date from
- `endDate` (optional): Filter by disposal date to
- `disposalType` (optional): Filter by disposal type

**Response Example**:
```json
{
  "success": true,
  "message": "Disposed assets retrieved successfully",
  "data": {
    "totalRecords": 25,
    "totalPages": 3,
    "currentPage": 1,
    "records": [
      {
        "assetId": "123e4567-e89b-12d3-a456-426614174000",
        "assetName": "Laptop Dell XPS",
        "disposalId": null,
        "disposalDate": null,
        "disposalType": "sale",
        "isPartial": false,
        "disposalProceeds": null,
        "gainLoss": null,
        "isGain": null
      }
    ]
  }
}
```

---

## 5. Reporting and Analytics (RA)

### 5.1 Generate Depreciation Schedule Report
**Endpoint**: `POST /api/assets/depreciations/reports/depreciation-schedule/`

**Description**: Generate a depreciation schedule report showing projected depreciation over assets' useful life.

**Request Payload**:
```json
{
  "assetIds": [
    "123e4567-e89b-12d3-a456-426614174000",
    "123e4567-e89b-12d3-a456-426614174001"
  ],
  "filters": {
    "categories": ["category-uuid-1"],
    "departments": ["dept-uuid-1"],
    "acquisitionDateFrom": "2020-01-01",
    "acquisitionDateTo": "2025-01-01"
  },
  "reportPeriod": {
    "startDate": "2025-01-01",
    "endDate": "2030-01-01"
  },
  "interval": "monthly",
  "includeFullyDepreciated": false
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Depreciation schedule report generated successfully",
  "data": {
    "reportId": "RPT-DEPR-SCHED-20250107-001",
    "reportName": "Depreciation Schedule Report",
    "reportPeriod": {
      "startDate": "2025-01-01",
      "endDate": "2030-01-01"
    },
    "interval": "monthly",
    "generatedAt": "2025-01-07T10:30:00Z",
    "assets": [
      {
        "assetId": "123e4567-e89b-12d3-a456-426614174000",
        "assetName": "Laptop Dell XPS",
        "assetCategory": "IT Equipment",
        "assetCost": 10000.00,
        "residualValue": 1000.00,
        "depreciationRate": 10.00,
        "depreciationStartDate": "2025-01-01",
        "expectedEndDate": "2035-01-01",
        "accumulatedDepreciationToDate": 0.00,
        "netBookValueToDate": 10000.00,
        "schedulePoints": [
          {
            "periodEndDate": "2025-01-31",
            "periodDepreciation": 76.44,
            "accumulatedDepreciation": 76.44,
            "netBookValue": 9923.56,
            "residualValueReached": false
          }
        ]
      }
    ],
    "summary": {
      "totalAssets": 1,
      "totalAssetCost": 10000.00,
      "totalResidualValue": 1000.00,
      "totalAccumulatedDepreciationToDate": 0.00,
      "totalNetBookValueToDate": 10000.00,
      "periodTotals": [
        {
          "periodEndDate": "2025-01-31",
          "totalPeriodDepreciation": 76.44,
          "totalAccumulatedDepreciation": 76.44,
          "totalNetBookValue": 9923.56
        }
      ]
    }
  }
}
```

---

## 6. Complete API Endpoint List

### Asset Parameters Management
1. `GET /api/assets/depreciations/assets/{pk}/depreciation-parameters/` - Get parameters
2. `PUT /api/assets/depreciations/assets/{pk}/depreciation-parameters/` - Update parameters
3. `POST /api/assets/depreciations/assets/bulk/depreciation-parameters/` - Bulk update
4. `POST /api/assets/depreciations/assets/bulk/depreciation-parameters/preview/` - Preview bulk update
5. `GET /api/assets/depreciations/parameters/history/` - Get history
6. `GET /api/assets/depreciations/parameters/history/export/` - Export history
7. `GET /api/assets/depreciations/parameters/import/template/` - Download template
8. `POST /api/assets/depreciations/parameters/import/preview/` - Preview import
9. `POST /api/assets/depreciations/parameters/import/` - Import parameters

### Depreciation Calculations
10. `GET /api/assets/depreciations/calculations/calculate-depreciable-amount/` - Calculate depreciable amount
11. `GET /api/assets/depreciations/calculations/annual-depreciation/` - Calculate annual depreciation
12. `GET /api/assets/depreciations/assets/{asset_id}/depreciation/daily-rate/` - Calculate daily rate
13. `GET /api/assets/depreciations/assets/{asset_id}/depreciation/as-of-date/` - Calculate for specific date
14. `POST /api/assets/depreciations/assets/{asset_id}/depreciation/recalculate/preview/` - Preview recalculation
15. `POST /api/assets/depreciations/assets/{asset_id}/depreciation/recalculate/confirm/` - Confirm recalculation

### Net Book Value
16. `GET /api/assets/depreciations/assets/{asset_id}/nbv/` - Calculate NBV
17. `POST /api/assets/depreciations/assets/nbv/batch/` - Batch calculate NBV
18. `GET /api/assets/depreciations/nbv/history/` - Get NBV history
19. `GET /api/assets/depreciations/nbv/history/export/` - Export NBV history
20. `GET /api/assets/depreciations/nbv/projection/` - Generate NBV projection
21. `GET /api/assets/depreciations/nbv/comparison/` - Compare actual vs projected NBV

### Disposal Integration
22. `GET /api/assets/depreciations/assets/{asset_id}/disposal/accumulated-depreciation/` - Get accumulated depreciation for disposal
23. `GET /api/assets/depreciations/assets/{asset_id}/disposal/gain-loss/` - Calculate gain/loss on disposal
24. `POST /api/assets/depreciations/assets/{asset_id}/disposal/financial-entries/` - Generate financial entries
25. `GET /api/assets/depreciations/assets/{asset_id}/disposal/financial-entries/preview/` - Preview financial entries
26. `GET /api/assets/depreciations/assets/{asset_id}/disposal/partial/` - Calculate partial disposal
27. `POST /api/assets/depreciations/assets/{asset_id}/disposal/partial/` - Process partial disposal
28. `GET /api/assets/depreciations/assets/{asset_id}/disposal/history/` - Get disposal history
29. `GET /api/assets/depreciations/assets/disposed/` - List disposed assets

### Reporting and Analytics
30. `POST /api/assets/depreciations/reports/depreciation-schedule/` - Generate schedule report
31. `POST /api/assets/depreciations/reports/depreciation-schedule/export/` - Export schedule report
32. `POST /api/assets/depreciations/reports/accumulated-depreciation/` - Generate accumulated depreciation report
33. `POST /api/assets/depreciations/reports/accumulated-depreciation/export/` - Export accumulated depreciation report
34. `POST /api/assets/depreciations/reports/analytics-dashboard/` - Generate analytics dashboard
35. `POST /api/assets/depreciations/reports/analytics-dashboard/export/` - Export analytics dashboard
36. `POST /api/assets/depreciations/reports/financial-impact-analysis/` - Generate financial impact analysis
37. `POST /api/assets/depreciations/reports/financial-impact-analysis/export/` - Export financial impact analysis
38. `POST /api/assets/depreciations/reports/depreciation-forecast/` - Generate forecast report
39. `POST /api/assets/depreciations/reports/depreciation-forecast/export/` - Export forecast report

### Category-Based Depreciation Management (NEW)
40. `GET /api/assets/depreciations/categories/{pk}/depreciation-parameters/` - Get category defaults
41. `PUT /api/assets/depreciations/categories/{pk}/depreciation-parameters/` - Update category defaults
42. `GET /api/assets/depreciations/categories/{category_id}/depreciation-summary/` - Get category summary
43. `POST /api/assets/depreciations/categories/{category_id}/apply-defaults/` - Apply category defaults to assets
44. `POST /api/assets/depreciations/categories/{category_id}/preview-defaults/` - Preview category defaults application
45. `GET /api/assets/depreciations/assets/{asset_id}/effective-parameters/` - Get effective parameters (asset + category)

---

## 6. Category-Based Depreciation Management (NEW FEATURE)

### 6.1 Get Category Depreciation Parameters
**Endpoint**: `GET /api/assets/depreciations/categories/{pk}/depreciation-parameters/`

**Description**: Retrieve default depreciation parameters for an asset category.

**Response Example**:
```json
{
  "success": true,
  "message": "Category depreciation parameters retrieved successfully",
  "data": {
    "id": "cat-123e4567-e89b-12d3-a456-426614174000",
    "name": "IT Equipment",
    "default_depreciation_rate": 20.00,
    "default_useful_life_years": 5,
    "default_residual_value_percentage": 10.00
  }
}
```

### 6.2 Update Category Depreciation Parameters
**Endpoint**: `PUT /api/assets/depreciations/categories/{pk}/depreciation-parameters/`

**Description**: Update default depreciation parameters for an asset category.

**Request Payload**:
```json
{
  "default_depreciation_rate": 25.00,
  "default_useful_life_years": 4,
  "default_residual_value_percentage": 15.00
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Category depreciation parameters updated successfully",
  "data": {
    "id": "cat-123e4567-e89b-12d3-a456-426614174000",
    "name": "IT Equipment",
    "default_depreciation_rate": 25.00,
    "default_useful_life_years": 4,
    "default_residual_value_percentage": 15.00
  }
}
```

### 6.3 Get Category Depreciation Summary
**Endpoint**: `GET /api/assets/depreciations/categories/{category_id}/depreciation-summary/`

**Description**: Get summary of how assets in the category are using depreciation parameters.

**Response Example**:
```json
{
  "success": true,
  "message": "Category depreciation summary retrieved successfully",
  "data": {
    "category": {
      "id": "cat-123e4567-e89b-12d3-a456-426614174000",
      "name": "IT Equipment",
      "default_depreciation_rate": 20.00,
      "default_useful_life_years": 5,
      "default_residual_value_percentage": 10.00
    },
    "assets_summary": {
      "total_assets": 25,
      "assets_using_category_rate": 18,
      "assets_with_custom_rate": 5,
      "assets_without_rate": 2
    }
  }
}
```

### 6.4 Preview Category Defaults Application
**Endpoint**: `POST /api/assets/depreciations/categories/{category_id}/preview-defaults/`

**Description**: Preview what would happen if category defaults were applied to assets.

**Request Payload**:
```json
{
  "asset_ids": [
    "123e4567-e89b-12d3-a456-426614174000",
    "123e4567-e89b-12d3-a456-426614174001"
  ]
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Category defaults preview generated successfully",
  "data": {
    "category": {
      "id": "cat-123e4567-e89b-12d3-a456-426614174000",
      "name": "IT Equipment",
      "default_depreciation_rate": 20.00,
      "default_useful_life_years": 5,
      "default_residual_value_percentage": 10.00
    },
    "preview": [
      {
        "asset_id": "123e4567-e89b-12d3-a456-426614174000",
        "asset_tag": "IT-001",
        "asset_name": "Laptop Dell XPS",
        "current_parameters": {
          "depreciation_rate": null,
          "residual_value": null,
          "expected_end_date": null
        },
        "new_parameters": {
          "depreciation_rate": 20.00,
          "residual_value": 1000.00,
          "expected_end_date": "2030-01-01"
        },
        "will_be_updated": true
      }
    ],
    "summary": {
      "total_assets": 2,
      "assets_to_update": 1,
      "assets_no_change": 1
    }
  }
}
```

### 6.5 Apply Category Defaults to Assets
**Endpoint**: `POST /api/assets/depreciations/categories/{category_id}/apply-defaults/`

**Description**: Apply category default depreciation parameters to assets.

**Request Payload**:
```json
{
  "asset_ids": [
    "123e4567-e89b-12d3-a456-426614174000",
    "123e4567-e89b-12d3-a456-426614174001"
  ],
  "override_existing": false
}
```

**Response Example**:
```json
{
  "success": true,
  "message": "Category defaults applied successfully",
  "data": {
    "total_assets": 2,
    "updated_assets": 1,
    "skipped_assets": 1,
    "errors": [],
    "details": [
      {
        "asset_id": "123e4567-e89b-12d3-a456-426614174000",
        "asset_tag": "IT-001",
        "asset_name": "Laptop Dell XPS",
        "category_name": "IT Equipment",
        "applied_parameters": {
          "depreciation_rate": 20.00,
          "residual_value": 1000.00,
          "expected_end_date": "2030-01-01"
        }
      }
    ]
  }
}
```

### 6.6 Get Asset Effective Depreciation Parameters
**Endpoint**: `GET /api/assets/depreciations/assets/{asset_id}/effective-parameters/`

**Description**: Get the effective depreciation parameters for an asset (considering both asset-level and category-level parameters with proper precedence).

**Response Example**:
```json
{
  "success": true,
  "message": "Effective depreciation parameters retrieved successfully",
  "data": {
    "asset_id": "123e4567-e89b-12d3-a456-426614174000",
    "asset_tag": "IT-001",
    "asset_name": "Laptop Dell XPS",
    "category_name": "IT Equipment",
    "effective_depreciation_rate": 15.00,
    "effective_residual_value": 800.00,
    "effective_expected_end_date": "2028-01-01",
    "parameter_sources": {
      "depreciation_rate_source": "asset",
      "residual_value_source": "asset", 
      "expected_end_date_source": "category"
    },
    "category_defaults": {
      "id": "cat-123e4567-e89b-12d3-a456-426614174000",
      "name": "IT Equipment",
      "default_depreciation_rate": 20.00,
      "default_useful_life_years": 5,
      "default_residual_value_percentage": 10.00
    }
  }
}
```

---

## 7. Precedence Hierarchy (NEW FEATURE)

### **Parameter Resolution Order**
1. **Asset-Level Parameters** (Highest Precedence)
   - `asset.depreciation_rate` overrides `category.default_depreciation_rate`
   - `asset.residual_value` overrides `category.default_residual_value_percentage`
   - `asset.expected_end_date` overrides calculated date from `category.default_useful_life_years`

2. **Category-Level Defaults** (Fallback)
   - Used when asset-level parameters are not set
   - `default_residual_value_percentage` applied to `asset.purchase_value`
   - `default_useful_life_years` added to `asset.depreciation_start_date`

3. **System Defaults** (Final Fallback)
   - Returns 0.00 for rates and values when neither asset nor category has parameters

### **Example Scenarios**

#### Scenario 1: Asset Override
```json
// Asset has custom rate, category has default
{
  "asset_depreciation_rate": 15.00,        // ← Used (asset precedence)
  "category_default_rate": 20.00,          // ← Ignored
  "effective_rate": 15.00,
  "source": "asset"
}
```

#### Scenario 2: Category Fallback
```json
// Asset has no rate, category has default
{
  "asset_depreciation_rate": null,         // ← Not set
  "category_default_rate": 20.00,          // ← Used (category fallback)
  "effective_rate": 20.00,
  "source": "category"
}
```

#### Scenario 3: Mixed Sources
```json
// Asset has some parameters, category provides others
{
  "depreciation_rate": 15.00,              // From asset (precedence)
  "residual_value": 1000.00,               // From category default (10% of $10,000)
  "expected_end_date": "2028-01-01",       // From asset (precedence)
  "sources": {
    "depreciation_rate_source": "asset",
    "residual_value_source": "category",
    "expected_end_date_source": "asset"
  }
}
```

---

## 8. Testing Priority Order (UPDATED)

### High Priority (Core Functionality)
1. Asset parameter management (endpoints 1-2) - **INCLUDES ASSET-LEVEL UPDATES**
2. Category parameter management (endpoints 40-41) - **NEW CATEGORY DEFAULTS**
3. Effective parameters resolution (endpoint 45) - **NEW PRECEDENCE LOGIC**
4. Basic depreciation calculations (endpoints 10-13)
5. NBV calculations (endpoints 16-17)

### Medium Priority (Advanced Features)
1. Category defaults application (endpoints 43-44) - **NEW BULK CATEGORY OPERATIONS**
2. Bulk operations (endpoints 3-4)
3. History tracking (endpoints 5-6, 18-19)
4. Recalculation features (endpoints 14-15)
5. Basic reporting (endpoints 30, 32)


### Lower Priority (Advanced Reporting)
1. Import/export features (endpoints 7-9)
2. Advanced analytics (endpoints 34-39)
3. Projections and comparisons (endpoints 20-21)
4. Partial disposal (endpoints 26-27)

---

## 9. Implementation Notes

### Key Features Implemented
- **Complete Asset Parameters Management**: Full CRUD operations with history tracking
- **Category-Based Depreciation**: Hierarchical parameter resolution with precedence logic
- **Comprehensive Calculations**: Depreciable amount, annual/daily depreciation, NBV calculations
- **Disposal Integration**: Full and partial disposal with financial entries generation
- **Advanced Reporting**: Multiple report types with export capabilities
- **Bulk Operations**: Mass updates with preview functionality
- **Import/Export**: CSV-based data exchange with validation

### Authentication & Authorization
All endpoints require valid JWT authentication. The system uses Django's permission framework to ensure users can only access resources within their company scope.

### Error Handling
All endpoints follow a consistent error response format:
```json
{
  "success": false,
  "message": "Error description",
  "error": "Detailed error information (optional)"
}
```

### Data Validation
- All monetary values are validated as positive decimals
- Date fields follow ISO 8601 format (YYYY-MM-DD)
- Depreciation rates are validated between 0-100%
- Asset cost vs residual value relationships are enforced

This completes the comprehensive API documentation for manual testing of the Depreciation Module.