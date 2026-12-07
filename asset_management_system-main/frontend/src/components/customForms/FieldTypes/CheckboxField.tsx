import React from 'react';
import {
  Checkbox,
  FormControl,
  FormControlLabel,
  FormGroup,
  FormHelperText,
  FormLabel,
  Typography,
} from '@mui/material';
import { CustomFieldRendererProps } from '../../../types/customForms.types';
import { useGetListMasterOptionsDropdownQuery } from '../../../store/api/customFormsApi';

const CheckboxField: React.FC<CustomFieldRendererProps> = ({
  field,
  value,
  onChange,
  error,
  disabled = false,
}) => {
  // Type guard to check if field has list_master_id (CustomFieldWithOptions)
  const hasListMasterId = 'list_master_id' in field;
  const hasListMaster = 'list_master' in field;
  
  const listMasterId = hasListMasterId ? field.list_master_id : (hasListMaster ? field.list_master : null);
  
  const { data: listOptions, isLoading } = useGetListMasterOptionsDropdownQuery(listMasterId || '', {
    skip: !listMasterId,
  });

  const selectedValues = Array.isArray(value) ? value : [];

  const handleChange = (optionId: string, checked: boolean) => {
    let newValues: string[];
    
    if (checked) {
      newValues = [...selectedValues, optionId];
    } else {
      newValues = selectedValues.filter(id => id !== optionId);
    }
    
    onChange(newValues);
  };

  if (!listMasterId) {
    return (
      <FormControl fullWidth margin="normal" error={!!error}>
        <Typography color="error">No list master configured for this field</Typography>
        {error && <FormHelperText>{error}</FormHelperText>}
      </FormControl>
    );
  }

  if (isLoading) {
    return (
      <FormControl fullWidth margin="normal">
        <FormLabel>{field.label}</FormLabel>
        <FormHelperText>Loading options...</FormHelperText>
      </FormControl>
    );
  }

  return (
    <FormControl fullWidth margin="normal" error={!!error}>
      <FormLabel required={field.is_mandatory}>
        {field.label}
      </FormLabel>
      <FormGroup>
        {listOptions?.map((option) => (
          <FormControlLabel
            key={option.id}
            control={
              <Checkbox
                checked={selectedValues.includes(option.id)}
                onChange={(event) => handleChange(option.id, event.target.checked)}
                disabled={disabled}
              />
            }
            label={option.label}
          />
        ))}
      </FormGroup>
      {(error || field.hint_text) && (
        <FormHelperText>{error || field.hint_text}</FormHelperText>
      )}
    </FormControl>
  );
};

export default CheckboxField;