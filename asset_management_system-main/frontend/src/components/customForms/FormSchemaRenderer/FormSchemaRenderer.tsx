import React from 'react';
import {
  Box,
  Card,
  CardContent,
  CircularProgress,
  Divider,
  Typography,
} from '@mui/material';
import {
  CFFieldType,
  CustomFieldWithOptions,
  CustomSectionWithFields,
  FormSchemaRendererHandle,
  FormSchemaRendererProps,
} from '../../../types/customForms.types';
import { useGetEntityFormSchemaQuery } from '../../../store/api/customFormsApi';
import CustomFieldRenderer from '../CustomFieldRenderer';
import { isFieldHidden } from '../../../utils/systemFieldsUtils';

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/**
 * Check if a custom field is enabled for editing in workflow mode
 * @param fieldSlug - The field slug to check
 * @param isWorkflowEdit - Whether we're in workflow edit mode
 * @param modifiable - Array of field slugs that are modifiable in workflow
 * @returns true if the field is enabled for editing, false otherwise
 */
const isCustomFieldEnabled = (fieldSlug: string, isWorkflowEdit: boolean, modifiable: string[]): boolean => {
  if (!isWorkflowEdit) return true;
  if (!modifiable || modifiable.length === 0) return false;
  return modifiable.includes(fieldSlug);
};

/**
 * Check if a custom field should be hidden
 * @param field - The custom field definition
 * @param isWorkflowEdit - Whether we're in workflow edit mode
 * @param modifiable - Array of field slugs that are modifiable in workflow
 * @returns true if the field should be hidden, false otherwise
 */
const isCustomFieldHidden = (
  field: CustomFieldWithOptions,
  isWorkflowEdit: boolean,
  modifiable: string[],
  systemFieldsConfig: Record<string, { is_hidden: boolean; is_mandatory: boolean }>
): boolean => {
  // Always respect the schema-defined hidden state
  if (field.is_hidden) return true;
  
  // Check if this custom field corresponds to a system field that is hidden
  if (isFieldHidden(field.slug, systemFieldsConfig)) {
    return true;
  }
  
  // Don't hide fields in workflow edit mode - let them be disabled instead
  // This allows users to see the fields but not edit them if they're not modifiable
  
  return false;
};

function validateField(field: CustomFieldWithOptions, value: any): string {
  const isEmpty =
    value === null ||
    value === undefined ||
    value === '' ||
    (Array.isArray(value) && value.length === 0);

  if (field.is_mandatory && isEmpty) {
    return `${field.label} is required`;
  }

  if (isEmpty) return '';

  const rules = field.validation_rules || {};

  switch (field.field_type) {
    case CFFieldType.TEXTBOX:
    case CFFieldType.MULTILINE_TEXT: {
      const str = String(value);
      if (rules.min_length && str.length < rules.min_length)
        return `Minimum ${rules.min_length} characters required`;
      if (rules.max_length && str.length > rules.max_length)
        return `Maximum ${rules.max_length} characters allowed`;
      if (rules.regex && !new RegExp(rules.regex).test(str))
        return rules.regex_message || 'Invalid format';
      break;
    }
    case CFFieldType.EMAIL: {
      if (!EMAIL_REGEX.test(String(value))) return 'Invalid email address';
      break;
    }
    case CFFieldType.NUMERIC:
    case CFFieldType.DECIMAL: {
      const num = Number(value);
      if (isNaN(num)) return 'Must be a valid number';
      if (rules.min_value !== undefined && num < rules.min_value)
        return `Minimum value is ${rules.min_value}`;
      if (rules.max_value !== undefined && num > rules.max_value)
        return `Maximum value is ${rules.max_value}`;
      if (rules.allow_negative === false && num < 0)
        return 'Negative values are not allowed';
      break;
    }
    case CFFieldType.DATE: {
      if (rules.min_date && value < rules.min_date)
        return `Date must be on or after ${rules.min_date}`;
      if (rules.max_date && value > rules.max_date)
        return `Date must be on or before ${rules.max_date}`;
      break;
    }
  }

  return '';
}

const FormSchemaRenderer = React.forwardRef<
  FormSchemaRendererHandle,
  FormSchemaRendererProps
>(
  (
    {
      contentTypeId,
      formData,
      onChange,
      errors = {},
      onErrorsChange,
      disabled = false,
      onSystemFieldsLoaded,
      isWorkflowEdit = false,
      modifiable = [],
    },
    ref
  ) => {
    const { data: schema, isLoading, error } =
      useGetEntityFormSchemaQuery(contentTypeId, {
        refetchOnMountOrArgChange: true,
      });

    const [systemConfig, setSystemConfig] = React.useState<
      Record<string, { is_hidden: boolean; is_mandatory: boolean }>
    >({});

    React.useEffect(() => {
      if (schema?.system_sections) {
        const config: Record<
          string,
          { is_hidden: boolean; is_mandatory: boolean }
        > = {};

        schema.system_sections.forEach((section) => {
          section.fields.forEach((field) => {
            config[field.slug] = { is_hidden: field.is_hidden, is_mandatory: field.is_mandatory };
          });
        });
        setSystemConfig(config);
        onSystemFieldsLoaded?.(config);
      }
    }, [schema, onSystemFieldsLoaded]);

    React.useImperativeHandle(ref, () => ({
      validate(): boolean {
        if (!schema?.custom_sections) return true;

        const newErrors: Record<string, string> = {};
        schema.custom_sections.forEach((section) => {
          section.fields.forEach((field) => {
            // Skip validation for hidden fields and disabled fields in workflow edit mode
            if (isCustomFieldHidden(field, isWorkflowEdit, modifiable, systemConfig)) return;
            
            // Skip validation for disabled fields in workflow edit mode
            if (isWorkflowEdit && !isCustomFieldEnabled(field.slug, isWorkflowEdit, modifiable)) return;
            
            const msg = validateField(field, formData[field.slug]);
            if (msg) newErrors[field.slug] = msg;
          });
        });

        onErrorsChange?.(newErrors);
        return Object.keys(newErrors).length === 0;
      },
    }));

    const handleFieldChange = (fieldSlug: string, value: any) => {
      onChange({ ...formData, [fieldSlug]: value });
      // Clear error for this field on change
      if (errors[fieldSlug]) {
        const updated = { ...errors };
        delete updated[fieldSlug];
        onErrorsChange?.(updated);
      }
    };

    if (isLoading) {
      return (
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
          <Typography sx={{ ml: 2 }}>
            Loading form schema...
          </Typography>
        </Box>
      );
    }

    if (error) {
      return (
        <Box sx={{ p: 2 }}>
          <Typography color="error">
            Error loading form schema: {error.toString()}
          </Typography>
        </Box>
      );
    }

    if (!schema) return null;

    const customSections = schema.custom_sections
      ? [...schema.custom_sections].sort((a, b) => a.order - b.order)
      : [];

    if (customSections.length === 0) return null;

    return (
      <Box sx={{ mt: 2 }}>
        {customSections.map((section, index) => (
          <React.Fragment key={`custom-${section.name}-${index}`}>
            {index > 0 && <Divider sx={{ my: 3 }} />}
            <CustomSectionRenderer
              section={section}
              formData={formData}
              onFieldChange={handleFieldChange}
              errors={errors}
              disabled={disabled}
              isWorkflowEdit={isWorkflowEdit}
              modifiable={modifiable}
              systemFieldsConfig={systemConfig}
            />
          </React.Fragment>
        ))}
      </Box>
    );
  }
);

FormSchemaRenderer.displayName = 'FormSchemaRenderer';

interface CustomSectionRendererProps {
  section: CustomSectionWithFields;
  formData: Record<string, any>;
  onFieldChange: (fieldSlug: string, value: any) => void;
  errors: Record<string, string>;
  disabled: boolean;
  isWorkflowEdit: boolean;
  modifiable: string[];
  systemFieldsConfig: Record<string, { is_hidden: boolean; is_mandatory: boolean }>;
}

const CustomSectionRenderer: React.FC<CustomSectionRendererProps> = ({
  section,
  formData,
  onFieldChange,
  errors,
  disabled,
  isWorkflowEdit,
  modifiable,
  systemFieldsConfig,
}) => {
  // Filter fields based on schema visibility, workflow configuration, and system field visibility
  const visibleFields = section.fields.filter((field) =>
    !isCustomFieldHidden(field, isWorkflowEdit, modifiable, systemFieldsConfig)
  );

  if (visibleFields.length === 0) return null;

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Typography variant="h5" gutterBottom>
          {section.name}
        </Typography>
        <Box sx={{ mt: 2 }}>
          {visibleFields
            .sort((a, b) => a.order - b.order)
            .map((field) => (
              <CustomFieldRenderer
                key={field.id}
                field={field}
                value={formData[field.slug]}
                onChange={(value) => onFieldChange(field.slug, value)}
                error={errors[field.slug]}
                disabled={disabled || !isCustomFieldEnabled(field.slug, isWorkflowEdit, modifiable)}
              />
            ))}
        </Box>
      </CardContent>
    </Card>
  );
};

export default FormSchemaRenderer;