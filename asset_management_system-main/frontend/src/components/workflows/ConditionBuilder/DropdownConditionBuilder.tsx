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
  DropdownCondition,
  FieldMetadata,
  useGetDropdownValuesQuery,
  useGetFieldOperatorsQuery
} from '../../../store/api/workflowConditionApi';

interface DropdownConditionBuilderProps {
  condition?: DropdownCondition;
  fieldMetadata?: FieldMetadata;
  onSave: (condition: Partial<DropdownCondition>) => void;
  onCancel: () => void;
  onUpdate?: (condition: Partial<DropdownCondition>) => void;
  entityType?: string;
  eventType?: string;
}

/** Operators that require a list of values. */
const LIST_OPERATORS = ['in', 'not_in'];

const DropdownConditionBuilder: React.FC<DropdownConditionBuilderProps> = ({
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

  // Determine initial values from existing condition
  const initialIsMulti = LIST_OPERATORS.includes(condition?.operator || '');
  const initialMultiValue: string[] = initialIsMulti && Array.isArray(condition?.field_value)
    ? (condition!.field_value as string[])
    : [];
  const initialSingleValue: string = !initialIsMulti
    ? (condition?.value?.toString() || '')
    : '';

  const [selectedOperator, setSelectedOperator] = useState<string>(condition?.operator || 'equals');
  const [selectedOperatorName, setSelectedOperatorName] = useState<string>(condition?.operator_name || 'Equals');

  // Single-select state (equals / not_equals)
  const [selectedValue, setSelectedValue] = useState<string>(initialSingleValue);
  const [selectedValueName, setSelectedValueName] = useState<string>(
    !initialIsMulti ? (condition?.display_value as string || '') : ''
  );

  // Multi-select state (in / not_in)
  const [selectedValues, setSelectedValues] = useState<string[]>(initialMultiValue);

  const isMultiOperator = LIST_OPERATORS.includes(selectedOperator);

  React.useEffect(() => {
    if (condition) {
      const isMulti = LIST_OPERATORS.includes(condition.operator || '');
      setSelectedOperator(condition.operator || 'equals');
      setSelectedOperatorName(condition.operator_name || 'Equals');
      if (isMulti) {
        setSelectedValues(Array.isArray(condition.field_value) ? (condition.field_value as string[]) : []);
        setSelectedValue('');
        setSelectedValueName('');
      } else {
        setSelectedValue(condition.value?.toString() || '');
        setSelectedValueName(condition.display_value as string || '');
        setSelectedValues([]);
      }
    }
  }, [condition]);

  const getDropdownFieldName = () => fieldMetadata?.name || '';
  const dropdownFieldName = getDropdownFieldName();

  const { data: dropdownFields, isLoading: isLoadingValues, isFetching, isError, error } = useGetDropdownValuesQuery(
    { entity_type: entityType ?? '', fieldName: dropdownFieldName },
    { skip: !entityType || !dropdownFieldName, refetchOnMountOrArgChange: true }
  );

  const dropdownValues = isFetching || isError || !dropdownFields ? [] : dropdownFields;

  const { data: operators, isLoading: isLoadingOperators } = useGetFieldOperatorsQuery(
    { entity_type: entityType ?? '', event_type: eventType ?? '', fieldName: fieldMetadata?.name || '' },
    { skip: !fieldMetadata?.name || !entityType || !eventType, refetchOnMountOrArgChange: true }
  );

  const isLoading = isLoadingValues || isLoadingOperators;

  // ------- Handlers -------

  const handleOperatorChange = (event: SelectChangeEvent) => {
    const newOperator = event.target.value as string;
    const wasMulti = LIST_OPERATORS.includes(selectedOperator);
    const willBeMulti = LIST_OPERATORS.includes(newOperator);

    const selectedOp = operators?.find(op => op.value === newOperator);
    const operatorName = selectedOp ? selectedOp.label : newOperator;

    setSelectedOperator(newOperator);
    setSelectedOperatorName(operatorName || newOperator);

    // Clear value on family switch
    if (wasMulti !== willBeMulti) {
      setSelectedValue('');
      setSelectedValueName('');
      setSelectedValues([]);
    }

    if (isEditing && onUpdate) {
      onUpdate({ operator: newOperator, operator_name: operatorName });
    }
  };

  const handleSingleValueChange = (event: SelectChangeEvent) => {
    const value = event.target.value as string;
    setSelectedValue(value);
    const option = dropdownValues.find(o => o.id === value);
    const displayName = option ? option.name : value;
    setSelectedValueName(displayName);

    if (isEditing && onUpdate) {
      onUpdate({ value, display_value: displayName });
    }
  };

  const handleMultiValueChange = (event: SelectChangeEvent<string[]>) => {
    const value = event.target.value as string[];
    setSelectedValues(value);

    if (isEditing && onUpdate) {
      onUpdate({ field_value: value } as Partial<DropdownCondition>);
    }
  };

  const handleSave = () => {
    if (!selectedOperator) return;

    if (isMultiOperator) {
      if (selectedValues.length === 0) return;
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
        condition_type: 'dropdown'
      });
    } else {
      if (!selectedValue) return;
      onSave({
        field_name: fieldName,
        operator: selectedOperator,
        operator_name: selectedOperatorName,
        value: selectedValue,
        field_value: selectedValue,
        display_value: selectedValueName,
        condition_type: 'dropdown'
      });
    }
  };

  const isSaveDisabled = !selectedOperator || isLoading ||
    (isMultiOperator ? selectedValues.length === 0 : !selectedValue);

  // Build preview text
  const previewText = (() => {
    const fieldLabel = fieldMetadata?.label || fieldName;
    if (!selectedOperator) return null;
    if (isMultiOperator) {
      if (selectedValues.length === 0) return null;
      const names = selectedValues.map(id => dropdownValues.find(o => o.id === id)?.name || id).join(', ');
      return <><strong>{fieldLabel}</strong> {selectedOperatorName.toLowerCase()} [<strong>{names}</strong>]</>;
    }
    if (!selectedValue) return null;
    return <><strong>{fieldLabel}</strong> {selectedOperatorName.toLowerCase()} "<strong>{selectedValueName}</strong>"</>;
  })();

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
                  { value: 'equals', label: 'Equals' },
                  { value: 'not_equals', label: 'Not Equals' },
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

        {/* Value selector — single or multi depending on operator */}
        <Box sx={{ flex: 1 }}>
          {isMultiOperator ? (
            <FormControl fullWidth size="small">
              <InputLabel>Values</InputLabel>
              <Select
                multiple
                value={selectedValues}
                onChange={handleMultiValueChange}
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
                    {error ? 'Error fetching dropdown values' : 'No values available'}
                  </MenuItem>
                )}
              </Select>
              <FormHelperText>Select one or more values</FormHelperText>
            </FormControl>
          ) : (
            <FormControl fullWidth size="small">
              <InputLabel>Value</InputLabel>
              <Select
                value={selectedValue}
                onChange={handleSingleValueChange}
                label="Value"
                disabled={isLoadingValues}
              >
                <MenuItem value=""><em>Select a value</em></MenuItem>
                {isLoadingValues ? (
                  <MenuItem disabled><CircularProgress size={20} /></MenuItem>
                ) : dropdownValues.length > 0 ? (
                  dropdownValues.map((option) => (
                    <MenuItem key={option.id} value={option.id}>{option.name}</MenuItem>
                  ))
                ) : (
                  <MenuItem disabled>
                    {error ? 'Error fetching dropdown values' : 'No values available'}
                  </MenuItem>
                )}
              </Select>
              <FormHelperText>The value to compare against</FormHelperText>
            </FormControl>
          )}
        </Box>
      </Box>

      {/* Preview */}
      {previewText && (
        <Box sx={{ mt: 2, p: 2, bgcolor: 'grey.50', borderRadius: 1, border: '1px solid', borderColor: 'grey.200' }}>
          <Typography variant="body2" color="text.secondary">
            Preview: {previewText}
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
          disabled={isSaveDisabled}
          className="button button__solid--primary"
        >
          {condition ? 'Update Condition' : 'Save Condition'}
        </Button>
      </Box>
    </Box>
  );
};

export default DropdownConditionBuilder;
