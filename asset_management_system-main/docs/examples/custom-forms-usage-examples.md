
# Custom Forms Usage Examples and Best Practices

## Overview

This document provides practical examples and best practices for using the Custom Forms feature in the Asset Management System. It includes real-world scenarios, code examples, and recommendations for optimal implementation.

## Table of Contents

1. [Basic Usage Examples](#basic-usage-examples)
2. [Advanced Scenarios](#advanced-scenarios)
3. [Best Practices](#best-practices)
4. [Performance Optimization](#performance-optimization)
5. [Common Patterns](#common-patterns)
6. [Error Handling Examples](#error-handling-examples)
7. [Testing Examples](#testing-examples)
8. [Migration Scenarios](#migration-scenarios)

## Basic Usage Examples

### Example 1: Creating a Simple Asset Custom Form

This example shows how to create a basic custom form for asset acquisition details.

#### Step 1: Create List Masters for Choice Fields

```bash
# Create asset condition list
curl -X POST "https://api.example.com/api/v1/custom-forms/list-masters/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Asset Conditions",
    "description": "Physical condition ratings for assets"
  }'

# Response: {"id": "condition-list-uuid", "name": "Asset Conditions", ...}
```

```bash
# Add condition options
curl -X POST "https://api.example.com/api/v1/custom-forms/list-masters/condition-list-uuid/options/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"label": "Excellent", "order": 0}'

curl -X POST "https://api.example.com/api/v1/custom-forms/list-masters/condition-list-uuid/options/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"label": "Good", "order": 1}'

curl -X POST "https://api.example.com/api/v1/custom-forms/list-masters/condition-list-uuid/options/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"label": "Fair", "order": 2}'
```

#### Step 2: Create Custom Section

```bash
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "content_type": "assets.asset",
    "name": "Acquisition Details",
    "order": 0
  }'

# Response: {"id": "section-uuid", "name": "Acquisition Details", ...}
```

#### Step 3: Add Custom Fields

```bash
# Purchase Order Number (Text Field)
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/section-uuid/fields/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "purchase_order",
    "field_type": "textbox",
    "label": "Purchase Order Number",
    "hint_text": "Enter the PO number for this asset",
    "is_mandatory": true,
    "order": 0,
    "validation_rules": {"max_length": 50}
  }'

# Vendor Contact (Email Field)
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/section-uuid/fields/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "vendor_email",
    "field_type": "email",
    "label": "Vendor Contact Email",
    "hint_text": "Primary contact email for the vendor",
    "is_mandatory": false,
    "order": 1,
    "validation_rules": {"max_length": 255}
  }'

# Purchase Cost (Decimal Field)
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/section-uuid/fields/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "purchase_cost",
    "field_type": "decimal",
    "label": "Purchase Cost",
    "hint_text": "Total cost including taxes",
    "is_mandatory": false,
    "order": 2,
    "validation_rules": {
      "min_value": "0",
      "max_value": "999999.99",
      "decimal_places": 2
    }
  }'

# Installation Date (Date Field)
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/section-uuid/fields/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "installation_date",
    "field_type": "date",
    "label": "Installation Date",
    "hint_text": "When was this asset installed?",
    "is_mandatory": false,
    "order": 3,
    "validation_rules": {
      "allow_future_date": true,
      "allow_past_date": true,
      "default_to_today": false
    }
  }'

# Physical Condition (Choice Field)
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/section-uuid/fields/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "physical_condition",
    "field_type": "choices",
    "label": "Physical Condition",
    "hint_text": "Current physical condition",
    "is_mandatory": false,
    "order": 4,
    "render_type": "single_select",
    "list_master": "condition-list-uuid"
  }'
```

#### Step 4: Submit Asset with Custom Fields

```bash
curl -X POST "https://api.example.com/api/v1/assets/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Dell Laptop",
    "tag_id": "LT001",
    "category": "category-uuid",
    "location": "location-uuid",
    "custom_fields": {
      "field-uuid-1": "PO-2024-001",
      "field-uuid-2": "vendor@example.com",
      "field-uuid-3": 1299.99,
      "field-uuid-4": "2024-01-15",
      "field-uuid-5": "excellent-option-uuid"
    }
  }'
```

### Example 2: Configuring System Field Visibility

```bash
# Hide optional system fields
curl -X PATCH "https://api.example.com/api/v1/custom-forms/system-fields/system-field-uuid/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "is_hidden": true,
    "is_mandatory": false
  }'

# Make a system field mandatory
curl -X PATCH "https://api.example.com/api/v1/custom-forms/system-fields/another-field-uuid/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "is_hidden": false,
    "is_mandatory": true
  }'
```

## Advanced Scenarios

### Example 3: Multi-Choice Field with Complex Validation

Creating a multi-choice field for asset features with validation:

```bash
# Create features list master
curl -X POST "https://api.example.com/api/v1/custom-forms/list-masters/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Asset Features",
    "description": "Available features for IT assets"
  }'

# Add feature options
features=("WiFi" "Bluetooth" "USB-C" "Touchscreen" "Backlit Keyboard" "Fingerprint Reader")
for i in "${!features[@]}"; do
  curl -X POST "https://api.example.com/api/v1/custom-forms/list-masters/features-list-uuid/options/" \
    -H "Authorization: Bearer <token>" \
    -H "Content-Type: application/json" \
    -d "{\"label\": \"${features[$i]}\", \"order\": $i}"
done

# Create multi-choice field
curl -X POST "https://api.example.com/api/v1/custom-forms/sections/section-uuid/fields/" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "asset_features",
    "field_type": "multi_choices",
    "label": "Asset Features",
    "hint_text": "Select all applicable features",
    "is_mandatory": false,
    "order": 5,
    "render_type": "checkboxes",
    "list_master": "features-list-uuid"
  }'
```

### Example 4: Dynamic Form Schema Integration

Python code for integrating dynamic form schema in a Django view:

```python
# views.py
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.contenttypes.models import ContentType
from apps.custom_forms.models import CustomFieldDefinition

class AssetViewSet(viewsets.ModelViewSet):
    @action(detail=False, methods=['get'], url_path='form-config')
    def form_config(self, request):
        """Get complete form configuration including validation rules"""
        schema = Asset.get_form_schema()
        
        # Add client-side validation rules
        for section in schema.get('custom_sections', []):
            for field in section.get('fields', []):
                field['client_validation'] = self._get_client_validation(field)
        
        return Response(schema)
    
    def _get_client_validation(self, field):
        """Generate client-side validation rules"""
        rules = {}
        field_type = field['field_type']
        validation_rules = field.get('validation_rules', {})
        
        if field['is_mandatory']:
            rules['required'] = True
        
        if field_type in ['textbox', 'multiline_text', 'email']:
            if 'max_length' in validation_rules:
                rules['maxLength'] = validation_rules['max_length']
            if field_type == 'email':
                rules['pattern'] = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
        
        elif field_type in ['numeric', 'decimal']:
            if 'min_value' in validation_rules:
                rules['min'] = float(validation_rules['min_value'])
            if 'max_value' in validation_rules:
                rules['max'] = float(validation_rules['max_value'])
            if field_type == 'decimal' and 'decimal_places' in validation_rules:
                rules['step'] = 1 / (10 ** validation_rules['decimal_places'])
        
        elif field_type == 'date':
            if not validation_rules.get('allow_future_date', True):
                rules['max'] = datetime.now().strftime('%Y-%m-%d')
            if not validation_rules.get('allow_past_date', True):
                rules['min'] = datetime.now().strftime('%Y-%m-%d')
        
        return rules

    @action(detail=True, methods=['get'], url_path='form-data')
    def form_data(self, request, pk=None):
        """Get form data with resolved choice values"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        data = serializer.data
        
        # Resolve custom field choice values
        if 'custom_fields' in data:
            data['custom_fields'] = self._resolve_choice_values(data['custom_fields'])
        
        return Response(data)
    
    def _resolve_choice_values(self, custom_fields):
        """Resolve choice field UUIDs to human-readable labels"""
        content_type = ContentType.objects.get_for_model(Asset)
        field_defs = CustomFieldDefinition.objects.filter(
            content_type=content_type,
            field_type__in=['choices', 'multi_choices']
        ).select_related('list_master').prefetch_related('list_master__options')
        
        # Create lookup maps
        choice_field_map = {}
        for field_def in field_defs:
            if field_def.list_master:
                options_map = {
                    str(opt.id): opt.label 
                    for opt in field_def.list_master.options.all()
                }
                choice_field_map[str(field_def.id)] = {
                    'field_type': field_def.field_type,
                    'options': options_map
                }
        
        # Resolve values
        resolved_fields = {}
        for field_id, field_data in custom_fields.items():
            if field_id in choice_field_map:
                choice_info = choice_field_map[field_id]
                raw_value = field_data.get('raw_value')
                
                if choice_info['field_type'] == 'choices':
                    # Single choice
                    resolved_value = choice_info['options'].get(str(raw_value), raw_value)
                else:
                    # Multiple choices
                    if isinstance(raw_value, list):
                        resolved_value = [
                            choice_info['options'].get(str(uuid), uuid) 
                            for uuid in raw_value
                        ]
                    else:
                        resolved_value = raw_value
                
                field_data['resolved_value'] = resolved_value
            
            resolved_fields[field_id] = field_data
        
        return resolved_fields
```

### Example 5: Bulk Operations with Custom Fields

```python
# serializers.py
class AssetBulkCreateSerializer(serializers.Serializer):
    assets = AssetWriteSerializer(many=True)
    
    def create(self, validated_data):
        assets_data = validated_data['assets']
        created_assets = []
        
        # Validate all custom fields first
        self._validate_bulk_custom_fields(assets_data)
        
        # Create assets in bulk
        with transaction.atomic():
            for asset_data in assets_data:
                asset = Asset.objects.create(**asset_data)
                created_assets.append(asset)
        
        return {'assets': created_assets}
    
    def _validate_bulk_custom_fields(self, assets_data):
        """Validate custom fields for all assets in bulk"""
        content_type = ContentType.objects.get_for_model(Asset)
        field_defs = CustomFieldDefinition.objects.filter(
            content_type=content_type
        ).select_related('list_master')
        
        # Create validation context
        validation_context = self._build_validation_context(field_defs)
        
        errors = []
        for i, asset_data in enumerate(assets_data):
            custom_fields = asset_data.get('custom_fields', {})
            asset_errors = self._validate_asset_custom_fields(
                custom_fields, validation_context, i
            )
            if asset_errors:
                errors.extend(asset_errors)
        
        if errors:
            raise serializers.ValidationError({'custom_fields': errors})
    
    def _build_validation_context(self, field_defs):
        """Build validation context for efficient bulk validation"""
        context = {
            'mandatory_fields': [],
            'field_validators': {},
            'choice_options': {}
        }
        
        for field_def in field_defs:
            field_id = str(field_def.id)
            
            if field_def.is_mandatory:
                context['mandatory_fields'].append({
                    'id': field_id,
                    'label': field_def.label
                })
            
            # Build field-specific validators
            context['field_validators'][field_id] = {
                'field_type': field_def.field_type,
                'validation_rules': field_def.validation_rules or {},
                'label': field_def.label
            }
            
            # Build choice options lookup
            if field_def.field_type in ['choices', 'multi_choices'] and field_def.list_master:
                valid_options = set(
                    str(opt.id) for opt in field_def.list_master.options.all()
                )
                context['choice_options'][field_id] = valid_options
        
        return context
```

## Best Practices

### 1. Field Design Best Practices

#### Naming Conventions

```python
# Good: Use descriptive, consistent slugs
GOOD_SLUGS = [
    'purchase_order_number',
    'vendor_contact_email',
    'installation_date',
    'warranty_expiry_date',
    'maintenance_schedule_type'
]

# Bad: Unclear or inconsistent slugs
BAD_SLUGS = [
    'po',
    'email',
    'date1',
    'warranty',
    'maint_type'
]
```

#### Validation Rules Design

```python
# Good: Comprehensive validation rules
GOOD_VALIDATION_RULES = {
    'textbox': {
        'max_length': 100,  # Always set reasonable limits
    },
    'email': {
        'max_length': 255,  # Standard email length
    },
    'numeric': {
        'min_value': '0',
        'max_value': '999999',  # Reasonable business limits
    },
    'date': {
        'allow_future_date': True,
        'allow_past_date': True,
        'default_to_today': False  # Explicit default
    }
}

# Bad: Missing or unrealistic validation
BAD_VALIDATION_RULES = {
    'textbox': {},  # No length limit
    'numeric': {
        'max_value': '999999999999999'  # Unrealistic limit
    },
    'date': {
        'allow_future_date': True
        # Missing allow_past_date - will cause validation error
    }
}
```

### 2. Performance Best Practices

#### Efficient Form Schema Loading

```python
# Good: Cache form schemas
from django.core.cache import cache

class AssetViewSet(viewsets.ModelViewSet):
    @action(detail=False, methods=['get'])
    def form_schema(self, request):
        cache_key = f"asset_form_schema_{request.user.company_id}"
        schema = cache.get(cache_key)
        
        if schema is None:
            schema = Asset.get_form_schema()
            cache.set(cache_key, schema, timeout=300)  # 5 minutes
        
        return Response(schema)

# Good: Prefetch related data
def get_form_schema_optimized(cls):
    """Optimized version with prefetch_related"""
    sections_qs = (
        CustomSection.objects
        .filter(content_type=content_type)
        .prefetch_related(
            Prefetch(
                'fields',
                queryset=CustomFieldDefinition.objects.select_related('list_master'),
                to_attr='active_fields'
            ),
            Prefetch(
                'fields__list_master__options',
                queryset=ListMasterOption.objects.order_by('order'),
                to_attr='active_options'
            )
        )
        .order_by('order', 'name')
    )
    return sections_qs
```

#### Efficient Custom Field Validation

```python
# Good: Batch validation
class CustomFieldValidator:
    def __init__(self, content_type):
        self.content_type = content_type
        self._field_defs = None
        self._choice_options = None
    
    @property
    def field_definitions(self):
        if self._field_defs is None:
            self._field_defs = CustomFieldDefinition.objects.filter(
                content_type=self.content_type
            ).select_related('list_master').prefetch_related('list_master__options')
        return self._field_defs
    
    @property
    def choice_options(self):
        if self._choice_options is None:
            self._choice_options = {}
            for field_def in self.field_definitions:
                if field_def.list_master:
                    self._choice_options[str(field_def.id)] = set(
                        str(opt.id) for opt in field_def.list_master.options.all()
                    )
        return self._choice_options
    
    def validate_fields(self, custom_fields_data):
        """Validate multiple custom field sets efficiently"""
        errors = []
        for field_id, value in custom_fields_data.items():
            field_def = self._get_field_definition(field_id)
            if field_def:
                field_errors = self._validate_single_field(field_def, value)
                if field_errors:
                    errors.extend(field_errors)
        return errors
```

### 3. Security Best Practices

#### Input Sanitization

```python
# Good: Sanitize and validate all inputs
import bleach
from django.utils.html import escape

class CustomFieldSerializer(serializers.ModelSerializer):
    def validate_custom_fields(self, value):
        if not value:
            return {}
        
        sanitized_data = {}
        for field_id, field_value in value.items():
            # Validate field ID is UUID
            try:
                uuid.UUID(field_id)
            except ValueError:
                raise serializers.ValidationError(f"Invalid field ID: {field_id}")
            
            # Sanitize field value based on type
            field_def = self._get_field_definition(field_id)
            if field_def:
                sanitized_value = self._sanitize_field_value(field_def, field_value)
                sanitized_data[field_id] = sanitized_value
        
        return sanitized_data
    
    def _sanitize_field_value(self, field_def, value):
        """Sanitize field value based on field type"""
        if field_def.field_type in ['textbox', 'multiline_text']:
            # Remove HTML tags and escape special characters
            return escape(bleach.clean(str(value), strip=True))
        elif field_def.field_type == 'email':
            # Basic email sanitization
            return str(value).strip().lower()
        elif field_def.field_type in ['numeric', 'decimal']:
            # Ensure numeric values
            try:
                return float(value)
            except (TypeError, ValueError):
                raise serializers.ValidationError("Invalid numeric value")
        return value
```

#### Permission Checks

```python
# Good: Implement proper permission checks
from apps.core.permissions import HasEntityPermission

class CustomSectionViewSet(viewsets.ModelViewSet):
    permission_classes = [HasEntityPermission]
    
    def get_queryset(self):
        # Ensure users only see their company's data
        return CustomSection.objects.filter(
            company=self.request.user.company
        )
    
    def perform_create(self, serializer):
        # Automatically set company context
        serializer.save(
            company=self.request.user.company,
            created_by=self.request.user
        )
    
    def check_object_permissions(self, request, obj):
        # Ensure users can only access their company's objects
        if obj.company != request.user.company:
            self.permission_denied(request, "Access denied")
        super().check_object_permissions(request, obj)
```

### 4. Data Migration Best Practices

#### Safe Field Type Changes

```python
# Good: Safe migration strategy for field type changes
from django.db import migrations, transaction

def migrate_field_type_safely(apps, schema_editor):
    """Safely migrate field type from numeric to decimal"""
    CustomFieldDefinition = apps.get_model('custom_forms', 'CustomFieldDefinition')
    Asset = apps.get_model('assets', 'Asset')
    
    # Find fields to migrate
    fields_to_migrate = CustomFieldDefinition.objects.filter(
        field_type='numeric',
        slug__in=['purchase_cost', 'current_value']
    )
    
    with transaction.atomic():
        for field_def in fields_to_migrate:
            # Update field type
            field_def.field_type = 'decimal'
            field_def.validation_rules = {
                'min_value': '0',
                'max_value': '999999.99',
                'decimal_places': 2
            }
            field_def.save()
            
            # Migrate existing data
            assets_with_field = Asset.objects.filter(
                custom_fields__has_key=str(field_def.id)
            )
            
            for asset in assets_with_field:
                old_value = asset.custom_fields.get(str(field_def.id))
                if old_value is not None:
                    try:
                        # Convert to decimal with 2 places
                        new_value = round(float(old_value), 2)
                        asset.custom_fields[str(field_def.id)] = new_value
                        asset.save(update_fields=['custom_fields'])
                    except (TypeError, ValueError):
                        # Log error but don't fail migration
                        print(f"Failed to migrate value for asset {asset.id}: {old_value}")

class Migration(migrations.Migration):
    dependencies = [
        ('custom_forms', '0001_initial'),
        ('assets', '0010_add_custom_fields'),
    ]
    
    operations = [
        migrations.RunPython(
            migrate_field_type_safely,
            reverse_code=migrations.RunPython.noop
        ),
    ]
```

## Performance Optimization

### 1. Database Query Optimization

```python
# Good: Optimized queries with select_related and prefetch_related
class OptimizedAssetSerializer(serializers.ModelSerializer):
    custom_fields = serializers.SerializerMethodField()
    
    @classmethod
    def setup_eager_loading(cls, queryset):
        """Set up eager loading for related objects"""
        return queryset.select_related(
            'category',
            'location',
            'company'
        ).prefetch_related(
            # Prefetch custom field definitions
            Prefetch(
                'company__custom_field_definitions',
                queryset=CustomFieldDefinition.objects.filter(
                    content_type=ContentType.objects.get_for_model(Asset)
                ).select_related('list_master').prefetch_related('list_master__options'),
                to_attr='asset_custom_fields'
            )
        )
    
    def get_custom_fields(self, obj):
        """Efficiently resolve custom fields using prefetched data"""
        if not hasattr(obj.company, 'asset_custom_fields'):
            return {}
        
        result = {}
        for field_def in obj.company.asset_custom_fields:
            raw_value = obj.custom_fields.get(str(field_def.id))
            if raw_value is not None:
                result[str(field_def.id)] = {
                    'slug': field_def.slug,
                    'label': field_def.label,
                    'field_type': field_def.field_type,
                    'value': self._resolve_field_value(field_def, raw_value),
                    'raw_value': raw_value
                }
        
        return result

# Usage in ViewSet
class AssetViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        queryset = Asset.objects.all()
        return OptimizedAssetSerializer.setup_eager_loading(queryset)
```

### 2. Caching Strategies

```python
# Good: Multi-level caching strategy
from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key

class CachedFormSchemaService:
    CACHE_TIMEOUT = 300  # 5 minutes
    
    @classmethod
    def get_form_schema(cls, model_class, company_id):
        """Get form schema with caching"""
        cache_key = cls._get_cache_key(model_class, company_id)
        schema = cache.get(cache_key)
        
        if schema is None:
            schema = model_class.get_form_schema()
            cache.set(cache_key, schema, cls.CACHE_TIMEOUT)
        
        return schema
    
    @classmethod
    def invalidate_cache(cls, model_class, company_id):
        """Invalidate form schema cache"""
        cache_key = cls._get_cache_key(model_class, company_id)
        cache.delete(cache_key)
    
    @classmethod
    def _get_cache_key(cls, model_class, company_id):
        content_type = ContentType.objects.get_for_model(model_class)
        return f"form_schema_{content_type.id}_{company_id}"

# Cache invalidation signals
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

@receiver([post_save, post_delete], sender=CustomFieldDefinition)
def invalidate_form_schema_cache(sender, instance, **kwargs):
    """Invalidate form schema cache when field definitions change"""
    model_class = instance.content_type.model_class()
    if model_class:
        CachedFormSchemaService.invalidate_cache(
            model_class, 
            instance.company_id
        )
```

### 3. Frontend Performance

```typescript
// Good: Efficient frontend caching and lazy loading
class FormSchemaCache {
    private cache = new Map<string, FormSchema>();
    private loadingPromises = new Map<string, Promise<FormSchema>>();
    
    async getSchema(entityType: string, companyId: string): Promise<FormSchema> {
        const cacheKey = `${entityType}_${companyId}`;
        
        // Return cached schema if available
        if (this.cache.has(cacheKey)) {
            return this.cache.get(cacheKey)!;
        }
        
        // Return existing loading promise if in progress
        if (this.loadingPromises.has(cacheKey)) {
            return this.loadingPromises.get(cacheKey)!;
        }
        
        // Start new loading process
        const loadingPromise = this.loadSchema(entityType);
        this.loadingPromises.set(cacheKey, loadingPromise);
        
        try {
            const schema = await loadingPromise;
            this.cache.set(cacheKey, schema);
            return schema;
        } finally {
            this.loadingPromises.delete(cacheKey);
        }
    }
    
    private async loadSchema(entityType: string): Promise<FormSchema> {
        const response = await fetch(`/api/v1/${entityType}/form-schema/`);
        return await response.json();
    }
    
    invalidate(entityType?: string, companyId?: string) {
        if (entityType && companyId) {
            const cacheKey = `${entityType}_${companyId}`;
            this.cache.delete(cacheKey);
            this.loadingPromises.delete(cacheKey);
        } else {
            this.cache.clear();
            this.loadingPromises.clear();
        }
    }
}

// Lazy loading form components
const LazyCustomForm = React.lazy(() => import('./CustomForm'));

const AssetForm: React.FC = () => {
    return (
        <Suspense fallback={<FormSkeleton />}>
            <LazyCustomForm entityType="assets" />
        </Suspense