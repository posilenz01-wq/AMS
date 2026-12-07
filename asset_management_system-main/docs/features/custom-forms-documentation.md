
# Custom Forms Feature Documentation

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Data Models](#data-models)
4. [API Endpoints](#api-endpoints)
5. [Field Types and Validation](#field-types-and-validation)
6. [Integration Guide](#integration-guide)
7. [Configuration](#configuration)
8. [Usage Examples](#usage-examples)
9. [Error Handling](#error-handling)
10. [Security and Permissions](#security-and-permissions)
11. [Testing](#testing)
12. [Troubleshooting](#troubleshooting)

## Overview

The Custom Forms feature allows tenants (companies) to extend core Asset Management System screens with custom sections and fields without modifying the underlying database schema. This provides flexibility for organizations to capture additional data specific to their business requirements.

### Supported Screens

The custom forms functionality is available for the following screens:

| Screen | Target Model | Description |
|--------|--------------|-------------|
| Add/Edit Asset | [`assets.Asset`](../../backend/apps/assets/models.py) | Asset creation and modification forms |
| Asset Transfer | [`assets.AssetTransferRequest`](../../backend/apps/assets/models.py) | Asset transfer request forms |
| Asset Disposal | [`assets.AssetDisposalRequest`](../../backend/apps/assets/models.py) | Asset disposal request forms |
| Asset Audit | [`audits.AuditRequest`](../../backend/apps/audits/models.py) | Asset audit forms |

### Key Features

- **Dynamic Field Creation**: Add custom fields without database schema changes
- **Multi-tenant Support**: Company-scoped custom forms and data
- **Rich Field Types**: Support for text, numeric, date, email, and choice fields
- **Validation Rules**: Configurable validation constraints per field type
- **System Field Control**: Hide/show and make mandatory existing system fields
- **List Masters**: Reusable option lists for choice-type fields
- **Immutability Controls**: Prevent breaking changes once data exists
- **Integration Ready**: Built-in support for workflows, bulk uploads, and reporting

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        UI[Form UI Components]
        Schema[Dynamic Form Schema]
    end
    
    subgraph "API Layer"
        Views[Custom Forms Views]
        Serializers[DRF Serializers]
        Validation[Validation Services]
    end
    
    subgraph "Data Layer"
        Models[Custom Forms Models]
        Mixins[Abstract Mixins]
        TargetModels[Target Models]
    end
    
    subgraph "Integration Layer"
        Workflows[Workflow Engine]
        BulkUpload[Bulk Upload]
        Reports[Reporting]
    end
    
    UI --> Views
    Views --> Serializers
    Serializers --> Validation
    Validation --> Models
    Models --> Mixins
    Mixins --> TargetModels
    
    Views --> Integration Layer
```

### Component Overview

```
apps/custom_forms/
├── models.py              # Core data models
├── views.py               # API ViewSets
├── serializers.py         # DRF serializers
├── urls.py                # URL routing
├── filters.py             # Query filters
├── enums.py               # Field type enums and validation rules
├── mixins.py              # Abstract model mixins
├── signals.py             # Django signals for data integrity
├── services/
│   └── validation.py      # Business logic validation
├── migrations/
│   └── 0001_initial.py    # Database schema
└── docs/
    ├── form_customization.md
    └── Customizable_Form_Requirements_v0_4_1.md
```

## Data Models

### Core Models

#### [`ListMaster`](../../backend/apps/custom_forms/models.py:73)

Tenant-scoped reusable option lists for choice-type fields.

```python
class ListMaster(models.Model):
    id = models.UUIDField(primary_key=True)
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE)
    name = models.CharField(max_length=255)  # Unique per company
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

**Key Features:**
- Soft-deleted via `is_deleted` field (managed by `CompanyManager`)
- Unique constraint on `(company, name)`
- Protected deletion when referenced by field definitions

#### [`ListMasterOption`](../../backend/apps/custom_forms/models.py:122)

Individual selectable options within a ListMaster.

```python
class ListMasterOption(models.Model):
    id = models.UUIDField(primary_key=True)
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE)
    list_master = models.ForeignKey(ListMaster, on_delete=models.CASCADE)
    label = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=0)
```

**Key Features:**
- Hard-deleted (no soft delete)
- Deletion blocked by signal if UUID referenced in target model data
- Orderable for consistent display

#### [`CustomSection`](../../backend/apps/custom_forms/models.py:159)

Named container grouping custom fields for a specific model type.

```python
class CustomSection(models.Model):
    id = models.UUIDField(primary_key=True)
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    name = models.CharField(max_length=128)
    order = models.PositiveIntegerField(default=0)
```

**Key Features:**
- Scoped to specific model types via ContentType
- Unique constraint on `(company, content_type, name)`
- Hard-deleted with cascade to field definitions

#### [`CustomFieldDefinition`](../../backend/apps/custom_forms/models.py:224)

Individual configurable field attached to a section.

```python
class CustomFieldDefinition(models.Model):
    id = models.UUIDField(primary_key=True)
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE)
    section = models.ForeignKey(CustomSection, on_delete=models.CASCADE)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    slug = models.SlugField(max_length=100)  # Immutable machine identifier
    field_type = models.CharField(max_length=20, choices=CFFieldType.choices)
    label = models.CharField(max_length=255)
    hint_text = models.CharField(max_length=500, blank=True)
    is_hidden = models.BooleanField(default=False)
    is_mandatory = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    default_value = models.JSONField(null=True, blank=True)
    validation_rules = models.JSONField(default=list, blank=True)
    render_type = models.CharField(max_length=20, choices=RenderType.choices)
    list_master = models.ForeignKey(ListMaster, on_delete=models.PROTECT)
```

**Key Features:**
- Unique constraint on `(company, content_type, slug)`
- Immutable fields once target model has records
- Type-aware default values and validation rules
- Auto-populated `content_type` from parent section

#### [`SystemFieldVisibility`](../../backend/apps/custom_forms/models.py:374)

Controls visibility and mandatory state of built-in system fields.

```python
class SystemFieldVisibility(models.Model):
    id = models.UUIDField(primary_key=True)
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    slug = models.CharField(max_length=100)  # System field machine name
    is_hidden = models.BooleanField(default=False)
    is_mandatory = models.BooleanField(default=False)
```

**Key Features:**
- Read-only via API (except `is_hidden` and `is_mandatory`)
- Unique constraint on `(company, content_type, slug)`
- Canonical source of truth for system field behavior

### Abstract Mixins

#### [`CustomFieldModelMixin`](../../backend/apps/custom_forms/mixins.py:6)

Abstract Django model mixin that adds custom field storage to target models.

```python
class CustomFieldModelMixin(models.Model):
    custom_fields = models.JSONField(default=dict, blank=True)
    
    @classmethod
    def get_system_field_visibility(cls) -> dict:
        """Returns system field visibility configuration"""
        
    @classmethod
    def get_form_schema(cls) -> dict:
        """Builds complete dynamic form schema"""
    
    class Meta:
        abstract = True
```

**JSON Structure:**
```json
{
  "<CustomFieldDefinition UUID>": <raw_value>
}
```

#### [`CustomFieldSchemaMixin`](../../backend/apps/custom_forms/mixins.py:173)

Plain Python mixin for form schema generation.

```python
class CustomFieldSchemaMixin:
    SYSTEM_FIELD_DEFINITIONS: list = []
    
    @classmethod
    def get_form_schema(cls) -> dict:
        """Builds complete add/edit form schema in 2 DB queries"""
```

## API Endpoints

Base URL: `api/v1/custom-forms/`

### Custom Sections

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | [`/sections/`](../../backend/apps/custom_forms/views.py:40) | List sections with filtering |
| `POST` | [`/sections/`](../../backend/apps/custom_forms/views.py:40) | Create new section |
| `GET` | [`/sections/{id}/`](../../backend/apps/custom_forms/views.py:40) | Retrieve section details |
| `PATCH` | [`/sections/{id}/`](../../backend/apps/custom_forms/views.py:40) | Update section |
| `DELETE` | [`/sections/{id}/`](../../backend/apps/custom_forms/views.py:40) | Delete section (cascades to fields) |
| `POST` | [`/sections/reorder/`](../../backend/apps/custom_forms/views.py:53) | Bulk reorder sections |

**Query Parameters:**
- `content_type`: Filter by model type (e.g., `assets.asset`)
- `ordering`: Sort by `order`, `name`, or `created_at`

**Example Request:**
```bash
GET /api/v1/custom-forms/sections/?content_type=assets.asset
```

**Example Response:**
```json
{
  "count": 2,
  "results": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "content_type": "assets.asset",
      "name": "Acquisition Details",
      "order": 0,
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

### Custom Field Definitions

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | [`/sections/{section_id}/fields/`](../../backend/apps/custom_forms/views.py:76) | List fields in section |
| `POST` | [`/sections/{section_id}/fields/`](../../backend/apps/custom_forms/views.py:76) | Add field to section |
| `GET` | [`/sections/{section_id}/fields/{id}/`](../../backend/apps/custom_forms/views.py:76) | Retrieve field details |
| `PATCH` | [`/sections/{section_id}/fields/{id}/`](../../backend/apps/custom_forms/views.py:76) | Update field (partial only) |
| `DELETE` | [`/sections/{section_id}/fields/{id}/`](../../backend/apps/custom_forms/views.py:76) | Delete field |

**Example Request:**
```bash
POST /api/v1/custom-forms/sections/123e4567-e89b-12d3-a456-426614174000/fields/
Content-Type: application/json

{
  "slug": "purchase_reference",
  "field_type": "textbox",
  "label": "Purchase Reference",
  "hint_text": "Enter the purchase order reference",
  "is_mandatory": false,
  "validation_rules": {"max_length": 100},
  "default_value": ""
}
```

### System Field Visibility

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | [`/system-fields/`](../../backend/apps/custom_forms/views.py:101) | List system field configurations |
| `GET` | [`/system-fields/{id}/`](../../backend/apps/custom_forms/views.py:101) | Retrieve system field config |
| `PATCH` | [`/system-fields/{id}/`](../../backend/apps/custom_forms/views.py:101) | Update visibility/mandatory flags |

**Query Parameters:**
- `content_type`: Filter by model type
- `is_hidden`: Filter by visibility state

### List Masters

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | [`/list-masters/`](../../backend/apps/custom_forms/views.py:116) | List option lists |
| `POST` | [`/list-masters/`](../../backend/apps/custom_forms/views.py:116) | Create option list |
| `GET` | [`/list-masters/{id}/`](../../backend/apps/custom_forms/views.py:116) | Retrieve list with options |
| `PATCH` | [`/list-masters/{id}/`](../../backend/apps/custom_forms/views.py:116) | Update list |
| `DELETE` | [`/list-masters/{id}/`](../../backend/apps/custom_forms/views.py:116) | Delete list (protected if in use) |

### List Master Options

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | [`/list-masters/{list_id}/options/`](../../backend/apps/custom_forms/views.py:149) | List options |
| `POST` | [`/list-masters/{list_id}/options/`](../../backend/apps/custom_forms/views.py:149) | Add option |
| `PATCH` | [`/list-masters/{list_id}/options/{id}/`](../../backend/apps/custom_forms/views.py:149) | Update option |
| `DELETE` | [`/list-masters/{list_id}/options/{id}/`](../../backend/apps/custom_forms/views.py:149) | Delete option |
| `POST` | [`/list-masters/{list_id}/options/reorder/`](../../backend/apps/custom_forms/views.py:184) | Reorder options |

### Utility Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | [`/entity-options/`](../../backend/apps/custom_forms/views.py:206) | Available entity types for new forms |
| `GET` | [`/menu/`](../../backend/apps/custom_forms/views.py:235) | Active custom form menu items |

## Field Types and Validation

### Supported Field Types

#### Text Fields

| Type | Enum Value | Validation Rules | Default Value Type |
|------|------------|------------------|-------------------|
| Textbox | `textbox` | `max_length` | `string` |
| Multiline Text | `multiline_text` | `max_length` | `string` |
| Email | `email` | `max_length` + email format | `string` |

**Validation Rules Schema:**
```json
{
  "max_length": 255  // positive integer
}
```

#### Numeric Fields

| Type | Enum Value | Validation Rules | Default Value Type |
|------|------------|------------------|-------------------|
| Numeric | `numeric` | `min_value`, `max_value` | `number` |
| Decimal | `decimal` | `min_value`, `max_value`, `decimal_places` | `number` |

**Validation Rules Schema:**
```json
{
  "min_value": "0",      // decimal string
  "max_value": "1000",   // decimal string
  "decimal_places": 2    // positive integer (decimal only)
}
```

#### Date Fields

| Type | Enum Value | Validation Rules | Default Value Type |
|------|------------|------------------|-------------------|
| Date | `date` | `allow_future_date`, `allow_past_date`, `default_to_today` | `"YYYY-MM-DD"` |

**Validation Rules Schema:**
```json
{
  "allow_future_date": true,   // boolean
  "allow_past_date": true,     // boolean (at least one must be true)
  "default_to_today": false    // boolean
}
```

#### Choice Fields

| Type | Enum Value | Required Fields | Default Value Type |
|------|------------|-----------------|-------------------|
| Choices | `choices` | `render_type`, `list_master` | `"<UUID>"` |
| Multiple Choices | `multi_choices` | `render_type`, `list_master` | `["<UUID>", ...]` |

**Render Types:**

| Render Type | Valid For | Description |
|-------------|-----------|-------------|
| `single_select` | `choices` | Dropdown selection |
| `radio_button` | `choices` | Radio button group |
| `multi_select` | `multi_choices` | Multi-select dropdown |
| `checkboxes` | `multi_choices` | Checkbox group |

### Validation Rules

#### Field Type Validation

Implemented in [`validation.py`](../../backend/apps/custom_forms/services/validation.py:114):

```python
def validate_field_type_rules(field_type, attrs, instance, rules):
    """Validates per-field-type constraints"""
    
    # Choice fields require render_type and list_master
    if field_type in (CFFieldType.CHOICES, CFFieldType.MULTI_CHOICES):
        if not attrs.get("render_type"):
            raise ValidationError("render_type required for choice fields")
        if not attrs.get("list_master"):
            raise ValidationError("list_master required for choice fields")
    
    # Date fields require at least one date direction
    if field_type == CFFieldType.DATE:
        if not rules.get("allow_future_date") and not rules.get("allow_past_date"):
            raise ValidationError("At least one date direction must be allowed")
    
    # Numeric fields require min < max
    if field_type in (CFFieldType.NUMERIC, CFFieldType.DECIMAL):
        min_val, max_val = rules.get("min_value"), rules.get("max_value")
        if min_val is not None and max_val is not None:
            if float(min_val) >= float(max_val):
                raise ValidationError("min_value must be less than max_value")
```

#### Immutability Rules

Certain fields become immutable once the target model has existing records:

**Always Immutable:**
- `field_type`
- `validation_rules` (entire JSON blob)
- `slug`

**Immutable by Type (once records exist):**
- `choices`/`multi_choices`: `render_type`, `list_master`

#### Mandatory Field Rules

- Cannot add mandatory fields if target model has existing records
- Cannot change optional fields to mandatory if records exist
- Implemented in [`validation.py`](../../backend/apps/custom_forms/services/validation.py:61)

## Integration Guide

### Applying Mixins to Target Models

To enable custom forms on a model, apply both mixins:

```python
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin

class Asset(CustomFieldSchemaMixin, CustomFieldModelMixin, models.Model):
    SYSTEM_FIELD_DEFINITIONS = [
        {
            "slug": "asset_name",
            "label": "Asset Name",
            "hint_text": "Asset Name used in AMS",
            "section": "default",
            "section_order": 0
        },
        {
            "slug": "tag_id",
            "label": "Tag ID",
            "hint_text": "Unique asset identifier",
            "section": "default",
            "section_order": 0
        }
    ]
    
    # Your existing model fields
    name = models.CharField(max_length=255)
    tag_id = models.CharField(max_length=100)
    # ...
```

### Serializer Integration

#### Reading Custom Fields

```python
class AssetSerializer(serializers.ModelSerializer):
    custom_fields = serializers.SerializerMethodField()
    
    def get_custom_fields(self, obj):
        """Resolve custom field values with metadata"""
        from apps.custom_forms.models import CustomFieldDefinition
        
        # Get field definitions for this content type
        content_type = ContentType.objects.get_for_model(obj.__class__)
        field_defs = CustomFieldDefinition.objects.filter(
            content_type=content_type
        ).select_related('list_master')
        
        result = {}
        for field_def in field_defs:
            raw_value = obj.custom_fields.get(str(field_def.id))
            result[str(field_def.id)] = {
                "label": field_def.label,
                "field_type": field_def.field_type,
                "value": raw_value
            }
        
        return result
```

#### Writing Custom Fields

```python
class AssetSerializer(serializers.ModelSerializer):
    custom_fields = serializers.JSONField(required=False)
    
    def validate_custom_fields(self, value):
        """Validate custom field values"""
        if not value:
            return value
            
        content_type = ContentType.objects.get_for_model(self.Meta.model)
        field_defs = CustomFieldDefinition.objects.filter(
            content_type=content_type
        )
        
        # Validate each field
        for field_def in field_defs:
            field_id = str(field_def.id)
            field_value = value.get(field_id)
            
            # Check mandatory fields
            if field_def.is_mandatory and not field_value:
                raise serializers.ValidationError(
                    f"Field '{field_def.label}' is mandatory"
                )
            
            # Type-specific validation
            if field_value is not None:
                self._validate_field_value(field_def, field_value)
        
        return value
    
    def _validate_field_value(self, field_def, value):
        """Validate individual field value against its definition"""
        # Implementation depends on field_type
        pass
```

### Form Schema Generation

Get the complete form schema for a model:

```python
# In your view or serializer
schema = Asset.get_form_schema()

# Returns:
{
    "system_sections": [
        {
            "name": "default",
            "order": 0,
            "fields": [
                {
                    "slug": "asset_name",
                    "label": "Asset Name",
                    "hint_text": "Asset Name used in AMS",
                    "is_hidden": false,
                    "is_mandatory": true,
                    "system_defined": true
                }
            ]
        }
    ],
    "custom_sections": [
        {
            "id": "uuid",
            "name": "Acquisition Info",
            "order": 0,
            "fields": [
                {
                    "id": "uuid",
                    "slug": "purchase_ref",
                    "label": "Purchase Reference",
                    "field_type": "textbox",
                    "is_mandatory": false,
                    "validation_rules": {"max_length": 100},
                    "list_options": []
                }
            ]
        }
    ]
}
```

## Configuration

### Django Settings

Add to `TENANT_SPECIFIC_APPS`:

```python
TENANT_SPECIFIC_APPS = [
    # ... other apps
    'apps.custom_forms',
]
```

### URL Configuration

Already configured in [`urls.py`](../../backend/asset_management_system/urls.py:114):

```python
path(f"{API_V1_PREFIX}/custom-forms/", include("apps.custom_forms.urls")),
```

### Database Migration

```bash
python manage.py makemigrations custom_forms
python manage.py migrate custom_forms
```

### Required Dependencies

- `django.contrib.contenttypes` (for ContentType relations)
- `rest_framework` (for API serialization)
- `django_filters` (for query filtering)

## Usage Examples

### Creating a Custom Form

1. **Create a List Master (for choice fields):**

```bash
POST /api/v1/custom-forms/list-masters/
{
  "name": "Asset Conditions",
  "description": "Possible asset conditions"
}
```

2. **Add Options to List Master:**

```bash
POST /api/v1/custom-forms/list-masters/{list_id}/options/
{
  "label": "Excellent",
  "order": 0
}
```

3. **Create a Custom Section:**

```bash
POST /api/v1/custom-forms/sections/
{
  "content_type": "assets.asset",
  "name": "Acquisition Details",
  "order": 0
}
```

4. **Add Custom Fields:**

```bash
# Text field
POST /api/v1/custom-forms/sections/{section_id}/fields/
{
  "slug": "purchase_order",
  "field_type": "textbox",
  "label": "Purchase Order Number",
  "hint_text": "Enter the PO number",
  "is_mandatory": true,
  "validation_rules": {"max_length": 50}
}

# Choice field
POST /api/v1/custom-forms/sections/{section_id}/fields/
{
  "slug": "condition_rating",
  "field_type": "choices",
  "label": "Condition Rating",
  "render_type": "single_select",
  "list_master": "{list_master_id}",
  "is_mandatory": false
}
```

### Configuring System Fields

Hide or make system fields mandatory:

```bash
PATCH /api/v1/custom-forms/system-fields/{field_id}/
{
  "is_hidden": true,
  "is_mandatory": false
}
```

### Submitting Custom Field Data

When creating/updating target models:

```bash
POST /api/v1/assets/
{
  "name": "Laptop",
  "tag_id": "LT001",
  "custom_fields": {
    "field-uuid-1": "PO-2024-001",
    "field-uuid-2": "excellent-option-uuid"
  }
}
```

## Error Handling

### Common Error Responses

#### Validation Errors

```json
{
  "field_type": ["render_type 'invalid' is not valid for 'choices'. Allowed: ['single_select', 'radio_button']."],
  "validation_rules": ["min_value must be less than max_value."]
}
```

#### Immutability Violations

```json
{
  "field_type": ["'field_type' cannot be changed after records have been added to this entity type."]
}
```

#### Mandatory Field Violations

```json
{
  "is_mandatory": ["Cannot add a mandatory field: existing records already exist for this entity type within your organisation."]
}
```

#### Protected Deletion

```json
{
  "error": "This List Master is in use by one or more custom field definitions and cannot be deleted."
}
```

### Error Handling in Code

```python
from rest_framework.exceptions import ValidationError

try:
    # Custom forms operation
    pass
except ValidationError as e:
    # Handle validation errors
    logger.error("Custom forms validation error: %s", e.detail)
    return Response({"error": str(e)}, status=400)
except Exception as e:
    # Handle unexpected errors
    logger.exception("Unexpected error in custom forms")
    return Response({"error": "Internal server error"}, status=500)
```

## Security and Permissions

### Permission Framework

Permissions are defined in [`permissions.py`](../../backend/apps/custom_forms/permissions.py) but not yet activated.

**Intended Permission Rules:**

| Action | Required Permissions |
|--------|---------------------|
| View fields/sections | `VIEW custom_form` + `VIEW <target feature>` |
| Add field/section | `ADD custom_form` + `ADD <target feature>` |
| Edit field/section | `EDIT custom_form` + `ADD <target feature>` |
| Delete field/section | `DELETE custom_form` + `ADD <target feature>` |

### Multi-Tenancy

- All models use [`CompanyManager`](../../backend/apps/core/managers.py) for automatic tenant scoping
- Company context injected via thread-local middleware
- No cross-tenant data access possible

### Data Validation

- Input sanitization via DRF serializers
- Type-safe validation rules per field type
- Immutability controls prevent data corruption
- Protected deletion prevents orphaned references

## Testing

### Model Tests

Located in [`test_models.py`](../../backend/apps/custom_forms/tests/test_models.py) (currently placeholder).

Example test structure:

```python
import pytest
from django.test import TestCase
from apps.custom_forms.models import CustomSection, CustomFieldDefinition

class CustomFieldDefinitionTest(TestCase):
    def test_slug_immutability(self):
        """Test that slug cannot be changed after creation"""
        
    def test_validation_rules_schema(self):
        """Test validation rules schema enforcement"""
        
    def test_mandatory_field_with_existing_records(self):
        """Test mandatory field validation with existing data"""
```

### API Tests

Located in [`test_views.py`](../../backend/apps/custom_forms/tests/test_views.py) (currently placeholder).

Example test structure:

```python
import pytest
from rest_framework.test import APIClient
from rest_framework import status

@pytest.mark.django_db
class TestCustomSectionViewSet:
    def test_create_section(self):
        """Test section creation"""
        
    def test_section_filtering_by_content_type(self):
        """Test content type filtering"""
        
    def test_section_reordering(self):
        """Test bulk reordering functionality"""
```

### Running Tests

```bash
# Run all custom forms tests
python manage.py test apps.custom_forms

# Run specific test class
python manage.py test apps.custom_forms.tests.test_models.CustomFieldDefinitionTest

# Run with coverage
coverage run --source='apps.custom_forms' manage.py test apps.custom_forms
coverage report
```

## Troubleshooting

### Common Issues

#### 1. Field Type Validation Errors

**Problem:** Getting validation errors when creating choice fields.

**Solution:** Ensure both `render_type` and `list_master` are provided for choice fields:

```json
{
  "field_type": "choices",
  "render_type": "single_select",
  "list_master": "uuid-of-list-master"
}
```

#### 2. Immutability Violations

**Problem:** Cannot update field properties after records exist.

**Solution:** Check if target model has existing records. Some fields become immutable:

```python
# Check if records exist
from apps.custom_forms.services.validation import target_has_records
has_records = target_has_records(section, company_id)
```

#### 3. Mandatory Field Issues

**Problem:** Cannot add mandatory fields to existing forms.

**Solution:** Add field as optional first, then make mandatory after ensuring all existing records have values.

#### 4. List Master Deletion Blocked

**Problem:** Cannot delete list master or options.

**Solution:** Check for references in custom field definitions and target model data:

```sql
-- Check field definitions
SELECT * FROM custom_forms_customfielddefinition 
WHERE list_master