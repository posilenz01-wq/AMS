import {
  Box,
  Button,
  CircularProgress,
  Container,
  FormControlLabel,
  Paper,
  Switch,
  TextField,
  Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ActivityType } from '../../../types/asset.types';
import scheduleService from '../../../services/scheduleService';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

interface ActivityTypeFormProps {
  isEdit?: boolean;
}

const ActivityTypeForm: React.FC<ActivityTypeFormProps> = ({ isEdit = false }) => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  // Auto pagination navigation for return to listing
  const { backToListing } = useAutoPaginationNavigation(navigate, '/activity-types');
  
  const [loading, setLoading] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  
  const [formData, setFormData] = useState<Partial<ActivityType>>({
    name: '',
    description: '',
    payment_required: false,
    checklist_required: false,
    file_upload_required: false
  });
    
  useEffect(() => {    
    if (isEdit && id) {
      loadActivityType(id);
    }
  }, [isEdit, id]);
  
  const loadActivityType = async (activityTypeId: string) => {
    try {
      setLoading(true);
      setError(null);

      const data = await scheduleService.getActivityTypeById(activityTypeId);
      setFormData(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load activity type details');
      console.error('Error loading activity type:', err);
    }
  };
  
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setFormData({
      ...formData,
      [name]: type === 'checkbox' ? checked : value
    });
    if (errors[name]) {
      setErrors((prev) => {
        const newErrors = { ...prev };
        delete newErrors[name];
        return newErrors;
      });
    }
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};
    if (!formData.name) {
      newErrors.name = 'Activity type name is required';
    }
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate form
    if (!validateForm()) {
      return;
    }
    
    try {
      setSubmitting(true);
      setError(null);
      setErrors({});

      if (isEdit && id) {
        await scheduleService.updateActivityType(id, formData);
      } else {
        await scheduleService.createActivityType(formData);
      }

      setSubmitting(false);
      backToListing();
    } catch (err: unknown) {
      setSubmitting(false);
      console.error('Error saving activity type:', err);
      const { fieldErrors, message } = parseApiError(err);
      if (Object.keys(fieldErrors).length > 0) {
        setErrors((prev) => ({ ...prev, ...fieldErrors }));
      } else {
        setError(message || 'Failed to save activity type');
      }
    } finally {
      setSubmitting(false);
    }
  };
  
  const handleCancel = () => {
    backToListing();
  };
  
  if (loading) {
    return (
      <Container maxWidth="md">
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <CircularProgress />
        </Box>
      </Container>
    );
  }
  
  return (
    <div className='appWrapper'>
      <h3 className='pageTitle'>
        {isEdit ? 'Edit Activity Type' : 'Create Activity Type'}
      </h3>
      <div className='appGridContainer'>
        <div className='gridWrapper'>
          {error && (
            <Paper sx={{ p: 3, mb: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
              <Typography>{error}</Typography>
            </Paper>
          )}
          <div className='formWrapper'>
            <div className='formContainer'>
              <form onSubmit={handleSubmit}>
                <h3 className='formTitle'>
                  Basic Information
                </h3>
                <div className='fieldWrapper' style={{ flexDirection: 'column' }}>
                  <div className='formField' style={{ flex: '1 1 100%', width: '100%' }}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Activity Type Name*
                    </Typography>
                    <TextField
                      fullWidth
                      required
                      placeholder="Activity Type Name"
                      name="name"
                      value={formData.name || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      margin="normal"
                      error={!!errors.name}
                      helperText={errors.name}
                    />
                  </div>
                  <div className='formField' style={{ flex: '1 1 100%', width: '100%' }}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Description
                    </Typography>
                    <TextField
                      fullWidth
                      placeholder="Description"
                      name="description"
                      value={formData.description || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      margin="normal"
                      multiline
                      rows={3}
                      error={!!errors.description}
                      helperText={errors.description}
                    />
                  </div>
                  <div className='formField' style={{ flex: '1 1 100%', width: '100%' }}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={formData.payment_required === true}
                          onChange={handleInputChange}
                          name="payment_required"
                          color="primary"
                        />
                      }
                      label="Payment Required"
                    />
                  </div>
                  <div className='formField' style={{ flex: '1 1 100%', width: '100%' }}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={formData.checklist_required === true}
                          onChange={handleInputChange}
                          name="checklist_required"
                          color="primary"
                        />
                      }
                      label="Checklist Required"
                    />
                  </div>
                  <div className='formField' style={{ flex: '1 1 100%', width: '100%' }}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={formData.file_upload_required === true}
                          onChange={handleInputChange}
                          name="file_upload_required"
                          color="primary"
                        />
                      }
                      label="File Upload Required"
                    />
                  </div>
                </div>

                <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end', gap: 2 }}>
                  <Button
                    variant="outlined"
                    color="secondary"
                    onClick={handleCancel}
                    disabled={submitting}
                    className='button button__bordered--primary'
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="contained"
                    color="primary"
                    disabled={submitting}
                    startIcon={submitting ? <CircularProgress size={20} /> : null}
                    className='button button__solid--primary'
                  >
                    {submitting ? 'Saving...' : isEdit ? 'Update Activity Type' : 'Create Activity Type'}
                  </Button>
                </Box>
              </form>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ActivityTypeForm;