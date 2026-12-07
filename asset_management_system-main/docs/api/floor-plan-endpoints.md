# Floor Plan API Endpoints

This document describes all the available API endpoints for floor plan management functionality.

## Overview

The floor plan management system provides comprehensive APIs for:
- File upload and validation (PDF, JPG/JPEG)
- Interactive navigation with tile serving
- Location association and hierarchy
- Metadata management
- Search and filtering

## Base URL

All endpoints are prefixed with `/api/v1/`

## Authentication

All endpoints require authentication via Bearer token in the Authorization header:
```
Authorization: Bearer <your-token>
```

## Core Floor Plan Management

### 1. List Floor Plans
**GET** `/api/v1/floor-plans/`

List all floor plans with pagination, search, and filtering.

**Query Parameters:**
- `search` (string): Search in name and description
- `location_id` (UUID): Filter by location ID
- `file_format` (string): Filter by file format (pdf, image)
- `date_from` (datetime): Filter by creation date from
- `date_to` (datetime): Filter by creation date to
- `ordering` (string): Sort order (name, -name, created_at, -created_at, file_size, -file_size)
- `page` (int): Page number (default: 1)
- `page_size` (int): Items per page (default: 20)

**Response:**
```json
{
  "count": 25,
  "next": "http://api/v1/floor-plans/?page=2",
  "previous": null,
  "results": [
    {
      "id": "uuid",
      "name": "Building A - Floor 1",
      "description": "Main floor plan for Building A",
      "file_name": "building_a_floor_1.pdf",
      "file_size_mb": 2.5,
      "file_format": "pdf",
      "width": 2400,
      "height": 1800,
      "location": "uuid",
      "location_name": "Building A",
      "preview_url": "/api/v1/floor-plans/uuid/preview?size=thumbnail",
      "is_active": true,
      "created_at": "2024-01-15T10:30:00Z",
      "created_by_name": "John Doe"
    }
  ]
}
```

### 2. Get Floor Plan Details
**GET** `/api/v1/floor-plans/{id}/`

Get detailed information about a specific floor plan.

**Response:**
```json
{
  "id": "uuid",
  "name": "Building A - Floor 1",
  "description": "Main floor plan for Building A",
  "file_name": "building_a_floor_1.pdf",
  "file_size": 2621440,
  "file_size_mb": 2.5,
  "file_format": "pdf",
  "file_extension": ".pdf",
  "mime_type": "application/pdf",
  "width": 2400,
  "height": 1800,
  "location": "uuid",
  "location_name": "Building A",
  "location_details": {
    "id": "uuid",
    "name": "Building A",
    "location_type": "building",
    "site_name": "Main Campus",
    "site_id": "uuid"
  },
  "preview_url": "/api/v1/floor-plans/uuid/preview",
  "tile_base_url": "/api/v1/floor-plans/uuid/tiles",
  "metadata": {
    "page_count": 1,
    "converted_width": 2400,
    "converted_height": 1800,
    "conversion_dpi": 300
  },
  "is_active": true,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z",
  "created_by": "uuid",
  "created_by_name": "John Doe",
  "updated_by": "uuid",
  "updated_by_name": "John Doe"
}
```

### 3. Update Floor Plan Metadata
**PUT** `/api/v1/floor-plans/{id}/`
**PATCH** `/api/v1/floor-plans/{id}/`

Update floor plan name and description.

**Request Body:**
```json
{
  "name": "Updated Floor Plan Name",
  "description": "Updated description"
}
```

### 4. Delete Floor Plan
**DELETE** `/api/v1/floor-plans/{id}/`

Soft delete a floor plan (marks as deleted, cleans up files).

**Response:** `204 No Content`

### 5. Associate with Location
**PUT** `/api/v1/floor-plans/{id}/location/`

Associate a floor plan with a location.

**Request Body:**
```json
{
  "location_id": "uuid"
}
```

## File Upload

### 6. Upload Floor Plan
**POST** `/api/v1/floor-plans/upload/`

Upload a single floor plan file.

**Content-Type:** `multipart/form-data`

**Form Fields:**
- `file` (file): Floor plan file (PDF, JPG, JPEG)
- `location_id` (UUID, optional): Location to associate with
- `name` (string, optional): Custom name (defaults to filename)
- `description` (string, optional): Description

**File Requirements:**
- **Formats:** PDF, JPG, JPEG
- **Size:** 100KB - 5MB
- **Image Dimensions:** Minimum 1200x1200 pixels

**Response:**
```json
{
  "id": "uuid",
  "name": "building_a_floor_1.pdf",
  "preview_url": "/api/v1/floor-plans/uuid/preview",
  "metadata": {
    "width": 2400,
    "height": 1800,
    "file_format": "pdf",
    "page_count": 1
  },
  "message": "Floor plan uploaded successfully"
}
```

**Error Response:**
```json
{
  "errors": {
    "file": ["File size too large. Maximum size: 5 MB"],
    "location_id": ["Location not found or not accessible"]
  }
}
```

### 7. Bulk Upload Floor Plans
**POST** `/api/v1/floor-plans/bulk-upload/`

Upload multiple floor plan files (max 10 files).

**Content-Type:** `multipart/form-data`

**Form Fields:**
- `files` (array of files): Floor plan files
- `location_id` (UUID, optional): Default location for all files

**Response:**
```json
{
  "successful_uploads": [
    {
      "id": "uuid",
      "name": "floor1.pdf",
      "preview_url": "/api/v1/floor-plans/uuid/preview",
      "metadata": {...},
      "message": "Floor plan uploaded successfully"
    }
  ],
  "failed_uploads": [
    {
      "filename": "invalid.txt",
      "index": 1,
      "errors": {
        "file": ["Unsupported file format"]
      }
    }
  ],
  "total_files": 2,
  "successful_count": 1,
  "failed_count": 1
}
```

## Interactive Navigation

### 8. Get Preview Image
**GET** `/api/v1/floor-plans/{id}/preview/`

Get a preview image of the floor plan.

**Query Parameters:**
- `size` (string): Preview size (thumbnail, medium, full) - default: medium

**Response:** Image file (JPEG)

**Headers:**
- `Content-Type: image/jpeg`
- `Cache-Control: public, max-age=86400`

### 9. Get Navigation Tile
**GET** `/api/v1/floor-plans/{id}/tiles/{z}/{x}/{y}/`

Get a specific tile for interactive navigation.

**Path Parameters:**
- `z` (int): Zoom level (0-5)
- `x` (int): Tile X coordinate
- `y` (int): Tile Y coordinate

**Response:** Tile image (JPEG, 256x256 pixels)

**Headers:**
- `Content-Type: image/jpeg`
- `Cache-Control: public, max-age=86400`

## Location Integration

### 10. Get Floor Plans by Location
**GET** `/api/v1/locations/{location_id}/floor-plans/`

Get all floor plans associated with a specific location.

**Query Parameters:**
- `ordering` (string): Sort order

**Response:**
```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "uuid",
      "name": "Floor 1",
      "description": "Ground floor",
      "file_name": "floor1.pdf",
      "file_size_mb": 2.1,
      "file_format": "pdf",
      "width": 2400,
      "height": 1800,
      "location": "uuid",
      "location_name": "Building A",
      "preview_url": "/api/v1/floor-plans/uuid/preview?size=thumbnail",
      "is_active": true,
      "created_at": "2024-01-15T10:30:00Z",
      "created_by_name": "John Doe"
    }
  ]
}
```

### 11. Get Location Hierarchy
**GET** `/api/v1/locations/hierarchy/`

Get location hierarchy with floor plan indicators.

**Query Parameters:**
- `search` (string): Search in location name and type

**Response:**
```json
[
  {
    "id": "uuid",
    "name": "Main Campus",
    "location_type": "site",
    "description": "Main campus site",
    "site": null,
    "site_name": null,
    "parent_location": null,
    "parent_location_name": null,
    "floor_plan_count": 5,
    "has_floor_plans": true,
    "is_active": true
  },
  {
    "id": "uuid",
    "name": "Building A",
    "location_type": "building",
    "description": "Main office building",
    "site": "uuid",
    "site_name": "Main Campus",
    "parent_location": "uuid",
    "parent_location_name": "Main Campus",
    "floor_plan_count": 3,
    "has_floor_plans": true,
    "is_active": true
  }
]
```

## Advanced Features (RFID Integration)

### 12. RFID and Mislocation Features
**Base Path:** `/api/v1/floor-plans/rfid/`

These endpoints provide advanced RFID integration and mislocation detection features:

- `GET /api/v1/floor-plans/rfid/mislocation-events/` - Asset mislocation events
- `GET /api/v1/floor-plans/rfid/highlighting-rules/` - Mislocation highlighting rules
- `GET /api/v1/floor-plans/rfid/rfid-detection-rules/` - RFID detection rules
- `GET /api/v1/floor-plans/rfid/floor-plan-permissions/` - Floor plan permissions
- `GET /api/v1/floor-plans/rfid/floor-plan-access-logs/` - Access logs
- `GET /api/v1/floor-plans/rfid/rfid-integration/` - RFID integration management

### 13. Polygon and Asset Position Management

#### Floor Plan Polygons
- `GET /api/v1/floor-plans/{floor_plan_id}/polygons/` - List polygons
- `POST /api/v1/floor-plans/{floor_plan_id}/polygons/` - Create polygon
- `GET /api/v1/floor-plans/{floor_plan_id}/polygons/{id}/` - Get polygon
- `PUT /api/v1/floor-plans/{floor_plan_id}/polygons/{id}/` - Update polygon
- `DELETE /api/v1/floor-plans/{floor_plan_id}/polygons/{id}/` - Delete polygon

#### Asset Positions
- `GET /api/v1/floor-plans/{floor_plan_id}/asset-positions/` - List asset positions
- `POST /api/v1/floor-plans/{floor_plan_id}/asset-positions/` - Create asset position
- `GET /api/v1/floor-plans/{floor_plan_id}/asset-positions/{id}/` - Get asset position
- `PUT /api/v1/floor-plans/{floor_plan_id}/asset-positions/{id}/` - Update asset position
- `DELETE /api/v1/floor-plans/{floor_plan_id}/asset-positions/{id}/` - Delete asset position

## Error Responses

### Common Error Codes

**400 Bad Request**
```json
{
  "errors": {
    "field_name": ["Error message"]
  }
}
```

**401 Unauthorized**
```json
{
  "detail": "Authentication credentials were not provided."
}
```

**403 Forbidden**
```json
{
  "detail": "You do not have permission to perform this action."
}
```

**404 Not Found**
```json
{
  "detail": "Floor plan not found."
}
```

**413 Payload Too Large**
```json
{
  "error": "File size too large",
  "details": "Maximum file size is 5MB"
}
```

**500 Internal Server Error**
```json
{
  "error": "Floor plan upload failed",
  "details": "Processing error occurred"
}
```

## Usage Examples

### JavaScript/Fetch API

```javascript
// Upload a floor plan
const formData = new FormData();
formData.append('file', fileInput.files[0]);
formData.append('location_id', 'uuid');
formData.append('name', 'My Floor Plan');

const response = await fetch('/api/v1/floor-plans/upload/', {
  method: 'POST',
  headers: {
    'Authorization': 'Bearer ' + token
  },
  body: formData
});

const result = await response.json();
```

### Python/Requests

```python
import requests

# List floor plans with search
response = requests.get(
    'http://api/v1/floor-plans/',
    headers={'Authorization': f'Bearer {token}'},
    params={
        'search': 'building',
        'location_id': 'uuid',
        'ordering': '-created_at'
    }
)

floor_plans = response.json()
```

### cURL

```bash
# Upload floor plan
curl -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@floor_plan.pdf" \
  -F "location_id=uuid" \
  -F "name=Building A Floor 1" \
  http://api/v1/floor-plans/upload/

# Get preview image
curl -H "Authorization: Bearer $TOKEN" \
  http://api/v1/floor-plans/uuid/preview/?size=medium \
  -o preview.jpg
```

## Rate Limits

- **Anonymous users:** 1,000,000 requests/day
- **Authenticated users:** 10,000,000 requests/day

## File Storage

- Files are stored using the configured Django storage backend (local/S3)
- Preview images are generated in 3 sizes: thumbnail (200x200), medium (800x600), full (1920x1440)
- Tiles are generated for zoom levels 0-5 with 256x256 pixel size
- All images are optimized for web delivery with appropriate compression

## Performance Considerations

- Preview and tile endpoints include caching headers (24-hour cache)
- Large files may take time to process - use the upload response to track status
- Bulk uploads are limited to 10 files to prevent timeout issues
- Consider implementing client-side progress tracking for large uploads

## Security

- All endpoints require authentication
- File uploads are validated for type, size, and content
- Files are scanned for security threats during upload
- Company-based data isolation ensures users only see their organization's data