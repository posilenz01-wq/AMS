import React, { useState, useEffect } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Stepper,
  Step,
  StepLabel,
  Box,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  FormControlLabel,
  Switch,
  Alert,
  CircularProgress,
} from '@mui/material';
import {
  useGetChartSchemaQuery,
  useCreateWidgetMutation,
  useUpdateWidgetMutation,
} from '../../../store/api/dashboardApi';
import {
  DashboardWidget,
  WidgetDataSource,
  WidgetChartType,
  SortBy,
  CreateWidgetRequest,
  UpdateWidgetRequest,
} from '../../../types/dashboard.types';
import { useToast } from '../../common/Toast/ToastProvider';

interface WidgetBuilderModalProps {
  open: boolean;
  onClose: () => void;
  dashboardId: string;
  widget?: DashboardWidget | null;
  onSave: () => void;
}

const steps = ['Data Source', 'Chart Type', 'Configuration', 'Filters'];

const WidgetBuilderModal: React.FC<WidgetBuilderModalProps> = ({
  open,
  onClose,
  dashboardId,
  widget,
  onSave,
}) => {
  const { showToast } = useToast();
  const [activeStep, setActiveStep] = useState(0);
  const [formData, setFormData] = useState<CreateWidgetRequest>({
    dashboard: dashboardId,
    data_source: '' as WidgetDataSource,
    chart_type: '' as WidgetChartType,
    metric: '',
    group_by: '',
    sort_by: '' as SortBy,
    show_legend: true,
    filters: {},
  });

  // API hooks
  const { data: chartSchema, isLoading: schemaLoading } = useGetChartSchemaQuery();
  const [createWidget, { isLoading: isCreating }] = useCreateWidgetMutation();
  const [updateWidget, { isLoading: isUpdating }] = useUpdateWidgetMutation();

  const isEditing = Boolean(widget);
  const isLoading = isCreating || isUpdating;

  // Initialize form data when editing
  useEffect(() => {
    if (widget) {
      setFormData({
        dashboard: dashboardId,
        title: widget.title,
        data_source: widget.data_source,
        chart_type: widget.chart_type,
        metric: widget.metric,
        group_by: widget.group_by,
        date_grouping: widget.date_grouping,
        filters: widget.filters,
        sort_by: widget.sort_by,
        top_n: widget.top_n,
        show_legend: widget.show_legend,
        color_scheme: widget.color_scheme,
      });
    } else {
      // Reset form for new widget
      setFormData({
        dashboard: dashboardId,
        data_source: '' as WidgetDataSource,
        chart_type: '' as WidgetChartType,
        metric: '',
        group_by: '',
        sort_by: '' as SortBy,
        show_legend: true,
        filters: {},
      });
    }
    setActiveStep(0);
  }, [widget, open, dashboardId]);

  const handleNext = () => {
    setActiveStep((prevStep) => prevStep + 1);
  };

  const handleBack = () => {
    setActiveStep((prevStep) => prevStep - 1);
  };

  const handleSave = async () => {
    try {
      if (isEditing && widget) {
        await updateWidget({
          dashboardId,
          widgetId: widget.id,
          widget: formData as UpdateWidgetRequest,
        }).unwrap();
        showToast('Widget updated successfully', 'success');
      } else {
        await createWidget({
          dashboardId,
          widget: formData,
        }).unwrap();
        showToast('Widget created successfully', 'success');
      }
      onSave();
    } catch (error) {
      console.error('Failed to save widget:', error);
      showToast('Failed to save widget', 'error');
    }
  };

  const canProceed = () => {
    switch (activeStep) {
      case 0: // Data Source
        return Boolean(formData.data_source);
      case 1: // Chart Type
        return Boolean(formData.chart_type);
      case 2: // Configuration
        return Boolean(formData.metric) && Boolean(formData.group_by);
      case 3: // Filters
        return true;
      default:
        return false;
    }
  };

  const renderStepContent = () => {
    if (schemaLoading) {
      return (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
          <CircularProgress />
        </Box>
      );
    }

    if (!chartSchema) {
      return (
        <Alert severity="error">
          Failed to load chart schema. Please try again.
        </Alert>
      );
    }

    const currentDataSource = chartSchema[formData.data_source];

    switch (activeStep) {
      case 0: // Data Source
        return (
          <Box sx={{ py: 2 }}>
            <Typography variant="h5" gutterBottom>
              Data Source
            </Typography>
            <FormControl fullWidth sx={{ my: 2 }}>
              {/* <InputLabel>Data Source</InputLabel> */}
              <Select
                value={formData.data_source}
                label="Data Source"
                displayEmpty
                onChange={(e) =>
                  setFormData({
                    ...formData,
                    data_source: e.target.value as WidgetDataSource,
                    metric: '', // Reset dependent fields
                    group_by: '',
                  })
                }
              >
                <MenuItem value="" disabled>Select Data Source</MenuItem>
                {Object.entries(chartSchema).map(([key, source]) => (
                  <MenuItem key={key} value={key}>
                    {source.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Box>
        );

      case 1: // Chart Type
        return (
          <Box sx={{ py: 2 }}>
            <Typography variant="h5" gutterBottom>
              Chart Type
            </Typography>
            <FormControl fullWidth sx={{ my: 2 }}>
              <Select
                value={formData.chart_type}
                displayEmpty
                onChange={(e) =>
                  setFormData({
                    ...formData,
                    chart_type: e.target.value as WidgetChartType,
                  })
                }
              >
                <MenuItem value="" disabled>Select Chart Type</MenuItem>
                <MenuItem value={WidgetChartType.BAR}>Bar Chart</MenuItem>
                <MenuItem value={WidgetChartType.PIE}>Pie Chart</MenuItem>
                <MenuItem value={WidgetChartType.LINE}>Line Chart</MenuItem>
                <MenuItem value={WidgetChartType.AREA}>Area Chart</MenuItem>
              </Select>
            </FormControl>
          </Box>
        );

      case 2: // Configuration
        return (
          <Box sx={{ py: 2 }}>
            <Typography variant="h5" gutterBottom>
              Configuration
            </Typography>
            
            <Typography variant="h6" gutterBottom sx={{ mt: 3, mb: 1 }}>
              Widget Title (Optional)
            </Typography>
            <TextField
              fullWidth
              value={formData.title || ''}
              onChange={(e) =>
                setFormData({ ...formData, title: e.target.value })
              }
              sx={{ mb: 2 }}
            />

            <Typography variant="h6" gutterBottom sx={{ mb: 1 }}>
              Metric (Y-Axis)
            </Typography>
            <FormControl fullWidth sx={{ mb: 2 }}>
              <Select
                value={formData.metric}
                displayEmpty
                onChange={(e) =>
                  setFormData({ ...formData, metric: e.target.value })
                }
              >
                <MenuItem value="" disabled>Select Metric (Y-Axis)</MenuItem>
                {currentDataSource?.metrics.map((metric) => (
                  <MenuItem key={metric.id} value={metric.id}>
                    {metric.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <Typography variant="h6" gutterBottom sx={{ mb: 1 }}>
              Group By (X-Axis)
            </Typography>
            <FormControl fullWidth sx={{ mb: 2 }}>
              <Select
                value={formData.group_by}
                displayEmpty
                onChange={(e) =>
                  setFormData({ ...formData, group_by: e.target.value })
                }
              >
                <MenuItem value="" disabled>Select Group By (X-Axis)</MenuItem>
                {currentDataSource?.group_by.map((dimension) => (
                  <MenuItem key={dimension.id} value={dimension.id}>
                    {dimension.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <Typography variant="h6" gutterBottom sx={{ mb: 1 }}>
              Sort By
            </Typography>
            <FormControl fullWidth sx={{ mb: 2 }}>
              <Select
                value={formData.sort_by}
                displayEmpty
                onChange={(e) =>
                  setFormData({ ...formData, sort_by: e.target.value as SortBy })
                }
              >
                <MenuItem value="" disabled>Select Sort By</MenuItem>
                <MenuItem value={SortBy.VALUE_DESC}>Highest First</MenuItem>
                <MenuItem value={SortBy.VALUE_ASC}>Lowest First</MenuItem>
                <MenuItem value={SortBy.LABEL_ASC}>Label A → Z</MenuItem>
                <MenuItem value={SortBy.LABEL_DESC}>Label Z → A</MenuItem>
              </Select>
            </FormControl>

            <Typography variant="h6" gutterBottom sx={{ mb: 1 }}>
              Top N (Optional)
            </Typography>
            <TextField
              fullWidth
              type="number"
              value={formData.top_n || ''}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  top_n: e.target.value ? parseInt(e.target.value) : undefined,
                })
              }
              helperText="Limit chart to top N items"
              sx={{ mb: 2 }}
            />

            <FormControlLabel
              control={
                <Switch
                  checked={formData.show_legend}
                  onChange={(e) =>
                    setFormData({ ...formData, show_legend: e.target.checked })
                  }
                />
              }
              label="Show Legend"
            />
          </Box>
        );

      case 3: // Filters
        return (
          <Box sx={{ py: 2 }}>
            <Typography variant="h5" gutterBottom>
              Filters (Optional)
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Advanced filtering options will be available in a future update.
              For now, you can configure basic filters after creating the widget.
            </Typography>
          </Box>
        );

      default:
        return null;
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>
        {isEditing ? 'Edit Widget' : 'Create New Widget'}
      </DialogTitle>
      
      <DialogContent>
        <Stepper activeStep={activeStep} sx={{ mb: 3 }}>
          {steps.map((label) => (
            <Step key={label}>
              <StepLabel>{label}</StepLabel>
            </Step>
          ))}
        </Stepper>

        {renderStepContent()}
      </DialogContent>

      <DialogActions>
        <Button onClick={onClose} variant="outlined">Cancel</Button>
        
        <Box sx={{ flex: 1 }} />
        
        {activeStep > 0 && (
          <Button onClick={handleBack}>Back</Button>
        )}
        
        {activeStep < steps.length - 1 ? (
          <Button
            variant="contained"
            onClick={handleNext}
            disabled={!canProceed()}
          >
            Next
          </Button>
        ) : (
          <Button
            variant="contained"
            onClick={handleSave}
            disabled={!canProceed() || isLoading}
          >
            {isLoading ? 'Saving...' : isEditing ? 'Update' : 'Create'}
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
};

export default WidgetBuilderModal;