
# Custom Forms Integration Guide

## Overview

This guide provides step-by-step instructions for integrating the Custom Forms functionality into your models, serializers, and views. It covers both backend integration and frontend considerations.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Model Integration](#model-integration)
3. [Serializer Integration](#serializer-integration)
4. [View Integration](#view-integration)
5. [Frontend Integration](#frontend-integration)
6. [Testing Integration](#testing-integration)
7. [Migration Guide](#migration-guide)
8. [Best Practices](#best-practices)
9. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Dependencies

Ensure these packages are installed and configured:

```python
# settings.py
INSTALLED_APPS = [
    'django.contrib.contenttypes',  # Required for ContentType relations
    'rest_framework',               # Required for API serialization
    'django_filters',              # Required for query filtering
    'apps.custom_forms',           # The custom forms app
    # ... other apps
]

TENANT_SPECIFIC_APPS = [
    'apps.custom_forms',
    # ... other tenant-specific apps
]
```

### Database Migration

Run the custom forms migrations:

```bash
python manage.py migrate custom_forms
```

## Model Integration

### Step 1: Apply Mixins to Target Model

Add both mixins to your target model and define system fields:

```python
# apps/assets/models.py
from django.db import models
from apps.custom_forms.mixins import CustomFieldModelMixin, CustomFieldSchemaMixin

class Asset(CustomFieldSchemaMixin, CustomFieldModelMixin, models.Model):
    """Asset model with custom forms support"""
    
    # Define system fields that should appear in the form schema
    SYSTEM_FIELD_DEFINITIONS = [
        {
            "slug": "name",
            "label": "Asset Name",
            "hint_text": "Enter the asset name",
            "section": "basic_info",
            "section_order": 0
        },
        {
            "slug": "tag_id",
            "label": "Asset Tag ID",
            "hint_text": "Unique identifier for the asset",
            "section": "basic_info",
            "section_order": 0
        },
        {
            "slug": "category",
            "label": "Category",
            "hint_text": "Asset category",
            "section": "classification",
            "section_order": 1
        },
        {
            "slug": "location",
            "label": "Location",
            "hint_text": "Current asset location",
            "section": "classification",
            "section_order": 1
        },
        {
            "slug": "purchase_value",
            "label": "Purchase Value",
            "hint_text": "Original purchase price",
            "section": "financial",
            "section_order": 2
        }
    ]
    
    # Your existing model fields
    name = models.CharField(max_length=255)
    tag_id = models.CharField(max_length=100, unique=True)
    category = models.ForeignKey('Category', on_delete=models.CASCADE)
    location = models.ForeignKey('Location', on_delete=models.CASCADE)
    purchase_value = models.DecimalField(max_digits=12, decimal_places=2)
    
    # The custom_fields JSONField is added automatically by CustomFieldModelMixin
    
    class Meta:
        db_table = 'assets_asset'
        verbose_name = 'Asset'
        verbose_name_plural = 'Assets'
```

### Step 2: Create and Run Migration

Generate migration for the new `custom_fields` field:

```bash
python manage.py makemigrations assets
python manage.py migrate assets
```

### Step 3: Register Model in Custom Forms

Update the entity mapping in [`models.py`](../../backend/apps/custom_forms/models.py:21):

```python
# apps/custom_forms/models.py
from apps.assets.models import Asset, AssetTransferRequest, AssetDisposalRequest
from apps.audits.models import AuditRequest

CUSTOMFORMS_ENTITY_MAPPING = {
    PermissionEntityType.ASSET: Asset,
    PermissionEntityType.ASSET_TRANSFER: AssetTransferRequest,
    PermissionEntityType.ASSET_DISPOSAL: AssetDisposalRequest,
    PermissionEntityType.AUDIT: AuditRequest,
}
```

## Serializer Integration

### Step 1: Reading Custom Fields

Create a method to resolve custom field values with metadata:

```python
# apps/assets/serializers.py
from rest_framework import serializers
from django.contrib.contenttypes.models import ContentType
from apps.custom_forms.models import CustomFieldDefinition, ListMasterOption
from .models import Asset

class AssetSerializer(serializers.ModelSerializer):
    custom_fields = serializers.SerializerMethodField()
    
    class Meta:
        model = Asset
        fields = [
            'id', 'name', 'tag_id', 'category', 'location', 
            'purchase_value', 'custom_fields'
        ]
    
    def get_custom_fields(self, obj):
        """Resolve custom field values with metadata"""
        content_type = ContentType.objects.get_for_model(Asset)
        
        # Get all field definitions for this content type
        field_defs = CustomFieldDefinition.objects.filter(
            content_type=content_type
        ).select_related('list_master').prefetch_related('list_master__options')
        
        result = {}
        for field_def in field_defs:
            raw_value = obj.custom_fields.get(str(field_def.id))
            
            # Resolve choice field values to include labels
            resolved_value = self._resolve_field_value(field_def, raw_value)
            
            result[str(field_def.id)] = {
                "slug": field_def.slug,
                "label": field_def.label,
                "field_type": field_def.field_type,
                "value": resolved_value,
                "raw_value": raw_value
            }
        
        return result
    
    def _resolve_field_value(self, field_def, raw_value):
        """Resolve choice field UUIDs to human-readable labels"""
        if not raw_value or field_def.field_type not in ['choices', 'multi_choices']:
            return raw_value
        
        if not field_def.list_master:
            return raw_value
        
        options = {str(opt.id): opt.label for opt in field_def.list_master.options.all()}
        
        if field_def.field_type == 'choices':
            # Single choice - return label
            return options.get(str(raw_value), raw_value)
        else:
            # Multiple choices - return list of labels
            if isinstance(raw_value, list):
                return [options.get(str(uuid), uuid) for uuid in raw_value]
            return raw_value
```

### Step 2: Writing Custom Fields

Add validation and writing support for custom fields:

```python
class AssetWriteSerializer(serializers.ModelSerializer):
    custom_fields = serializers.JSONField(required=False, allow_null=True)
    
    class Meta:
        model = Asset
        fields = [
            'name', 'tag_id', 'category', 'location', 
            'purchase_value', 'custom_fields'
        ]
    
    def validate_custom_fields(self, value):
        """Validate custom field values against their definitions"""
        if not value:
            return {}
        
        content_type = ContentType.objects.get_for_model(Asset)
        field_defs = CustomFieldDefinition.objects.filter(
            content_type=content_type
        ).select_related('list_master')
        
        # Create lookup dict for field definitions
        field_def_map = {str(fd.id): fd for fd in field_defs}
        
        validated_data = {}
        
        for field_id, field_value in value.items():
            field_def = field_def_map.get(field_id)
            if not field_def:
                raise serializers.ValidationError(
                    f"Unknown custom field: {field_id}"
                )
            
            # Validate mandatory fields
            if field_def.is_mandatory and not field_value:
                raise serializers.ValidationError(
                    f"Field '{field_def.label}' is mandatory"
                )
            
            # Skip validation for empty optional fields
            if not field_value and not field_def.is_mandatory:
                continue
            
            # Type-specific validation
            validated_value = self._validate_field_value(field_def, field_value)
            validated_data[field_id] = validated_value
        
        # Check for missing mandatory fields
        for field_def in field_defs:
            if field_def.is_mandatory and str(field_def.id) not in validated_data:
                raise serializers.ValidationError(
                    f"Mandatory field '{field_def.label}' is missing"
                )
        
        return validated_data
    
    def _validate_field_value(self, field_def, value):
        """Validate individual field value against its definition"""
        field_type = field_def.field_type
        validation_rules = field_def.validation_rules or {}
        
        if field_type in ['textbox', 'multiline_text', 'email']:
            return self._validate_text_field(field_def, value, validation_rules)
        elif field_type in ['numeric', 'decimal']:
            return self._validate_numeric_field(field_def, value, validation_rules)
        elif field_type == 'date':
            return self._validate_date_field(field_def, value, validation_rules)
        elif field_type in ['choices', 'multi_choices']:
            return self._validate_choice_field(field_def, value)
        
        return value
    
    def _validate_text_field(self, field_def, value, rules):
        """Validate text field value"""
        if not isinstance(value, str):
            raise serializers.ValidationError(
                f"Field '{field_def.label}' must be a string"
            )
        
        max_length = rules.get('max_length')
        if max_length and len(value) > max_length:
            raise serializers.ValidationError(
                f"Field '{field_def.label}' exceeds maximum length of {max_length}"
            )
        
        # Email validation
        if field_def.field_type == 'email':
            from django.core.validators import validate_email
            try:
                validate_email(value)
            except ValidationError:
                raise serializers.ValidationError(
                    f"Field '{field_def.label}' must be a valid email address"
                )
        
        return value
    
    def _validate_numeric_field(self, field_def, value, rules):
        """Validate numeric field value"""
        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            raise serializers.ValidationError(
                f"Field '{field_def.label}' must be a number"
            )
        
        min_value = rules.get('min_value')
        max_value = rules.get('max_value')
        
        if min_value is not None and numeric_value < float(min_value):
            raise serializers.ValidationError(
                f"Field '{field_def.label}' must be at least {min_value}"
            )
        
        if max_value is not None and numeric_value > float(max_value):
            raise serializers.ValidationError(
                f"Field '{field_def.label}' must be at most {max_value}"
            )
        
        # Return as integer for numeric fields, float for decimal
        if field_def.field_type == 'numeric':
            return int(numeric_value)
        return numeric_value
    
    def _validate_date_field(self, field_def, value, rules):
        """Validate date field value"""
        from datetime import datetime, date
        
        if isinstance(value, str):
            try:
                parsed_date = datetime.strptime(value, '%Y-%m-%d').date()
            except ValueError:
                raise serializers.ValidationError(
                    f"Field '{field_def.label}' must be in YYYY-MM-DD format"
                )
        elif isinstance(value, date):
            parsed_date = value
        else:
            raise serializers.ValidationError(
                f"Field '{field_def.label}' must be a date"
            )
        
        today = date.today()
        allow_future = rules.get('allow_future_date', True)
        allow_past = rules.get('allow_past_date', True)
        
        if parsed_date > today and not allow_future:
            raise serializers.ValidationError(
                f"Field '{field_def.label}' cannot be a future date"
            )
        
        if parsed_date < today and not allow_past:
            raise serializers.ValidationError(
                f"Field '{field_def.label}' cannot be a past date"
            )
        
        return value if isinstance(value, str) else parsed_date.strftime('%Y-%m-%d')
    
    def _validate_choice_field(self, field_def, value):
        """Validate choice field value"""
        if not field_def.list_master:
            raise serializers.ValidationError(
                f"Field '{field_def.label}' has no associated list master"
            )
        
        valid_option_ids = set(
            str(opt.id) for opt in field_def.list_master.options.all()
        )
        
        if field_def.field_type == 'choices':
            # Single choice
            if not isinstance(value, str):
                raise serializers.ValidationError(
                    f"Field '{field_def.label}' must be a string (option UUID)"
                )
            
            if value not in valid_option_ids:
                raise serializers.ValidationError(
                    f"Invalid option for field '{field_def.label}'"
                )
            
            return value
        
        else:
            # Multiple choices
            if not isinstance(value, list):
                raise serializers.ValidationError(
                    f"Field '{field_def.label}' must be a list of option UUIDs"
                )
            
            for option_id in value:
                if str(option_id) not in valid_option_ids:
                    raise serializers.ValidationError(
                        f"Invalid option '{option_id}' for field '{field_def.label}'"
                    )
            
            return value
```

## View Integration

### Step 1: Add Form Schema Endpoint

Create an endpoint to serve the dynamic form schema:

```python
# apps/assets/views.py
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import viewsets

class AssetViewSet(viewsets.ModelViewSet):
    queryset = Asset.objects.all()
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return AssetWriteSerializer
        return AssetSerializer
    
    @action(detail=False, methods=['get'], url_path='form-schema')
    def form_schema(self, request):
        """Get the dynamic form schema for asset creation/editing"""
        schema = Asset.get_form_schema()
        return Response(schema)
    
    @action(detail=True, methods=['get'], url_path='form-schema')
    def instance_form_schema(self, request, pk=None):
        """Get form schema with current instance values"""
        instance = self.get_object()
        schema = Asset.get_form_schema()
        
        # Add current values to the schema
        if instance.custom_fields:
            for section in schema.get('custom_sections', []):
                for field in section.get('fields', []):
                    field_id = field['id']
                    if field_id in instance.custom_fields:
                        field['current_value'] = instance.custom_fields[field_id]
        
        return Response(schema)
```

### Step 2: Update URL Configuration

Add the new endpoints to your URL configuration:

```python
# apps/assets/urls.py
from rest_framework.routers import DefaultRouter
from .views import AssetViewSet

router = DefaultRouter()
router.register(r'assets', AssetViewSet, basename='asset')

urlpatterns = router.urls
```

## Frontend Integration

### Step 1: Fetch Form Schema

Create a service to fetch and cache form schemas:

```typescript
// services/customFormsService.ts
interface FormSchema {
  system_sections: SystemSection[];
  custom_sections: CustomSection[];
}

interface SystemSection {
  name: string;
  order: number;
  fields: SystemField[];
}

interface CustomSection {
  id: string;
  name: string;
  order: number;
  fields: CustomField[];
}

interface CustomField {
  id: string;
  slug: string;
  label: string;
  hint_text: string;
  field_type: string;
  is_mandatory: boolean;
  validation_rules: Record<string, any>;
  render_type?: string;
  list_options: Array<{id: string; label: string}>;
  default_value?: any;
  current_value?: any;
}

class CustomFormsService {
  private schemaCache = new Map<string, FormSchema>();
  
  async getFormSchema(entityType: string): Promise<FormSchema> {
    if (this.schemaCache.has(entityType)) {
      return this.schemaCache.get(entityType)!;
    }
    
    const response = await fetch(`/api/v1/${entityType}/form-schema/`);
    const schema = await response.json();
    
    this.schemaCache.set(entityType, schema);
    return schema;
  }
  
  async getInstanceFormSchema(entityType: string, instanceId: string): Promise<FormSchema> {
    const response = await fetch(`/api/v1/${entityType}/${instanceId}/form-schema/`);
    return await response.json();
  }
  
  clearCache(entityType?: string) {
    if (entityType) {
      this.schemaCache.delete(entityType);
    } else {
      this.schemaCache.clear();
    }
  }
}

export const customFormsService = new CustomFormsService();
```

### Step 2: Dynamic Form Component

Create a React component to render dynamic forms:

```tsx
// components/DynamicForm.tsx
import React, { useState, useEffect } from 'react';
import { customFormsService, FormSchema, CustomField } from '../services/customFormsService';

interface DynamicFormProps {
  entityType: string;
  instanceId?: string;
  onSubmit: (data: any) => void;
  initialData?: any;
}

export const DynamicForm: React.FC<DynamicFormProps> = ({
  entityType,
  instanceId,
  onSubmit,
  initialData = {}
}) => {
  const [schema, setSchema] = useState<FormSchema | null>(null);
  const [formData, setFormData] = useState<any>(initialData);
  const [loading, setLoading] = useState(true);
  const [errors, setErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    loadSchema();
  }, [entityType, instanceId]);

  const loadSchema = async () => {
    try {
      setLoading(true);
      const formSchema = instanceId 
        ? await customFormsService.getInstanceFormSchema(entityType, instanceId)
        : await customFormsService.getFormSchema(entityType);
      
      setSchema(formSchema);
      
      // Initialize form data with default values
      const customFields: any = {};
      formSchema.custom_sections.forEach(section => {
        section.fields.forEach(field => {
          if (field.current_value !== undefined) {
            customFields[field.id] = field.current_value;
          } else if (field.default_value !== undefined) {
            customFields[field.id] = field.default_value;
          }
        });
      });
      
      setFormData(prev => ({
        ...prev,
        custom_fields: { ...customFields, ...prev.custom_fields }
      }));
    } catch (error) {
      console.error('Failed to load form schema:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleFieldChange = (fieldId: string, value: any) => {
    setFormData(prev => ({
      ...prev,
      custom_fields: {
        ...prev.custom_fields,
        [fieldId]: value
      }
    }));
    
    // Clear field error
    if (errors[fieldId]) {
      setErrors(prev => {
        const newErrors = { ...prev };
        delete newErrors[fieldId];
        return newErrors;
      });
    }
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};
    
    if (!schema) return false;
    
    // Validate custom fields
    schema.custom_sections.forEach(section => {
      section.fields.forEach(field => {
        const value = formData.custom_fields?.[field.id];
        
        if (field.is_mandatory && (!value || value === '')) {
          newErrors[field.id] = `${field.label} is required`;
        }
        
        // Type-specific validation
        if (value) {
          const fieldError = validateFieldValue(field, value);
          if (fieldError) {
            newErrors[field.id] = fieldError;
          }
        }
      });
    });
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const validateFieldValue = (field: CustomField, value: any): string | null => {
    const rules = field.validation_rules || {};
    
    switch (field.field_type) {
      case 'textbox':
      case 'multiline_text':
      case 'email':
        if (rules.max_length && value.length > rules.max_length) {
          return `Maximum length is ${rules.max_length} characters`;
        }
        if (field.field_type === 'email' && !isValidEmail(value)) {
          return 'Please enter a valid email address';
        }
        break;
        
      case 'numeric':
      case 'decimal':
        const numValue = parseFloat(value);
        if (isNaN(numValue)) {
          return 'Please enter a valid number';
        }
        if (rules.min_value !== undefined && numValue < parseFloat(rules.min_value)) {
          return `Minimum value is ${rules.min_value}`;
        }
        if (rules.max_value !== undefined && numValue > parseFloat(rules.max_value)) {
          return `Maximum value is ${rules.max_value}`;
        }
        break;
        
      case 'date':
        if (!isValidDate(value)) {
          return 'Please enter a valid date';
        }
        const date = new Date(value);
        const today = new Date();
        if (!rules.allow_future_date && date > today) {
          return 'Future dates are not allowed';
        }
        if (!rules.allow_past_date && date < today) {
          return 'Past dates are not allowed';
        }
        break;
    }
    
    return null;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    if (validateForm()) {
      onSubmit(formData);
    }
  };

  if (loading) {
    return <div>Loading form...</div>;
  }

  if (!schema) {
    return <div>Failed to load form schema</div>;
  }

  return (
    <form onSubmit={handleSubmit} className="dynamic-form">
      {/* Render system sections */}
      {schema.system_sections.map(section => (
        <div key={section.name} className="form-section">
          <h3>{section.name}</h3>
          {section.fields.map(field => (
            <SystemFieldComponent
              key={field.slug}
              field={field}
              value={formData[field.slug]}
              onChange={(value) => setFormData(prev => ({ ...prev, [field.slug]: value }))}
              error={errors[field.slug]}
            />
          ))}
        </div>
      ))}
      
      {/* Render custom sections */}
      {schema.custom_sections.map(section => (
        <div key={section.id} className="form-section">
          <h3>{section.name}</h3>
          {section.fields.map(field => (
            <CustomFieldComponent
              key={field.id}
              field={field}
              value={formData.custom_fields?.[field.id]}
              onChange={(value) => handleFieldChange(field.id, value)}
              error={errors[field.id]}
            />
          ))}
        </div>
      ))}
      
      <button type="submit" className="submit-button">
        Submit
      </button>
    </form>
  );
};

// Helper components for rendering different field types
const CustomFieldComponent: React.FC<{
  field: CustomField;
  value: any;
  onChange: (value: any) => void;
  error?: string;
}> = ({ field, value, onChange, error }) => {
  const renderField = () => {
    switch (field.field_type) {
      case 'textbox':
      case 'email':
        return (
          <input
            type={field.field_type === 'email' ? 'email' : 'text'}
            value={value || ''}
            onChange={(e) => onChange(e.target.value)}
            placeholder={field.hint_text}
            required={field.is_mandatory}
          />
        );
        
      case 'multiline_text':
        return (
          <textarea
            value={value || ''}
            onChange={(e) => onChange(e.target.value)}
            placeholder={field.hint_text}
            required={field.is_mandatory}
          />
        );
        
      case 'numeric':
      case 'decimal':
        return (
          <input
            type="number"
            step={field.field_type === 'decimal' ? '0.01' : '1'}
            value={value || ''}
            onChange={(e) => onChange(e.target.value)}
            placeholder={field.hint_text}
            required={field.is_mandatory}
          />
        );
        
      case 'date':
        return (
          <input
            type="date"
            value={value || ''}
            onChange={(e) => onChange(e.target.value)}
            required={field.is_mandatory}
          />
        );
        
      case 'choices':
        if (field.render_type === 'single_select') {
          return (
            <select
              value={value || ''}
              onChange={(e) => onChange(e.target.value)}
              required={field.is_mandatory}
            >
              <option value="">Select an option</option>
              {field.list_options.map(option => (
                <option key={option.id} value={option.id}>
                  {option.label}
                </option>
              ))}
            </select>
          );
        } else {
          // Radio buttons
          return (
            <div className="radio-group">
              {field.list_options.map(option => (
                <label key={option.id}>
                  <input
                    type="radio"
                    name={field.id}
                    value={option.id}
                    checked={value === option.id}
                    onChange={(e) => onChange(e.target.value)}
                  />
                  {option.label}
                </label>
              ))}
            </div>
          );
        }
        
      case 'multi_choices':
        if (field.render_type === 'multi_select') {
          return (
            <select
              multiple
              value={value || []}
              onChange={(e) => {
                const selectedValues = Array.from(e.target.selectedOptions, option => option.value);
                onChange(selectedValues);
              }}
            >
              {field.list_options.map(option => (
                <option key={option.id} value={option.id}>
                  {option.label}
                </option>
              ))}
            </select>
          );
        } else {
          // Checkboxes
          return (
            <div className="checkbox-group">
              {field.list_options.map(option => (
                <label key={option.id}>
                  <input
                    type="checkbox"
                    value={option.id}
                    checked={(value || []).includes(option.id)}
                    onChange={(e) => {
                      const currentValues = value || [];
                      if (e.target.checked) {
                        onChange([...currentValues, option.id]);
                      } else {
                        onChange(currentValues.filter((v: string) => v !== option.id));
                      }
                    }}
                  />
                  {option.label}
                </label>
              ))}
            </div>
          );
        }
        
      default:
        return <div>Unsupported field type: {field.field_type}</div>;
    }
  };

  return (
    <div className="form-field">
      <label>
        {field.label}
        {field.is_mandatory && <span className="required">*</span>}
      </label>
      {renderField()}
      {field.hint_text && <div className="hint-text">{field.hint_text}</div>}
      {error && <div className="error-text">{error}</div>}
    </div>
  );
};

// Utility functions
const isValidEmail = (email: string): boolean => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};

const isValidDate = (dateString: string): boolean => {
  const date = new Date(dateString);
  return !isNaN(date.getTime());
};
```

## Testing Integration

### Step 1: Model Tests

```python
# apps/assets/tests/test_custom_forms.py
from django.test import TestCase
from django.contrib.contenttypes.models import ContentType
from apps.custom_forms.models import CustomSection, CustomFieldDefinition, ListMaster, ListMasterOption
from apps.assets.models import Asset

class AssetCustomFormsTest(TestCase):
    def setUp(self):
        self.content_type = ContentType.objects.get_for_model(Asset)
        
        # Create a custom section
        self.section = CustomSection.objects.create(
            content_type=self.content_type,
            name="Test Section",
            order=0
        )
        
        # Create custom fields
        self.text_field = CustomFieldDefinition.objects.create(
            section=self.section,
            slug="test_text",
            field_type="textbox",
            label="Test Text Field",
            is_mandatory=True,
            validation_rules={"max_length": 100}
        )
        
        # Create list master for choice field
        self.list_master = ListMaster.objects.create(
            name="Test Options",
            description="Test option list"
        )
        
        self.option1 = ListMasterOption.objects.create(
            list_master=self.list_master,
            label="Option 1",
            order=0
        )
        
        self.choice_field = CustomFieldDefinition.objects.create(
            section=self.section,
            slug="test_choice",
            field_type="choices",
            label="Test Choice Field",
            render_type="single_select",
            list_master=self.list_master
        )
    
    def test_form_schema_generation(self):
        """Test that form schema is generated correctly"""
        schema = Asset.get_form_schema()
        
        self.assertIn('system