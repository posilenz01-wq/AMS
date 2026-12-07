import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Button,
  Paper,
  Breadcrumbs,
  Link,
  Alert,
  CircularProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  FormHelperText,
  FormControlLabel,
  Switch,
  Chip,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Tooltip
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import {
  Add as AddIcon,
  ArrowBack as ArrowBackIcon,
  Save as SaveIcon,
  Cancel as CancelIcon,
  SwapVert as SwapVertIcon,
  DragIndicator as DragIndicatorIcon,
  ExpandMore as ExpandMoreIcon,
} from '@mui/icons-material';
import { TableView } from '../../common/Table';
import ConfirmDialog from '../../common/ConfirmDialog/ConfirmDialog';
import {
  useGetCustomSectionByIdQuery,
  useGetCustomFieldBySectionIdQuery,
  useDeleteCustomFieldMutation,
  useGetFieldTypesQuery,
  useGetListMastersQuery,
  useCreateCustomFieldMutation,
  useUpdateCustomFieldMutation,
  useReorderCustomFieldsMutation,
  useGetFieldTypeValidationRulesQuery,
} from '../../../store/api/customFormsApi';
import { CustomFieldDefinition, FieldTypeOption, CFFieldType, RenderType } from '../../../types/customForms.types';
import { TableHeader } from '../../common/Table/table.types';
import toast from '../../../utils/toast';
import { DEFAULT_PAGE_SIZE } from '@/config/constants';
import { parseApiError } from '@/utils/apiFieldErrors';

// Validation Rules Builder Component
const ValidationRulesBuilder: React.FC<{
  fieldType: CFFieldType;
  validationRules: Record<string, any>;
  onChange: (rules: Record<string, any>) => void;
  readonly?: boolean;
}> = ({ fieldType, validationRules, onChange, readonly = false }) => {
  const { data: validationSchema } = useGetFieldTypeValidationRulesQuery(fieldType, {
    skip: !fieldType,
  });

  const handleRuleChange = (ruleKey: string, value: any) => {
    const newRules = {
      ...validationRules,
      [ruleKey]: value,
    };
    
    // Validate min_date and max_date relationship
    if (ruleKey === 'min_date' || ruleKey === 'max_date') {
      const minDate = ruleKey === 'min_date' ? value : newRules.min_date;
      const maxDate = ruleKey === 'max_date' ? value : newRules.max_date;
      
      if (minDate && maxDate) {
        const minDateObj = new Date(minDate);
        const maxDateObj = new Date(maxDate);
        
        if (maxDateObj < minDateObj) {
          // If max_date is being set and it's less than min_date, don't update
          if (ruleKey === 'max_date') {
            return; // Don't update max_date if it's less than min_date
          }
          // If min_date is being set and it's greater than max_date, clear max_date
          if (ruleKey === 'min_date') {
            delete newRules.max_date;
          }
        }
      }
    }
    
    onChange(newRules);
  };

  const handleRuleRemove = (ruleKey: string) => {
    const newRules = { ...validationRules };
    delete newRules[ruleKey];
    onChange(newRules);
  };

  const handleToggleRule = (ruleKey: string, ruleConfig: any, enabled: boolean) => {
    if (enabled) {
      // Add the rule with default value
      const defaultValue = ruleConfig.default !== undefined ? ruleConfig.default :
                          (ruleConfig.type === 'int' || ruleConfig.type === 'number') ? 0 :
                          (ruleConfig.type === 'bool' || ruleConfig.type === 'boolean') ? false : '';
      handleRuleChange(ruleKey, defaultValue);
    } else {
      // Remove the rule
      handleRuleRemove(ruleKey);
    }
  };

  if (!validationSchema || Object.keys(validationSchema).length === 0) {
    return (
      <Box sx={{ p: 2, textAlign: 'center', color: 'text.secondary' }}>
        <Typography variant="body2">
          No validation rules available for this field type.
        </Typography>
      </Box>
    );
  }

  if (readonly) {
    // Readonly mode - just display the current validation rules
    if (Object.keys(validationRules).length === 0) {
      return (
        <Box sx={{ p: 2, textAlign: 'center', color: 'text.secondary' }}>
          <Typography variant="body2">
            No validation rules configured for this field.
          </Typography>
        </Box>
      );
    }

    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        <Typography variant="subtitle2" gutterBottom>
          Validation Rules (Read-only)
        </Typography>
        
        {Object.entries(validationRules).map(([ruleKey, ruleValue]) => (
          <Box key={ruleKey} sx={{ display: 'flex', alignItems: 'center', gap: 2, p: 1, bgcolor: 'grey.50', borderRadius: 1 }}>
            <Typography variant="body2" sx={{ fontWeight: 500, textTransform: 'capitalize' }}>
              {ruleKey.replace('_', ' ')}:
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {typeof ruleValue === 'boolean' ? (ruleValue ? 'Enabled' : 'Disabled') : ruleValue}
            </Typography>
          </Box>
        ))}
      </Box>
    );
  }

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      <Typography variant="subtitle2" gutterBottom>
        Validation Rules
      </Typography>
      
      {Object.entries(validationSchema).map(([ruleKey, ruleConfig]) => {
        const currentValue = validationRules[ruleKey];
        const hasValue = validationRules.hasOwnProperty(ruleKey);
        
        return (
          <Box key={ruleKey} sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <FormControlLabel
                control={
                  <Switch
                    checked={hasValue}
                    onChange={(e) => handleToggleRule(ruleKey, ruleConfig, e.target.checked)}
                    size="small"
                  />
                }
                label={ruleKey.replace('_', ' ').toUpperCase()}
                sx={{ textTransform: 'capitalize' }}
              />
            </Box>
            
            {hasValue && (
              <Box sx={{ ml: 4 }}>
                {(ruleConfig.type === 'int' || ruleConfig.type === 'number') ? (
                  <TextField
                    type="number"
                    size="small"
                    value={currentValue !== undefined ? currentValue : ''}
                    onChange={(e) => {
                      const inputValue = e.target.value;
                      if (inputValue === '') {
                        handleRuleChange(ruleKey, 0);
                      } else {
                        const numValue = parseInt(inputValue, 10);
                        handleRuleChange(ruleKey, isNaN(numValue) ? 0 : numValue);
                      }
                    }}
                    placeholder={`Enter ${ruleKey.replace('_', ' ')}`}
                    fullWidth
                    helperText={`Default: ${ruleConfig.default || 0}`}
                    inputProps={{
                      min: 0,
                      step: 1
                    }}
                  />
                ) : (ruleConfig.type === 'bool' || ruleConfig.type === 'boolean') ? (
                  <FormControlLabel
                    control={
                      <Switch
                        checked={!!currentValue}
                        onChange={(e) => handleRuleChange(ruleKey, e.target.checked)}
                        size="small"
                      />
                    }
                    label={currentValue ? 'Enabled' : 'Disabled'}
                  />
                ) : ruleConfig.type === 'date' ? (
                  <LocalizationProvider dateAdapter={AdapterDateFns}>
                    <DatePicker
                      label={ruleKey.replace('_', ' ').toUpperCase()}
                      value={currentValue ? new Date(currentValue) : null}
                      onChange={(newValue) => {
                        if (newValue) {
                          const dateString = newValue.toISOString().split('T')[0];
                          handleRuleChange(ruleKey, dateString);
                        } else {
                          handleRuleChange(ruleKey, '');
                        }
                      }}
                      minDate={ruleKey === 'max_date' && validationRules.min_date ? new Date(validationRules.min_date) : undefined}
                      maxDate={ruleKey === 'min_date' && validationRules.max_date ? new Date(validationRules.max_date) : undefined}
                      slotProps={{
                        textField: {
                          size: "small",
                          fullWidth: true,
                          helperText: (() => {
                            if (ruleKey === 'max_date' && validationRules.min_date) {
                              return `Must be after ${validationRules.min_date}`;
                            }
                            if (ruleKey === 'min_date' && validationRules.max_date) {
                              return `Must be before ${validationRules.max_date}`;
                            }
                            return ruleConfig.default ? `Default: ${ruleConfig.default}` : 'Select a date';
                          })(),
                        },
                        actionBar: {
                          actions: ['clear'],
                        },
                      }}
                    />
                  </LocalizationProvider>
                ) : (
                  <TextField
                    size="small"
                    value={currentValue !== undefined ? currentValue : ''}
                    onChange={(e) => handleRuleChange(ruleKey, e.target.value)}
                    placeholder={`Enter ${ruleKey.replace('_', ' ')}`}
                    fullWidth
                    helperText={ruleConfig.default ? `Default: ${ruleConfig.default}` : ''}
                  />
                )}
              </Box>
            )}
          </Box>
        );
      })}
      
      {Object.keys(validationRules).length > 0 && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="caption" color="text.secondary">
            Current validation rules: {Object.keys(validationRules).join(', ')}
          </Typography>
        </Box>
      )}
    </Box>
  );
};

// Field Builder Component
const FieldBuilder: React.FC<{
  open: boolean;
  onClose: () => void;
  onSave: () => void;
  field?: CustomFieldDefinition | null;
  sectionId: string;
  contentType: string;
}> = ({ open, onClose, onSave, field, sectionId, contentType }) => {
  const [formData, setFormData] = useState({
    field_type: field?.field_type || CFFieldType.TEXTBOX,
    label: field?.label || '',
    hint_text: field?.hint_text || '',
    is_mandatory: field?.is_mandatory || false,
    order: field?.order || 0,
    validation_rules: field?.validation_rules || {},
    render_type: field?.render_type || null,
    list_master: field?.list_master || null,
  });

  const { data: fieldTypes = [], isLoading: isLoadingFieldTypes, error: fieldTypesError } = useGetFieldTypesQuery();
  const { data: listMastersResponse, isLoading: isLoadingListMasters } = useGetListMastersQuery({});
  const [createField] = useCreateCustomFieldMutation();
  const [updateField] = useUpdateCustomFieldMutation();

  const listMasters = listMastersResponse?.results || [];

  const validateForm = () => {
    const errors: string[] = [];
    
    // Basic field validation
    if (!formData.label.trim()) {
      errors.push('Field label is required');
    }
    
    if (!formData.field_type) {
      errors.push('Field type is required');
    }
    
    // Validate date rules if they exist
    const { validation_rules } = formData;
    if (validation_rules.min_date && validation_rules.max_date) {
      const minDate = new Date(validation_rules.min_date);
      const maxDate = new Date(validation_rules.max_date);
      
      if (maxDate < minDate) {
        errors.push('Maximum date cannot be earlier than minimum date');
      }
    }
    
    // Validate choice field requirements
    if ((formData.field_type === CFFieldType.CHOICES || formData.field_type === CFFieldType.MULTI_CHOICES)) {
      if (!formData.list_master) {
        errors.push('List master is required for choice fields');
      }
      if (!formData.render_type) {
        errors.push('Render type is required for choice fields');
      }
    }
    
    return errors;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate form before submission
    const validationErrors = validateForm();
    if (validationErrors.length > 0) {
      validationErrors.forEach(error => toast.error(error));
      return; // Prevent form submission
    }
    
    try {
      if (field) {
        // Update existing field
        await updateField({
          sectionId,
          fieldId: field.id,
          field: formData,
        }).unwrap();
        toast.success('Field updated successfully');
      } else {
        // Create new field
        const createInput = {
          section: sectionId,
          content_type: contentType, // Pass the section's content_type string directly
          field_type: formData.field_type,
          label: formData.label,
          hint_text: formData.hint_text,
          is_mandatory: formData.is_mandatory,
          order: formData.order,
          validation_rules: formData.validation_rules,
          render_type: formData.render_type,
          list_master: formData.list_master,
        };

        await createField({
          sectionId,
          field: createInput,
        }).unwrap();
        toast.success('Field created successfully');
      }
      
      onSave();
    } catch (error: unknown) {
      const { fieldErrors, message } = parseApiError(error);
      if (Object.keys(fieldErrors).length > 0) {
        Object.values(fieldErrors).forEach((msg) => toast.error(msg));
      } else {
        toast.error(message || 'Failed to save field');
      }
    }
  };

  useEffect(() => {
    if (field) {
      setFormData({
        field_type: field.field_type || CFFieldType.TEXTBOX,
        label: field.label || '',
        hint_text: field.hint_text || '',
        is_mandatory: field.is_mandatory || false,
        order: field.order || 0,
        validation_rules: field.validation_rules || {},
        render_type: field.render_type || null,
        list_master: field.list_master || null,
      });
    } else if (open && !field) {
      // Only reset form data when dialog opens for new field creation
      setFormData({
        field_type: CFFieldType.TEXTBOX,
        label: '',
        hint_text: '',
        is_mandatory: false,
        order: 0,
        validation_rules: {},
        render_type: null,
        list_master: null,
      });
    }
  }, [field, open]);

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>
        {field ? 'Edit Field' : 'Create New Field'}
      </DialogTitle>
      
      <form onSubmit={handleSubmit}>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            <TextField
              label="Field Label"
              value={formData.label}
              onChange={(e) => setFormData(prev => ({ ...prev, label: e.target.value }))}
              fullWidth
              required
              autoFocus
            />

            <FormControl fullWidth required error={!!fieldTypesError}>
              <InputLabel id="field-type-label">Field Type</InputLabel>
              <Select
                labelId="field-type-label"
                label="Field Type"
                value={formData.field_type}
                readOnly={!!field} // Make field type read-only when editing
                onChange={(e) => {
                  const newType = e.target.value as CFFieldType;
                  setFormData(prev => ({
                    ...prev,
                    field_type: newType,
                    is_mandatory: newType === CFFieldType.MULTI_CHOICES ? false : prev.is_mandatory,
                  }));
                }}
                disabled={isLoadingFieldTypes || !!fieldTypesError}
              >
                <MenuItem value="">
                  <em>Select Field Type</em>
                </MenuItem>
                {isLoadingFieldTypes ? (
                  <MenuItem value="" disabled>
                    Loading...
                  </MenuItem>
                ) : fieldTypesError ? (
                  <MenuItem value="" disabled>
                    Error loading field types
                  </MenuItem>
                ) : (
                  fieldTypes.map((type: FieldTypeOption) => (
                    <MenuItem key={type.value} value={type.value}>
                      {type.label}
                    </MenuItem>
                  ))
                )}
              </Select>
                <FormHelperText>
                  {field
                    ? "Field type cannot be changed after creation"
                    : isLoadingFieldTypes
                    ? "Loading field types..."
                    : fieldTypesError
                    ? "Failed to load field types"
                    : "Select the type of the field"}
                </FormHelperText>
            </FormControl>

            {/* Render Type Selection - only for choice fields */}
            {(formData.field_type === CFFieldType.CHOICES || formData.field_type === CFFieldType.MULTI_CHOICES) && (
              <FormControl fullWidth>
                <InputLabel id="render-type-label">Render Type</InputLabel>
                <Select
                  labelId="render-type-label"
                  label="Render Type"
                  value={formData.render_type || ''}
                  onChange={(e) => setFormData(prev => ({ ...prev, render_type: e.target.value as RenderType || null }))}
                >
                  <MenuItem value="">
                    <em>Select Render Type</em>
                  </MenuItem>
                  {formData.field_type === CFFieldType.CHOICES && (
                    <MenuItem value={RenderType.SINGLE_SELECT}>Single Select (Dropdown)</MenuItem>
                  )}
                  {formData.field_type === CFFieldType.CHOICES && (
                    <MenuItem value={RenderType.RADIO_BUTTON}>Radio Buttons</MenuItem>
                  )}
                  {formData.field_type === CFFieldType.MULTI_CHOICES && (
                    <MenuItem value={RenderType.MULTI_SELECT}>Multi Select (Dropdown)</MenuItem>
                  )}
                  {formData.field_type === CFFieldType.MULTI_CHOICES && (
                    <MenuItem value={RenderType.CHECKBOXES}>Checkboxes</MenuItem>
                  )}
                </Select>
                <FormHelperText>
                  Choose how the field should be displayed to users
                </FormHelperText>
              </FormControl>
            )}

            {/* List Master Selection - only for choice fields */}
            {(formData.field_type === CFFieldType.CHOICES || formData.field_type === CFFieldType.MULTI_CHOICES) && (
              <FormControl fullWidth>
                <InputLabel id="list-master-label">List Master</InputLabel>
                <Select
                  labelId="list-master-label"
                  label="List Master"
                  value={formData.list_master || ''}
                  onChange={(e) => setFormData(prev => ({ ...prev, list_master: e.target.value || null }))}
                  disabled={isLoadingListMasters}
                >
                  <MenuItem value="">
                    <em>Select List Master</em>
                  </MenuItem>
                  {listMasters.map((listMaster) => (
                    <MenuItem key={listMaster.id} value={listMaster.id}>
                      {listMaster.name}
                    </MenuItem>
                  ))}
                </Select>
                <FormHelperText>
                  {isLoadingListMasters
                    ? "Loading list masters..."
                    : "Select the list master that contains the options for this field"
                  }
                </FormHelperText>
              </FormControl>
            )}

            <TextField
              label="Hint Text"
              value={formData.hint_text}
              onChange={(e) => setFormData(prev => ({ ...prev, hint_text: e.target.value }))}
              fullWidth
              multiline
              rows={2}
            />

            <TextField
              label="Display Order"
              type="number"
              value={formData.order}
              onChange={(e) => setFormData(prev => ({ ...prev, order: parseInt(e.target.value) || 0 }))}
              fullWidth
              inputProps={{ min: 0 }}
            />

            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              <Tooltip
                title={
                  formData.field_type === CFFieldType.MULTI_CHOICES
                    ? 'Multi-choice fields cannot be set as mandatory (not supported in bulk uploads)'
                    : 'Fields can only be marked as required if this entity has no existing records, or all existing records have been updated with a default value for this field.'
                }
                placement="top-start"
                arrow
              >
                <span style={{ width: 'fit-content' }}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={formData.is_mandatory}
                        onChange={(e) => setFormData(prev => ({ ...prev, is_mandatory: e.target.checked }))}
                        color="primary"
                        disabled={formData.field_type === CFFieldType.MULTI_CHOICES}
                      />
                    }
                    label={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="body2">Required Field</Typography>
                        {formData.field_type === CFFieldType.MULTI_CHOICES && (
                          <Chip
                            label="Not Available"
                            size="small"
                            color="warning"
                            variant="outlined"
                          />
                        )}
                      </Box>
                    }
                    labelPlacement="end"
                    sx={{
                      ml: 0,
                      mr: 'auto',
                      width: 'fit-content'
                    }}
                  />
                </span>
              </Tooltip>
              <Typography variant="caption" color="text.secondary" sx={{ ml: 0, maxWidth: '400px' }}>
                {formData.field_type === CFFieldType.MULTI_CHOICES
                  ? 'Multi-choice fields cannot be mandatory due to bulk upload limitations.'
                  : 'Toggle to make this field mandatory. Organization settings may affect default behavior.'
                }
              </Typography>
            </Box>

            {/* Validation Rules Section */}
            <Accordion sx={{ mt: 2 }}>
              <AccordionSummary
                expandIcon={<ExpandMoreIcon />}
                aria-controls="validation-rules-content"
                id="validation-rules-header"
              >
                <Typography variant="subtitle1">
                  Validation Rules
                </Typography>
              </AccordionSummary>
              <AccordionDetails>
                <ValidationRulesBuilder
                  fieldType={formData.field_type}
                  validationRules={formData.validation_rules}
                  onChange={(rules) => setFormData(prev => ({ ...prev, validation_rules: rules }))}
                  readonly={false}
                />
              </AccordionDetails>
            </Accordion>
          </Box>
        </DialogContent>

        <DialogActions>
          <Button variant="outlined" onClick={onClose} startIcon={<CancelIcon />}>
            Cancel
          </Button>
          <Button
            type="submit"
            variant="contained"
            startIcon={<SaveIcon />}
            disabled={isLoadingFieldTypes || !!fieldTypesError}
          >
            {field ? 'Update Field' : 'Create Field'}
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
};

// Field Viewer Component
const FieldViewer: React.FC<{
  open: boolean;
  onClose: () => void;
  field: CustomFieldDefinition | null;
}> = ({ open, onClose, field }) => {
  
  if (!field) return null;

  const formatFieldType = (fieldType: string) => {
    return fieldType.replace('_', ' ').toUpperCase();
  };

  const formatRenderType = (renderType: string | null | undefined) => {
    if (!renderType) return 'Default';
    return renderType.replace('_', ' ').toUpperCase();
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>
        Field Details: {field.label}
      </DialogTitle>
      
      <DialogContent>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
          {/* Basic Information */}
          <Box>
            <Typography variant="h6" gutterBottom color="primary">
              Basic Information
            </Typography>
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
              <Box>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Field Label
                </Typography>
                <Typography variant="body1" sx={{ fontWeight: 500 }}>
                  {field.label}
                </Typography>
              </Box>
              
              <Box>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Field Type
                </Typography>
                <Chip
                  label={formatFieldType(field.field_type)}
                  color="primary"
                  variant="filled"
                  size="small"
                />
              </Box>
              
              <Box>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Display Order
                </Typography>
                <Typography variant="body1">
                  {field.order}
                </Typography>
              </Box>
              
              <Box>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Required Field
                </Typography>
                <Chip
                  label={field.is_mandatory ? 'Yes' : 'No'}
                  color={field.is_mandatory ? 'error' : 'default'}
                  variant="filled"
                  size="small"
                />
              </Box>
              
            </Box>
          </Box>

          {/* Hint Text */}
          {field.hint_text && (
            <Box>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                Hint Text
              </Typography>
              <Typography variant="body1" sx={{ bgcolor: 'grey.50', p: 2, borderRadius: 1, fontStyle: 'italic' }}>
                {field.hint_text}
              </Typography>
            </Box>
          )}

          {/* Choice Field Configuration */}
          {(field.field_type === CFFieldType.CHOICES || field.field_type === CFFieldType.MULTI_CHOICES) && (
            <Box>
              <Typography variant="h6" gutterBottom color="primary">
                Choice Field Configuration
              </Typography>
              <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
                <Box>
                  <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                    Render Type
                  </Typography>
                  <Chip
                    label={formatRenderType(field.render_type)}
                    color="secondary"
                    variant="filled"
                    size="small"
                  />
                </Box>
                
                <Box>
                  <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                    List Master
                  </Typography>
                  <Typography variant="body1">
                    {field.list_master_detail ? field.list_master_detail.name : 'None'}
                  </Typography>
                </Box>
              </Box>
            </Box>
          )}

          {/* Validation Rules */}
          <Box>
            <Typography variant="h6" gutterBottom color="primary">
              Validation Rules
            </Typography>
            <ValidationRulesBuilder
              fieldType={field.field_type}
              validationRules={field.validation_rules || {}}
              onChange={() => {}} // No-op since this is read-only
              readonly={true}
            />
          </Box>

          {/* Timestamps */}
          <Box>
            <Typography variant="h6" gutterBottom color="primary">
              Timestamps
            </Typography>
            <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
              <Box>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Created At
                </Typography>
                <Typography variant="body2">
                  {new Date(field.created_at).toLocaleString()}
                </Typography>
              </Box>
              
              <Box>
                <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                  Last Updated
                </Typography>
                <Typography variant="body2">
                  {new Date(field.updated_at).toLocaleString()}
                </Typography>
              </Box>
            </Box>
          </Box>
        </Box>
      </DialogContent>

      <DialogActions>
        <Button onClick={onClose} variant="outlined">
          Close
        </Button>
      </DialogActions>
    </Dialog>
  );
};

const CustomFieldsManager: React.FC = () => {
  const { sectionId } = useParams<{ sectionId: string }>();
  const navigate = useNavigate();
  
  // State for field management
  const [showFieldDialog, setShowFieldDialog] = useState(false);
  const [showViewDialog, setShowViewDialog] = useState(false);
  const [editingField, setEditingField] = useState<CustomFieldDefinition | null>(null);
  const [viewingField, setViewingField] = useState<CustomFieldDefinition | null>(null);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [fieldToDelete, setFieldToDelete] = useState<string | null>(null);
  const [isReorderMode, setIsReorderMode] = useState(false);
  const [reorderedFields, setReorderedFields] = useState<CustomFieldDefinition[]>([]);
  
  // Client-side pagination state
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);

  // API hooks
  const {
    data: section,
    isLoading: isLoadingSection,
    error: sectionError,
  } = useGetCustomSectionByIdQuery(sectionId!, { skip: !sectionId });

  const {
    data: fields = [],
    isFetching: isLoadingFields,
    error: fieldsError,
    refetch: refetchFields,
  } = useGetCustomFieldBySectionIdQuery(
    { sectionId: sectionId! },
    { skip: !sectionId }
  );

  const [deleteField] = useDeleteCustomFieldMutation();
  const [reorderCustomFields] = useReorderCustomFieldsMutation();

  const totalFields = fields.length;

  // Handlers

  const handleAddField = () => {
    setEditingField(null);
    setShowFieldDialog(true);
  };

  const handleEditField = (fieldId: string | number) => {
    const field = fields.find(f => f.id === fieldId.toString());
    if (field) {
      setEditingField(field);
      setShowFieldDialog(true);
    }
  };

  const handleViewField = (fieldId: string | number) => {
    const field = fields.find(f => f.id === fieldId.toString());
    if (field) {
      setViewingField(field);
      setShowViewDialog(true);
    }
  };

  const handleDeleteField = (fieldId: string | number) => {
    setFieldToDelete(fieldId.toString());
    setDeleteConfirmOpen(true);
  };

  const confirmDeleteField = async () => {
    if (fieldToDelete && sectionId) {
      try {
        await deleteField({ sectionId, fieldId: fieldToDelete }).unwrap();
        toast.success('Field deleted successfully');
        refetchFields();
        setDeleteConfirmOpen(false);
        setFieldToDelete(null);
      } catch (error: any) {
        toast.error(error?.data?.message || 'Failed to delete field');
      }
    }
  };

  const handleFieldSaved = () => {
    setShowFieldDialog(false);
    setEditingField(null);
    refetchFields();
  };

  const handleBack = () => {
    navigate(-1);
  };

  const sectionFields = fields;

  // Reorder handlers
  const handleToggleReorderMode = () => {
    if (isReorderMode) {
      // Cancel reorder mode
      setIsReorderMode(false);
      setReorderedFields([]);
    } else {
      // Enter reorder mode
      setIsReorderMode(true);
      setReorderedFields([...sectionFields]);
    }
  };

  const handleMoveField = (fieldId: string, direction: 'up' | 'down') => {
    const currentIndex = reorderedFields.findIndex(field => field.id === fieldId);
    if (currentIndex === -1) return;

    const newFields = [...reorderedFields];
    const targetIndex = direction === 'up' ? currentIndex - 1 : currentIndex + 1;

    if (targetIndex >= 0 && targetIndex < newFields.length) {
      // Swap the fields
      [newFields[currentIndex], newFields[targetIndex]] = [newFields[targetIndex], newFields[currentIndex]];
      setReorderedFields(newFields);
    }
  };

  const handleSaveReorder = async () => {
    try {
      const fieldIds = reorderedFields.map(field => field.id);
      await reorderCustomFields({
        order: fieldIds,
      }).unwrap();
      
      toast.success('Fields reordered successfully');
      setIsReorderMode(false);
      setReorderedFields([]);
      refetchFields();
    } catch (error: any) {
      toast.error(error?.data?.message || 'Failed to reorder fields');
    }
  };

  const handleCancelReorder = () => {
    setIsReorderMode(false);
    setReorderedFields([]);
  };

  // Custom reorder table component for fields
  const ReorderTable: React.FC<{ fields: CustomFieldDefinition[] }> = ({ fields }) => (
    <Box sx={{ border: 1, borderColor: 'divider', borderRadius: 1 }}>
      {fields.map((field, index) => (
        <Box
          key={field.id}
          sx={{
            display: 'flex',
            alignItems: 'center',
            p: 2,
            borderBottom: index < fields.length - 1 ? 1 : 0,
            borderColor: 'divider',
            backgroundColor: 'background.paper',
            '&:hover': {
              backgroundColor: 'grey.50',
            },
          }}
        >
          <DragIndicatorIcon sx={{ color: 'grey.400', mr: 2 }} />
          
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', gap: 2 }}>
            <Typography variant="body1" sx={{ fontWeight: 500 }}>
              {field.label}
            </Typography>
            <Chip
              label={field.field_type.replace('_', ' ').toUpperCase()}
              size="small"
              variant="filled"
              color="primary"
            />
            <Chip
              label={`Order: ${field.order}`}
              size="small"
              variant="filled"
              color="secondary"
            />
            {field.is_mandatory && (
              <Chip
                label="Required"
                size="small"
                variant="filled"
                color="error"
              />
            )}
          </Box>

          <Box sx={{ display: 'flex', gap: 1 }}>
            <Button
              size="small"
              variant="outlined"
              onClick={() => handleMoveField(field.id, 'up')}
              disabled={index === 0}
              sx={{ minWidth: 'auto', px: 1 }}
            >
              ↑
            </Button>
            <Button
              size="small"
              variant="outlined"
              onClick={() => handleMoveField(field.id, 'down')}
              disabled={index === fields.length - 1}
              sx={{ minWidth: 'auto', px: 1 }}
            >
              ↓
            </Button>
          </Box>
        </Box>
      ))}
    </Box>
  );

  // Create a separate type for display data
  interface DisplayFieldData {
    id: string;
    label: string;
    field_type: string;
    render_type: string;
    list_master: string;
    is_mandatory: string;
    hint_text?: string;
    order: number;
  }

  // Format field data for table display
  const formatFieldData = (field: CustomFieldDefinition): DisplayFieldData => ({
    id: field.id,
    label: field.label,
    hint_text: field.hint_text,
    order: field.order,
    field_type: field.field_type.replace(/_/g, ' ').toUpperCase(),
    render_type: field.render_type ? field.render_type.replace(/_/g, ' ').toUpperCase() : '-',
    list_master: field.list_master_detail ? field.list_master_detail.name : '-',
    is_mandatory: field.is_mandatory ? 'Yes' : 'No',
  });

  const formattedFields = fields.map(formatFieldData);

  // Client-side pagination logic
  const totalCount = formattedFields.length;
  const startIndex = page * rowsPerPage;
  const endIndex = startIndex + rowsPerPage;
  const paginatedFields = formattedFields.slice(startIndex, endIndex);

  // Pagination handlers
  const handlePageChange = (newPage: number) => {
    setPage(newPage);
  };

  const handleRowsPerPageChange = (newRowsPerPage: number) => {
    setRowsPerPage(newRowsPerPage);
    setPage(0); // Reset to first page when changing rows per page
  };

  // Update table headers to match DisplayFieldData
  const displayTableHeaders: TableHeader<DisplayFieldData>[] = [
    { key: 'label', label: 'Field Name', sortable: true },
    { key: 'field_type', label: 'Field Type', sortable: true },
    { key: 'render_type', label: 'Render Type', sortable: false },
    { key: 'list_master', label: 'List Master', sortable: false },
    { key: 'is_mandatory', label: 'Required', sortable: true },
  ];

  if (isLoadingSection) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (sectionError || !section) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error">
          Failed to load section details. Please try again.
        </Alert>
        <Button
          startIcon={<ArrowBackIcon />}
          onClick={handleBack}
          sx={{ mt: 2 }}
        >
          Back to Custom Forms
        </Button>
      </Box>
    );
  }  

  return (
    <Box sx={{ p: 3 }}>
      {/* Header with breadcrumbs */}
      <Box sx={{ mb: 3 }}>
        <Breadcrumbs aria-label="breadcrumb" sx={{ mb: 2 }}>
          <Link
            color="inherit"
            href="#"
            onClick={(e) => {
              e.preventDefault();
              handleBack();
            }}
            sx={{ cursor: 'pointer' }}
          >
            Custom Forms
          </Link>
          <Typography color="text.primary">
            {section.name} - Fields
          </Typography>
        </Breadcrumbs>

        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
          <Box>
            <Typography variant="h4" gutterBottom>
              Manage Fields
            </Typography>
            <Typography variant="subtitle1" color="text.secondary">
              Section: {section.name} ({section.content_type})
            </Typography>
          </Box>
          <Box sx={{ display: 'flex', gap: 2 }}>
            <Button
              startIcon={<ArrowBackIcon />}
              onClick={handleBack}
              variant="outlined"
            >
              Back
            </Button>
            {!isReorderMode ? (
              <>
                <Button
                  variant="outlined"
                  startIcon={<SwapVertIcon />}
                  onClick={handleToggleReorderMode}
                  disabled={fields.length < 2}
                >
                  Reorder Fields
                </Button>
                <Button
                  variant="contained"
                  startIcon={<AddIcon />}
                  onClick={handleAddField}
                >
                  Add Field
                </Button>
              </>
            ) : (
              <>
                <Button
                  variant="outlined"
                  onClick={handleCancelReorder}
                >
                  Cancel
                </Button>
                <Button
                  variant="contained"
                  startIcon={<SaveIcon />}
                  onClick={handleSaveReorder}
                >
                  Save Order
                </Button>
              </>
            )}
          </Box>
        </Box>
      </Box>

      {/* Fields Table */}
      <Paper sx={{ p: 3 }}>
        <Typography variant="h6" gutterBottom>
          Custom Fields ({totalFields})
        </Typography>

        {fieldsError && (
          <Alert severity="error" sx={{ mb: 2 }}>
            Failed to load fields. Please try again.
          </Alert>
        )}

        {isReorderMode ? (
          <ReorderTable fields={reorderedFields} />
        ) : (
          <TableView
            data={paginatedFields}
            headerDetails={displayTableHeaders}
            loading={isLoadingFields}
            emptyMessage={
              <Box sx={{ p: 4, textAlign: 'center' }}>
                <Typography variant="h6" gutterBottom>
                  No fields created yet
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  Create your first field to start collecting custom data.
                </Typography>
                <Button
                  variant="contained"
                  startIcon={<AddIcon />}
                  onClick={handleAddField}
                >
                  Create First Field
                </Button>
              </Box>
            }
            rowKey={(field: any) => field.id}
            handleView={handleViewField}
            handleEdit={handleEditField}
            handleDelete={handleDeleteField}
            // Client-side pagination props
            page={page}
            rowsPerPage={rowsPerPage}
            totalCount={totalCount}
            rowsPerPageOptions={[5, 10, 25, 50]}
            onPageChange={handlePageChange}
            onRowsPerPageChange={handleRowsPerPageChange}
            disablePagination={false}
          />
        )}
      </Paper>

      {/* Field Builder Dialog */}
      {showFieldDialog && (
        <FieldBuilder
          open={showFieldDialog}
          onClose={() => setShowFieldDialog(false)}
          onSave={handleFieldSaved}
          field={editingField}
          sectionId={sectionId!}
          contentType={section.content_type}
        />
      )}

      {/* Field Viewer Dialog */}
      <FieldViewer
        open={showViewDialog}
        onClose={() => {
          setShowViewDialog(false);
          setViewingField(null);
        }}
        field={viewingField}
      />

      {/* Delete Confirmation Dialog */}
      <ConfirmDialog
        open={deleteConfirmOpen}
        title="Delete Field"
        content="Are you sure you want to delete this field? This action cannot be undone."
        onConfirm={confirmDeleteField}
        onCancel={() => {
          setDeleteConfirmOpen(false);
          setFieldToDelete(null);
        }}
      />
    </Box>
  );
};

export default CustomFieldsManager;