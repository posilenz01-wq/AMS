import React, { useState, useEffect, useMemo } from 'react';
import {
  Box, 
  Button, 
  CircularProgress, 
  Container, 
  Divider, 
  Paper, 
  TextField, 
  Typography,
  Dialog,
  DialogTitle,
  DialogContent,
  Tooltip,
  useTheme
} from '@mui/material';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import { Add } from '@mui/icons-material';
import { useNavigate, useParams } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { Model, Manufacturer } from '../../../types/asset.types';
import toast from '../../../utils/toast';
import { useDebounce } from '../../../hooks/useDebounce';
import { useGetManufacturerDataDropdownQuery } from '@/store/api/manufacturerApi';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

interface ModelFormProps {
  isEdit?: boolean;
}

const ModelForm: React.FC<ModelFormProps> = ({ isEdit = false }) => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  
  const { backToListing, toListing } = useCompletePaginationNavigation(
    navigate,
    '/models'
  );
  
  const [loading, setLoading] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [showChangeReasonPrompt, setShowChangeReasonPrompt] = useState<boolean>(false);
  const [openAddManufacturer, setOpenAddManufacturer] = useState(false);
  const [originalData, setOriginalData] = useState<Partial<Model> | null>(null);
  const [changeReason, setChangeReason] = useState<string>('');
  const [manufacturerFieldErrors, setManufacturerFieldErrors] = useState<Record<string, string>>({});

  const theme = useTheme();
  const [formData, setFormData] = useState<Partial<Model>>({
    name: '',
    code: '',
    manufacturer: '',
    description: '',
    specifications: {},
  });

  const [manufacturerForm, setManufacturerForm] = useState<Partial<Manufacturer>>({
    name: '',
    description: '',
    contact_email: '',
    contact_phone: '',
    website: '',
  });

  const [manufacturerState, setManufacturerState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  const debouncedManufacturerSearch = useDebounce(manufacturerState.search, 300);

  const { data: manufacturersData, isFetching: isManufacturersFetching } =
    useGetManufacturerDataDropdownQuery(
    {
      page: manufacturerState.page,
      dropdown: true,
      limit: 25,
      search: debouncedManufacturerSearch,
    },
    {
      refetchOnMountOrArgChange: true,
    }
  );

  const manufacturerOptions = useMemo(() => {
    return manufacturerState.data.map((m: any) => ({
      label: m.name,
      value: m.id,
    }));
  }, [manufacturerState.data]);

  const handleManufacturerSearch = (value: string) => {
    setManufacturerState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleManufacturerScrollEnd = () => {
    if (manufacturerState.hasMore && !isManufacturersFetching) {
      setManufacturerState((prev) => ({
        ...prev,
        page: prev.page + 1,
      }));
    }
  };

  const handleManufacturerChange = (e: React.ChangeEvent<HTMLInputElement>
  ) => {
    const { name, value, checked, type } = e.target;

    setManufacturerForm(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }));
    if (manufacturerFieldErrors[name]) {
      setManufacturerFieldErrors((prev) => ({ ...prev, [name]: '' }));
    }
  };

  useEffect(() => {
    if (manufacturersData?.results) {
      setManufacturerState((prev) => {
        const merged =
          prev.page === 1
            ? manufacturersData.results
            : [...prev.data, ...manufacturersData.results];

        const unique = merged.filter(
          (item, index, self) =>
            index === self.findIndex((i) => i.id === item.id)
        );

        return {
          ...prev,
          data: unique,
          hasMore: !!manufacturersData.next,
        };
      });
    }
  }, [manufacturersData]);

  // Load model data in edit mode
  useEffect(() => {
    if (isEdit && id) {
      loadModel(id);
    }
  }, [isEdit, id]);
  
  const loadModel = async (modelId: string) => {
    try {
      setLoading(true);
      setError(null);
      const data = await assetService.getModelById(modelId);
      setFormData(data);
      setOriginalData(data);
      setLoading(false);
    } catch (err) {
      setLoading(false);
      setError('Failed to load model details');
      console.error('Error loading model:', err);
    }
  };
  
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | { name?: string; value: unknown }>) => {
    const { name, value } = e.target;
    if (name) {
      setFormData({
        ...formData,
        [name]: value
      });
      if (fieldErrors[name]) {
        setFieldErrors((prev) => ({ ...prev, [name]: '' }));
      }
    }
  };
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate form
    if (!formData.name) {
      setError('Model name is required');
      return;
    }
    
    if (!formData.manufacturer) {
      setError('Manufacturer is required');
      return;
    }
    
    // Check if anything changed in edit mode
    if (isEdit && originalData) {
      const hasChanges = Object.keys(formData).some(key => {
        return formData[key as keyof Model] !== originalData[key as keyof Model];
      });
      
      if (hasChanges && !changeReason && !showChangeReasonPrompt) {
        setShowChangeReasonPrompt(true);
        return;
      }
    }
    
    try {
      setSubmitting(true);
      setError(null);
      setFieldErrors({});

      if (isEdit && id) {
        // Add change reason to form data if provided
        await assetService.updateModel(id, formData, changeReason);
      } else {
        await assetService.createModel(formData);
      }

      setSubmitting(false);

      if (isEdit) {
        backToListing();
      } else {
        toListing();
      }
    } catch (err: unknown) {
      setSubmitting(false);
      console.error('Error saving model:', err);
      const { fieldErrors: apiFieldErrors, message } = parseApiError(err);
      if (Object.keys(apiFieldErrors).length > 0) {
        setFieldErrors(apiFieldErrors);
      } else if (err instanceof Error) {
        setError(message || err.message || 'Failed to save model');
      } else {
        setError(message || 'Failed to save model');
      }
    }
  };
  

  const handleManufacturerSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!manufacturerForm.name) {
      toast.error('Manufacturer name is required');
      return;
    }

    try {
      setSubmitting(true);
      setManufacturerFieldErrors({});

      await assetService.createManufacturer(manufacturerForm);

      toast.success('Manufacturer created');

      setManufacturerState({
        search: '',
        page: 1,
        data: [],
        hasMore: true,
      });

      setOpenAddManufacturer(false);

      setManufacturerForm({
        name: '',
        description: '',
        contact_email: '',
        contact_phone: '',
        website: '',
      });
    } catch (err) {
      const { fieldErrors: apiFieldErrors, message } = parseApiError(err);
      if (Object.keys(apiFieldErrors).length > 0) {
        setManufacturerFieldErrors(apiFieldErrors);
      } else {
        toast.error(message || 'Failed to create manufacturer');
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
        {isEdit ? 'Edit Model' : 'Create Model'}
      </h3>
      <div className='appGridContainer'>
        <div className='gridWrapper'>
          {error && Object.keys(fieldErrors).length === 0 && (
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
                      Model Name*
                    </Typography>
                    <TextField
                      fullWidth
                      name="name"
                      value={formData.name || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      error={!formData.name || Boolean(fieldErrors.name)}
                      helperText={fieldErrors.name || (!formData.name ? 'Name is required' : '')}
                      placeholder="Enter Model Name"
                    />
                  </div>
                  <div className='formField'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Model Code
                    </Typography>
                    <TextField
                      fullWidth
                      name="code"
                      value={formData.code || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      error={Boolean(fieldErrors.code)}
                      helperText={fieldErrors.code || ''}
                      placeholder="Enter Model Code"
                    />
                  </div>
                  <div className='formField'>
                    <Box display="flex" alignItems="flex-start" gap={1} sx={{ flex: 1, minWidth: 0 }}>
                      <Box sx={{ flex: 1, minWidth: 0 }}>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          Manufacturer *
                        </Typography>
                        <AutoCompleteSelect
                          fullwidth  
                          options={manufacturerOptions}
                          value={formData.manufacturer || ''}
                          loading={isManufacturersFetching}
                          placeholder="Select a manufacturer"
                          searchable
                          searchValue={manufacturerState.search}
                          onSearchChange={handleManufacturerSearch}
                          onScrollEnd={handleManufacturerScrollEnd}
                          onChange={(value) =>
                            setFormData((prev) => ({
                              ...prev,
                              manufacturer: value as string,
                            }))
                          }
                          disabled={isEdit}
                        />
                        {(fieldErrors.manufacturer || !formData.manufacturer) && (
                          <Typography
                            variant="caption"
                            color="error"
                            sx={{ mt: 0.5, display: 'block' }}
                          >
                            {fieldErrors.manufacturer || 'Manufacturer is required'}
                          </Typography>
                        )}
                      </Box>
                      {!isEdit && (
                        <Tooltip title="Add Manufacturer" arrow>
                          <span>
                            <Button
                              variant="contained"
                              onClick={() => setOpenAddManufacturer(true)}
                              sx={{
                                minWidth: '40px',
                                height: '40px',
                                padding: 0,
                                marginTop: '24px',
                                backgroundColor: theme.palette.primary.main,
                                '&:hover': {
                                  backgroundColor: theme.palette.primary.dark,
                                },
                              }}
                            >
                              <Add />
                            </Button>
                          </span>
                        </Tooltip>
                      )}
                    </Box>
                  </div>
                  <div className='formSplit'>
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
                      error={Boolean(fieldErrors.description)}
                      helperText={fieldErrors.description || ''}
                      placeholder="Enter Description"
                    />
                  </div>
                  <div className='formSplit' style={{ display: 'flex', alignItems: 'center'}}>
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
                          margin="normal"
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
                    {submitting ? 'Saving...' : isEdit ? 'Update Model' : 'Create Model'}
                  </Button>
                </Box>
              </form>
              <Dialog
                open={openAddManufacturer}
                onClose={() => setOpenAddManufacturer(false)}
                fullWidth
                maxWidth="md"
                scroll="body"   // ⬅️ move scroll to page instead of dialog
              >
                <DialogTitle sx={{ fontWeight: 600, pb: 1 }}>
                  Add Manufacturer 
                </DialogTitle>
      
                <DialogContent
                  dividers
                  sx={{
                    padding: 1,
                    overflow: 'visible',   // ⬅️ remove internal scroll
                  }}
                >
                  <div className='appWrapper'>
                    <div className='appGridContainer'>
                      <div className='gridWrapper'>
                        {error && (
                          <Paper sx={{ p: 3, mb: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
                            <Typography>{error}</Typography>
                          </Paper>
                        )}
                        <div className='formWrapper'>
                          <div className='formContainer'>
                            <form onSubmit={handleManufacturerSubmit }>
                              <h3 className='formTitle'>
                                Basic Information
                              </h3>
                              <div className='fieldWrapper'>
                                <div className='formField'>
                                  <label>Manufacturer Name *</label>
                                  <TextField
                                    fullWidth
                                    required
                                    name="name"
                                    value={manufacturerForm.name || ''}
                                    onChange={handleManufacturerChange}
                                    variant="outlined"
                                    error={!manufacturerForm.name || Boolean(manufacturerFieldErrors.name)}
                                    helperText={
                                      manufacturerFieldErrors.name ||
                                      (!manufacturerForm.name ? 'Name is required' : '')
                                    }
                                  />
                                </div>
                                <div className='formField'>
                                  <label>Description</label>
                                  <TextField
                                    fullWidth
                                    name="description"
                                    value={manufacturerForm.description || ''}
                                    onChange={handleManufacturerChange}
                                    variant="outlined"
                                    multiline
                                    rows={3}
                                  />
                                </div>
                                <div className='formField'style={{ display: 'flex', alignItems: 'center',marginTop: '8px' }}>
                                </div>
                              </div>
                              
                              <h3 className='formTitle'>
                                Contact Information
                              </h3>
                              <div className='fieldWrapper'>
                                <div className='formField'>
                                  <label>Contact Email</label>
                                  <TextField
                                    fullWidth
                                    name="contact_email"
                                    type="email"
                                    value={manufacturerForm.contact_email || ''}
                                    onChange={handleManufacturerChange}
                                    variant="outlined"
                                  />
                                </div>
                                <div className='formField'>
                                  <label>Contact Phone</label>
                                  <TextField
                                    fullWidth
                                    type="tel"
                                    name="contact_phone"
                                    value={manufacturerForm.contact_phone || ''}
                                    onChange={(e) => {
                                      const onlyNums = e.target.value.replace(/\D/g, '').slice(0, 10);
                                      setManufacturerForm(prev => ({
                                        ...prev,
                                        contact_phone: onlyNums,
                                      }));
                                    }}
                                    variant="outlined"
                                    inputProps={{ maxLength: 10 }}
                                  />
                                </div>
                                <div className='formField'>
                                  <label>Website</label>
                                  <TextField
                                    fullWidth
                                    name="website"
                                    value={manufacturerForm.website || ''}
                                    onChange={handleManufacturerChange}
                                    variant="outlined"
                                  />
                                </div>
                              </div>
                              
                              
                              <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end', gap: 2 }}>
                                <Button
                                  variant="outlined"
                                  color="secondary"
                                  onClick={() => setOpenAddManufacturer(false)}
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
      
                </DialogContent>
              </Dialog>
      
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ModelForm;