import React from 'react';
import {
  FormControl,
  FormControlLabel,
  FormHelperText,
  FormLabel,
  Radio,
  RadioGroup,
} from '@mui/material';
import { CustomFieldRendererProps } from '../../../types/customForms.types';
import { useGetListMasterOptionsDropdownQuery } from '../../../store/api/customFormsApi';

const RadioField: React.FC<CustomFieldRendererProps> = ({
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

  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    onChange(event.target.value);
  };

  if (!listMasterId) {
    return (
      <FormControl fullWidth margin="normal" error={!!error}>
        <FormLabel>No list master configured for this field</FormLabel>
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
      <RadioGroup
        value={value || ''}
        onChange={handleChange}
        row={false}
      >
        {listOptions?.map((option) => (
          <FormControlLabel
            key={option.id}
            value={option.id}
            control={<Radio disabled={disabled} />}
            label={option.label}
          />
        ))}
      </RadioGroup>
      {(error || field.hint_text) && (
        <FormHelperText>{error || field.hint_text}</FormHelperText>
      )}
    </FormControl>
  );
};

export default RadioField;