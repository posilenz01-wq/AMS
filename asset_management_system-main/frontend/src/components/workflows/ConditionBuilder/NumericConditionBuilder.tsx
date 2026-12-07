import {
  Box,
  Button,
  CircularProgress,
  FormControl,
  FormHelperText,
  InputLabel,
  MenuItem,
  Select,
  SelectChangeEvent,
  TextField,
  Typography
} from '@mui/material';
import React, { useState } from 'react';
import {
  FieldMetadata,
  NumericCondition,
  useGetFieldOperatorsQuery
} from '../../../store/api/workflowConditionApi';

interface NumericConditionBuilderProps {
  condition?: NumericCondition;
  fieldMetadata?: FieldMetadata;
  onSave: (condition: Partial<NumericCondition>) => void;
  onCancel: () => void;
  onUpdate?: (condition: Partial<NumericCondition>) => void;
  entityType?: string;
  eventType?: string;
}

const NumericConditionBuilder: React.FC<NumericConditionBuilderProps> = ({
  condition,
  fieldMetadata,
  onSave,
  onCancel,
  onUpdate,
  entityType,
  eventType
}) => {
  // Determine if we're editing an existing condition or creating a new one
  const isEditing = !!condition && !!onUpdate;
  const fieldName = condition?.field_name || fieldMetadata?.name || '';
  
  // State for numeric value and operator
  const [numericValue, setNumericValue] = useState<string>(
    condition?.value !== undefined ? condition.value.toString() : ''
  );
  const [operator, setOperator] = useState<string>(condition?.operator || 'equals');
  const [error, setError] = useState<string>('');
  
  // Update state when condition prop changes (for editing)
  React.useEffect(() => {
    if (condition) {
      setNumericValue(condition.value !== undefined ? condition.value.toString() : '');
      setOperator(condition.operator || 'equals');
    }
  }, [condition]);
  
  // Get operators for this field
  const { data: fieldOperators, isLoading: isLoadingOperators } = useGetFieldOperatorsQuery(
    { entity_type: entityType ?? '', event_type: eventType ?? '', fieldName },
    { skip: !fieldName || !entityType || !eventType }
  );
  
  // Available operators (fallback if API doesn't return any)
  const operators = fieldOperators || [
    { value: 'equals', display_name: 'Equals (=)' },
    { value: 'not_equals', display_name: 'Not Equals (≠)' },
    { value: 'greater_than', display_name: 'Greater Than (>)' },
    { value: 'less_than', display_name: 'Less Than (<)' },
    { value: 'greater_than_or_equal', display_name: 'Greater Than or Equal (≥)' },
    { value: 'less_than_or_equal', display_name: 'Less Than or Equal (≤)' }
  ];
  
  // Handle value change
  const handleValueChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const value = event.target.value;
    setNumericValue(value);
    
    // Validate
    if (value && isNaN(Number(value))) {
      setError('Please enter a valid number');
    } else {
      setError('');
    }
    
    // If editing, update immediately
    if (isEditing && onUpdate && !error && !isNaN(Number(value))) {
      const parsedValue = Number(value);
      const isInteger = Number.isInteger(parsedValue);
      const valueToStore = isInteger ? parseInt(value, 10) : parsedValue;
      
      onUpdate({
        value: valueToStore
      });
    }
  };
  
  // Handle operator change
  const handleOperatorChange = (event: SelectChangeEvent) => {
    const value = event.target.value;
    setOperator(value);
    
    // If editing, update immediately
    if (isEditing && onUpdate) {
      onUpdate({
        operator: value
      });
    }
  };
  
  // Handle save
  const handleSave = () => {
    if (error || !numericValue) return;
    
    // Parse the numeric value while preserving integer format
    const parsedValue = Number(numericValue);
    
    // For integers, use the original string to avoid .0 suffix
    // For decimals, use the parsed number
    const isInteger = Number.isInteger(parsedValue);
    const valueToStore = isInteger ? parseInt(numericValue, 10) : parsedValue;
    
    onSave({
      field_name: fieldName,
      operator,
      operator_name: operators?.find(op => op.value === operator)?.display_name || operator,
      value: valueToStore,
      field_value: valueToStore,
      display_value: numericValue,
      condition_type: 'number'
    });
  };
  
  return (
    <Box>
      <Typography variant="subtitle2" gutterBottom sx={{ mb: 2, color: 'text.secondary' }}>
        Configure the condition for {fieldMetadata?.label || fieldName}
      </Typography>
      
      <Box sx={{ display: 'flex', gap: 2, flexDirection: { xs: 'column', sm: 'row' } }}>
        <Box sx={{ flex: 1 }}>
          <FormControl fullWidth size="small">
            <InputLabel>Operator</InputLabel>
            <Select
              value={operator}
              onChange={handleOperatorChange}
              label="Operator"
              disabled={isLoadingOperators}
            >
              {isLoadingOperators ? (
                <MenuItem disabled>
                  <CircularProgress size={20} />
                </MenuItem>
              ) : (
                operators.map((op) => (
                  <MenuItem key={op.value} value={op.value}>
                    {op.display_name || op.label || op.value}
                  </MenuItem>
                ))
              )}
            </Select>
            <FormHelperText>
              How to compare the field value
            </FormHelperText>
          </FormControl>
        </Box>
        
        <Box sx={{ flex: 1 }}>
          <TextField
            label="Numeric Value"
            value={numericValue}
            onChange={handleValueChange}
            error={!!error}
            helperText={error || 'Enter a numeric value'}
            fullWidth
            type="number"
            size="small"
          />
        </Box>
      </Box>

      {/* Show preview of the condition being built */}
      {operator && numericValue && !error && (
        <Box sx={{ mt: 2, p: 2, bgcolor: 'grey.50', borderRadius: 1, border: '1px solid', borderColor: 'grey.200' }}>
          <Typography variant="body2" color="text.secondary">
            Preview: <strong>{fieldMetadata?.label || fieldName}</strong> {operator.toLowerCase()} <strong>{numericValue}</strong>
          </Typography>
        </Box>
      )}

      {/* Action Buttons */}
      <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 2, mt: 3, pt: 2, borderTop: '1px solid', borderColor: 'grey.200' }}>
        <Button
          variant="outlined"
          onClick={onCancel}
          disabled={isLoadingOperators}
        >
          Cancel
        </Button>
        <Button
          variant="contained"
          color="primary"
          onClick={handleSave}
          disabled={!numericValue || !!error || isLoadingOperators}
          className="button button__solid--primary"
        >
          {condition ? 'Update Condition' : 'Save Condition'}
        </Button>
      </Box>
    </Box>
  );
};

export default NumericConditionBuilder;