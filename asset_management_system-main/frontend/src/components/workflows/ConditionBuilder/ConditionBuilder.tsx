import AddIcon from '@mui/icons-material/Add';
import DeleteIcon from '@mui/icons-material/Delete';
import EditIcon from '@mui/icons-material/Edit';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  FormControl,
  FormHelperText,
  IconButton,
  InputLabel,
  MenuItem,
  Select,
  Typography
} from '@mui/material';
import React, { useEffect, useReducer, useCallback } from 'react';

import {
  FieldMetadata,
  WorkflowCondition,
  useCreateConditionMutation,
  useDeleteConditionMutation,
  useGetDateFieldsQuery,
  useGetDropdownFieldsQuery,
  useGetFieldMetadataQuery,
  useGetNumericFieldsQuery,
  useGetTextFieldsQuery,
  useGetWorkflowConditionsQuery,
  useUpdateConditionMutation
} from '../../../store/api/workflowConditionApi';

import DateConditionBuilder from './DateConditionBuilder';
import DropdownConditionBuilder from './DropdownConditionBuilder';
import MultiDropdownConditionBuilder from './MultiDropdownConditionBuilder';
import NumericConditionBuilder from './NumericConditionBuilder';
import TextConditionBuilder from './TextConditionBuilder';
import styles from './ConditionBuilder.module.scss';

interface ConditionBuilderProps {
  workflowTemplateId?: string;
  entityType?: string;
  eventType?: string;
  initialConditions?: WorkflowCondition[];
  onConditionsChange?: (conditions: Partial<WorkflowCondition>[]) => void;
  isCreating?: boolean;
  editingConditionIndex?: number | null;
  onEditingComplete?: () => void;
  autoStartAdding?: boolean;
}

// Define the state structure
interface ConditionBuilderState {
  localConditions: Partial<WorkflowCondition>[];
  showAddCondition: boolean;
  selectedFieldType: string;
  selectedField: FieldMetadata | null;
  editingCondition: {
    condition: Partial<WorkflowCondition>;
    index: number;
  } | null;
}

// Define action types
type ConditionBuilderAction =
  | { type: 'SET_LOCAL_CONDITIONS'; payload: Partial<WorkflowCondition>[] }
  | { type: 'SHOW_ADD_CONDITION'; payload: boolean }
  | { type: 'SET_FIELD_TYPE'; payload: string }
  | { type: 'SET_FIELD'; payload: FieldMetadata | null }
  | { type: 'START_EDITING'; payload: { condition: Partial<WorkflowCondition>; index: number; fieldMetadata: FieldMetadata } }
  | { type: 'RESET_FORM' }
  | { type: 'UPDATE_CONDITION'; payload: { index: number; condition: Partial<WorkflowCondition> } }
  | { type: 'ADD_CONDITION'; payload: Partial<WorkflowCondition> }
  | { type: 'DELETE_CONDITION'; payload: number };

// Reducer function
const conditionBuilderReducer = (state: ConditionBuilderState, action: ConditionBuilderAction): ConditionBuilderState => {
  switch (action.type) {
    case 'SET_LOCAL_CONDITIONS':
      return { ...state, localConditions: action.payload };
    
    case 'SHOW_ADD_CONDITION':
      return { ...state, showAddCondition: action.payload };
    
    case 'SET_FIELD_TYPE':
      return { ...state, selectedFieldType: action.payload, selectedField: null };
    
    case 'SET_FIELD':
      return { ...state, selectedField: action.payload };
    
    case 'START_EDITING':
      return {
        ...state,
        editingCondition: { condition: action.payload.condition, index: action.payload.index },
        selectedFieldType: action.payload.fieldMetadata.type,
        selectedField: action.payload.fieldMetadata,
        showAddCondition: true
      };
    
    case 'RESET_FORM':
      return {
        ...state,
        showAddCondition: false,
        selectedFieldType: '',
        selectedField: null,
        editingCondition: null
      };
    
    case 'UPDATE_CONDITION':
      const updatedConditions = [...state.localConditions];
      updatedConditions[action.payload.index] = action.payload.condition;
      return {
        ...state,
        localConditions: updatedConditions,
        showAddCondition: false,
        selectedFieldType: '',
        selectedField: null,
        editingCondition: null
      };
    
    case 'ADD_CONDITION':
      return {
        ...state,
        localConditions: [...state.localConditions, action.payload],
        showAddCondition: false,
        selectedFieldType: '',
        selectedField: null,
        editingCondition: null
      };
    
    case 'DELETE_CONDITION':
      return {
        ...state,
        localConditions: state.localConditions.filter((_, i) => i !== action.payload)
      };
    
    default:
      return state;
  }
};

const ConditionBuilder: React.FC<ConditionBuilderProps> = ({
  workflowTemplateId,
  entityType,
  eventType,
  initialConditions = [],
  onConditionsChange,
  isCreating = false,
  editingConditionIndex = null,
  onEditingComplete,
  autoStartAdding = false
}) => {
  // Initialize state with reducer
  const [state, dispatch] = useReducer(conditionBuilderReducer, {
    localConditions: initialConditions,
    showAddCondition: false,
    selectedFieldType: '',
    selectedField: null,
    editingCondition: null
  });
  
  // Update local conditions when initialConditions prop changes
  useEffect(() => {
    if (initialConditions && initialConditions.length > 0) {
      dispatch({ type: 'SET_LOCAL_CONDITIONS', payload: initialConditions });
    }
  }, [initialConditions]);

  // API queries and mutations
  const { data: fields, isLoading: isLoadingAllFields } = useGetFieldMetadataQuery({ entity_type: entityType || '', event_type: eventType || '' }, { skip: !entityType || !eventType });
  const { data: dropdownFields, isLoading: isLoadingDropdownFields } = useGetDropdownFieldsQuery({ entity_type: entityType || '', event_type: eventType || '' }, { skip: !entityType || !eventType });
  const { data: textFields, isLoading: isLoadingTextFields } = useGetTextFieldsQuery({entity_type: entityType || '', event_type: eventType || ''}, { skip: !entityType || !eventType });
  const { data: numericFields, isLoading: isLoadingNumericFields } = useGetNumericFieldsQuery({ entity_type: entityType || '', event_type: eventType || '' }, { skip: !entityType || !eventType });
  const { data: dateFields, isLoading: isLoadingDateFields } = useGetDateFieldsQuery({ entity_type: entityType || '', event_type: eventType || '' }, { skip: !entityType || !eventType });
  
  const { data: conditions, isLoading: isLoadingConditions } = useGetWorkflowConditionsQuery(
    workflowTemplateId || '',
    { skip: !workflowTemplateId || isCreating }
  );
  const [createConditionMutation, { isLoading: isCreatingCondition }] = useCreateConditionMutation();
  const [updateCondition, { isLoading: isUpdating }] = useUpdateConditionMutation();
  const [deleteCondition, { isLoading: isDeleting }] = useDeleteConditionMutation();
  
  // Combine field data from specific endpoints
  const fieldsByType = React.useMemo(() => {
    const result: Record<string, FieldMetadata[]> = {};
    
    if (dropdownFields) {
      result['dropdown'] = dropdownFields.map(field => ({
        name: field.name,
        label: field.label,
        type: 'dropdown',
        operators: ['equals', 'not_equals', 'in', 'not_in']
      }));
    }
    
    if (textFields) {
      result['text'] = textFields.map(field => ({
        name: field.name,
        label: field.label,
        type: 'text',
        operators: ['equals', 'not_equals', 'contains', 'starts_with', 'ends_with']
      }));
    }
    
    if (numericFields) {
      result['number'] = numericFields.map(field => ({
        name: field.name,
        label: field.label,
        type: 'number',
        operators: ['equals', 'not_equals', 'greater_than', 'less_than', 'greater_than_or_equal', 'less_than_or_equal']
      }));
    }
    
    if (dateFields) {
      result['date'] = dateFields.map(field => ({
        name: field.name,
        label: field.label,
        type: 'date',
        operators: ['equals', 'not_equals', 'greater_than', 'less_than', 'greater_than_or_equal', 'less_than_or_equal']
      }));
    }
    
    if (fields && Object.keys(result).length === 0) {
      return fields.reduce((acc, field) => {
        if (!acc[field.type]) {
          acc[field.type] = [];
        }
        acc[field.type].push(field);
        return acc;
      }, {} as Record<string, FieldMetadata[]>);
    }

    // Supplement result with multi_dropdown fields from the generic metadata endpoint
    // (the typed endpoints only cover dropdown/text/number/date)
    if (fields) {
      const multiDropdownFields = fields.filter(f => f.type === 'multi_dropdown');
      if (multiDropdownFields.length > 0) {
        result['multi_dropdown'] = multiDropdownFields;
      }
    }

    return result;
  }, [fields, dropdownFields, textFields, numericFields, dateFields]);

  // Helper function to get field metadata from condition
  const getFieldMetadataFromCondition = (condition: Partial<WorkflowCondition>): FieldMetadata | null => {
    if (!condition.field_name || !condition.condition_type) return null;
    
    // First try to find the field in the available fields
    const fieldsByTypeFlat = Object.values(fieldsByType).flat();
    const existingField = fieldsByTypeFlat.find(field => field.name === condition.field_name);
    
    if (existingField) {
      return existingField;
    }
    
    // If not found, create a fallback field metadata
    const fallbackOperators = condition.condition_type === 'dropdown'
      ? ['equals', 'not_equals', 'in', 'not_in']
      : condition.condition_type === 'multi_dropdown'
      ? ['in', 'not_in']
      : condition.condition_type === 'text'
      ? ['equals', 'not_equals', 'contains', 'starts_with', 'ends_with']
      : condition.condition_type === 'number' || condition.condition_type === 'date'
      ? ['equals', 'not_equals', 'greater_than', 'less_than', 'greater_than_or_equal', 'less_than_or_equal']
      : [];
    
    return {
      name: condition.field_name,
      label: condition.field_label || condition.field_name,
      type: condition.condition_type,
      operators: fallbackOperators
    };
  };

  // Handle condition editing
  const handleEditCondition = useCallback((index: number) => {
    const conditionToEdit = state.localConditions[index];
    if (!conditionToEdit) return;

    const fieldMetadata = getFieldMetadataFromCondition(conditionToEdit);
    if (!fieldMetadata) {
      // If we don't have field metadata yet, wait for it to load
      // This prevents the "shake" effect on first click
      if (!fields || fields.length === 0) {
        return;
      }
      return;
    }

    // Use the reducer to set all editing state at once
    dispatch({
      type: 'START_EDITING',
      payload: {
        condition: conditionToEdit,
        index,
        fieldMetadata
      }
    });
  }, [state.localConditions, fields, getFieldMetadataFromCondition]);

  // Handle editing condition from parent component
  useEffect(() => {
    if (editingConditionIndex !== null && editingConditionIndex >= 0 && state.localConditions[editingConditionIndex]) {
      // Automatically start editing the specified condition
      handleEditCondition(editingConditionIndex);
    }
  }, [editingConditionIndex, state.localConditions, handleEditCondition]);

  // Handle auto-start adding when autoStartAdding prop is true
  useEffect(() => {
    if (autoStartAdding && !state.showAddCondition && !state.editingCondition && fieldsByType && Object.keys(fieldsByType).length > 0) {
      // Automatically show the add condition form
      dispatch({ type: 'SHOW_ADD_CONDITION', payload: true });
    }
  }, [autoStartAdding, state.showAddCondition, state.editingCondition, fieldsByType]);
   
  // Helper function to reset form state
  const resetFormState = () => {
    dispatch({ type: 'RESET_FORM' });
    // Call parent callback if provided
    if (onEditingComplete) {
      onEditingComplete();
    }
  };
  
  // Handle field type selection
  const handleFieldTypeChange = (event: { target: { value: string } }) => {
    dispatch({ type: 'SET_FIELD_TYPE', payload: event.target.value });
  };
  
  // Handle field selection
  const handleFieldChange = (event: { target: { value: string } }) => {
    const fieldName = event.target.value;
    // Look up from the type-specific list that populates the dropdown.
    // Falling back to the generic `fields` list would miss fields with dot-notation
    // names (e.g. "purchase_info.vendor") that are only present in the typed endpoints.
    const field =
      fieldsByType[state.selectedFieldType]?.find(f => f.name === fieldName) ||
      fields?.find(f => f.name === fieldName) ||
      null;
    dispatch({ type: 'SET_FIELD', payload: field });
  };
  
  // Handle condition creation or update
  const handleSaveCondition = async (condition: Partial<WorkflowCondition>) => {
    if (state.editingCondition) {
      // Update existing condition
      const updatedCondition: Partial<WorkflowCondition> = {
        ...state.editingCondition.condition,
        operator: condition.operator || state.editingCondition.condition.operator,
        operator_name: condition.operator_name || state.editingCondition.condition.operator_name,
        value: condition.value !== undefined ? condition.value : state.editingCondition.condition.value,
        field_value: condition.field_value !== undefined ? condition.field_value : state.editingCondition.condition.field_value,
        display_value: condition.display_value || String(condition.value || state.editingCondition.condition.value || ''),
      };

      // If we're in creation mode or no workflow template ID, just update local state
      if (isCreating || !workflowTemplateId || !state.editingCondition.condition.id) {
        dispatch({
          type: 'UPDATE_CONDITION',
          payload: {
            index: state.editingCondition.index,
            condition: updatedCondition
          }
        });
        onConditionsChange?.(state.localConditions.map((c, i) =>
          i === state.editingCondition!.index ? updatedCondition : c
        ));
        
        // Call parent callback to indicate editing is complete
        if (onEditingComplete) {
          onEditingComplete();
        }
      } else {
        // Call API to update the condition on the server
        try {
          const updatePayload = {
            workflow_template: workflowTemplateId,
            field_name: updatedCondition.field_name,
            operator: updatedCondition.operator,
            value: updatedCondition.value,
            field_value: updatedCondition.field_value ?? null,
            condition_type: updatedCondition.condition_type,
            order: updatedCondition.order
          };

          await updateCondition({
            id: state.editingCondition.condition.id!,
            condition: updatePayload
          }).unwrap();

          // Update local state after successful API call
          dispatch({
            type: 'UPDATE_CONDITION',
            payload: {
              index: state.editingCondition.index,
              condition: updatedCondition
            }
          });
          onConditionsChange?.(state.localConditions.map((c, i) =>
            i === state.editingCondition!.index ? updatedCondition : c
          ));
          
          // Call parent callback to indicate editing is complete
          if (onEditingComplete) {
            onEditingComplete();
          }
        } catch (error) {
          console.error('Error updating condition:', error);
          // You might want to show a toast notification or error message here
        }
      }
    } else {
      // Create new condition
      if (!state.selectedField) return;
      
      const newCondition: Partial<WorkflowCondition> = {
        field_name: state.selectedField.name,
        field_label: state.selectedField.label,
        operator: condition.operator || '=',
        operator_name: condition.operator_name || condition.operator,
        value: condition.value || '',
        field_value: condition.field_value !== undefined ? condition.field_value : (condition.value ?? null),
        display_value: condition.display_value || String(condition.value || ''),
        key: condition.key || '',
        condition_type: state.selectedField.type,
        order: state.localConditions.length
      };

      if (isCreating || !workflowTemplateId) {
        dispatch({ type: 'ADD_CONDITION', payload: newCondition });
        onConditionsChange?.([...state.localConditions, newCondition]);
      } else {
        createConditionMutation({
          workflow_template: workflowTemplateId,
          field_name: state.selectedField.name,
          operator: condition.operator || '=',
          value: condition.value || '',
          field_value: condition.field_value !== undefined ? condition.field_value : (condition.value ?? null),
          condition_type: state.selectedField.type,
          order: conditions?.results.length || 0
        });
      }
    }
  };


  // Handle condition deletion
  const handleDeleteCondition = async (conditionId: string, index?: number) => {
    if (isCreating || !workflowTemplateId) {
      if (index !== undefined) {
        dispatch({ type: 'DELETE_CONDITION', payload: index });
        const updatedConditions = state.localConditions.filter((_, i) => i !== index);
        onConditionsChange?.(updatedConditions);
      }
    } else {
      try {
        await deleteCondition(conditionId).unwrap();
      } catch (error) {
        console.error('Error deleting condition:', error);
      }
    }
  };
  
  // Handle real-time condition updates during editing
  const handleUpdateCondition = useCallback((updatedFields: Partial<WorkflowCondition>) => {
    if (state.editingCondition) {
      const updatedCondition = {
        ...state.editingCondition.condition,
        ...updatedFields
      };
      
      // Update the condition in local state
      dispatch({
        type: 'UPDATE_CONDITION',
        payload: {
          index: state.editingCondition.index,
          condition: updatedCondition
        }
      });
      
      // Notify parent of the change
      onConditionsChange?.(state.localConditions.map((c, i) =>
        i === state.editingCondition!.index ? updatedCondition : c
      ));
    }
  }, [state.editingCondition, state.localConditions, onConditionsChange]);

  // Render condition builder based on selected field type
  const renderConditionBuilder = () => {
    if (!state.selectedField) {
      return null;
    }
    
    const baseProps = {
      entityType,
      eventType,
      fieldMetadata: state.selectedField,
      onSave: handleSaveCondition,
      onCancel: resetFormState,
      // onUpdate is passed to enable child "editing" logic; currently a no-op to avoid
      // changing behavior.
      onUpdate: (_updated: Partial<WorkflowCondition>) => {},
    };
    
    switch (state.selectedField.type) {
      case 'dropdown':
        return (
          <DropdownConditionBuilder
            {...baseProps}
            condition={state.editingCondition?.condition as any}
          />
        );
      case 'multi_dropdown':
        return (
          <MultiDropdownConditionBuilder
            {...baseProps}
            condition={state.editingCondition?.condition as any}
          />
        );
      case 'text':
        return (
          <TextConditionBuilder
            {...baseProps}
            condition={state.editingCondition?.condition as any}
          />
        );
      case 'number':
        return (
          <NumericConditionBuilder
            {...baseProps}
            condition={state.editingCondition?.condition as any}
          />
        );
      case 'date':
        return (
          <DateConditionBuilder
            {...baseProps}
            condition={state.editingCondition?.condition as any}
          />
        );
      default:
        return <Typography>Unknown field type: {state.selectedField.type}</Typography>;
    }
  };

  
  const isLoading =
    isLoadingAllFields ||
    isLoadingDropdownFields ||
    isLoadingTextFields ||
    isLoadingNumericFields ||
    isLoadingDateFields ||
    isLoadingConditions ||
    isCreatingCondition ||
    isUpdating ||
    isDeleting;
  
  // Use localConditions for both create and edit modes when we have initialConditions
  // Fall back to API conditions only if no initialConditions are provided
  const displayConditions = (isCreating || !workflowTemplateId || initialConditions.length > 0)
    ? state.localConditions
    : conditions?.results;

  return (
    <div className={styles.conditionBuilderContainer}>
      {/* Header with description */}
      <div className={styles.conditionBuilderHeader}>
        <Typography variant="body2" color="textSecondary">
          Add conditions to control when this workflow should trigger. All conditions must be met (AND logic).
        </Typography>
      </div>
      
      {/* Current Conditions - Simple List */}
      {displayConditions && displayConditions.length > 0 && (
        <div className={styles.conditionsList}>
          <Typography variant="subtitle2" className={styles.conditionsTitle}>
            Current Conditions ({displayConditions.length})
          </Typography>
          
          <div className={styles.conditionsSimpleList}>
            {displayConditions.map((condition: Partial<WorkflowCondition>, index: number) => (
              <div key={condition.id || index} className={styles.conditionItem}>
                <div className={styles.conditionContent}>
                  <div className={styles.conditionText}>
                    <span className={styles.fieldName}>
                      {condition.field_label || condition.field_name}
                    </span>
                    <span className={styles.operator}>
                      {condition.operator_name || condition.operator}
                    </span>
                    <span className={styles.value}>
                      "{Array.isArray(condition.display_value)
                        ? condition.display_value.join(', ')
                        : (condition.display_value || condition.value)}"
                    </span>
                  </div>
                  <Chip
                    label={condition.condition_type === 'multi_dropdown' ? 'multi-select' : condition.condition_type}
                    size="small"
                    className={styles.typeChip}
                  />
                </div>
                <div className={styles.conditionActions}>
                  <IconButton
                    size="small"
                    onClick={() => handleEditCondition(index)}
                    disabled={isLoading}
                    className={styles.editButton}
                    title="Edit condition"
                  >
                    <EditIcon fontSize="small" />
                  </IconButton>
                  <IconButton
                    size="small"
                    onClick={() => handleDeleteCondition(condition.id || '', index)}
                    disabled={isDeleting}
                    className={styles.deleteButton}
                    title="Delete condition"
                  >
                    <DeleteIcon fontSize="small" />
                  </IconButton>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
      
      {/* No Conditions State */}
      {(!displayConditions || displayConditions.length === 0) && (
        <Alert severity="info" className={styles.noConditionsAlert}>
          No conditions set. This workflow will trigger for all events of the selected type.
        </Alert>
      )}
      
      {/* Add Condition Section */}
      {!state.showAddCondition ? (
        <div className={styles.addConditionSection}>
          <Button
            variant="outlined"
            startIcon={<AddIcon />}
            onClick={() => dispatch({ type: 'SHOW_ADD_CONDITION', payload: true })}
            disabled={isLoading || !fields || fields.length === 0}
            className={styles.addConditionButton}
          >
            Add Condition
          </Button>
        </div>
      ) : state.showAddCondition ? (
        <Card className={`${styles.addConditionCard} ${state.editingCondition ? styles.editing : ''}`}>
          <CardContent>
            <Typography variant="subtitle2" className={styles.addConditionTitle}>
              {state.editingCondition ? 'Edit Condition' : 'Add New Condition'}
              {state.editingCondition && (
                <Typography variant="caption" color="primary" sx={{ ml: 1, fontWeight: 'normal' }}>
                  (Editing: {state.editingCondition.condition.field_label || state.editingCondition.condition.field_name})
                </Typography>
              )}
            </Typography>
            
            <div className={styles.conditionForm}>
              {/* Field Type and Field Selection */}
              <div className={styles.fieldSelectors}>
                <FormControl size="small" className={styles.fieldTypeSelect}>
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                    Field Type
                  </Typography>
                  <Select
                    value={state.selectedFieldType}
                    onChange={handleFieldTypeChange}
                    placeholder="Field Type"
                    disabled={isLoading || !!state.editingCondition}
                  >
                    <MenuItem value="">
                      <em>Select field type</em>
                    </MenuItem>
                    {Object.keys(fieldsByType).map((type) => (
                      <MenuItem key={type} value={type}>
                        {type === 'multi_dropdown'
                          ? 'Multi-Select Dropdown Fields'
                          : type.charAt(0).toUpperCase() + type.slice(1) + ' Fields'}
                      </MenuItem>
                    ))}
                  </Select>
                  {state.editingCondition && (
                    <FormHelperText>
                      Field type cannot be changed when editing
                    </FormHelperText>
                  )}
                </FormControl>
                
                <FormControl size="small" disabled={!state.selectedFieldType || isLoading || !!state.editingCondition} className={styles.fieldSelect}>
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                    Field
                  </Typography>
                  <Select
                    value={state.selectedField?.name || ''}
                    onChange={handleFieldChange}
                    placeholder="Field"
                  >
                    <MenuItem value="">
                      <em>Select field</em>
                    </MenuItem>
                    {state.selectedFieldType && fieldsByType[state.selectedFieldType]?.map((field) => (
                      <MenuItem key={field.name} value={field.name}>
                        {field.label}
                      </MenuItem>
                    ))}
                  </Select>
                  {state.editingCondition && (
                    <FormHelperText>
                      Field cannot be changed when editing
                    </FormHelperText>
                  )}
                </FormControl>
              </div>
              
              {/* Condition Builder */}
              {state.selectedField && (
                <div className={styles.conditionBuilderWrapper}>
                  {renderConditionBuilder()}
                </div>
              )}
              
              {/* Actions */}
              <div className={styles.conditionFormActions}>
                <Button
                  variant="outlined"
                  onClick={resetFormState}
                  disabled={isLoading}
                >
                  Cancel
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      ) : null}
      
      {/* Loading State */}
      {isLoading && (
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 2 }}>
          <CircularProgress size={20} />
        </Box>
      )}
    </div>
  );
};

export default ConditionBuilder;