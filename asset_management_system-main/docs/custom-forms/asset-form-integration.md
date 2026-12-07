# Custom Form Integration with Asset Form

This document explains how the Custom Forms module integrates with the existing Asset create/edit form, covering the frontend rendering pipeline, data flow, and validation.

---

## Overview

The Asset form (`/assets/create` and `/assets/:id/edit`) dynamically renders additional custom sections and fields defined by the tenant's Custom Forms configuration. This is achieved through the `FormSchemaRenderer` component, which fetches the form schema for the Asset entity and renders all configured custom sections below the standard asset fields.

The integration is non-invasive — the core asset form fields are unchanged. Custom sections appear as additional cards after the system fields.

---

## Architecture

```
AssetCreate / AssetUpdate (page)
  └── FormSchemaRenderer (contentTypeId = Asset content type ID)
        ├── useGetEntityFormSchemaQuery → GET /api/v1/custom-forms/entity-form-schema/{contentTypeId}/
        ├── system_sections → onSystemFieldsLoaded callback (controls system field visibility)
        └── custom_sections → CustomSectionRenderer (one card per section)
              └── CustomFieldRenderer (one input per visible field)
```

---

## Form Schema API

The integration relies on a single endpoint that returns the complete form schema for an entity:

```
GET /api/v1/custom-forms/entity-form-schema/{contentTypeId}/
```

**Response structure:**
```json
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
      "id": "section-uuid",
      "name": "Acquisition Details",
      "order": 0,
      "fields": [
        {
          "id": "field-uuid",
          "slug": "purchase_order",
          "label": "Purchase Order Number",
          "field_type": "textbox",
          "is_hidden": false,
          "is_mandatory": true,
          "order": 0,
          "validation_rules": { "max_length": 50 },
          "list_options": []
        }
      ]
    }
  ]
}
```

---

## FormSchemaRenderer Component

**Location:** `frontend/src/components/customForms/FormSchemaRenderer/FormSchemaRenderer.tsx`

**Props:**

| Prop | Type | Description |
|------|------|-------------|
| `contentTypeId` | `string` | The content type ID for the entity (e.g., Asset's content type ID) |
| `formData` | `Record<string, any>` | Current custom field values, keyed by field slug |
| `onChange` | `(data) => void` | Called when any custom field value changes |
| `errors` | `Record<string, string>` | Validation error messages keyed by field slug |
| `onErrorsChange` | `(errors) => void` | Called when errors are updated |
| `disabled` | `boolean` | Disables all fields (e.g., in view mode) |
| `onSystemFieldsLoaded` | `(config) => void` | Callback with system field visibility config |

**Ref handle:**

The component exposes a `validate()` method via `React.forwardRef`:

```typescript
const schemaRef = useRef<FormSchemaRendererHandle>(null);
const isValid = schemaRef.current?.validate(); // returns true if no errors
```

### Usage in Asset Form

```tsx
import FormSchemaRenderer, { FormSchemaRendererHandle } from '../../components/customForms/FormSchemaRenderer/FormSchemaRenderer';

const AssetCreate: React.FC = () => {
  const schemaRef = useRef<FormSchemaRendererHandle>(null);
  const [customFieldData, setCustomFieldData] = useState<Record<string, any>>({});
  const [customFieldErrors, setCustomFieldErrors] = useState<Record<string, string>>({});
  const [systemFieldsConfig, setSystemFieldsConfig] = useState<Record<string, { is_hidden: boolean; is_mandatory: boolean }>>({});

  const handleSubmit = async () => {
    // Validate custom fields before submitting
    const customFieldsValid = schemaRef.current?.validate() ?? true;
    if (!customFieldsValid) return;

    await createAsset({
      name: formData.name,
      // ... other asset fields
      custom_fields: customFieldData,
    });
  };

  return (
    <form onSubmit={handleSubmit}>
      {/* Standard asset fields */}
      {!systemFieldsConfig['asset_name']?.is_hidden && (
        <TextField label="Asset Name" required={systemFieldsConfig['asset_name']?.is_mandatory} />
      )}

      {/* Custom sections rendered dynamically */}
      <FormSchemaRenderer
        ref={schemaRef}
        contentTypeId={assetContentTypeId}
        formData={customFieldData}
        onChange={setCustomFieldData}
        errors={customFieldErrors}
        onErrorsChange={setCustomFieldErrors}
        onSystemFieldsLoaded={setSystemFieldsConfig}
      />
    </form>
  );
};
```

---

## Data Flow

### Reading (View/Edit)

When loading an existing asset, the `custom_fields` JSON from the API response is passed directly as `formData` to `FormSchemaRenderer`. The field values are keyed by **field slug** (not UUID) in the renderer, but stored by **field UUID** in the database.

```
Asset API response:
{
  "custom_fields": {
    "field-uuid-1": "PO-2024-001",
    "field-uuid-2": "excellent-option-uuid"
  }
}
```

The `FormSchemaRenderer` maps UUID keys to slug keys for display, using the schema returned by `getEntityFormSchema`.

### Writing (Create/Update)

On form submission, `customFieldData` (keyed by slug) must be transformed back to UUID keys before sending to the Asset API:

```typescript
// customFieldData from FormSchemaRenderer is keyed by slug
// The asset API expects custom_fields keyed by field UUID
const payload = {
  name: formData.name,
  custom_fields: customFieldData, // FormSchemaRenderer handles slug→UUID mapping internally
};
```

> The `FormSchemaRenderer` uses field slugs as keys in `formData` for the UI, but the backend stores and expects values keyed by field UUID. Ensure the serializer or a transformation step maps slugs to UUIDs before the API call.

---

## Validation

### Client-Side Validation

`FormSchemaRenderer` performs client-side validation when `validate()` is called on the ref. It checks:

- **Required fields:** Empty values on mandatory fields produce an error.
- **Text length:** `min_length` / `max_length` from `validation_rules`.
- **Email format:** Validates against `/^[^\s@]+@[^\s@]+\.[^\s@]+$/`.
- **Numeric range:** `min_value` / `max_value` from `validation_rules`.
- **Date range:** `min_date` / `max_date` from `validation_rules`.

Errors are stored per field slug and displayed inline below each field.

### Server-Side Validation

The Asset serializer validates `custom_fields` on the backend:

- Mandatory fields must have a value.
- Values must conform to the field type and validation rules.
- Choice field values must be valid UUIDs from the linked List Master.

**Error response example:**
```json
{
  "custom_fields": {
    "purchase_order": ["This field is required."],
    "condition_rating": ["Invalid choice: 'unknown-uuid'."]
  }
}
```

---

## System Field Visibility Integration

The `onSystemFieldsLoaded` callback receives a map of system field slugs to their visibility/mandatory config:

```typescript
{
  "asset_name": { "is_hidden": false, "is_mandatory": true },
  "tag_id": { "is_hidden": false, "is_mandatory": false },
  "serial_number": { "is_hidden": true, "is_mandatory": false }
}
```

The asset form uses this to conditionally render system fields:

```tsx
{!systemFieldsConfig['serial_number']?.is_hidden && (
  <TextField
    label="Serial Number"
    required={systemFieldsConfig['serial_number']?.is_mandatory}
  />
)}
```

This ensures the form respects the tenant's System Fields Settings configuration without any hardcoded visibility logic.

---

## Supported Entities

The same integration pattern applies to all entities that use `CustomFieldModelMixin`:

| Entity | Content Type | Form Route |
|--------|-------------|------------|
| Asset | `assets.asset` | `/assets/create`, `/assets/:id/edit` |
| Asset Transfer | `assets.assettransferrequest` | `/asset-transfer/new` |
| Asset Disposal | `assets.assetdisposalrequest` | `/asset-disposal/new` |
| Asset Audit | `audits.auditrequest` | `/audit/requests/create` |

To integrate `FormSchemaRenderer` into any of these forms, pass the correct `contentTypeId` for that entity.

---

## RTK Query Hook

```typescript
import { useGetEntityFormSchemaQuery } from '../store/api/customFormsApi';

const { data: schema, isLoading } = useGetEntityFormSchemaQuery(contentTypeId, {
  refetchOnMountOrArgChange: true,
});
```

The hook is cached by `contentTypeId` and tagged as `FormSchema` for cache invalidation when sections or fields are modified.

---

## Troubleshooting

**Custom sections not appearing on the asset form:**
- Verify the entity has sections configured in Custom Forms Menu.
- Check that the `contentTypeId` passed to `FormSchemaRenderer` matches the Asset's content type ID from `/api/v1/custom-forms/entity-content-types/`.
- Ensure sections have at least one visible (non-hidden) field.

**Validation not triggering:**
- Confirm `schemaRef.current?.validate()` is called before form submission.
- Check that `onErrorsChange` is wired to update the `errors` state passed back to `FormSchemaRenderer`.

**Custom field values not saving:**
- Verify `custom_fields` is included in the asset create/update API payload.
- Check that the backend serializer includes `custom_fields` as a writable field.
