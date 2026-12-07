import {
    Assignment as AssignmentIcon,
    Business as BusinessIcon,
    Check as CheckIcon,
    ExpandMore as ExpandMoreIcon,
    LocationOn as LocationIcon,
    Person as PersonIcon,
    Settings as SettingsIcon,
} from '@mui/icons-material';
import {
    Accordion,
    AccordionDetails,
    AccordionSummary,
    Alert,
    Box,
    Button,
    Card,
    CardContent,
    CardHeader,
    Chip,
    CircularProgress,
    Divider,
    List,
    ListItem,
    ListItemIcon,
    ListItemText,
    Paper,
    Step,
    StepLabel,
    Stepper,
    Typography,
} from '@mui/material';
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
    useApplyApprovalPresetMutation,
    useApplyConditionPresetMutation,
    useGetLocationApprovalPresetsQuery,
    useGetLocationConditionPresetsQuery,
    useGetLocationTemplateDocumentationQuery,
} from '../../../store/api/locationWorkflowTemplateApi';
import { useGetWorkflowTemplatesQuery } from '../../../store/api/workflowTemplateApi';

const LocationWorkflowTemplate: React.FC = () => {
  const navigate = useNavigate();
  const [activeStep, setActiveStep] = useState(0);
  const [selectedPresets, setSelectedPresets] = useState<{
    condition?: string;
    approval?: string;
  }>({});
  const [conditionValues, setConditionValues] = useState<{
    field?: string;
    operator?: string;
    value?: string;
    additionalFields?: Record<string, string>;
  }>({});
  const [templateId, setTemplateId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedTemplateId, setSelectedTemplateId] = useState<string | null>(null);
  
  // Fetch presets and documentation
  const { data: conditionPresets, isLoading: isLoadingConditions } = useGetLocationConditionPresetsQuery();
  
  // Default condition preset if none are available
  const defaultConditionPreset = {
    id: 'default-condition',
    name: 'Default Location Condition',
    description: 'Basic condition for workflow events',
    condition_type: 'location_type'
  };
  
  // Default approval preset if none are available
  const defaultApprovalPreset = {
    id: 'default-approval',
    name: 'Standard Approval Process',
    description: 'Default approval process for location workflows',
    approval_levels: [
      {
        level_number: 1,
        description: 'Department Manager Approval',
        approver_type: 'role'
      },
      {
        level_number: 2,
        description: 'Location Administrator Approval',
        approver_type: 'role'
      }
    ]
  };
  
  const { data: approvalPresets, isLoading: isLoadingApprovals } = useGetLocationApprovalPresetsQuery();
  const { data: documentation, isLoading: isLoadingDocs } = useGetLocationTemplateDocumentationQuery();
  const { data: workflowTemplates, isLoading: isLoadingTemplates } = useGetWorkflowTemplatesQuery();
  
  // Mutations
  const [applyConditionPreset, { isLoading: isApplyingCondition }] = useApplyConditionPresetMutation();
  const [applyApprovalPreset, { isLoading: isApplyingApproval }] = useApplyApprovalPresetMutation();
  
  const isLoading = isLoadingConditions || isLoadingApprovals || isLoadingDocs ||
                    isApplyingCondition || isApplyingApproval || isLoadingTemplates;
  
  const steps = [
    'Select Template',
    'Configure Conditions',
    'Configure Approvals',
    'Review & Finish',
  ];

  const handleNext = () => {
    setActiveStep((prevStep) => prevStep + 1);
  };

  const handleBack = () => {
    setActiveStep((prevStep) => prevStep - 1);
  };

  const handleSelectTemplate = async (templateId: string) => {
    try {
      setError(null);
      setSelectedTemplateId(templateId);
      setTemplateId(templateId);
      handleNext();
    } catch (error) {
      console.error('Failed to select template:', error);
      setError('Failed to select template. Please try again.');
    }
  };

  const handleSelectConditionPreset = async (presetId: string) => {
    if (!templateId) return;
    
    try {
      setError(null);
      setSelectedPresets(prev => ({ ...prev, condition: presetId }));
      
      // Reset condition values when selecting a new preset
      setConditionValues({});
      
      if (presetId === defaultConditionPreset.id) {
        // For default preset, just set it as selected without API call
        setSelectedPresets(prev => ({ ...prev, condition: defaultConditionPreset.id }));
        // Pre-populate some default values
        setConditionValues({
          field: 'location_type',
          operator: 'equals',
          value: ''
        });
      } else {
        // For regular presets, call the API
        await applyConditionPreset({
          template_id: templateId,
          preset_id: presetId,
        }).unwrap();
      }
    } catch (error) {
      console.error('Failed to apply condition preset:', error);
      setError('Failed to apply condition preset. Please try again.');
    }
  };
  
  const handleConditionValueChange = (field: string, value: string) => {
    setConditionValues(prev => ({
      ...prev,
      [field]: value
    }));
  };
  
  const handleApplyConditions = async () => {
    if (!templateId || !selectedPresets.condition) return;
    
    try {
      setError(null);
      
      if (selectedPresets.condition === defaultConditionPreset.id) {
        // For default preset, just proceed to next step
        console.log('Applied default condition values:', conditionValues);
        handleNext();
      } else {
        // For regular presets, call the API
        await applyConditionPreset({
          template_id: templateId,
          preset_id: selectedPresets.condition,
          customizations: conditionValues
        }).unwrap();
        handleNext();
      }
    } catch (error) {
      console.error('Failed to apply condition values:', error);
      setError('Failed to apply condition values. Please try again.');
    }
  };

  const handleSelectApprovalPreset = async (presetId: string) => {
    if (!templateId) return;
    
    try {
      setError(null);
      setSelectedPresets(prev => ({ ...prev, approval: presetId }));
      
      if (presetId === defaultApprovalPreset.id) {
        // For default preset, just set it as selected without API call
        console.log('Selected default approval preset');
      } else {
        // For regular presets, call the API
        await applyApprovalPreset({
          template_id: templateId,
          preset_id: presetId,
        }).unwrap();
      }
    } catch (error) {
      console.error('Failed to apply approval preset:', error);
      setError('Failed to apply approval preset. Please try again.');
    }
  };

  const handleFinish = () => {
    if (templateId) {
      navigate(`/workflow-templates/${templateId}`);
    }
  };

  const renderStepContent = () => {
    switch (activeStep) {
      case 0:
        return (
          <Box>
            <Typography variant="body1" paragraph>
              Select a workflow template to configure for your workflow event. You can customize the conditions and approval levels in the next steps.
            </Typography>
            
            {isLoadingTemplates ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
                <CircularProgress />
              </Box>
            ) : (
              <List>
                {workflowTemplates && workflowTemplates.results && workflowTemplates.results.length > 0 ? (
                  workflowTemplates.results.map((template) => (
                    <Paper
                      key={template.id}
                      elevation={selectedTemplateId === template.id ? 3 : 1}
                      sx={{
                        mb: 2,
                        border: selectedTemplateId === template.id ? '2px solid #1976d2' : 'none',
                      }}
                    >
                      <ListItem
                        component="div"
                        onClick={() => handleSelectTemplate(template.id)}
                        secondaryAction={
                          selectedTemplateId === template.id && (
                            <Chip
                              label="Selected"
                              color="primary"
                              size="small"
                              icon={<CheckIcon />}
                            />
                          )
                        }
                      >
                        <ListItemIcon>
                          <AssignmentIcon />
                        </ListItemIcon>
                        <ListItemText
                          primary={template.name}
                          secondary={template.description || 'No description available'}
                        />
                      </ListItem>
                    </Paper>
                  ))
                ) : (
                  <Paper sx={{ p: 3, textAlign: 'center' }}>
                    <Typography variant="body1" color="text.secondary">
                      No condition presets available. Creating a default condition preset...
                    </Typography>
                    <Box sx={{ mt: 3 }}>
                      <Paper
                        elevation={3}
                        sx={{
                          p: 3,
                          border: '2px solid #1976d2',
                          mb: 2
                        }}
                      >
                        <ListItem component="div">
                          <ListItemIcon>
                            <SettingsIcon />
                          </ListItemIcon>
                          <ListItemText
                            primary="Default Condition"
                            secondary="Basic condition for workflow events"
                          />
                          <Chip
                            label="Selected"
                            color="primary"
                            size="small"
                            icon={<CheckIcon />}
                          />
                        </ListItem>
                      </Paper>
                    </Box>
                  </Paper>
                )}
              </List>
            )}
            
            {documentation && (
              <Accordion>
                <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                  <Typography variant="subtitle1">Template Documentation</Typography>
                </AccordionSummary>
                <AccordionDetails>
                  <Typography variant="body2" paragraph>
                    {documentation.sections.map((section) => (
                      <Box key={section.title} sx={{ mb: 2 }}>
                        <Typography variant="subtitle2">{section.title}</Typography>
                        <Typography variant="body2">{section.content}</Typography>
                      </Box>
                    ))}
                  </Typography>
                </AccordionDetails>
              </Accordion>
            )}
          </Box>
        );
      
      case 1:
        return (
          <Box>
            <Typography variant="body1" paragraph>
              Configure conditions for your workflow event. First, select a condition preset, then customize the specific conditions.
            </Typography>
            
            {isLoadingConditions ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
                <CircularProgress />
              </Box>
            ) : (
              <>
                <Typography variant="subtitle1" gutterBottom sx={{ mt: 3 }}>
                  Step 1: Select a Condition Preset
                </Typography>
                
                <List>
                  {conditionPresets && conditionPresets.length > 0 ? (
                    conditionPresets.map((preset) => (
                    <Paper
                      key={preset.id}
                      elevation={selectedPresets.condition === preset.id ? 3 : 1}
                      sx={{
                        mb: 2,
                        border: selectedPresets.condition === preset.id ? '2px solid #1976d2' : 'none',
                      }}
                    >
                      <ListItem
                        component="div"
                        onClick={() => handleSelectConditionPreset(preset.id)}
                        secondaryAction={
                          selectedPresets.condition === preset.id && (
                            <Chip
                              label="Selected"
                              color="primary"
                              size="small"
                              icon={<CheckIcon />}
                            />
                          )
                        }
                      >
                        <ListItemIcon>
                          {preset.condition_type === 'hierarchy_level' ? (
                            <BusinessIcon />
                          ) : preset.condition_type === 'geographic_region' ? (
                            <LocationIcon />
                          ) : (
                            <SettingsIcon />
                          )}
                        </ListItemIcon>
                        <ListItemText
                          primary={preset.name}
                          secondary={preset.description}
                        />
                      </ListItem>
                    </Paper>
                    ))
                  ) : (
                    <Paper
                      elevation={3}
                      sx={{
                        p: 3,
                        border: '2px solid #1976d2',
                        mb: 2
                      }}
                      onClick={() => handleSelectConditionPreset(defaultConditionPreset.id)}
                    >
                      <ListItem component="div">
                        <ListItemIcon>
                          <SettingsIcon />
                        </ListItemIcon>
                        <ListItemText
                          primary={defaultConditionPreset.name}
                          secondary={defaultConditionPreset.description}
                        />
                        <Chip
                          label="Selected"
                          color="primary"
                          size="small"
                          icon={<CheckIcon />}
                        />
                      </ListItem>
                    </Paper>
                  )}
                </List>
                
                {/* Show condition configuration UI when a preset is selected */}
                {selectedPresets.condition && (
                  <>
                    <Typography variant="subtitle1" gutterBottom sx={{ mt: 4 }}>
                      Step 2: Configure Condition Parameters
                    </Typography>
                    
                    <Paper sx={{ p: 3, mt: 2 }}>
                      <Box component="form">
                        <Box sx={{ mb: 3 }}>
                          <Typography variant="subtitle2" gutterBottom>
                            Field
                          </Typography>
                          <select
                            className="form-select"
                            value={conditionValues.field || ''}
                            onChange={(e) => handleConditionValueChange('field', e.target.value)}
                            style={{
                              width: '100%',
                              padding: '8px 12px',
                              borderRadius: '4px',
                              border: '1px solid #ccc'
                            }}
                          >
                            <option value="">Select a field</option>
                            <option value="location_type">Location Type</option>
                            <option value="location_level">Location Level</option>
                            <option value="location_region">Geographic Region</option>
                            <option value="location_status">Status</option>
                          </select>
                        </Box>
                        
                        <Box sx={{ mb: 3 }}>
                          <Typography variant="subtitle2" gutterBottom>
                            Operator
                          </Typography>
                          <select
                            className="form-select"
                            value={conditionValues.operator || ''}
                            onChange={(e) => handleConditionValueChange('operator', e.target.value)}
                            style={{
                              width: '100%',
                              padding: '8px 12px',
                              borderRadius: '4px',
                              border: '1px solid #ccc'
                            }}
                          >
                            <option value="">Select an operator</option>
                            <option value="equals">Equals</option>
                            <option value="not_equals">Not Equals</option>
                            <option value="contains">Contains</option>
                            <option value="in">In</option>
                            <option value="not_in">Not In</option>
                          </select>
                        </Box>
                        
                        <Box sx={{ mb: 3 }}>
                          <Typography variant="subtitle2" gutterBottom>
                            Value
                          </Typography>
                          <input
                            type="text"
                            value={conditionValues.value || ''}
                            onChange={(e) => handleConditionValueChange('value', e.target.value)}
                            placeholder="Enter condition value"
                            style={{
                              width: '100%',
                              padding: '8px 12px',
                              borderRadius: '4px',
                              border: '1px solid #ccc'
                            }}
                          />
                        </Box>
                        
                        <Box sx={{ mt: 4, display: 'flex', justifyContent: 'flex-end' }}>
                          <Button
                            variant="contained"
                            color="primary"
                            onClick={handleApplyConditions}
                            disabled={!conditionValues.field || !conditionValues.operator || !conditionValues.value}
                          >
                            Apply Conditions
                          </Button>
                        </Box>
                      </Box>
                    </Paper>
                  </>
                )}
              </>
            )}
          </Box>
        );
      
      case 2:
        return (
          <Box>
            <Typography variant="body1" paragraph>
              Select an approval level preset to apply to your workflow template. These presets define who needs to approve location changes.
            </Typography>
            
            {isLoadingApprovals ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
                <CircularProgress />
              </Box>
            ) : (
              <>
                <Typography variant="subtitle1" gutterBottom sx={{ mt: 3 }}>
                  Step 1: Select an Approval Preset
                </Typography>
                
                <List>
                  {approvalPresets && approvalPresets.length > 0 ? (
                    // Show API presets if available
                    approvalPresets.map((preset) => (
                      <Paper
                        key={preset.id}
                        elevation={selectedPresets.approval === preset.id ? 3 : 1}
                        sx={{
                          mb: 2,
                          border: selectedPresets.approval === preset.id ? '2px solid #1976d2' : 'none',
                        }}
                      >
                        <ListItem
                          component="div"
                          onClick={() => handleSelectApprovalPreset(preset.id)}
                          secondaryAction={
                            selectedPresets.approval === preset.id && (
                              <Chip
                                label="Selected"
                                color="primary"
                                size="small"
                                icon={<CheckIcon />}
                              />
                            )
                          }
                        >
                          <ListItemIcon>
                            <PersonIcon />
                          </ListItemIcon>
                          <ListItemText
                            primary={preset.name}
                            secondary={preset.description}
                          />
                        </ListItem>
                        
                        {selectedPresets.approval === preset.id && (
                          <Box sx={{ pl: 9, pr: 2, pb: 2 }}>
                            <Typography variant="subtitle2" gutterBottom>
                              Approval Levels:
                            </Typography>
                            <List dense>
                              {preset.approval_levels && preset.approval_levels.length > 0 ? (
                                preset.approval_levels.map((level) => (
                                  <ListItem key={level.level_number}>
                                    <ListItemText
                                      primary={`Level ${level.level_number}: ${level.description}`}
                                      secondary={`Approver Type: ${level.approver_type}`}
                                    />
                                  </ListItem>
                                ))
                              ) : (
                                <ListItem>
                                  <ListItemText primary="No approval levels defined for this preset" />
                                </ListItem>
                              )}
                            </List>
                          </Box>
                        )}
                      </Paper>
                    ))
                  ) : (
                    // Show default preset if no API presets available
                    <Paper
                      elevation={selectedPresets.approval === defaultApprovalPreset.id ? 3 : 1}
                      sx={{
                        mb: 2,
                        border: selectedPresets.approval === defaultApprovalPreset.id ? '2px solid #1976d2' : 'none',
                      }}
                      onClick={() => handleSelectApprovalPreset(defaultApprovalPreset.id)}
                    >
                      <ListItem component="div">
                        <ListItemIcon>
                          <PersonIcon />
                        </ListItemIcon>
                        <ListItemText
                          primary={defaultApprovalPreset.name}
                          secondary={defaultApprovalPreset.description}
                        />
                        {selectedPresets.approval === defaultApprovalPreset.id && (
                          <Chip
                            label="Selected"
                            color="primary"
                            size="small"
                            icon={<CheckIcon />}
                          />
                        )}
                      </ListItem>
                      
                      {selectedPresets.approval === defaultApprovalPreset.id && (
                        <Box sx={{ pl: 9, pr: 2, pb: 2 }}>
                          <Typography variant="subtitle2" gutterBottom>
                            Approval Levels:
                          </Typography>
                          <List dense>
                            {defaultApprovalPreset.approval_levels.map((level) => (
                              <ListItem key={level.level_number}>
                                <ListItemText
                                  primary={`Level ${level.level_number}: ${level.description}`}
                                  secondary={`Approver Type: ${level.approver_type}`}
                                />
                              </ListItem>
                            ))}
                          </List>
                        </Box>
                      )}
                    </Paper>
                  )}
                </List>
                
                {selectedPresets.approval && (
                  <Box sx={{ mt: 4, display: 'flex', justifyContent: 'flex-end' }}>
                    <Button
                      variant="contained"
                      color="primary"
                      onClick={handleNext}
                    >
                      Apply Approval Configuration
                    </Button>
                  </Box>
                )}
              </>
            )}
          </Box>
        );
      
      case 3:
        return (
          <Box>
            <Typography variant="body1" paragraph>
              Review your workflow event template configuration and click "Finish" to save and view the complete template.
            </Typography>
            
            <Paper sx={{ p: 2, mb: 3 }}>
              <Typography variant="subtitle1" gutterBottom>
                Template Configuration Summary
              </Typography>
              <List dense>
                <ListItem>
                  <ListItemIcon>
                    <AssignmentIcon />
                  </ListItemIcon>
                  <ListItemText
                    primary="Template Type"
                    secondary="Workflow Event"
                  />
                </ListItem>
                
                <ListItem>
                  <ListItemIcon>
                    <SettingsIcon />
                  </ListItemIcon>
                  <ListItemText
                    primary="Condition Preset"
                    secondary={
                      selectedPresets.condition
                        ? conditionPresets?.find(p => p.id === selectedPresets.condition)?.name || 'Custom'
                        : 'None selected'
                    }
                  />
                </ListItem>
                
                <ListItem>
                  <ListItemIcon>
                    <PersonIcon />
                  </ListItemIcon>
                  <ListItemText
                    primary="Approval Preset"
                    secondary={
                      selectedPresets.approval
                        ? approvalPresets?.find(p => p.id === selectedPresets.approval)?.name || 'Custom'
                        : 'None selected'
                    }
                  />
                </ListItem>
              </List>
            </Paper>
            
            <Typography variant="body1" paragraph>
              After clicking "Finish", you'll be taken to the template detail page where you can make additional customizations if needed.
            </Typography>
            
            <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
              <Button
                variant="contained"
                color="primary"
                size="large"
                onClick={handleFinish}
                disabled={!templateId}
              >
                Finish
              </Button>
            </Box>
          </Box>
        );
      
      default:
        return null;
    }
  };

  return (
    <Card>
      <CardHeader title="Workflow Event Template" />
      <Divider />
      <CardContent>
        {error && (
          <Alert severity="error" sx={{ mb: 3 }}>
            {error}
          </Alert>
        )}
        
        <Stepper activeStep={activeStep} sx={{ mb: 4 }}>
          {steps.map((label) => (
            <Step key={label}>
              <StepLabel>{label}</StepLabel>
            </Step>
          ))}
        </Stepper>
        
        {isLoading && activeStep === 0 ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
            <CircularProgress />
          </Box>
        ) : (
          renderStepContent()
        )}
        
        <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 3 }}>
          <Button
            variant="outlined"
            disabled={activeStep === 0 || isLoading}
            onClick={handleBack}
          >
            Back
          </Button>
          
          {activeStep < steps.length - 1 && (
            <Button
              variant="contained"
              disabled={
                (activeStep === 0 && !selectedTemplateId) ||
                (activeStep === 1 && !selectedPresets.condition) ||
                (activeStep === 2 && !selectedPresets.approval) ||
                isLoading
              }
              onClick={handleNext}
            >
              Next
            </Button>
          )}
        </Box>
      </CardContent>
    </Card>
  );
};

export default LocationWorkflowTemplate;