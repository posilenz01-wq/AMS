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
  TextCondition,
  useGetFieldOperatorsQuery
} from '../../../store/api/workflowConditionApi';

interface TextConditionBuilderProps {
  condition?: TextCondition;
  fieldMetadata?: FieldMetadata;
  onSave: (condition: Partial<TextCondition>) => void;
  onCancel: () => void;
  onUpdate?: (condition: Partial<TextCondition>) => void;
  entityType?: string;
  eventType?: string;
}

const TextConditionBuilder: React.FC<TextConditionBuilderProps> = ({
  condition,
  fieldMetadata,
  onSave,
  onCancel,
  onUpdate,
  entityType,
  eventType,
}) => {
  // Determine if we're editing an existing condition or creating a new one
  const isEditing = !!condition && !!onUpdate;
  const fieldName = condition?.field_name || fieldMetadata?.name || '';
  
  // State for text value and operator
  const [textValue, setTextValue] = useState<string>(condition?.value?.toString() || '');
  const [selectedOperator, setSelectedOperator] = useState<string>(condition?.operator || 'equals');
  const [error, setError] = useState<string>('');
  
  // Update state when condition prop changes (for editing)
  React.useEffect(() => {
    if (condition) {
      setTextValue(condition.value?.toString() || '');
      setSelectedOperator(condition.operator || 'equals');
    }
  }, [condition]);
  
  // Get operators for this field
  const { data: operators, isLoading: isLoadingOperators } = useGetFieldOperatorsQuery(
    { entity_type: entityType ?? '', event_type: eventType ?? '', fieldName },
    { skip: !fieldName || !entityType || !eventType },
  );
  
  // Handle value change
  const handleValueChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const value = event.target.value;
    setTextValue(value);
    
    // Validate
    if (value.length > 255) {
      setError('Text must be less than 255 characters');
    } else {
      setError('');
    }
    
    // If editing, update immediately
    if (isEditing && onUpdate && !error) {
      onUpdate({
        value
      });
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
    if (error) return;
    
    onSave({
      field_name: fieldName,
      operator: selectedOperator,
      operator_name: operators?.find(op => op.value === selectedOperator)?.display_name || selectedOperator,
      value: textValue,
      field_value: textValue,
      display_value: textValue,
      condition_type: 'text'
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
                ) : operators && operators.length > 0 ? (
                  operators.map((op) => (
                    <MenuItem key={op.value} value={op.value}>
                      {op.display_name || op.label}
                    </MenuItem>
                  ))
                ) : (
                  // Fallback operators if API doesn't return any
                  [
                    { value: 'equals', display_name: 'Equals' },
                    { value: 'not_equals', display_name: 'Not Equals' },
                    { value: 'contains', display_name: 'Contains' },
                    { value: 'starts_with', display_name: 'Starts With' },
                    { value: 'ends_with', display_name: 'Ends With' }
                  ].map((op) => (
                    <MenuItem key={op.value} value={op.value}>
                      {op.display_name}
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
            label="Text Value"
            value={textValue}
            onChange={handleValueChange}
            error={!!error}
            helperText={error || 'Enter the text value'}
            fullWidth
            size="small"
          />
        </Box>
      </Box>

      {/* Show preview of the condition being built */}
      {selectedOperator && textValue && (
        <Box sx={{ mt: 2, p: 2, bgcolor: 'grey.50', borderRadius: 1, border: '1px solid', borderColor: 'grey.200' }}>
          <Typography variant="body2" color="text.secondary">
            Preview: <strong>{fieldMetadata?.label || fieldName}</strong> {selectedOperator.toLowerCase()} "<strong>{textValue}</strong>"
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
          disabled={!textValue || !!error || isLoadingOperators}
          className="button button__solid--primary"
        >
          {condition ? 'Update Condition' : 'Save Condition'}
        </Button>
      </Box>
    </Box>
  );
};

export default TextConditionBuilder;