# UUID Resolver API Documentation

The UUID Resolver API provides a powerful way to convert UUIDs in JSON payloads to meaningful, human-readable names. This is particularly useful for making API responses more meaningful and easier to understand.

## Overview

The UUID Resolver API can process complex, nested JSON structures and automatically identify UUID fields based on their field names. It then looks up the corresponding model instances and replaces UUIDs with meaningful names.

## Endpoints

### 1. Resolve UUIDs
- **URL**: `/health/uuid-resolver/`
- **Method**: `POST`
- **Authentication**: Required
- **Content-Type**: `application/json`

### 2. Get Supported Fields
- **URL**: `/health/uuid-resolver/info/`
- **Method**: `GET`
- **Authentication**: Required

## Supported Field Mappings

The system automatically recognizes these field patterns and maps them to the appropriate models:

| Field Name Pattern | Model | Display Field | Alt Fields |
|---------------------|--------|---------------|------------|
| `asset`, `asset_id` | Asset | asset_name | asset_tag, description |
| `company`, `company_id` | Company | name | description |
| `asset_status`, `asset_status_id` | AssetStatus | name | description |
| `asset_condition`, `asset_condition_id` | AssetCondition | name | description |
| `user`, `user_id`, `created_by`, `updated_by` | User | get_full_name | email, username |
| `manufacturer`, `manufacturer_id` | Manufacturer | name | description |
| `supplier`, `supplier_id` | Supplier | name | contact_email |
| `location`, `location_id` | Location | name | description |
| `country`, `country_id` | Country | name | code |
| `state`, `state_id` | State | name | code |

## Usage Examples

### Basic Usage

**Request:**
```bash
POST /health/uuid-resolver/
Content-Type: application/json

{
  "data": {
    "asset_id": "123e4567-e89b-12d3-a456-426614174000",
    "company": "987fcdeb-51a2-43d7-8f9e-123456789abc",
    "status": "active"
  }
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "asset_id": "Laptop Dell XPS 13",
    "company": "TechCorp Inc",
    "status": "active"
  },
  "resolved_count": 2,
  "total_uuids_found": 2,
  "message": "Successfully processed payload. Resolved 2 out of 2 UUIDs."
}
```

### Nested Structure Example

**Request:**
```bash
POST /health/uuid-resolver/
Content-Type: application/json

{
  "data": {
    "asset": {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "company": "987fcdeb-51a2-43d7-8f9e-123456789abc",
      "details": {
        "created_by": "789a0123-b45c-67d8-e90f-123456789def"
      }
    },
    "metadata": {
      "timestamp": "2024-01-15T10:30:00Z",
      "version": "1.0"
    }
  }
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "asset": {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "company": "TechCorp Inc",
      "details": {
        "created_by": "John Doe"
      }
    },
    "metadata": {
      "timestamp": "2024-01-15T10:30:00Z",
      "version": "1.0"
    }
  },
  "resolved_count": 3,
  "total_uuids_found": 4,
  "message": "Successfully processed payload. Resolved 3 out of 4 UUIDs."
}
```

### Array Processing Example

**Request:**
```bash
POST /health/uuid-resolver/
Content-Type: application/json

{
  "data": {
    "assets": [
      {
        "asset_id": "123e4567-e89b-12d3-a456-426614174000",
      },
      {
        "asset_id": "789a0123-b45c-67d8-e90f-123456789def",
      }
    ],
    "summary": {
      "total_assets": 2,
      "company": "987fcdeb-51a2-43d7-8f9e-123456789abc"
    }
  }
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "assets": [
      {
        "asset_id": "Laptop Dell XPS 13",
      },
      {
        "asset_id": "iPhone 14 Pro",  
      }
    ],
    "summary": {
      "total_assets": 2,
      "company": "TechCorp Inc"
    }
  },
  "resolved_count": 5,
  "total_uuids_found": 5,
  "message": "Successfully processed payload. Resolved 5 out of 5 UUIDs."
}
```

### Include Original UUID Option

**Request:**
```bash
POST /health/uuid-resolver/
Content-Type: application/json

{
  "data": {
    "asset_id": "123e4567-e89b-12d3-a456-426614174000",
    "company": "987fcdeb-51a2-43d7-8f9e-123456789abc"
  },
  "include_original_uuid": true
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "asset_id": {
      "uuid": "123e4567-e89b-12d3-a456-426614174000",
      "name": "Laptop Dell XPS 13"
    },
    "company": {
      "uuid": "987fcdeb-51a2-43d7-8f9e-123456789abc", 
      "name": "TechCorp Inc"
    }
  },
  "resolved_count": 2,
  "total_uuids_found": 2,
  "message": "Successfully processed payload. Resolved 2 out of 2 UUIDs."
}
```

### Get Supported Fields

**Request:**
```bash
GET /health/uuid-resolver/info/
```

**Response:**
```json
{
  "success": true,
  "supported_fields": [
    "asset",
    "asset_id", 
    "company",
    "company_id",
    "user",
    "created_by",
    "manufacturer",
    "..."
  ],
  "field_mappings": {
    "asset": {
      "model": "assets.Asset",
      "display_field": "asset_name",
      "alt_display_fields": ["asset_tag", "description"]
    },
    "company": {
      "model": "company.Company", 
      "display_field": "name",
      "alt_display_fields": ["description"]
    }
  },
  "total_supported_fields": 25,
  "message": "Currently supporting 25 field types for UUID resolution"
}
```

## Error Handling

### Missing Data Field
```json
{
  "success": false,
  "error": "Missing required field: data",
  "message": "Request must contain a \"data\" field with the JSON payload to process"
}
```

### Authentication Required
```json
{
  "detail": "Authentication credentials were not provided."
}
```

### Internal Server Error
```json
{
  "success": false,
  "error": "Error message details",
  "message": "An error occurred while resolving UUIDs"
}
```

## Integration Examples

### Python/Requests Example
```python
import requests
import json

# Authenticate and get token first
response = requests.post('http://your-api/auth/login/', {
    'username': 'your_username',
    'password': 'your_password'
})
token = response.json()['access_token']

# Use UUID resolver
headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

payload = {
    "data": {
        "asset_id": "123e4567-e89b-12d3-a456-426614174000",
        "company": "987fcdeb-51a2-43d7-8f9e-123456789abc"
    }
}

response = requests.post(
    'http://your-api/health/uuid-resolver/',
    headers=headers,
    data=json.dumps(payload)
)

resolved_data = response.json()
print(resolved_data['data'])
```

### JavaScript/Fetch Example
```javascript
// Assuming you have a valid JWT token
const token = 'your-jwt-token';

const payload = {
  data: {
    asset_id: '123e4567-e89b-12d3-a456-426614174000',
    company: '987fcdeb-51a2-43d7-8f9e-123456789abc'
  }
};

fetch('/health/uuid-resolver/', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify(payload)
})
.then(response => response.json())
.then(data => {
  console.log('Resolved data:', data.data);
})
.catch(error => {
  console.error('Error:', error);
});
```

### cURL Example
```bash
curl -X POST \
  http://your-api/health/uuid-resolver/ \
  -H 'Authorization: Bearer your-jwt-token' \
  -H 'Content-Type: application/json' \
  -d '{
    "data": {
      "asset_id": "123e4567-e89b-12d3-a456-426614174000",
      "company": "987fcdeb-51a2-43d7-8f9e-123456789abc"
    }
  }'
```

## Performance Considerations

1. **Caching**: The resolver queries the database for each UUID. Consider implementing caching if you're processing large payloads frequently.

2. **Batch Processing**: For very large payloads, consider breaking them into smaller chunks to avoid timeout issues.

3. **Field Mapping**: The resolver only attempts UUID resolution for recognized field names. Unknown field names with UUIDs will be left unchanged.

4. **Database Load**: Each UUID resolution results in a database query. Monitor your database performance when processing many UUIDs.

## Extending the Resolver

### Adding New Field Mappings

You can extend the resolver by adding new field mappings programmatically:

```python
from apps.core.services.uuid_resolver import uuid_resolver

# Add a custom mapping
uuid_resolver.add_field_mapping(
    field_name='custom_entity',
    model_path='your_app.YourModel',
    display_field='name',
    alt_display_fields=['title', 'description']
)
```

### Custom Display Logic

For complex display logic, you can extend the `UUIDResolver` class:

```python
from apps.core.services.uuid_resolver import UUIDResolver

class CustomUUIDResolver(UUIDResolver):
    def _get_display_value(self, instance, display_field, alt_display_fields):
        # Custom logic here
        if hasattr(instance, 'custom_display_method'):
            return instance.custom_display_method()
        
        return super()._get_display_value(instance, display_field, alt_display_fields)
```

## Best Practices

1. **Field Naming**: Use consistent field naming patterns (e.g., `entity_id` or just `entity`) for better automatic recognition.

2. **Testing**: Always test UUID resolution with your specific data structure before using in production.

3. **Error Handling**: Implement proper error handling in your client applications to gracefully handle resolution failures.

4. **Documentation**: Document which fields in your API responses may contain resolved names instead of UUIDs.

5. **Versioning**: Consider the impact on API contracts when implementing UUID resolution in existing endpoints.

## Security Considerations

1. **Authentication**: Always ensure proper authentication before allowing UUID resolution.

2. **Authorization**: The resolver respects the multi-tenant architecture and company-based filtering.

3. **Data Exposure**: Be careful about exposing sensitive information through resolved names.

4. **Input Validation**: The API validates UUID format before attempting resolution.