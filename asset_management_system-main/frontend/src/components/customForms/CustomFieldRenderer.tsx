import React from 'react';
import { Box, Typography } from '@mui/material';
import { CFFieldType, RenderType, CustomFieldRendererProps } from '../../types/customForms.types';

// Import field type components
import TextboxField from './FieldTypes/TextboxField';
import MultilineTextField from './FieldTypes/MultilineTextField';
import NumericField from './FieldTypes/NumericField';
import DecimalField from './FieldTypes/DecimalField';
import DateField from './FieldTypes/DateField';
import EmailField from './FieldTypes/EmailField';
import DropdownField from './FieldTypes/DropdownField';
import RadioField from './FieldTypes/RadioField';
import CheckboxField from './FieldTypes/CheckboxField';

const CustomFieldRenderer: React.FC<CustomFieldRendererProps> = ({
  field,
  value,
  onChange,
  error,
  disabled = false,
}) => {
  // Don't render hidden fields
  if (field.is_hidden) {
    return null;
  }

  const renderField = () => {
    switch (field.field_type) {
      case CFFieldType.TEXTBOX:
        return (
          <TextboxField
            field={field}
            value={value}
            onChange={onChange}
            error={error}
            disabled={disabled}
          />
        );

      case CFFieldType.MULTILINE_TEXT:
        return (
          <MultilineTextField
            field={field}
            value={value}
            onChange={onChange}
            error={error}
            disabled={disabled}
          />
        );

      case CFFieldType.NUMERIC:
        return (
          <NumericField
            field={field}
            value={value}
            onChange={onChange}
            error={error}
            disabled={disabled}
          />
        );

      case CFFieldType.DECIMAL:
        return (
          <DecimalField
            field={field}
            value={value}
            onChange={onChange}
            error={error}
            disabled={disabled}
          />
        );

      case CFFieldType.DATE:
        return (
          <DateField
            field={field}
            value={value}
            onChange={onChange}
            error={error}
            disabled={disabled}
          />
        );

      case CFFieldType.EMAIL:
        return (
          <EmailField
            field={field}
            value={value}
            onChange={onChange}
            error={error}
            disabled={disabled}
          />
        );

      case CFFieldType.CHOICES:
        // Render based on render_type
        if (field.render_type === RenderType.RADIO_BUTTON) {
          return (
            <RadioField
              field={field}
              value={value}
              onChange={onChange}
              error={error}
              disabled={disabled}
            />
          );
        } else {
          // Default to dropdown for single select
          return (
            <DropdownField
              field={field}
              value={value}
              onChange={onChange}
              error={error}
              disabled={disabled}
            />
          );
        }

      case CFFieldType.MULTI_CHOICES:
        // Render based on render_type
        if (field.render_type === RenderType.CHECKBOXES) {
          return (
            <CheckboxField
              field={field}
              value={value}
              onChange={onChange}
              error={error}
              disabled={disabled}
            />
          );
        } else {
          // Default to multi-select dropdown
          return (
            <DropdownField
              field={field}
              value={value}
              onChange={onChange}
              error={error}
              disabled={disabled}
            />
          );
        }

      default:
        return (
          <Box sx={{ p: 2, border: '1px dashed #ccc', borderRadius: 1 }}>
            <Typography color="error">
              Unsupported field type: {field.field_type}
            </Typography>
          </Box>
        );
    }
  };

  return (
    <Box sx={{ mb: 2 }}>
      {renderField()}
    </Box>
  );
};

export default CustomFieldRenderer;