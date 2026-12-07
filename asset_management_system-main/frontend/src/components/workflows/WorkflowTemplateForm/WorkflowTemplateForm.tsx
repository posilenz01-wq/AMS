import InfoIcon from '@mui/icons-material/Info';
import EditIcon from '@mui/icons-material/Edit';
import DeleteIcon from '@mui/icons-material/Delete';
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  FormControl,
  FormHelperText,
  IconButton,
  MenuItem,
  Select,
  TextField,
  Tooltip,
  Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAutoPaginationNavigation } from '../../../utils/autoPaginationNavigation';
import {
  Role,
  useAssignRoleToWorkflowTemplateMutation,
  useGetRolesQuery,
  useGetWorkflowTemplateRolesQuery,
  useRemoveRoleFromWorkflowTemplateMutation
} from '../../../store/api/roleApi';
import { useGetWorkflowEventsQuery } from '../../../store/api/workflowEventApi';
import { useGetWorkflowEntitiesQuery } from '../../../store/api/workflowEntityApi';
import {
  WorkflowTemplate,
  WorkflowTemplateCreateInput,
  WorkflowTemplateUpdateInput,
  useCreateWorkflowTemplateMutation,
  useUpdateWorkflowTemplateMutation
} from '../../../store/api/workflowTemplateApi';
import ConditionBuilder from '../ConditionBuilder';
import { WorkflowCondition, useGetWorkflowConditionsQuery, useDeleteConditionMutation } from '../../../store/api/workflowConditionApi';
import AutocompleteSelect from '../../common/AutoCompleteSelect/AutoCompleteSelect';
import { parseApiError } from '@/utils/apiFieldErrors';
import styles from './WorkflowTemplateForm.module.scss';

interface WorkflowTemplateFormProps {
  template?: WorkflowTemplate;
  isEdit?: boolean;
  initialEntityType?: string;
}

const WorkflowTemplateForm: React.FC<WorkflowTemplateFormProps> = ({ template, isEdit = false, initialEntityType }) => {
  const navigate = useNavigate();
  
  // Auto pagination navigation
  const { backToListing } = useAutoPaginationNavigation(navigate, '/workflow-templates');
  
  // Form state
  const [name, setName] = useState<string>('');
  const [description, setDescription] = useState<string>('');
  const [eventType, setEventType] = useState<string>('');
  const [entityType, setEntityType] = useState<string>('');
  const [selectedRoles, setSelectedRoles] = useState<Role[]>([]);
  const [showConditionBuilder, setShowConditionBuilder] = useState<boolean>(false);
  const [conditions, setConditions] = useState<Partial<WorkflowCondition>[]>([]);
  const [editingConditionIndex, setEditingConditionIndex] = useState<number | null>(null);
  
  // Validation state
  const [nameError, setNameError] = useState<string>('');
  const [eventTypeError, setEventTypeError] = useState<string>('');
  const [entityTypeError, setEntityTypeError] = useState<string>('');
  const [submitError, setSubmitError] = useState<string>('');
  
  // API queries and mutations
  const [createTemplate, { isLoading: isCreating }] = useCreateWorkflowTemplateMutation();
  const [updateTemplate, { isLoading: isUpdating }] = useUpdateWorkflowTemplateMutation();
  const { data: events, isLoading: isLoadingEvents } = useGetWorkflowEventsQuery(
    {
      dropdown: true,
      entity_type: entityType || undefined,
    },
    { skip: !entityType }
  );
  const { data: entities, isLoading: isLoadingEntities } = useGetWorkflowEntitiesQuery({
    dropdown: true,
  });
  const { data: roles, isLoading: isLoadingRoles } = useGetRolesQuery({
    dropdown: true,
  });
  
  // Role assignment mutations
  const [assignRole, { isLoading: isAssigningRole }] = useAssignRoleToWorkflowTemplateMutation();
  const [removeRole, { isLoading: isRemovingRole }] = useRemoveRoleFromWorkflowTemplateMutation();
  const [deleteCondition, { isLoading: isDeletingCondition }] = useDeleteConditionMutation();
  
  // Get assigned roles if editing
  const { data: assignedRoles } = useGetWorkflowTemplateRolesQuery(
    template?.id || '',
    { skip: !isEdit || !template }
  );

  // Get existing conditions if editing
  const { data: existingConditions } = useGetWorkflowConditionsQuery(
    template?.id || '',
    { skip: !isEdit || !template }
  );
  
  // Set initial form values if editing
  useEffect(() => {
    if (isEdit && template) {
      setName(template.name);
      setDescription(template.description || '');
      setEventType(template.event_type || '');
      setEntityType(template.entity_type || '');
    }
  }, [isEdit, template]);
  
  // Set assigned roles when data is loaded
  useEffect(() => {
    if (assignedRoles?.results && Array.isArray(assignedRoles.results) && roles) {
      const roleMap = new Map(roles.map(role => [role.id, role]));
      
      const mappedRoles = assignedRoles.results
        .map(assignment => roleMap.get(assignment.role))
        .filter(role => role !== undefined) as Role[];
      
      setSelectedRoles(mappedRoles);
    }
  }, [assignedRoles, roles]);

  // Set existing conditions when data is loaded
  useEffect(() => {
    if (existingConditions?.results && Array.isArray(existingConditions.results)) {
      setConditions(existingConditions.results);
    }
  }, [existingConditions]);
  
  // Validate form
  const validateForm = (): boolean => {
    let isValid = true;
    
    // Validate name
    if (!name.trim()) {
      setNameError('Name is required');
      isValid = false;
    } else if (name.length > 100) {
      setNameError('Name must be less than 100 characters');
      isValid = false;
    } else {
      setNameError('');
    }
    
    // Validate event type
    if (!eventType) {
      setEventTypeError('Event type is required');
      isValid = false;
    } else {
      setEventTypeError('');
    }
    
    // Validate entity type
    if (!entityType) {
      setEntityTypeError('Entity type is required');
      isValid = false;
    } else {
      setEntityTypeError('');
    }
    
    return isValid;
  };
  

  // Handle condition builder toggle
  const toggleConditionBuilder = () => {
    // Reset editing state when toggling
    if (showConditionBuilder) {
      setEditingConditionIndex(null);
    }
    setShowConditionBuilder(!showConditionBuilder);
  };

  // Handle add conditions button click - show condition builder and automatically start adding
  const handleAddConditionsClick = () => {
    setShowConditionBuilder(true);
    setEditingConditionIndex(null);
  };

  // Handle conditions change
  const handleConditionsChange = (newConditions: Partial<WorkflowCondition>[]) => {
    setConditions(newConditions);
  };

  // Handle entity type change
  const handleEntityTypeChange = (newEntityType: string) => {
    setEntityType(newEntityType);
    setConditions([]);
    setShowConditionBuilder(false);
    setEditingConditionIndex(null);
  };

  // Handle event type change
  const handleEventTypeChange = (newEventType: string) => {
    setEventType(newEventType);
    setConditions([]);
    setShowConditionBuilder(false);
    setEditingConditionIndex(null);
  };

  // Handle condition deletion from preview
  const handleDeleteConditionFromPreview = async (conditionId: string, index: number) => {
    if (isEdit && template && conditionId) {
      try {
        await deleteCondition(conditionId).unwrap();
        // Remove from local state
        const updatedConditions = conditions.filter((_, i) => i !== index);
        setConditions(updatedConditions);
      } catch (error) {
        console.error('Error deleting condition:', error);
      }
    } else {
      // For creation mode, just remove from local state
      const updatedConditions = conditions.filter((_, i) => i !== index);
      setConditions(updatedConditions);
    }
  };

  // Handle condition editing from preview - delegate to ConditionBuilder
  const handleEditConditionFromPreview = (index: number) => {
    // Set the editing index and show the condition builder
    setEditingConditionIndex(index);
    setShowConditionBuilder(true);
  };

  // Handle form submission
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!validateForm()) {
      return;
    }

    setSubmitError('');

    try {
      if (isEdit && template) {
        // Update existing template
        const updateData: WorkflowTemplateUpdateInput = {
          name,
          description: description || undefined,
          event_type: eventType,
          entity_type: entityType,
          conditions: conditions.length > 0 ? conditions.map(condition => ({
            field_name: condition.field_name!,
            operator: condition.operator!,
            value: condition.value!,
            condition_type: condition.condition_type!,
            order: condition.order || 0
          })) : []
        };
        
        const result = await updateTemplate({
          id: template.id,
          template: updateData
        }).unwrap();
        
        // Update role assignments
        if (assignedRoles?.results && Array.isArray(assignedRoles.results)) {
          // Get current role IDs
          const currentRoleIds = assignedRoles.results.map(assignment => assignment.role);
          // Get selected role IDs
          const selectedRoleIds = selectedRoles.map(role => role.id);
          
          // Roles to add
          const rolesToAdd = selectedRoleIds.filter(id => !currentRoleIds.includes(id));
          // Roles to remove
          const rolesToRemove = assignedRoles.results
            .filter(assignment => !selectedRoleIds.includes(assignment.role))
            .map(assignment => assignment.id);
          
          // Add new roles
          for (const roleId of rolesToAdd) {
            await assignRole({ workflowTemplateId: template.id, roleId }).unwrap();
          }
          
          // Remove roles
          for (const roleId of rolesToRemove) {
            await removeRole({ workflowTemplateId: template.id, roleId }).unwrap();
          }
        }
        
        navigate(`/workflow-templates/${template.id}`);
      } else {
        // Create new template
        const createData: WorkflowTemplateCreateInput = {
          name,
          description: description || undefined,
          event_type: eventType,
          entity_type: entityType,
          conditions: conditions.length > 0 ? conditions.map(condition => ({
            field_name: condition.field_name!,
            operator: condition.operator!,
            value: condition.value!,
            field_value: condition.field_value!,
            condition_type: condition.condition_type!,
            order: condition.order || 0
          })) : []
        };
        
        const result = await createTemplate(createData).unwrap();
        
        // Assign roles
        for (const role of selectedRoles) {
          await assignRole({
            workflowTemplateId: result.id,
            roleId: role.id,
            description: `${role.name} can initiate this workflow`
          }).unwrap();
        }
        
        navigate(`/workflow-templates/${result.id}`);
      }
    } catch (err: unknown) {
      console.error('Error saving workflow template:', err);
      const { fieldErrors, message } = parseApiError(err);
      if (fieldErrors.name) setNameError(fieldErrors.name);
      if (fieldErrors.event_type) setEventTypeError(fieldErrors.event_type);
      if (fieldErrors.entity_type) setEntityTypeError(fieldErrors.entity_type);
      if (Object.keys(fieldErrors).length === 0) {
        setSubmitError(message || `Failed to ${isEdit ? 'update' : 'create'} workflow template. Please try again.`);
      }
    }
  };
  
  // Handle cancel
  const handleCancel = () => {
    if (isEdit && template) {
      navigate(`/workflow-templates/${template.id}`);
    } else {
      // Use auto pagination navigation to restore saved state
      backToListing();
    }
  };
  
  const isLoading = isCreating || isUpdating || isAssigningRole || isRemovingRole || isDeletingCondition;

  return (
    <div className={styles.workflowFormContainer}>
      {submitError && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {submitError}
        </Alert>
      )}

      <form onSubmit={handleSubmit} className={styles.formContent}>
        {/* Basic Information Section */}
        <div className={styles.formSection}>
          <div className={styles.sectionHeader}>
            <Typography variant="h5" className={styles.sectionTitle}>
              Basic Information
            </Typography>
          </div>
          
          <div className={styles.fieldWrapper}>
            <div className={styles.formField}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Workflow Name*
              </Typography>
              <TextField
                fullWidth
                placeholder="Workflow Name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                error={!!nameError}
                helperText={nameError || 'Enter a descriptive name for this workflow template'}
                required
                disabled={isLoading}
                variant="outlined"
                size="small"
              />
            </div>
            
            <div className={styles.formField}>
            </div>
          </div>

          <div className={styles.fieldWrapper}>
            <div className={styles.formField}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Description
              </Typography>
              <TextField
                fullWidth
                placeholder="Description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                multiline
                rows={3}
                disabled={isLoading}
                variant="outlined"
                size="small"
                helperText="Optional description for this workflow template"
              />
            </div>
          </div>
        </div>

        {/* Configuration Section */}
        <div className={styles.formSection}>
          <div className={styles.sectionHeader}>
            <Typography variant="h5" className={styles.sectionTitle}>
              Workflow Configuration
            </Typography>
          </div>
          
          <div className={styles.fieldWrapper}>
            <div className={styles.formField}>
              <FormControl fullWidth error={!!entityTypeError} size="small">
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Entity Type *
                </Typography>
                <Select
                  labelId="entity-type-select-label"
                  value={entityType}
                  onChange={(e) => handleEntityTypeChange(e.target.value)}
                  placeholder="Entity Type *"
                  disabled={isLoading || isEdit}
                  required
                >
                  {isLoadingEntities ? (
                    <MenuItem value="">
                      <CircularProgress size={20} />
                    </MenuItem>
                  ) : entities && entities.length > 0 ? (
                    entities.map((entity) => (
                      <MenuItem key={entity.value} value={entity.value}>
                        {entity.label}
                      </MenuItem>
                    ))
                  ) : (
                    <MenuItem value="">No entity types available</MenuItem>
                  )}
                </Select>
                {entityTypeError && <FormHelperText>{entityTypeError}</FormHelperText>}
                <FormHelperText>
                  Select the entity type this workflow applies to
                </FormHelperText>
              </FormControl>
            </div>
            
            <div className={styles.formField}>
              <FormControl fullWidth error={!!eventTypeError} size="small">
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Event Type *
                  <Tooltip
                    title="Select the event type that will trigger this workflow"
                    placement="top"
                  >
                    <InfoIcon fontSize="small" sx={{ ml: 0.5, verticalAlign: 'middle' }} />
                  </Tooltip>
                </Typography>
                <Select
                  labelId="event-type-select-label"
                  value={eventType}
                  onChange={(e) => handleEventTypeChange(e.target.value)}
                  label="Event Type *"
                  disabled={isLoading || isLoadingEvents}
                  required
                >
                  {isLoadingEvents ? (
                    <MenuItem value="">
                      <CircularProgress size={20} />
                    </MenuItem>
                  ) : events && events.length > 0 ? (
                    events.map((event) => (
                      <MenuItem key={event.value} value={event.value}>
                        <Box>
                          <Typography variant="body2">{event.label}</Typography>
                          {event.description && (
                            <Typography variant="caption" color="text.secondary">
                              {event.description}
                            </Typography>
                          )}
                        </Box>
                      </MenuItem>
                    ))
                  ) : (
                    <MenuItem value="">No event types available</MenuItem>
                  )}
                </Select>
                {eventTypeError && <FormHelperText error>{eventTypeError}</FormHelperText>}
                <FormHelperText>
                  Select the event type that will trigger this workflow
                </FormHelperText>
              </FormControl>
            </div>
          </div>
        </div>

        {/* Role Assignment Section */}
        <div className={styles.formSection}>
          <div className={styles.sectionHeader}>
            <Typography variant="h6" className={styles.sectionTitle}>
              Role Assignment
              <Tooltip title="Select roles that can initiate this workflow" placement="top">
                <InfoIcon fontSize="small" sx={{ ml: 1, verticalAlign: 'middle' }} />
              </Tooltip>
            </Typography>
          </div>
          
          <div className={styles.fieldWrapper}>
            <div className={styles.formField}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Assigned Roles
              </Typography>
              <AutocompleteSelect
                fullwidth
                multiple
                placeholder="Select roles that can initiate this workflow"
                options={(roles || []).map(role => ({ label: role.name, value: role.id }))}
                value={selectedRoles.map(role => role.id)}
                onChange={(value) => {
                  const selectedIds = Array.isArray(value) ? value : [value];
                  const newSelectedRoles = (roles || []).filter(role => selectedIds.includes(role.id));
                  setSelectedRoles(newSelectedRoles);
                }}
                loading={isLoadingRoles}
                disabled={isLoading}
                height={40}
              />
              <FormHelperText sx={{ mt: 1, fontSize: '12px', color: 'text.secondary' }}>
                Select the roles that will be allowed to initiate this workflow
              </FormHelperText>
            </div>
          </div>
        </div>

        {/* Workflow Conditions Section */}
        <div className={styles.formSection}>
          <div className={styles.sectionHeader}>
            <Typography variant="h6" className={styles.sectionTitle}>
              Workflow Conditions
              <Tooltip title="Add conditions to make this workflow conditional. Leave empty for unconditional workflow." placement="top">
                <InfoIcon fontSize="small" sx={{ ml: 1, verticalAlign: 'middle' }} />
              </Tooltip>
            </Typography>
            <Button
              variant="outlined"
              onClick={showConditionBuilder ? toggleConditionBuilder : handleAddConditionsClick}
              disabled={isLoading || !entityType || !eventType}
              size="small"
              className={styles.conditionToggleBtn}
            >
              {showConditionBuilder ? 'Hide Conditions' : 'Add Conditions'}
            </Button>
          </div>

          {/* Show current conditions in edit mode even when condition builder is collapsed */}
          {isEdit && conditions.length > 0 && !showConditionBuilder && entityType && eventType && (
            <div className={styles.currentConditionsDisplay}>
              <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
                Current Conditions ({conditions.length})
              </Typography>
              <div className={styles.conditionsPreview}>
                {conditions.map((condition, index) => (
                  <div key={condition.id || index} className={styles.conditionPreviewItem}>
                    <div className={styles.conditionPreviewContent}>
                      <span className={styles.fieldName}>
                        {condition.field_label || condition.field_name}
                      </span>
                      <span className={styles.operator}>
                        {condition.operator_name || condition.operator}
                      </span>
                      <span className={styles.value}>
                        "{condition.display_value || condition.value}"
                      </span>
                    </div>
                    <div className={styles.conditionMeta}>
                      <div className={styles.conditionType}>
                        {condition.condition_type || 'condition'}
                      </div>
                      <div className={styles.conditionActions}>
                        <IconButton
                          size="small"
                          onClick={() => handleEditConditionFromPreview(index)}
                          disabled={isLoading}
                          className={styles.editButton}
                          title="Edit condition"
                        >
                          <EditIcon fontSize="small" />
                        </IconButton>
                        <IconButton
                          size="small"
                          onClick={() => handleDeleteConditionFromPreview(condition.id || '', index)}
                          disabled={isLoading}
                          className={styles.deleteButton}
                          title="Delete condition"
                        >
                          <DeleteIcon fontSize="small" />
                        </IconButton>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {showConditionBuilder && entityType && eventType && (
            <div className={styles.conditionBuilderWrapper}>
              <ConditionBuilder
                workflowTemplateId={template?.id}
                entityType={entityType}
                eventType={eventType}
                isCreating={!isEdit}
                onConditionsChange={handleConditionsChange}
                initialConditions={conditions as WorkflowCondition[]}
                editingConditionIndex={editingConditionIndex}
                autoStartAdding={editingConditionIndex === null && showConditionBuilder}
                onEditingComplete={() => {
                  setEditingConditionIndex(null);
                  setShowConditionBuilder(false);
                }}
              />
            </div>
          )}

          {!entityType || !eventType ? (
            <Typography variant="body2" color="textSecondary" className={styles.helperText}>
              Please select an entity type and event type first to manage conditions.
            </Typography>
          ) : null}

          {conditions.length > 0 && !isEdit && (
            <div className={styles.conditionsSummary}>
              <Typography variant="body2" color="textSecondary">
                {conditions.length} condition{conditions.length > 1 ? 's' : ''} configured
              </Typography>
            </div>
          )}
        </div>
      </form>

      {/* Sticky Footer */}
      <div className={styles.stickyFooter}>
        <Button
          variant="outlined"
          onClick={handleCancel}
          disabled={isLoading}
        >
          Cancel
        </Button>
        <Button
          onClick={handleSubmit}
          variant="contained"
          color="primary"
          disabled={isLoading}
          className="button button__solid--primary"
        >
          {isLoading ? (
            <CircularProgress size={24} />
          ) : (
            isEdit ? 'Update Workflow' : 'Create Workflow'
          )}
        </Button>
      </div>
    </div>
  );
};

export default WorkflowTemplateForm;