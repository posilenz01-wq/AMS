import React from 'react';
import { TextField, Typography } from '@mui/material';
import { CustomFieldRendererProps } from '../../../types/customForms.types';

const NumericField: React.FC<CustomFieldRendererProps> = ({
  field,
  value,
  onChange,
  error,
  disabled = false,
}) => {
  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const inputValue = event.target.value;
    
    // Allow empty string or valid numbers
    if (inputValue === '' || /^-?\d+$/.test(inputValue)) {
      onChange(inputValue === '' ? null : parseInt(inputValue, 10));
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
    
    if (field.validation_rules?.allow_negative === false) {
      props.inputProps.min = Math.max(props.inputProps.min || 0, 0);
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

export default NumericField;