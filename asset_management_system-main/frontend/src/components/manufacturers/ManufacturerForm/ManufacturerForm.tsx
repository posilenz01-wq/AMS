import React, { useState, useEffect } from 'react';
import { 
  Box, 
  Button, 
  CircularProgress, 
  Container, 
  Divider, 
  FormControlLabel, 
  Paper, 
  Switch, 
  TextField, 
  Typography 
} from '@mui/material';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import assetService from '../../../services/assetService';
import { Manufacturer } from '../../../types/asset.types';
import PhoneInput from '../../common/PhoneInput/PhoneInput';
import { useGetPhoneCountryCodesQuery } from '../../../store/api/phoneCodeApi';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

interface ManufacturerFormProps {
  isEdit?: boolean;
}

const ManufacturerForm: React.FC<ManufacturerFormProps> = ({ isEdit = false }) => {
  const navigate = useNavigate();
  const location = useLocation();
  const { id } = useParams<{ id: string }>();
  
  const { backToListing, toListing } = useCompletePaginationNavigation(
    navigate,
    '/manufacturers'
  );
  
  const [loading, setLoading] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [showChangeReasonPrompt, setShowChangeReasonPrompt] = useState<boolean>(false);
  // Server-side (API) validation errors keyed by backend field name, shown
  // directly under the field that caused them (e.g. "name" for a duplicate
  // manufacturer name).
  const [apiFieldErrors, setApiFieldErrors] = useState<Record<string, string>>({});
  
  const { data: phoneCountryCodes = [], isLoading: isPhoneCodesLoading, error: phoneCodesError } = useGetPhoneCountryCodesQuery();
  
  // Get return path from navigation state
  const returnTo = (location.state as any)?.returnTo;
  const isDialogMode = (location.state as any)?.isDialog;
  
  const [formData, setFormData] = useState<Partial<Manufacturer>>({
    name: '',
    description: '',
    website: '',
    contact_email: '',
    contact_phone: '',
  });
  
  const { control, setValue, watch, trigger, setError: setPhoneFieldError, formState: { errors } } = useForm({
    defaultValues: { contact_phone: '' }
  });

  const watchedPhone = watch('contact_phone');

  useEffect(() => {
    if (watchedPhone !== undefined && watchedPhone !== formData.contact_phone) {
      setFormData(prev => ({ ...prev, contact_phone: watchedPhone }));
    }
  }, [watchedPhone]);
  
  const [originalData, setOriginalData] = useState<Partial<Manufacturer> | null>(null);
  const [changeReason, setChangeReason] = useState<string>('');
  
  useEffect(() => {
    if (isEdit && id) {
      loadManufacturer(id);
    }
  }, [isEdit, id]);
  
  const loadManufacturer = async (manufacturerId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getManufacturerById(manufacturerId);
      
      // Format phone from contact_phone_detail if available
      if (data.contact_phone_detail) {
        const { dial_code, national_number } = data.contact_phone_detail;
        const formattedPhone = `${dial_code} ${national_number}`.trim();
        setValue('contact_phone', formattedPhone);
        data.contact_phone = formattedPhone;
      } else if (data.contact_phone) {
        setValue('contact_phone', data.contact_phone);
      }
      
      setFormData(data);
      setOriginalData(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load manufacturer details');
      console.error('Error loading manufacturer:', err);
    }
  };
  
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setFormData({
      ...formData,
      [name]: type === 'checkbox' ? checked : value
    });
    if (apiFieldErrors[name]) {
      setApiFieldErrors((prev) => {
        const next = { ...prev };
        delete next[name];
        return next;
      });
    }
  };
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate form
    if (!formData.name) {
      setError('Manufacturer name is required');
      return;
    }
    
    // Validate phone input
    const isPhoneValid = await trigger('contact_phone');
    if (!isPhoneValid) {
      setError('Please fix the phone number validation errors');
      return;
    }
    
    // Check if anything changed in edit mode
    if (isEdit && originalData) {
      const hasChanges = Object.keys(formData).some(key => {
        return formData[key as keyof Manufacturer] !== originalData[key as keyof Manufacturer];
      });
      
      if (hasChanges && !changeReason && !showChangeReasonPrompt) {
        setShowChangeReasonPrompt(true);
        return;
      }
    }
    
    try {
      setSubmitting(true);
      setError(null);
      setApiFieldErrors({});

      let result;
      if (isEdit && id) {
        result = await assetService.updateManufacturer(id, formData, changeReason);
      } else {
        result = await assetService.createManufacturer(formData);
      }
      
      setSubmitting(false);
      
      // If in dialog mode (opened from purchase details), navigate back with the new manufacturer
      if (isDialogMode && result && returnTo) {
        navigate(returnTo, {
          state: {
            newManufacturerId: result.id,
            newManufacturerName: result.name
          }
        });
      } else {
        // Otherwise, navigate to manufacturers list
        if (isEdit) {
          backToListing();
        } else {
          toListing();
        }
      }
    } catch (err: unknown) {
      setSubmitting(false);

      const { fieldErrors, message } = parseApiError(err);
      const localFieldErrors: Record<string, string> = {};
      let matched = false;

      Object.entries(fieldErrors).forEach(([apiField, msg]) => {
        if (apiField === 'contact_phone') {
          setPhoneFieldError('contact_phone', { type: 'server', message: msg });
        } else {
          localFieldErrors[apiField] = msg;
        }
        matched = true;
      });

      if (Object.keys(localFieldErrors).length > 0) {
        setApiFieldErrors(localFieldErrors);
      }

      if (matched) {
        // Field-level messages are shown inline; avoid a duplicate generic banner.
        setError(null);
      } else if (err instanceof Error) {
        setError(err.message || 'Failed to save manufacturer');
      } else {
        setError('Failed to save manufacturer');
      }
      console.error('Error saving manufacturer:', err);
    }
  };
  
  const handleCancel = () => {
    if (isDialogMode && returnTo) {
      navigate(returnTo);
    } else {
      backToListing();
    }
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
        {isEdit ? 'Edit Manufacturer' : 'Create Manufacturer'}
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
                <div className='fieldWrapper'>
                  <div className='formField'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Manufacturer Name*
                    </Typography>
                    <TextField
                      fullWidth
                      name="name"
                      value={formData.name || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      error={!formData.name || Boolean(apiFieldErrors.name)}
                      helperText={!formData.name ? 'Name is required' : apiFieldErrors.name || ''}
                      placeholder="Enter Manufacturer Name"
                    />
                  </div>
                  <div className='formField'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Description
                    </Typography>
                    <TextField
                      fullWidth
                      name="description"
                      value={formData.description || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      multiline
                      rows={3}
                      error={Boolean(apiFieldErrors.description)}
                      helperText={apiFieldErrors.description || ''}
                      placeholder="Enter Description"
                    />
                  </div>
                  <div className='formField' style={{ display: 'flex', alignItems: 'center'}}>
                  </div>
                </div>
                
                <h3 className='formTitle'>
                  Contact Information
                </h3>
                <div className='fieldWrapper'>
                  <div className='formField'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Contact Email
                    </Typography>
                    <TextField
                      fullWidth
                      name="contact_email"
                      type="email"
                      value={formData.contact_email || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      placeholder="Enter Contact Email"
                    />
                  </div>
                  <div className='formField'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Contact Phone
                    </Typography>
                    <PhoneInput
                      control={control}
                      name="contact_phone"
                      countryCodes={phoneCountryCodes.map((country) => ({
                        code: country.dial_code,
                        flag: country.region,
                      }))}
                      isLoading={isPhoneCodesLoading}
                      hasError={!!phoneCodesError}
                      error={errors.contact_phone}
                      placeholder="Enter Contact Phone"
                    />
                  </div>
                  <div className='formField'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Website
                    </Typography>
                    <TextField
                      fullWidth
                      name="website"
                      value={formData.website || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      placeholder="Enter Website"
                    />
                  </div>
                </div>
                
                {isEdit && showChangeReasonPrompt && (
                  <>
                    <Divider sx={{ my: 3 }} />
                    <h3 className='formTitle'>
                      Change Reason
                    </h3>
                    <div className='fieldWrapper'>
                      <div className='formField'>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          Reason for Change *
                        </Typography>
                        <TextField
                          fullWidth
                          name="changeReason"
                          value={changeReason}
                          onChange={(e) => setChangeReason(e.target.value)}
                          variant="outlined"
                          error={!changeReason}
                          helperText={!changeReason ? 'Please provide a reason for the change' : ''}
                          placeholder="Enter Reason for Change"
                        />
                      </div>
                    </div>
                  </>
                )}
                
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
                    {submitting ? 'Saving...' : isEdit ? 'Update Manufacturer' : 'Create Manufacturer'}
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

export default ManufacturerForm;