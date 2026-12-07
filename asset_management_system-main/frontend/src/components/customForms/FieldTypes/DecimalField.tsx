import React from 'react';
import { TextField, Typography } from '@mui/material';
import { CustomFieldRendererProps } from '../../../types/customForms.types';

const DecimalField: React.FC<CustomFieldRendererProps> = ({
  field,
  value,
  onChange,
  error,
  disabled = false,
}) => {
  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const inputValue = event.target.value;
    
    // Allow empty string or valid decimal numbers
    if (inputValue === '' || /^-?\d*\.?\d*$/.test(inputValue)) {
      onChange(inputValue === '' ? null : parseFloat(inputValue));
    }
  };

  const getValidationProps = () => {
    const props: any = {
      type: 'number',
      inputProps: {},
    };
    
    if (field.validation_rules?.min_value !== undefined) {
      props.inputProps.min = field.validation_rules.min_value;
    }
    
    if (field.validation_rules?.max_value !== undefined) {
      props.inputProps.max = field.validation_rules.max_value;
    }
    
    if (field.validation_rules?.decimal_places !== undefined) {
      props.inputProps.step = Math.pow(10, -field.validation_rules.decimal_places);
    } else {
      props.inputProps.step = 0.01; // Default to 2 decimal places
    }
    
    return props;
  };

  return (
    <>
      <Typography variant="subtitle2" gutterBottom>
        {field.label} {field.is_mandatory && <span>*</span>}
      </Typography>
      <TextField
        fullWidth
        label={field.label}
        value={value ?? ''}
        onChange={handleChange}
        error={!!error}
        helperText={error || field.hint_text}
        required={field.is_mandatory}
        disabled={disabled}
        size="small"
        margin="normal"
        {...getValidationProps()}
      />
    </>
  );
};

export default DecimalField;