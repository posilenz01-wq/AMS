import React from 'react';
import { TextField, Typography } from '@mui/material';
import { CustomFieldRendererProps } from '../../../types/customForms.types';

const EmailField: React.FC<CustomFieldRendererProps> = ({
  field,
  value,
  onChange,
  error,
  disabled = false,
}) => {
  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    onChange(event.target.value);
  };

  const getValidationProps = () => {
    const props: any = {
      type: 'email',
    };
    
    if (field.validation_rules?.min_length) {
      props.inputProps = { ...props.inputProps, minLength: field.validation_rules.min_length };
    }
    
    if (field.validation_rules?.max_length) {
      props.inputProps = { ...props.inputProps, maxLength: field.validation_rules.max_length };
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
        value={value || ''}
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

export default EmailField;