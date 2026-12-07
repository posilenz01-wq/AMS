import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Grid,
  TextField,
  Button,
  MenuItem,
  FormControl,
  InputLabel,
  Select,
  FormHelperText,
  Divider,
  Card,
  CardContent,
  CardHeader,
  Breadcrumbs,
  Link,
  IconButton,
  Autocomplete,
  CircularProgress,
} from '@mui/material';
import {
  Save as SaveIcon,
  Cancel as CancelIcon,
  ArrowBack as ArrowBackIcon,
} from '@mui/icons-material';
import { useForm, Controller } from 'react-hook-form';
import { yupResolver } from '@hookform/resolvers/yup';
import * as yup from 'yup';
import assetService from '../../../services/assetService';
import { 
  AssetMasterCreateInput, 
  AssetStatus, 
  FinancialType,
  Manufacturer,
  Model,
  Department,
  Location,
  ReferenceData
} from '../../../types/asset.types';
import { useToast } from '../../../components/common/Toast/ToastProvider';
import { parseApiError } from '../../../utils/apiFieldErrors';

// Maps backend (snake_case) field names to this form's react-hook-form field names.
const API_FIELD_TO_FORM_FIELD: Record<string, keyof AssetMasterFormInputs> = {
  asset_tag: 'assetTag',
  asset_name: 'assetName',
  asset_category: 'assetCategory',
  asset_status: 'assetStatus',
  manufacturer: 'manufacturer',
  model: 'model',
  serial_number: 'serialNumber',
  current_location: 'currentLocation',
  department: 'department',
  custodian: 'custodian',
  financial_type: 'financialType',
  description: 'description',
};

// Define form schema
const schema = yup.object({
  assetTag: yup.string().optional(),
  assetName: yup.string().required('Asset name is required'),
  assetCategory: yup.string().required('Asset category is required'),
  assetStatus: yup.string().required('Asset status is required'),
  manufacturer: yup.string().optional(),
  model: yup.string().optional(),
  serialNumber: yup
    .string()
    .optional()
    .matches(/^[a-zA-Z0-9\-/._*]*$/, 'Serial number can only contain letters, numbers, and - / . _ * characters'),
  currentLocation: yup.string().optional(),
  department: yup.string().optional(),
  custodian: yup.string().optional(),
  financialType: yup.string().optional(),
  description: yup.string().optional(),
});

type AssetMasterFormInputs = yup.InferType<typeof schema>;

const AssetMasterCreate: React.FC = () => {
  const navigate = useNavigate();
  
  // State for reference data
  const [referenceData, setReferenceData] = useState<ReferenceData>({
    assetCategories: [],
    assetStatuses: [],
    financialTypes: [],
  });
  
  // State for dropdown options
  const [manufacturers, setManufacturers] = useState<Manufacturer[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [locations, setLocations] = useState<Location[]>([]);
  
  // Loading states
  const [isLoadingManufacturers, setIsLoadingManufacturers] = useState(false);
  const [isLoadingModels, setIsLoadingModels] = useState(false);
  const [isLoadingDepartments, setIsLoadingDepartments] = useState(false);
  const [isLoadingLocations, setIsLoadingLocations] = useState(false);
  
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { showToast } = useToast();
  
  const {
    control,
    handleSubmit,
    watch,
    setError,
    formState: { errors },
  } = useForm<AssetMasterFormInputs>({
    resolver: yupResolver(schema),
    defaultValues: {
      assetTag: '',
      assetName: '',
      assetCategory: '',
      assetStatus: 'new',
      manufacturer: '',
      model: '',
      serialNumber: '',
      currentLocation: '',
      department: '',
      custodian: '',
      financialType: '',
      description: '',
    },
  });
  
  // Watch manufacturer to update models when it changes
  const selectedManufacturer = watch('manufacturer');
  
  // Fetch reference data on component mount
  useEffect(() => {
    const fetchReferenceData = async () => {
      try {
        const data = await assetService.getReferenceData();
        setReferenceData(data);
      } catch (error) {
        console.error('Error fetching reference data:', error);
        showToast('Error fetching reference data', 'error');
      }
    };
    
    fetchReferenceData();
  }, []);
  
  // Fetch manufacturers
  useEffect(() => {
    const fetchManufacturers = async () => {
      setIsLoadingManufacturers(true);
      try {
        const data = await assetService.getManufacturers();
        setManufacturers(data);
      } catch (error) {
        console.error('Error fetching manufacturers:', error);
      } finally {
        setIsLoadingManufacturers(false);
      }
    };
    
    fetchManufacturers();
  }, []);
  
  // Fetch departments
  useEffect(() => {
    const fetchDepartments = async () => {
      setIsLoadingDepartments(true);
      try {
        const data = await assetService.getDepartments();
        setDepartments(data);
      } catch (error) {
        console.error('Error fetching departments:', error);
      } finally {
        setIsLoadingDepartments(false);
      }
    };
    
    fetchDepartments();
  }, []);
  
  // Fetch locations
  useEffect(() => {
    const fetchLocations = async () => {
      setIsLoadingLocations(true);
      try {
        const data = await assetService.getLocations();
        setLocations(data);
      } catch (error) {
        console.error('Error fetching locations:', error);
      } finally {
        setIsLoadingLocations(false);
      }
    };
    
    fetchLocations();
  }, []);
  
  // Fetch models when manufacturer changes
  useEffect(() => {
    const fetchModels = async () => {
      if (!selectedManufacturer) {
        setModels([]);
        return;
      }
      
      setIsLoadingModels(true);
      try {
        const data = await assetService.getModels('', selectedManufacturer);
        setModels(data);
      } catch (error) {
        console.error('Error fetching models:', error);
      } finally {
        setIsLoadingModels(false);
      }
    };
    
    fetchModels();
  }, [selectedManufacturer]);
  
  const onSubmit = async (data: AssetMasterFormInputs) => {
    try {
      setIsSubmitting(true);
      
      // Convert form data to API format
      const assetMasterData: AssetMasterCreateInput = {
        ...data,
        assetStatus: data.assetStatus as AssetStatus,
        financialType: data.financialType as FinancialType,
      };
      
      // Call API to create asset master
      await assetService.createAssetMaster(assetMasterData);
      
      showToast('Asset master record created successfully', 'success');
      
      // Navigate back to the asset list after successful creation
      setTimeout(() => {
        navigate('/assets/master');
      }, 1500);
    } catch (error) {
      console.error('Error creating asset master:', error);
      const { fieldErrors, message } = parseApiError(error);
      let matched = false;

      Object.entries(fieldErrors).forEach(([apiField, msg]) => {
        const formField = API_FIELD_TO_FORM_FIELD[apiField];
        if (formField) {
          setError(formField, { type: 'server', message: msg });
          matched = true;
        }
      });

      showToast(
        matched
          ? message || 'Please fix the highlighted errors and try again'
          : message || 'Error creating asset master. Please try again.',
        'error'
      );
    } finally {
      setIsSubmitting(false);
    }
  };
  
  return (
    <Box>
      {/* Breadcrumbs */}
      <Breadcrumbs sx={{ mb: 2 }}>
        <Link
          underline="hover"
          color="inherit"
          onClick={() => navigate('/assets/master')}
          sx={{ cursor: 'pointer' }}
        >
          Asset Masters
        </Link>
        <Typography color="text.primary">Create New Asset Master</Typography>
      </Breadcrumbs>
      
      {/* Header */}
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          mb: 3,
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center' }}>
          <IconButton
            sx={{ mr: 1 }}
            onClick={() => navigate('/assets/master')}
          >
            <ArrowBackIcon />
          </IconButton>
          <Typography variant="h4">Create New Asset Master</Typography>
        </Box>
      </Box>
      
      <form onSubmit={handleSubmit(onSubmit as any)}>
        <Grid container spacing={3}>
          {/* Basic Information */}
          <Grid size={{ xs: 12, md: 6 }}>
            <Card>
              <CardHeader title="Basic Information" />
              <Divider />
              <CardContent>
                <Grid container spacing={2}>
                  <Grid size={{ xs: 12, sm: 6 }}>
                    <Controller
                      name="assetTag"
                      control={control}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          label="Asset Tag"
                          fullWidth
                          error={!!errors.assetTag}
                          helperText={errors.assetTag?.message}
                        />
                      )}
                    />
                  </Grid>
                  <Grid size={{ xs: 12, sm: 6 }}>
                    <Controller
                      name="assetName"
                      control={control}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          label="Asset Name"
                          fullWidth
                          error={!!errors.assetName}
                          helperText={errors.assetName?.message}
                          required
                        />
                      )}
                    />
                  </Grid>
                  <Grid size={{ xs: 12 }}>
                    <Controller
                      name="description"
                      control={control}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          label="Description"
                          fullWidth
                          multiline
                          rows={3}
                          error={!!errors.description}
                          helperText={errors.description?.message}
                        />
                      )}
                    />
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
          
          {/* Classification */}
          <Grid size={{ xs: 12, md: 6 }}>
            <Card>
              <CardHeader title="Classification" />
              <Divider />
              <CardContent>
                <Grid container spacing={2}>
                  <Grid size={{ xs: 12, sm: 6 }}>
                    <Controller
                      name="assetCategory"
                      control={control}
                      render={({ field }) => (
                        <FormControl fullWidth error={!!errors.assetCategory} required>
                          <InputLabel>Asset Category</InputLabel>
                          <Select {...field} label="Asset Category">
                            {referenceData.assetCategories.map((category) => (
                              <MenuItem key={category} value={category}>
                                {category}
                              </MenuItem>
                            ))}
                          </Select>
                          {errors.assetCategory && (
                            <FormHelperText>{errors.assetCategory.message}</FormHelperText>
                          )}
                        </FormControl>
                      )}
                    />
                  </Grid>
                  <Grid size={{ xs: 12, sm: 6 }}>
                    <Controller
                      name="assetStatus"
                      control={control}
                      render={({ field }) => (
                        <FormControl fullWidth error={!!errors.assetStatus} required>
                          <InputLabel>Asset Status</InputLabel>
                          <Select {...field} label="Asset Status">
                            {referenceData.assetStatuses.map((status) => (
                              <MenuItem key={status} value={status}>
                                {status.charAt(0).toUpperCase() + status.slice(1)}
                              </MenuItem>
                            ))}
                          </Select>
                          {errors.assetStatus && (
                            <FormHelperText>{errors.assetStatus.message}</FormHelperText>
                          )}
                        </FormControl>
                      )}
                    />
                  </Grid>
                  <Grid size={{ xs: 12, sm: 6 }}>
                    <Controller
                      name="financialType"
                      control={control}
                      render={({ field }) => (
                        <FormControl fullWidth error={!!errors.financialType}>
                          <InputLabel>Financial Type</InputLabel>
                          <Select {...field} label="Financial Type">
                            <MenuItem value="">
                              <em>None</em>
                            </MenuItem>
                            {referenceData.financialTypes.map((type) => (
                              <MenuItem key={type} value={type}>
                                {type}
                              </MenuItem>
                            ))}
                          </Select>
                          {errors.financialType && (
                            <FormHelperText>{errors.financialType.message}</FormHelperText>
                          )}
                        </FormControl>
                      )}
                    />
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
          
          {/* Manufacturer and Model */}
          <Grid size={{ xs: 12, md: 6 }}>
            <Card>
              <CardHeader title="Manufacturer and Model" />
              <Divider />
              <CardContent>
                <Grid container spacing={2}>
                  <Grid size={{ xs: 12, sm: 6 }}>
                    <Controller
                      name="manufacturer"
                      control={control}
                      render={({ field }) => (
                        <Autocomplete
                          options={manufacturers}
                          getOptionLabel={(option) => typeof option === 'string' ? option : option.name}
                          loading={isLoadingManufacturers}
                          renderInput={(params) => (
                            <TextField
                              {...params}
                              label="Manufacturer"
                              error={!!errors.manufacturer}
                              helperText={errors.manufacturer?.message}
                              InputProps={{
                                ...params.InputProps,
                                endAdornment: (
                                  <>
                                    {isLoadingManufacturers ? <CircularProgress color="inherit" size={20} /> : null}
                                    {params.InputProps.endAdornment}
                                  </>
                                ),
                              }}
                            />
                          )}
                          onChange={(_, value) => field.onChange(value ? value.id : '')}
                          value={manufacturers.find(m => m.id === field.value) || null}
                        />
                      )}
                    />
                  </Grid>
                  <Grid size={{ xs: 12, sm: 6 }}>
                    <Controller
                      name="model"
                      control={control}
                      render={({ field }) => (
                        <Autocomplete
                          options={models}
                          getOptionLabel={(option) => typeof option === 'string' ? option : option.name}
                          loading={isLoadingModels}
                          disabled={!selectedManufacturer}
                          renderInput={(params) => (
                            <TextField
                              {...params}
                              label="Model"
                              error={!!errors.model}
                              helperText={errors.model?.message || (!selectedManufacturer ? 'Select a manufacturer first' : '')}
                              InputProps={{
                                ...params.InputProps,
                                endAdornment: (
                                  <>
                                    {isLoadingModels ? <CircularProgress color="inherit" size={20} /> : null}
                                    {params.InputProps.endAdornment}
                                  </>
                                ),
                              }}
                            />
                          )}
                          onChange={(_, value) => field.onChange(value ? value.id : '')}
                          value={models.find(m => m.id === field.value) || null}
                        />
                      )}
                    />
                  </Grid>
                  <Grid size={{ xs: 12 }}>
                    <Controller
                      name="serialNumber"
                      control={control}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          label="Serial Number"
                          fullWidth
                          error={!!errors.serialNumber}
                          helperText={errors.serialNumber?.message}
                        />
                      )}
                    />
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
          
          {/* Location and Assignment */}
          <Grid size={{ xs: 12, md: 6 }}>
            <Card>
              <CardHeader title="Location and Assignment" />
              <Divider />
              <CardContent>
                <Grid container spacing={2}>
                  <Grid size={{ xs: 12, sm: 6 }}>
                    <Controller
                      name="currentLocation"
                      control={control}
                      render={({ field }) => (
                        <Autocomplete
                          options={locations}
                          getOptionLabel={(option) => typeof option === 'string' ? option : option.name}
                          loading={isLoadingLocations}
                          renderInput={(params) => (
                            <TextField
                              {...params}
                              label="Location"
                              error={!!errors.currentLocation}
                              helperText={errors.currentLocation?.message}
                              InputProps={{
                                ...params.InputProps,
                                endAdornment: (
                                  <>
                                    {isLoadingLocations ? <CircularProgress color="inherit" size={20} /> : null}
                                    {params.InputProps.endAdornment}
                                  </>
                                ),
                              }}
                            />
                          )}
                          onChange={(_, value) => field.onChange(value ? value.id : '')}
                          value={locations.find(l => l.id === field.value) || null}
                        />
                      )}
                    />
                  </Grid>
                  <Grid size={{ xs: 12, sm: 6 }}>
                    <Controller
                      name="department"
                      control={control}
                      render={({ field }) => (
                        <Autocomplete
                          options={departments}
                          getOptionLabel={(option) => typeof option === 'string' ? option : option.name}
                          loading={isLoadingDepartments}
                          renderInput={(params) => (
                            <TextField
                              {...params}
                              label="Department"
                              error={!!errors.department}
                              helperText={errors.department?.message}
                              InputProps={{
                                ...params.InputProps,
                                endAdornment: (
                                  <>
                                    {isLoadingDepartments ? <CircularProgress color="inherit" size={20} /> : null}
                                    {params.InputProps.endAdornment}
                                  </>
                                ),
                              }}
                            />
                          )}
                          onChange={(_, value) => field.onChange(value ? value.id : '')}
                          value={departments.find(d => d.id === field.value) || null}
                        />
                      )}
                    />
                  </Grid>
                  <Grid size={{ xs: 12 }}>
                    <Controller
                      name="custodian"
                      control={control}
                      render={({ field }) => (
                        <TextField
                          {...field}
                          label="Custodian"
                          fullWidth
                          error={!!errors.custodian}
                          helperText={errors.custodian?.message}
                        />
                      )}
                    />
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
        
        {/* Form Actions */}
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'flex-end',
            mt: 3,
            mb: 3,
          }}
        >
          <Button
            variant="outlined"
            color="secondary"
            onClick={() => navigate('/assets/master')}
            startIcon={<CancelIcon />}
            sx={{ mr: 2 }}
            disabled={isSubmitting}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            variant="contained"
            color="primary"
            startIcon={<SaveIcon />}
            disabled={isSubmitting}
          >
            {isSubmitting ? 'Creating...' : 'Create Asset Master'}
          </Button>
        </Box>
      </form>
    </Box>
  );
};

export default AssetMasterCreate;