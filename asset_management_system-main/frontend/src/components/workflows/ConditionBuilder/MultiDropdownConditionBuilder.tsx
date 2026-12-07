import {
  Box,
  Button,
  Checkbox,
  CircularProgress,
  FormControl,
  FormHelperText,
  InputLabel,
  ListItemText,
  MenuItem,
  OutlinedInput,
  Select,
  SelectChangeEvent,
  Typography
} from '@mui/material';
import React, { useState } from 'react';
import {
  FieldMetadata,
  MultiDropdownCondition,
  useGetDropdownValuesQuery,
  useGetFieldOperatorsQuery
} from '../../../store/api/workflowConditionApi';

interface MultiDropdownConditionBuilderProps {
  condition?: MultiDropdownCondition;
  fieldMetadata?: FieldMetadata;
  onSave: (condition: Partial<MultiDropdownCondition>) => void;
  onCancel: () => void;
  onUpdate?: (condition: Partial<MultiDropdownCondition>) => void;
  entityType?: string;
  eventType?: string;
}

const MultiDropdownConditionBuilder: React.FC<MultiDropdownConditionBuilderProps> = ({
  condition,
  fieldMetadata,
  onSave,
  onCancel,
  onUpdate,
  entityType,
  eventType
}) => {
  const isEditing = !!condition && !!onUpdate;
  const fieldName = condition?.field_name || fieldMetadata?.name || '';

  const initialValues: string[] = Array.isArray(condition?.field_value)
    ? (condition!.field_value as string[])
    : [];

  const [selectedOperator, setSelectedOperator] = useState<string>(condition?.operator || 'in');
  const [selectedOperatorName, setSelectedOperatorName] = useState<string>(condition?.operator_name || 'In');
  const [selectedValues, setSelectedValues] = useState<string[]>(initialValues);

  React.useEffect(() => {
    if (condition) {
      setSelectedOperator(condition.operator || 'in');
      setSelectedOperatorName(condition.operator_name || 'In');
      setSelectedValues(Array.isArray(condition.field_value) ? (condition.field_value as string[]) : []);
    }
  }, [condition]);

  const { data: dropdownFields, isLoading: isLoadingValues, isFetching, isError, error } = useGetDropdownValuesQuery(
    { entity_type: entityType ?? '', fieldName: fieldMetadata?.name || '' },
    { skip: !entityType || !fieldMetadata?.name, refetchOnMountOrArgChange: true }
  );

  const dropdownValues = isFetching || isError || !dropdownFields ? [] : dropdownFields;

  const { data: operators, isLoading: isLoadingOperators } = useGetFieldOperatorsQuery(
    { entity_type: entityType ?? '', event_type: eventType ?? '', fieldName: fieldMetadata?.name || '' },
    { skip: !fieldMetadata?.name || !entityType || !eventType, refetchOnMountOrArgChange: true }
  );

  const isLoading = isLoadingValues || isLoadingOperators;

  const handleOperatorChange = (event: SelectChangeEvent) => {
    const newOperator = event.target.value as string;
    const selectedOp = operators?.find(op => op.value === newOperator);
    const operatorName = selectedOp ? selectedOp.label : newOperator;
    setSelectedOperator(newOperator);
    setSelectedOperatorName(operatorName || newOperator);

    if (isEditing && onUpdate) {
      onUpdate({ operator: newOperator, operator_name: operatorName });
    }
  };

  const handleValuesChange = (event: SelectChangeEvent<string[]>) => {
    const value = event.target.value as string[];
    setSelectedValues(value);

    if (isEditing && onUpdate) {
      onUpdate({ field_value: value });
    }
  };

  const handleSave = () => {
    if (!selectedOperator || selectedValues.length === 0) return;
    const displayNames = selectedValues
      .map(id => dropdownValues.find(o => o.id === id)?.name || id)
      .join(', ');
    onSave({
      field_name: fieldName,
      operator: selectedOperator,
      operator_name: selectedOperatorName,
      value: JSON.stringify(selectedValues),
      field_value: selectedValues,
      display_value: displayNames,
      condition_type: 'multi_dropdown'
    });
  };

  const previewNames = selectedValues.length > 0
    ? selectedValues.map(id => dropdownValues.find(o => o.id === id)?.name || id).join(', ')
    : null;

  return (
    <Box>
      <Typography variant="subtitle2" gutterBottom sx={{ mb: 2, color: 'text.secondary' }}>
        Configure the condition for {fieldMetadata?.label || fieldName}
      </Typography>

      <Box sx={{ display: 'flex', gap: 2, flexDirection: { xs: 'column', sm: 'row' } }}>
        {/* Operator selector */}
        <Box sx={{ flex: 1 }}>
          <FormControl fullWidth size="small">
            <InputLabel>Operator</InputLabel>
            <Select
              value={selectedOperator}
              onChange={handleOperatorChange}
              label="Operator"
              disabled={isLoadingOperators}
            >
              {isLoadingOperators ? (
                <MenuItem disabled><CircularProgress size={20} /></MenuItem>
              ) : operators && operators.length > 0 ? (
                operators.map((op) => (
                  <MenuItem key={op.value} value={op.value}>{op.label}</MenuItem>
                ))
              ) : (
                [
                  { value: 'in', label: 'In' },
                  { value: 'not_in', label: 'Not In' }
                ].map((op) => (
                  <MenuItem key={op.value} value={op.value}>{op.label}</MenuItem>
                ))
              )}
            </Select>
            <FormHelperText>How to compare the field value</FormHelperText>
          </FormControl>
        </Box>

        {/* Multi-select value picker */}
        <Box sx={{ flex: 1 }}>
          <FormControl fullWidth size="small">
            <InputLabel>Values</InputLabel>
            <Select
              multiple
              value={selectedValues}
              onChange={handleValuesChange}
              input={<OutlinedInput label="Values" />}
              renderValue={(selected) =>
                (selected as string[])
                  .map(id => dropdownValues.find(o => o.id === id)?.name || id)
                  .join(', ')
              }
              disabled={isLoadingValues}
            >
              {isLoadingValues ? (
                <MenuItem disabled><CircularProgress size={20} /></MenuItem>
              ) : dropdownValues.length > 0 ? (
                dropdownValues.map((option) => (
                  <MenuItem key={option.id} value={option.id}>
                    <Checkbox checked={selectedValues.includes(option.id)} />
                    <ListItemText primary={option.name} />
                  </MenuItem>
                ))
              ) : (
                <MenuItem disabled>
                  {error ? 'Error fetching values' : 'No values available'}
                </MenuItem>
              )}
            </Select>
            <FormHelperText>Select one or more values</FormHelperText>
          </FormControl>
        </Box>
      </Box>

      {/* Preview */}
      {previewNames && (
        <Box sx={{ mt: 2, p: 2, bgcolor: 'grey.50', borderRadius: 1, border: '1px solid', borderColor: 'grey.200' }}>
          <Typography variant="body2" color="text.secondary">
            Preview: <strong>{fieldMetadata?.label || fieldName}</strong>{' '}
            {selectedOperatorName.toLowerCase()} [<strong>{previewNames}</strong>]
          </Typography>
        </Box>
      )}

      {/* Action Buttons */}
      <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 2, mt: 3, pt: 2, borderTop: '1px solid', borderColor: 'grey.200' }}>
        <Button variant="outlined" onClick={onCancel} disabled={isLoading}>
          Cancel
        </Button>
        <Button
          variant="contained"
          color="primary"
          onClick={handleSave}
          disabled={!selectedOperator || selectedValues.length === 0 || isLoading}
          className="button button__solid--primary"
        >
          {condition ? 'Update Condition' : 'Save Condition'}
        </Button>
      </Box>
    </Box>
  );
};

export default MultiDropdownConditionBuilder;
