# Custom Fields Integration Documentation

## Overview

The custom fields integration provides a comprehensive system for managing dynamic form fields, column customization, and table configuration in the asset management system. This documentation covers the architecture, components, and APIs that enable flexible data collection and display.

**Last Updated**: April 2026
**Version**: 2.0

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Custom Fields System](#custom-fields-system)
3. [Table Configuration & Column Customization](#table-configuration--column-customization)
4. [API Integration](#api-integration)
5. [Component Reference](#component-reference)
6. [Usage Examples](#usage-examples)
7. [Workflow Integration](#workflow-integration)
8. [Column Resizing](#column-resizing)
9. [Troubleshooting](#troubleshooting)
10. [Best Practices](#best-practices)

## Architecture Overview

The custom fields integration consists of three main subsystems:

### 1. Custom Forms System
- **Purpose**: Manages dynamic form fields and sections
- **Components**: [`CustomFieldsManager`](../frontend/src/components/customForms/CustomFieldsManager/CustomFieldsManager.tsx), [`CustomFormMenu`](../frontend/src/components/customForms/CustomFormMenu/CustomFormMenu.tsx)
- **API**: [`customFormsApi`](../frontend/src/store/api/customFormsApi.ts)

### 2. Table Configuration System
- **Purpose**: Handles table schema, column preferences, and dynamic filtering
- **Components**: [`ColumnCustomizer`](../frontend/src/components/common/Table/ColumnCustomizer.tsx), [`TanStackTableViewWithSchema`](../frontend/src/components/common/Table/TanStackTableViewWithSchema.tsx)
- **API**: [`tableConfigApi`](../frontend/src/store/api/tableConfigApi.ts)

### 3. Dynamic Table Rendering
- **Purpose**: Renders tables with schema-driven columns and custom field integration
- **Hooks**: [`useGridCustomizationWithAPI`](../frontend/src/components/common/Table/useGridCustomizationWithAPI.ts), [`useSchemaToHeaders`](../frontend/src/components/common/Table/useSchemaToHeaders.ts)

## Custom Fields System

### Field Types

The system supports various field types defined in [`CFFieldType`](../frontend/src/types/customForms.types.ts):

```typescript
export enum CFFieldType {
  TEXTBOX = 'textbox',
  MULTILINE_TEXT = 'multiline_text',
  NUMERIC = 'numeric',
  DECIMAL = 'decimal',
  CHOICES = 'choices',
  MULTI_CHOICES = 'multi_choices',
  DATE = 'date',
  EMAIL = 'email',
}
```

### Render Types

For choice fields, different render types are available:

```typescript
export enum RenderType {
  SINGLE_SELECT = 'single_select',
  RADIO_BUTTON = 'radio_button',
  MULTI_SELECT = 'multi_select',
  CHECKBOXES = 'checkboxes',
}
```

### Custom Field Definition

```typescript
interface CustomFieldDefinition {
  id: string;
  section: string;
  section_detail?: {
    id: string;
    content_type: number;
    name: string;
    order: number;
    created_at: string;
  };
  content_type: string;
  slug: string;
  field_type: CFFieldType;
  label: string;
  hint_text?: string;
  is_mandatory: boolean;
  order: number;
  validation_rules: Record<string, any>;
  render_type?: RenderType;
  list_master?: string | null;
  list_master_detail?: {
    id: string;
    name: string;
    description?: string;
  };
  created_at: string;
  updated_at: string;
}
```

### Custom Field with Options (Extended)

For form rendering, custom fields are extended with additional properties:

```typescript
interface CustomFieldWithOptions {
  id: string;
  section: string;
  content_type: string;
  slug: string;
  label: string;
  hint_text: string;
  field_type: CFFieldType;
  is_hidden: boolean;
  is_mandatory: boolean;
  system_defined: boolean;
  order: number;
  validation_rules: Record<string, any>;
  render_type?: RenderType;
  list_master_id: string | null;
  list_options: ListMasterOption[];
  created_at: string;
  updated_at: string;
}
```

### Validation Rules

Custom fields support dynamic validation rules that vary by field type. The [`ValidationRulesBuilder`](../frontend/src/components/customForms/CustomFieldsManager/CustomFieldsManager.tsx#L56) component provides an interface for configuring these rules:

- **Text fields**: `min_length`, `max_length`, `pattern`
- **Numeric fields**: `min_value`, `max_value`, `decimal_places`
- **Date fields**: `min_date`, `max_date`
- **Choice fields**: `min_selections`, `max_selections`

## Table Configuration & Column Customization

### Grid Schema Structure

The table configuration system uses a schema-driven approach:

```typescript
interface GridSchema {
  name: string;
  label: string;
  pagination: boolean;
  page_size: number;
  enable_multi_filter: boolean;
  content_type: number;
  updated_at: string | null;
  columns: GridColumnSchema[];
}

interface GridColumnSchema {
  key: string;
  label: string;
  visible: boolean;
  order: number;
  width: number;
  cell_type: string;
  sort_key?: string;
  filter_key?: string;
  filter_type?: string;
  relation_type?: string;
  filter_config?: {
    multiple?: boolean;
    async?: boolean;
    api_datasource?: string;
    label_key?: string;
    value_key?: string;
    [key: string]: unknown;
  };
}
```

### Column Customization Features

The [`ColumnCustomizer`](../frontend/src/components/common/Table/ColumnCustomizer.tsx) component provides:

1. **Visibility Toggle**: Show/hide columns
2. **Width Adjustment**: Resize columns with pixel precision
3. **Column Reordering**: Drag and drop or arrow-based reordering
4. **Preference Persistence**: Save user preferences to backend
5. **Reset Functionality**: Restore to default configuration

### Column State Management

The [`useGridCustomizationWithAPI`](../frontend/src/components/common/Table/useGridCustomizationWithAPI.ts) hook manages:

```typescript
interface GridColumnState {
  key: string;
  label: string;
  visible: boolean;
  order: number;
  width: number;
}
```

Key functions:
- `setVisibility(key: string, visible: boolean)`: Toggle column visibility
- `setWidth(key: string, width: number)`: Adjust column width
- `moveColumn(key: string, direction: 'up' | 'down')`: Reorder columns
- `savePreferencesToAPI()`: Persist preferences to backend
- `resetPreferencesToAPI()`: Reset to default configuration

## API Integration

### Table Configuration API

Base path: `/api/v1/table-config/`

#### Key Endpoints

1. **Get Table Schema**
   ```
   GET /{table_name}/schema/
   ```
   Returns merged schema with user preferences applied.

2. **Get Column Preferences**
   ```
   GET /{table_name}/preferences/
   ```
   Returns raw user preference delta.

3. **Update Column Preferences**
   ```
   PATCH /{table_name}/preferences/
   ```
   Updates user column preferences.

4. **Reset Column Preferences**
   ```
   DELETE /{table_name}/preferences/
   ```
   Resets preferences to defaults.

#### Column Preferences Structure

```typescript
interface ColumnPreferences {
  [columnKey: string]: {
    visible: boolean;
    order?: number;
    width?: number;
  };
}
```

### Custom Forms API

Base path: `/api/v1/custom-forms/`

#### Key Endpoints

1. **Custom Sections**
   - `GET /sections/` - List sections
   - `POST /sections/` - Create section
   - `PATCH /sections/{id}/` - Update section
   - `DELETE /sections/{id}/` - Delete section

2. **Custom Fields**
   - `GET /custom-fields/` - List fields
   - `POST /custom-fields/` - Create field
   - `PATCH /custom-fields/{id}/` - Update field
   - `DELETE /custom-fields/{id}/` - Delete field

3. **List Masters**
   - `GET /list-masters/` - List masters
   - `POST /list-masters/` - Create master
   - `GET /list-masters/{id}/options/` - Get options

## Component Reference

### ColumnCustomizer

**Location**: [`frontend/src/components/common/Table/ColumnCustomizer.tsx`](../frontend/src/components/common/Table/ColumnCustomizer.tsx)

**Props**:
```typescript
interface Props {
  columns: GridColumnState[];
  onVisibilityChange: (key: string, visible: boolean) => void;
  onWidthChange: (key: string, width: number) => void;
  onMove: (key: string, direction: 'up' | 'down') => void;
  onReset: () => void;
  onResetToAPI?: () => Promise<void>;
  onSave?: () => void;
}
```

**Features**:
- Drawer-based UI for column customization
- Real-time preview of changes
- Bulk operations support
- Keyboard navigation

### TanStackTableViewWithSchema

**Location**: [`frontend/src/components/common/Table/TanStackTableViewWithSchema.tsx`](../frontend/src/components/common/Table/TanStackTableViewWithSchema.tsx)

**Props**:
```typescript
interface TanStackTableViewWithSchemaProps<T> {
  entity: string;
  enableAPIConfig?: boolean;
  onFilterChange?: (key: string, value: any) => void;
  filterValues?: Record<string, any>;
  fallbackHeaders?: TableHeader<T>[];
  // ... other TableViewProps
}
```

**Features**:
- Schema-driven column rendering
- Custom field integration
- Dynamic filtering
- Column resizing
- Preference persistence

### CustomFieldsManager

**Location**: [`frontend/src/components/customForms/CustomFieldsManager/CustomFieldsManager.tsx`](../frontend/src/components/customForms/CustomFieldsManager/CustomFieldsManager.tsx)

**Features**:
- **Field Management**: Create, edit, view, and delete custom fields
- **Validation Rules Builder**: Dynamic validation configuration based on field type
- **Field Reordering**: Drag-and-drop style reordering with visual feedback
- **List Master Integration**: Seamless integration with choice field options
- **Real-time Preview**: Live preview of field configurations
- **Bulk Operations**: Reorder multiple fields simultaneously
- **Client-side Pagination**: Efficient handling of large field lists

**Key Components**:

#### ValidationRulesBuilder
Dynamic validation rule configuration component:

```typescript
interface ValidationRulesBuilderProps {
  fieldType: CFFieldType;
  validationRules: Record<string, any>;
  onChange: (rules: Record<string, any>) => void;
  readonly?: boolean;
}
```

**Features**:
- Field-type specific validation options
- Toggle-based rule activation
- Real-time rule preview
- Read-only mode for viewing existing rules

#### FieldBuilder Dialog
Comprehensive field creation and editing interface:

```typescript
interface FieldBuilderProps {
  open: boolean;
  onClose: () => void;
  onSave: () => void;
  field?: CustomFieldDefinition | null;
  sectionId: string;
  contentType: string;
}
```

**Features**:
- Field type selection (immutable after creation)
- Render type configuration for choice fields
- List master selection and integration
- Validation rules configuration
- Mandatory field toggle

#### FieldViewer Dialog
Read-only field details viewer:

```typescript
interface FieldViewerProps {
  open: boolean;
  onClose: () => void;
  field: CustomFieldDefinition | null;
}
```

**Features**:
- Comprehensive field information display
- Validation rules visualization
- Choice field configuration details
- Timestamp information

### FormSchemaRenderer

**Location**: [`frontend/src/components/customForms/FormSchemaRenderer/FormSchemaRenderer.tsx`](../frontend/src/components/customForms/FormSchemaRenderer/FormSchemaRenderer.tsx)

**Enhanced Features**:
- **Workflow Integration**: Support for workflow-specific field visibility
- **System Field Loading**: Callback for system field configuration
- **Advanced Validation**: Field-type specific validation with custom rules
- **Error Management**: Comprehensive error handling and display
- **Conditional Rendering**: Hide/show fields based on workflow state

**Props Interface**:
```typescript
interface FormSchemaRendererProps {
  contentTypeId: string;
  formData: Record<string, any>;
  onChange: (data: Record<string, any>) => void;
  errors?: Record<string, string>;
  onErrorsChange?: (errors: Record<string, string>) => void;
  disabled?: boolean;
  onSystemFieldsLoaded?: (systemFieldsConfig: Record<string, { is_hidden: boolean; is_mandatory: boolean }>) => void;
  // Workflow-related props
  isWorkflowEdit?: boolean;
  modifiable?: string[];
}
```

**Validation Features**:
- Email regex validation
- Numeric range validation
- Text length validation
- Date range validation
- Custom regex patterns
- Mandatory field enforcement

## Usage Examples

### Basic Table with Schema and Column Resizing

```typescript
import TanStackTableViewWithSchema from '@/components/common/Table/TanStackTableViewWithSchema';

function AssetList() {
  const [filterValues, setFilterValues] = useState({});
  
  const handleFilterChange = (key: string, value: any) => {
    setFilterValues(prev => ({ ...prev, [key]: value }));
  };

  return (
    <TanStackTableViewWithSchema
      entity="asset"
      data={assets}
      loading={isLoading}
      enableAPIConfig={true}
      onFilterChange={handleFilterChange}
      filterValues={filterValues}
      fallbackHeaders={defaultHeaders}
      // Column resizing is enabled by default
      // Users can drag column borders to adjust width
      // Changes are automatically saved to user preferences
    />
  );
}
```

### Advanced Custom Field Creation with Validation

```typescript
import { useCreateCustomFieldMutation } from '@/store/api/customFormsApi';
import { CFFieldType, RenderType } from '@/types/customForms.types';

function CreateAdvancedCustomField() {
  const [createField] = useCreateCustomFieldMutation();
  
  const handleCreateTextboxField = async () => {
    await createField({
      sectionId: 'section-uuid',
      field: {
        content_type: 'assets.asset',
        field_type: CFFieldType.TEXTBOX,
        label: 'Serial Number',
        hint_text: 'Enter the asset serial number',
        is_mandatory: true,
        order: 10,
        validation_rules: {
          min_length: 5,
          max_length: 50,
          regex: '^[A-Z0-9]+$',
          trim: true
        }
      }
    });
  };

  const handleCreateChoiceField = async () => {
    await createField({
      sectionId: 'section-uuid',
      field: {
        content_type: 'assets.asset',
        field_type: CFFieldType.CHOICES,
        label: 'Asset Category',
        hint_text: 'Select the asset category',
        is_mandatory: false,
        order: 20,
        render_type: RenderType.SINGLE_SELECT,
        list_master: 'list-master-uuid',
        validation_rules: {
          allow_custom_value: false
        }
      }
    });
  };

  const handleCreateNumericField = async () => {
    await createField({
      sectionId: 'section-uuid',
      field: {
        content_type: 'assets.asset',
        field_type: CFFieldType.NUMERIC,
        label: 'Quantity',
        hint_text: 'Enter the quantity',
        is_mandatory: true,
        order: 30,
        validation_rules: {
          min_value: '1',
          max_value: '1000',
          allow_negative: false,
          allow_zero: false
        }
      }
    });
  };
}
```

### Form Schema Renderer with Workflow Support

```typescript
import FormSchemaRenderer from '@/components/customForms/FormSchemaRenderer/FormSchemaRenderer';
import { FormSchemaRendererHandle } from '@/types/customForms.types';

function AssetForm({ isWorkflowMode = false, modifiableFields = [] }) {
  const [formData, setFormData] = useState({});
  const [errors, setErrors] = useState({});
  const formRef = useRef<FormSchemaRendererHandle>(null);

  const handleSubmit = () => {
    if (formRef.current?.validate()) {
      // Form is valid, proceed with submission
      console.log('Form data:', formData);
    } else {
      console.log('Form has validation errors:', errors);
    }
  };

  const handleSystemFieldsLoaded = (systemFieldsConfig) => {
    console.log('System fields configuration:', systemFieldsConfig);
    // Use this to configure system field visibility/mandatory state
  };

  return (
    <div>
      <FormSchemaRenderer
        ref={formRef}
        contentTypeId="assets.asset"
        formData={formData}
        onChange={setFormData}
        errors={errors}
        onErrorsChange={setErrors}
        onSystemFieldsLoaded={handleSystemFieldsLoaded}
        isWorkflowEdit={isWorkflowMode}
        modifiable={modifiableFields}
      />
      <button onClick={handleSubmit}>Submit</button>
    </div>
  );
}
```

### Column Customization with Auto-Save

```typescript
import useGridCustomizationWithAPI from '@/components/common/Table/useGridCustomizationWithAPI';
import ColumnCustomizer from '@/components/common/Table/ColumnCustomizer';

function CustomizableTable() {
  const {
    columns,
    visibleColumns,
    setVisibility,
    setWidth,
    moveColumn,
    savePreferencesToAPI,
    resetPreferencesToAPI,
    hasAPISchema,
    schemaLoading,
    schemaError
  } = useGridCustomizationWithAPI({
    entity: 'asset',
    enableAPIConfig: true
  });

  if (schemaLoading) return <div>Loading table configuration...</div>;
  if (schemaError) return <div>Error loading table configuration</div>;

  return (
    <div>
      <ColumnCustomizer
        columns={columns}
        onVisibilityChange={setVisibility}
        onWidthChange={setWidth}
        onMove={moveColumn}
        onReset={() => {
          // Reset to schema defaults
          window.location.reload();
        }}
        onResetToAPI={hasAPISchema ? resetPreferencesToAPI : undefined}
        onSave={hasAPISchema ? savePreferencesToAPI : undefined}
      />
      
      {/* Table with customizable columns */}
      <TanStackTableViewWithSchema
        entity="asset"
        data={assets}
        enableAPIConfig={true}
        // Column preferences are automatically applied
      />
    </div>
  );
}
```

### Custom Field Validation Rules Builder

```typescript
import { useState } from 'react';
import { CFFieldType } from '@/types/customForms.types';

function ValidationRulesExample() {
  const [fieldType, setFieldType] = useState(CFFieldType.TEXTBOX);
  const [validationRules, setValidationRules] = useState({});

  const handleRulesChange = (rules) => {
    setValidationRules(rules);
    console.log('Updated validation rules:', rules);
  };

  return (
    <div>
      <select
        value={fieldType}
        onChange={(e) => setFieldType(e.target.value as CFFieldType)}
      >
        <option value={CFFieldType.TEXTBOX}>Textbox</option>
        <option value={CFFieldType.NUMERIC}>Numeric</option>
        <option value={CFFieldType.DATE}>Date</option>
        <option value={CFFieldType.EMAIL}>Email</option>
      </select>

      <ValidationRulesBuilder
        fieldType={fieldType}
        validationRules={validationRules}
        onChange={handleRulesChange}
        readonly={false}
      />

      <pre>{JSON.stringify(validationRules, null, 2)}</pre>
    </div>
  );
}
```

### List Master Integration

```typescript
import { useGetListMastersQuery, useCreateListMasterMutation } from '@/store/api/customFormsApi';

function ListMasterExample() {
  const { data: listMastersResponse } = useGetListMastersQuery({});
  const [createListMaster] = useCreateListMasterMutation();

  const listMasters = listMastersResponse?.results || [];

  const handleCreateListMaster = async () => {
    const newListMaster = await createListMaster({
      name: 'Asset Categories',
      description: 'Categories for asset classification'
    }).unwrap();

    console.log('Created list master:', newListMaster);
  };

  return (
    <div>
      <button onClick={handleCreateListMaster}>
        Create List Master
      </button>
      
      <ul>
        {listMasters.map(listMaster => (
          <li key={listMaster.id}>
            {listMaster.name} - {listMaster.description}
          </li>
        ))}
      </ul>
    </div>
  );
}
```

## Workflow Integration

The custom fields system integrates with workflow functionality to support conditional field visibility and validation based on workflow states.

### Workflow-Aware Form Rendering

The [`FormSchemaRenderer`](../frontend/src/components/customForms/FormSchemaRenderer/FormSchemaRenderer.tsx) component supports workflow-specific field handling:

```typescript
interface FormSchemaRendererProps {
  contentTypeId: string;
  formData: Record<string, any>;
  onChange: (data: Record<string, any>) => void;
  errors?: Record<string, string>;
  onErrorsChange?: (errors: Record<string, string>) => void;
  disabled?: boolean;
  onSystemFieldsLoaded?: (systemFieldsConfig: Record<string, { is_hidden: boolean; is_mandatory: boolean }>) => void;
  // Workflow-related props
  isWorkflowEdit?: boolean;
  modifiable?: string[];
}
```

### Workflow Field Control

When `isWorkflowEdit` is true, the form renderer applies additional logic:

1. **Field Visibility**: Fields not in the `modifiable` array are hidden
2. **Field Enablement**: Only modifiable fields are enabled for editing
3. **Validation**: Hidden fields are excluded from validation

```typescript
// Example usage in workflow context
<FormSchemaRenderer
  contentTypeId="assets.asset"
  formData={assetData}
  onChange={handleDataChange}
  isWorkflowEdit={true}
  modifiable={['custom_field_1', 'custom_field_2']}
/>
```

### Workflow Field Mappings

Custom field models support workflow field mappings through mixin methods:

```typescript
// From CustomFieldModelMixin
get_cf_wf_field_mappings(): // Returns workflow field mappings
get_cf_wf_nested_field_mappings(): // Override for nested mappings
get_cf_wf_field_exclusions(): // Returns hidden field exclusions
```

## Column Resizing

The table system now supports interactive column resizing with automatic persistence.

### Features

- **Drag to Resize**: Users can drag column borders to adjust width
- **Visual Feedback**: Hover effects and resize indicators
- **Auto-Save**: Column widths are automatically saved to user preferences
- **Debounced Persistence**: Multiple rapid changes are batched to reduce API calls

### Implementation

Column resizing is enabled in [`TanStackTableViewWithSchema`](../frontend/src/components/common/Table/TanStackTableViewWithSchema.tsx):

```typescript
// Column resizing configuration
const table = useReactTable({
  data,
  columns: tanstackColumns,
  columnResizeMode: 'onChange',
  enableColumnResizing: true,
  onColumnSizingChange: (updater) => {
    // Handle column sizing changes with debounced save
    // Updates are automatically persisted to API
  },
});
```

### Column Definition

Columns support resizing constraints:

```typescript
{
  id: columnKey,
  accessorKey: columnKey,
  size: defaultWidth,
  minSize: 80,        // Minimum column width
  maxSize: 500,       // Maximum column width
  enableResizing: true,
}
```

### User Experience

- **Resize Handle**: 8px wide interactive area on column borders
- **Visual Cues**: Hover effects and active state indicators
- **Smooth Transitions**: CSS transitions for non-resize state changes
- **Touch Support**: Works on both desktop and mobile devices

## Troubleshooting

### Common Issues

#### Custom Fields Not Appearing

**Problem**: Custom fields don't show in forms or tables
**Solutions**:
1. Verify the field is not marked as `is_hidden: true`
2. Check that the section is properly associated with the content type
3. Ensure the user has proper permissions for the entity
4. Verify the API schema is loading correctly

#### Validation Errors

**Problem**: Custom field validation fails unexpectedly
**Solutions**:
1. Check `validation_rules` are properly configured for the field type
2. Verify mandatory fields have values when `enforce_mandatory: true`
3. Ensure choice field values reference valid `ListMasterOption` UUIDs
4. Check that hidden fields are excluded from validation in workflow mode

#### Column Resizing Not Working

**Problem**: Users cannot resize table columns
**Solutions**:
1. Verify `enableColumnResizing: true` in table configuration
2. Check that columns have `enableResizing: true` in their definitions
3. Ensure the resize handle is properly positioned and styled
4. Verify API endpoints for saving preferences are accessible

#### Performance Issues

**Problem**: Slow loading or rendering of custom forms
**Solutions**:
1. Check for N+1 query issues in custom field loading
2. Verify proper use of `prefetch_related` for list options
3. Consider pagination for large numbers of custom fields
4. Review debouncing settings for auto-save functionality

### Debug Information

Enable debug logging for custom fields:

```typescript
// In development, add logging to track field loading
console.log('Custom fields schema:', schema);
console.log('Field definitions:', definitions);
console.log('Validation errors:', errors);
```

### API Debugging

Common API endpoints for debugging:

```bash
# Get form schema
GET /api/v1/custom-forms/entity/{contentTypeId}/form-schema/

# Get table schema
GET /api/v1/table-config/{entity}/schema/

# Get column preferences
GET /api/v1/table-config/{entity}/preferences/
```

## Best Practices

### 1. Schema Design

- **Consistent Naming**: Use descriptive, consistent column keys and field slugs
- **Proper Ordering**: Set meaningful default order values (10, 20, 30...) for easy reordering
- **Appropriate Widths**: Set realistic default column widths (150-300px for most content)
- **Filter Configuration**: Configure appropriate filter types for data types
- **Content Type Consistency**: Ensure content type strings match across frontend and backend

### 2. Custom Fields

- **Validation Rules**: Always define appropriate validation for data integrity
  ```typescript
  // Good: Comprehensive validation
  validation_rules: {
    min_length: 3,
    max_length: 100,
    regex: '^[A-Za-z0-9\\s]+$',
    trim: true
  }
  ```
- **Field Ordering**: Use incremental order values (10, 20, 30) for easy reordering
- **List Masters**: Reuse list masters across similar fields to maintain consistency
- **Hint Text**: Provide clear, actionable guidance for users
- **Immutability Awareness**: Remember that field types and validation rules are immutable after records exist

### 3. Performance

- **Debounced Operations**: Use debounced auto-save for column resizing and preferences
  ```typescript
  // Implemented: 1-second debounce for column width changes
  setTimeout(() => savePreferencesToAPI(), 1000);
  ```
- **Efficient Queries**: Leverage prefetch relationships for list options
- **Pagination**: Implement client-side pagination for large field lists
- **Caching**: Utilize RTK Query caching for schema and preferences
- **Lazy Loading**: Load validation rules and filter options on demand

### 4. User Experience

- **Progressive Disclosure**: Show advanced options (validation rules) in collapsible sections
- **Visual Feedback**: Provide clear loading states, hover effects, and resize indicators
- **Keyboard Navigation**: Support tab navigation and keyboard shortcuts
- **Responsive Design**: Ensure forms work on mobile devices
- **Error Prevention**: Validate field configurations before allowing save
- **Contextual Help**: Use tooltips and hint text effectively

### 5. Data Integrity

- **Dual Validation**: Implement both client and server-side validation
  ```typescript
  // Client-side validation in FormSchemaRenderer
  const validateField = (field, value) => {
    // Validation logic
  };
  
  // Server-side validation in backend services
  validate_custom_fields_payload(model_cls, data)
  ```
- **Error Handling**: Graceful degradation when API calls fail
- **Fallback Schemas**: Provide fallback configurations for offline scenarios
- **Type Safety**: Use TypeScript interfaces consistently across components
- **Immutability Checks**: Respect field immutability rules to prevent data corruption

### 6. Workflow Integration

- **Field Visibility**: Properly handle workflow-specific field visibility
  ```typescript
  // Check if field should be hidden in workflow mode
  const isHidden = isWorkflowEdit && !modifiable.includes(field.slug);
  ```
- **Validation Context**: Exclude hidden fields from validation in workflow mode
- **State Management**: Maintain separate form state for workflow and normal modes
- **Permission Awareness**: Respect user permissions for field modifications

### 7. Column Resizing

- **Reasonable Constraints**: Set appropriate min/max column widths
  ```typescript
  {
    minSize: 80,    // Ensure content remains readable
    maxSize: 500,   // Prevent excessive column widths
  }
  ```
- **Auto-Save Strategy**: Use debounced saving to batch rapid changes
- **Visual Feedback**: Provide clear resize handles and hover states
- **Touch Support**: Ensure resize functionality works on touch devices

### 8. Testing

- **Component Testing**: Test custom field rendering with various configurations
- **Validation Testing**: Verify all validation rules work correctly
- **Integration Testing**: Test workflow integration scenarios
- **Performance Testing**: Monitor rendering performance with large field sets
- **Accessibility Testing**: Ensure forms are accessible to screen readers

### 9. Maintenance

- **Documentation**: Keep field definitions and validation rules documented
- **Migration Strategy**: Plan for schema changes and field type migrations
- **Monitoring**: Track custom field usage and performance metrics
- **Cleanup**: Regularly review and remove unused custom fields and list masters
- **Version Control**: Track changes to custom field configurations

### 10. Security

- **Input Sanitization**: Sanitize all custom field inputs
- **Permission Checks**: Verify user permissions before field operations
- **Data Validation**: Validate all data against defined schemas
- **Audit Trail**: Maintain logs of custom field configuration changes

## Integration with Custom Fields

### Custom Field Column Integration

Custom fields are automatically integrated into table schemas with the `cf_` prefix:

```typescript
// Custom field in schema
{
  "key": "cf_serial_no",
  "label": "Serial No (Custom)",
  "visible": true,
  "order": 50,
  "width": 150,
  "cell_type": "textbox",
  "filter_type": "json_text",
  "filter_config": {
    "operators": ["icontains"]
  }
}
```

### Filter Types for Custom Fields

- **json_text**: Text search in JSON custom field data
- **json_number**: Numeric filtering in JSON custom field data
- **json_select**: Single selection from custom field options
- **json_multiselect**: Multiple selection from custom field options

### Rendering Custom Field Values

The table system automatically handles custom field value rendering:

```typescript
// Array values (multi-choice fields)
if (Array.isArray(value)) {
  const labels = value.map(item => item.label || item.name || String(item));
  return labels.join(', ');
}

// Object values (single choice fields)
if (typeof value === 'object' && value !== null) {
  return value.label || value.name || String(value);
}
```

This comprehensive integration ensures that custom fields work seamlessly with the table configuration system, providing a unified experience for both static and dynamic data columns.