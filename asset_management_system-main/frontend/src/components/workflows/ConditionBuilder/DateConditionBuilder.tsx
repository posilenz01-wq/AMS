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
  Typography
} from '@mui/material';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import React, { useState } from 'react';
import {
  DateCondition,
  FieldMetadata,
  useGetFieldOperatorsQuery
} from '../../../store/api/workflowConditionApi';

interface DateConditionBuilderProps {
  condition?: DateCondition;
  fieldMetadata?: FieldMetadata;
  onSave: (condition: Partial<DateCondition>) => void;
  onCancel: () => void;
  onUpdate?: (condition: Partial<DateCondition>) => void;
  entityType?: string;
  eventType?: string;
}

const DateConditionBuilder: React.FC<DateConditionBuilderProps> = ({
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
  
  // State for date value and operator
  const [dateValue, setDateValue] = useState<Date | null>(
    condition?.value ? new Date(condition.value) : null
  );
  const [selectedOperator, setSelectedOperator] = useState<string>(condition?.operator || 'equals');
  const [error, setError] = useState<string>('');
  
  // Update state when condition prop changes (for editing)
  React.useEffect(() => {
    if (condition) {
      setDateValue(condition.value ? new Date(condition.value) : null);
      setSelectedOperator(condition.operator || 'equals');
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
    { value: 'greater_than', display_name: 'After (>)' },
    { value: 'less_than', display_name: 'Before (<)' },
    { value: 'greater_than_or_equal', display_name: 'On or After (≥)' },
    { value: 'less_than_or_equal', display_name: 'On or Before (≤)' }
  ];
  
  const formatDateToLocalString = (date: Date): string => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };

  // Handle date change
  const handleDateChange = (date: Date | null) => {
    const isValidDate = date && !isNaN(date.getTime());

    if (isValidDate) {
      setDateValue(date);
      setError('');

      if (isEditing && onUpdate) {
        onUpdate({
          value: formatDateToLocalString(date),
        });
      }
    } else {
      setDateValue(null);
      setError('Please select a date');

      if (isEditing && onUpdate) {
        onUpdate({
          value: '',
        });
      }
    }
  };
  
  // Handle operator change
  const handleOperatorChange = (event: SelectChangeEvent) => {
    const value = event.target.value as string;
    setSelectedOperator(value);
    
    // If editing, update immediately
    if (isEditing && onUpdate) {
      onUpdate({
        operator: value
      });
    }
  };
  
  // Handle save
  const handleSave = () => {
    if (error || !dateValue) return;
    
    const localDate = formatDateToLocalString(dateValue);
    onSave({
      field_name: fieldName,
      operator: selectedOperator,
      operator_name: operators?.find(op => op.value === selectedOperator)?.display_name || selectedOperator,
      value: localDate,
      field_value: localDate,
      display_value: dateValue.toLocaleDateString(),
      condition_type: 'date'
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
              value={selectedOperator}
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
          <LocalizationProvider dateAdapter={AdapterDateFns}>
            <DatePicker
              label="Date"
              value={dateValue}
              onChange={handleDateChange}
              slotProps={{
                textField: {
                  error: !!error,
                  helperText: error,
                  fullWidth: true,
                  size: 'small'
                },
                actionBar: {
                    actions: ['clear'],
                },
              }}
            />
          </LocalizationProvider>
        </Box>
      </Box>

      {/* Show preview of the condition being built */}
      {selectedOperator && dateValue && !error && (
        <Box sx={{ mt: 2, p: 2, bgcolor: 'grey.50', borderRadius: 1, border: '1px solid', borderColor: 'grey.200' }}>
          <Typography variant="body2" color="text.secondary">
            Preview: <strong>{fieldMetadata?.label || fieldName}</strong> {selectedOperator.toLowerCase()} <strong>{dateValue.toLocaleDateString()}</strong>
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
          disabled={!dateValue || !!error || isLoadingOperators}
          className="button button__solid--primary"
        >
          {condition ? 'Update Condition' : 'Save Condition'}
        </Button>
      </Box>
    </Box>
  );
};

export default DateConditionBuilder;