# Custom Forms Documentation

## Overview

The Custom Forms feature enables tenants to extend core Asset Management System screens with dynamic, configurable fields without modifying the underlying database schema. This comprehensive documentation covers all aspects of the feature from architecture to implementation.

## Quick Start

For immediate implementation, follow these steps:

1. **[Setup and Configuration](../setup/custom-forms-setup-guide.md)** - Install and configure the custom forms feature
2. **[Integration Guide](../guides/custom-forms-integration-guide.md)** - Integrate custom forms into your models
3. **[API Reference](../api/custom-forms-api-reference.md)** - Complete API documentation with examples
4. **[Usage Examples](../examples/custom-forms-usage-examples.md)** - Real-world implementation examples

## Documentation Structure

### 📋 Core Documentation

| Document | Description | Audience |
|----------|-------------|----------|
| **[Settings: Custom Forms, Fields, List Master & System Fields](settings.md)** | How to configure custom forms, fields, list masters, and system field visibility | Administrators, Developers |
| **[Asset Form Integration](asset-form-integration.md)** | How custom forms integrate with the existing asset create/edit form | Frontend Developers |
| **[Feature Documentation](../features/custom-forms-documentation.md)** | Comprehensive overview of architecture, models, and integration | Architects, Lead Developers |
| **[API Reference](../api/custom-forms-api-reference.md)** | Complete API documentation with request/response examples | Frontend & Backend Developers |
| **[Integration Guide](../guides/custom-forms-integration-guide.md)** | Step-by-step integration instructions with code examples | Backend Developers |
| **[Setup Guide](../setup/custom-forms-setup-guide.md)** | Installation, configuration, and deployment instructions | DevOps, System Administrators |
| **[Usage Examples](../examples/custom-forms-usage-examples.md)** | Real-world scenarios and best practices | All Developers |

### 🏗️ Architecture Overview

```mermaid
graph TB
    subgraph "Frontend Layer"
        UI[Dynamic Form Components]
        Schema[Form Schema Service]
    end
    
    subgraph "API Layer"
        Views[Custom Forms ViewSets]
        Serializers[DRF Serializers]
        Validation[Validation Services]
    end
    
    subgraph "Data Layer"
        Models[Custom Forms Models]
        Mixins[Abstract Mixins]
        TargetModels[Target Models with Custom Fields]
    end
    
    subgraph "Integration Layer"
        Workflows[Workflow Engine]
        BulkUpload[Bulk Upload System]
        Reports[Reporting System]
    end
    
    UI --> Views
    Views --> Serializers
    Serializers --> Validation
    Validation --> Models
    Models --> Mixins
    Mixins --> TargetModels
    
    Views --> Integration Layer
```

### 🎯 Supported Screens

The custom forms functionality is available for:

| Screen | Target Model | Status | Documentation |
|--------|--------------|--------|---------------|
| **Add/Edit Asset** | `assets.Asset` | ✅ Available | [Asset Integration](../guides/custom-forms-integration-guide.md#model-integration) |
| **Asset Transfer** | `assets.AssetTransferRequest` | ✅ Available | [Transfer Integration](../guides/custom-forms-integration-guide.md#serializer-integration) |
| **Asset Disposal** | `assets.AssetDisposalRequest` | ✅ Available | [Disposal Integration](../guides/custom-forms-integration-guide.md#view-integration) |
| **Asset Audit** | `audits.AuditRequest` | ✅ Available | [Audit Integration](../guides/custom-forms-integration-guide.md#frontend-integration) |

### 🔧 Field Types

| Field Type | Description | Validation Options | Example Use Cases |
|------------|-------------|-------------------|-------------------|
| **Textbox** | Single-line text input | `max_length` | Asset serial numbers, reference codes |
| **Multiline Text** | Multi-line text area | `max_length` | Descriptions, notes, comments |
| **Numeric** | Integer input | `min_value`, `max_value` | Quantities, counts, years |
| **Decimal** | Decimal number input | `min_value`, `max_value`, `decimal_places` | Costs, measurements, ratings |
| **Email** | Email address input | `max_length` + email validation | Contact emails, vendor contacts |
| **Date** | Date picker | `allow_future_date`, `allow_past_date` | Installation dates, warranty expiry |
| **Choices** | Single selection | Linked to List Master | Asset conditions, priorities |
| **Multi-Choices** | Multiple selections | Linked to List Master | Features, categories, tags |

## Key Features

### ✨ Dynamic Form Generation

- **Runtime Configuration**: Create and modify forms without code changes
- **Type-Safe Validation**: Comprehensive validation rules per field type
- **Multi-Tenant Support**: Company-scoped forms and data
- **System Field Control**: Hide/show and configure existing fields

### 🔒 Data Integrity

- **Immutability Controls**: Prevent breaking changes once data exists
- **Protected Deletion**: Block deletion of referenced list options
- **Validation Rules**: Configurable constraints per field type
- **Referential Integrity**: Maintain data consistency across relationships

### 🚀 Performance Optimized

- **Efficient Queries**: Optimized database queries with prefetch_related
- **Caching Support**: Built-in caching for form schemas
- **Bulk Operations**: Support for bulk data operations
- **Lazy Loading**: Frontend components with lazy loading

### 🔌 Integration Ready

- **Workflow Engine**: Custom fields available in workflow conditions
- **Bulk Upload**: Custom fields included in bulk upload templates
- **Reporting**: Custom fields appear in detailed reports
- **API First**: RESTful API with comprehensive documentation

## Getting Started

### Prerequisites

- Django 4.2+
- PostgreSQL 12+ (recommended) or MySQL 8.0+
- Python 3.8+
- Redis (for caching)

### Quick Installation

```bash
# 1. Install dependencies
pip install django>=4.2 djangorestframework>=3.14 django-filter>=22.1

# 2. Add to Django settings
INSTALLED_APPS = [
    # ... other apps
    'apps.custom_forms',
]

# 3. Run migrations
python manage.py migrate custom_forms

# 4. Set up initial data
python manage.py setup_custom_forms
```

### Basic Usage

```python
# 1. Apply mixins to your model
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin

class Asset(CustomFieldSchemaMixin, CustomFieldModelMixin, models.Model):
    SYSTEM_FIELD_DEFINITIONS = [
        {"slug": "name", "label": "Asset Name", "section": "basic_info"},
        {"slug": "tag_id", "label": "Tag ID", "section": "basic_info"},
    ]
    # ... your existing fields

# 2. Get dynamic form schema
schema = Asset.get_form_schema()

# 3. Submit data with custom fields
asset_data = {
    "name": "Laptop",
    "tag_id": "LT001",
    "custom_fields": {
        "field-uuid-1": "PO-2024-001",
        "field-uuid-2": "excellent-condition-uuid"
    }
}
```

## API Endpoints

Base URL: `/api/v1/custom-forms/`

### Core Endpoints

| Endpoint | Methods | Description |
|----------|---------|-------------|
| `/sections/` | GET, POST, PATCH, DELETE | Manage custom sections |
| `/sections/{id}/fields/` | GET, POST, PATCH, DELETE | Manage custom fields |
| `/system-fields/` | GET, PATCH | Configure system field visibility |
| `/list-masters/` | GET, POST, PATCH, DELETE | Manage option lists |
| `/list-masters/{id}/options/` | GET, POST, PATCH, DELETE | Manage list options |

### Utility Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/entity-options/` | GET | Available entity types for new forms |
| `/menu/` | GET | Active custom form menu items |

## Common Use Cases

### 1. Asset Acquisition Details

Add custom fields to capture purchase information:

- Purchase Order Number (Text)
- Vendor Contact Email (Email)
- Installation Date (Date)
- Physical Condition (Choice)
- Warranty Period (Numeric)

### 2. Maintenance Information

Track maintenance-specific data:

- Last Service Date (Date)
- Service Provider (Text)
- Maintenance Notes (Multiline Text)
- Service Cost (Decimal)
- Next Service Due (Date)

### 3. Compliance Tracking

Capture compliance-related information:

- Compliance Status (Choice)
- Certification Numbers (Text)
- Audit Findings (Multiline Text)
- Compliance Officer (Email)
- Review Date (Date)

## Best Practices

### 🎯 Design Guidelines

1. **Use Descriptive Names**: Choose clear, consistent field labels and slugs
2. **Set Appropriate Validation**: Always define reasonable validation rules
3. **Group Related Fields**: Organize fields into logical sections
4. **Consider User Experience**: Use appropriate field types and render options

### ⚡ Performance Tips

1. **Cache Form Schemas**: Implement caching for frequently accessed schemas
2. **Optimize Queries**: Use select_related and prefetch_related for efficiency
3. **Batch Operations**: Process multiple records efficiently
4. **Lazy Load Components**: Use lazy loading for frontend components

### 🔒 Security Considerations

1. **Validate All Inputs**: Sanitize and validate all custom field data
2. **Implement Permissions**: Use proper permission checks for all operations
3. **Audit Changes**: Log all custom form configuration changes
4. **Secure API Access**: Ensure proper authentication and authorization

## Migration and Deployment

### Development to Production

1. **Export Configuration**: Export custom form configurations from development
2. **Test Migrations**: Thoroughly test all migrations in staging
3. **Backup Data**: Always backup before production deployment
4. **Monitor Performance**: Monitor system performance after deployment

### Version Compatibility

| Version | Django | DRF | Python | Status |
|---------|--------|-----|--------|--------|
| 1.0.x | 4.2+ | 3.14+ | 3.8+ | ✅ Supported |
| 0.9.x | 4.1+ | 3.13+ | 3.8+ | ⚠️ Legacy |

## Support and Resources

### Documentation Links

- **[Complete Feature Documentation](../features/custom-forms-documentation.md)**
- **[API Reference with Examples](../api/custom-forms-api-reference.md)**
- **[Step-by-Step Integration Guide](../guides/custom-forms-integration-guide.md)**
- **[Setup and Configuration](../setup/custom-forms-setup-guide.md)**
- **[Usage Examples and Best Practices](../examples/custom-forms-usage-examples.md)**

### Code Examples

All documentation includes comprehensive code examples:

- **Backend Integration**: Django models, serializers, and views
- **Frontend Components**: React components with TypeScript
- **API Usage**: cURL examples and response formats
- **Testing**: Unit tests and integration tests

### Troubleshooting

Common issues and solutions are documented in each guide:

- **[Setup Issues](../setup/custom-forms-setup-guide.md#troubleshooting)**
- **[Integration Problems](../guides/custom-forms-integration-guide.md#troubleshooting)**
- **[API Errors](../api/custom-forms-api-reference.md#error-codes)**
- **[Performance Issues](../examples/custom-forms-usage-examples.md#performance-optimization)**

## Contributing

To contribute to the custom forms feature:

1. Review the [Feature Documentation](../features/custom-forms-documentation.md) for architecture details
2. Follow the [Integration Guide](../guides/custom-forms-integration-guide.md) for development setup
3. Use the [API Reference](../api/custom-forms-api-reference.md) for endpoint specifications
4. Reference [Usage Examples](../examples/custom-forms-usage-examples.md) for best practices

---

**Last Updated**: March 26, 2024  
**Version**: 1.0.0  
**Maintainer**: Technical Architecture Team