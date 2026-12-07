import React from 'react';
import {
  FormControl,
  FormControlLabel,
  FormHelperText,
  Switch,
  Typography,
} from '@mui/material';
import { CustomFieldRendererProps } from '../../../types/customForms.types';

const ToggleField: React.FC<CustomFieldRendererProps> = ({
  field,
  value,
  onChange,
  error,
  disabled = false,
}) => {
  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    onChange(event.target.checked);
  };

  return (
    <FormControl fullWidth margin="normal" error={!!error}>
      <FormControlLabel
        control={
          <Switch
            checked={Boolean(value)}
            onChange={handleChange}
            disabled={disabled}
          />
        }
        label={
          <Typography variant="body1">
            {field.label}
            {field.is_mandatory && ' *'}
          </Typography>
        }
      />
      {(error || field.hint_text) && (
        <FormHelperText>{error || field.hint_text}</FormHelperText>
      )}
    </FormControl>
  );
};

export default ToggleField;