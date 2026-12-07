import React, { useEffect, useState, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { useDebounce } from '@/hooks/useDebounce';
import {
  Box,
  Button,
  TextField,
  Typography,
  FormControl,
  FormHelperText,
  Alert,
  CircularProgress,
  Checkbox,
  FormControlLabel,
  Radio,
  RadioGroup,
  FormLabel,
} from '@mui/material';
import styles from './UnifiedAssetTransferForm.module.scss';
import { TRANSFER_REASONS } from '../../config/constants';
import {
  AssetSearchResult,
} from '../../services/assetTransferService';
import {
  CreateAssetTransferPayload,
  createTransferRequest,
  selectError,
  selectLoading,
  selectSelectedAssets,
} from '../../store/slices/assetTransferSlice';
import { AppDispatch } from '../../store/store';
import rfidService from '../../services/rfidService';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import { useCurrency } from '../common/CurrencyFormat';
import TreeSelect from '@/components/common/TreeSelect';
import { transformToTreeStructure } from '@/utils/treeUtils';
import { useGetLocationsDropdownQuery } from '../../store/api/locationApi';
import { useGetDepartmentsDropdownQuery } from '../../store/api/departmentAPI';
import { useGetTargetUsersQuery } from '../../store/api/userApi';
import FormSchemaRenderer from '@/components/customForms/FormSchemaRenderer/FormSchemaRenderer';
import { FormSchemaRendererHandle } from '@/types/customForms.types';
import { useGetEntityContentTypesQuery, useGetEntityFormSchemaQuery } from '../../store/api/customFormsApi';
import { isFieldHidden, getFieldLabel, SystemFieldsConfig } from '@/utils/systemFieldsUtils';
import { parseApiFieldErrors } from '@/utils/apiFieldErrors';

// Maps backend (DRF serializer) field names to this form's local field names,
// for the ones that don't already match 1:1.
const API_FIELD_TO_FORM_FIELD: Record<string, keyof FormErrors> = {
  reason: 'reason',
  to_location: 'to_location',
  target_custodian: 'assigned_to',
  target_department: 'department',
  transfer_cost: 'cost',
  vehicle: 'vehicle',
};

// Error response interface
interface ErrorResponse {
  status?: number;
  code?: string;
  message?: string;
}

interface UnifiedAssetTransferFormProps {
  mode: 'single' | 'bulk';
  selectedAsset?: AssetSearchResult; // For single mode
  // Prepopulated destination location (e.g. the scanned location from an audit
  // flow). When `lockLocation` is set the field is read-only.
  presetLocation?: { id: string; name: string };
  lockLocation?: boolean;
}

interface FormData {
  reason: string;
  to_location: string;
  assigned_to: string;
  department: string;
  comments: string;
  cost: string;
  files: File[];
  vehicle: string;
  // Movement tracking fields
  movement_tracking_enabled: boolean;
  tracking_type: string;
}

interface FormErrors {
  reason?: string;
  to_location?: string;
  assigned_to?: string;
  department?: string;
  cost?: string;
  vehicle?: string;
}

// Vehicle interface to match API response
interface Vehicle {
  id: string;
  name: string;
  registration_number: string;
  manufacturer_detail?: { id: string; name: string } | null;
  model_detail?: { id: string; name: string } | null;
  epc_id?: string | null;
}

const UnifiedAssetTransferForm: React.FC<UnifiedAssetTransferFormProps> = ({
  mode,
  selectedAsset,
  presetLocation,
  lockLocation = false,
}) => {
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();
  const loading = useSelector(selectLoading);
  const error = useSelector(selectError);
  const selectedAssets = useSelector(selectSelectedAssets);

  const [formData, setFormData] = useState<FormData>({
    reason: '',
    to_location: presetLocation?.id || '',
    assigned_to: '',
    department: '',
    comments: '',
    cost: '',
    files: [],
    vehicle: '',
    // Initialize movement tracking fields
    movement_tracking_enabled: false,
    tracking_type: 'vehicle', // Default to vehicle tracking
  });

  const [formErrors, setFormErrors] = useState<FormErrors>({});
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [loadingVehicles, setLoadingVehicles] = useState<boolean>(false);
  const [vehiclesError, setVehiclesError] = useState<string | null>(null);
  const currencySymbol = useCurrency().currencySymbol;
  const [formError, setFormError] = useState<string | null>(null);

  // Dropdown state management
  const [locationSearch, setLocationSearch] = useState('');
  const [departmentState, setDepartmentState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });
  const [userState, setUserState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });
  
  // Debounced search values
  const debouncedLocationSearch = useDebounce(locationSearch, 300);
  const debouncedDepartmentSearch = useDebounce(departmentState.search, 300);
  const debouncedUserSearch = useDebounce(userState.search, 300);
  
  // Custom form state
  const [customFormData, setCustomFormData] = useState<Record<string, any>>({});
  const [customFormErrors, setCustomFormErrors] = useState<Record<string, string>>({});
  const formSchemaRef = useRef<FormSchemaRendererHandle>(null);
  const [systemFieldsConfig, setSystemFieldsConfig] = useState<Record<string, { is_hidden: boolean; is_mandatory: boolean }>>({});
  const [isSystemFieldsLoaded, setIsSystemFieldsLoaded] = useState(false);

  // Get entity content type ID for asset_transfer
  const { data: entityContentTypes, isLoading: isLoadingContentTypes, error: contentTypesError }
    = useGetEntityContentTypesQuery();
  const transferContentTypeId = entityContentTypes?.find(
    (entity) => entity.value === 'asset_transfer'
  )?.content_type_id;

  // Get form schema
  const {
    data: formSchema,
    isLoading: isLoadingFormSchema,
    error: formSchemaError
  } = useGetEntityFormSchemaQuery(transferContentTypeId!, {
    skip: !transferContentTypeId,
    refetchOnMountOrArgChange: true,
  });

  // Handle content types loading error
  React.useEffect(() => {
    if (contentTypesError) {
      console.error('Failed to load content types for custom forms:', contentTypesError);
    }
    if (formSchemaError) {
      console.error('Failed to load form schema:', formSchemaError);
    }
  }, [contentTypesError, formSchemaError]);

  // Initialize system fields config when form schema loads
  React.useEffect(() => {
    if (formSchema?.system_sections) {
      const systemFieldsConfig: Record<string, { is_hidden: boolean; is_mandatory: boolean }> = {};
      
      formSchema.system_sections.forEach(section => {
        section.fields.forEach(field => {
          systemFieldsConfig[field.slug] = {
            is_hidden: field.is_hidden,
            is_mandatory: field.is_mandatory,
          };
        });
      });
      
      setSystemFieldsConfig(systemFieldsConfig);
      setIsSystemFieldsLoaded(true);
    } else if (formSchema && !formSchema.system_sections) {
      // If schema loaded but no system sections, still mark as loaded
      setIsSystemFieldsLoaded(true);
    }
  }, [formSchema]);

  // Handle system fields loaded callback from FormSchemaRenderer (for consistency)
  const handleSystemFieldsLoaded = React.useCallback((config: Record<string, { is_hidden: boolean; is_mandatory: boolean }>) => {
    setSystemFieldsConfig(config);
    setIsSystemFieldsLoaded(true);
  }, []);

  // Reset form state when selectedAsset changes (single mode) or when mode changes
  useEffect(() => {
    // Reset form data. A prepopulated destination location (e.g. the scanned
    // location from an audit flow) is preserved so dependent lookups (target
    // users for that location) fire automatically.
    setFormData({
      reason: '',
      to_location: presetLocation?.id || '',
      assigned_to: '',
      department: '',
      comments: '',
      cost: '',
      files: [],
      vehicle: '',
      // Reset movement tracking fields
      movement_tracking_enabled: false,
      tracking_type: 'vehicle',
    });

    // Reset form-level error
    setFormError(null);

    // Reset form errors
    setFormErrors({});

    // Reset selected files
    setSelectedFiles([]);
  }, [selectedAsset, mode, presetLocation?.id]);

  // Surface server-side (API) validation errors under their field, same as
  // client-side ones; editing the field clears it via the existing
  // formErrors-clearing logic in each field's onChange handler.
  useEffect(() => {
    if (!error) return;
    const { fieldErrors } = parseApiFieldErrors(error);
    const mapped: FormErrors = {};
    Object.entries(fieldErrors).forEach(([apiField, message]) => {
      const formField = API_FIELD_TO_FORM_FIELD[apiField];
      if (formField) {
        mapped[formField] = message;
      }
    });
    if (Object.keys(mapped).length > 0) {
      setFormErrors((prev) => ({ ...prev, ...mapped }));
    }
  }, [error]);

  const hasFieldLevelApiError = React.useMemo(() => {
    if (!error) return false;
    const { fieldErrors } = parseApiFieldErrors(error);
    return Object.keys(fieldErrors).some((apiField) => API_FIELD_TO_FORM_FIELD[apiField]);
  }, [error]);

  // Fetch locations, departments, and users
  const { data: locationsData, isFetching: isLocationsFetching } = useGetLocationsDropdownQuery({
    search: debouncedLocationSearch,
  });
  const { data: departmentsData, isFetching: isDepartmentsFetching } = useGetDepartmentsDropdownQuery({
    page: departmentState.page,
    limit: 25,
    search: debouncedDepartmentSearch,
  }, {
    // Refetch on every mount so re-entering the screen (e.g. a second transfer
    // from the audit flow) always calls the API instead of silently relying on
    // a stale cache that the local-state copy may not re-sync.
    refetchOnMountOrArgChange: true,
  });
  // Single source of truth for the destination location that drives the
  // dependent target-user lookup. In the audit flow the location is locked to
  // the prepopulated (scanned) location, which may not yet be reflected in
  // formData on the first render — preferring presetLocation guarantees the
  // target-user API fires as soon as the location is auto-populated.
  const destinationLocationId = formData.to_location || presetLocation?.id || '';

  const { data: usersData, isFetching: isUsersFetching } = useGetTargetUsersQuery({
    page: userState.page,
    limit: 25,
    search: debouncedUserSearch,
    location_id: destinationLocationId ? destinationLocationId : undefined,
  }, {
    skip: !destinationLocationId,
    // Refetch on every mount/location change so re-entering the screen always
    // calls the API rather than relying on a stale cache.
    refetchOnMountOrArgChange: true,
  });

  // Process locations data
  const locationTree = React.useMemo(() => {
    const data = locationsData?.results || [];
    if (!data.length) return [];
    const locationsWithParent = data.map((loc: any) => ({
      id: loc.id, name: loc.name, parent_location: loc.parent_location || null, site_name: loc.site_name || '',
    }));
    return transformToTreeStructure(locationsWithParent);
  }, [locationsData]);

  // Process departments data — fall back to the live query results so the
  // dropdown still renders options if the accumulated list is ever empty.
  const departments = React.useMemo(() => {
    const source = departmentState.data.length
      ? departmentState.data
      : departmentsData?.results || [];
    return source.map((dept: any) => ({ label: dept.name, value: dept.id }));
  }, [departmentState.data, departmentsData]);

  // Process users data. Prefer the accumulated (paginated) list, but fall back
  // to the latest API response so the dropdown reflects the fetched custodians
  // even if the accumulator effect hasn't synced yet (e.g. when the location is
  // prepopulated in the audit flow and the value never changes via onChange).
  const users = React.useMemo(() => {
    const source =
      userState.data.length > 0 ? userState.data : usersData?.results || [];
    return source.map((user: any) => ({
      label: user.name || `${user.first_name || ''} ${user.last_name || ''}`.trim(),
      value: user.id,
    }));
  }, [userState.data, usersData]);

  // Department pagination
  useEffect(() => {
    if (departmentsData?.results) {
      setDepartmentState(prev => ({
        ...prev,
        data: prev.page === 1 ? departmentsData.results : [...prev.data, ...departmentsData.results],
        hasMore: !!departmentsData.next
      }));
    }
  }, [departmentsData]);

  // User state management: sync with RTK Query and reset on location change
  useEffect(() => {
    // When location changes, reset selection and reset user list to trigger a fresh load
    // or immediate sync from cache
    setFormData(prev => ({ ...prev, assigned_to: '' }));
    
    if (usersData?.results) {
      setUserState(prev => ({
        ...prev,
        data: prev.page === 1 ? usersData.results : [...prev.data, ...usersData.results],
        hasMore: !!usersData.next
      }));
    } else if (!destinationLocationId) {
      // If no location, clear users
      setUserState({ search: '', page: 1, data: [], hasMore: true });
    }
  }, [usersData, destinationLocationId]);

  // Search handlers
  const handleLocationSearch = (value: string) => {
    setLocationSearch(value);
  };
  const handleDepartmentSearch = (value: string) => {
    // Reset to the first page on a new search, but keep the existing list until
    // the refetch returns — the page-1 branch of the effect above replaces it.
    // Clearing `data` here would blank the dropdown on a spurious empty search.
    setDepartmentState(prev => ({ ...prev, search: value, page: 1 }));
  };
  const handleUserSearch = (value: string) => {
    setUserState(prev => ({ ...prev, search: value, page: 1, data: [] }));
  };

  // Fetch vehicles from API
  useEffect(() => {
    const fetchVehicles = async () => {
      setLoadingVehicles(true);
      setVehiclesError(null);
      try {
        const response = await rfidService.getVehicleDropdown({ page: 1, page_size: 25, exclude_engaged: true });
        setVehicles(response.results || []);
      } catch (error) {
        console.error('Error fetching vehicles:', error);
        setVehiclesError('Failed to load vehicles. Please try again later.');
      } finally {
        setLoadingVehicles(false);
      }
    };
    fetchVehicles();
  }, []);

  const handleInputChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>
  ) => {
    const { name, value } = e.target;
    setFormData({
      ...formData,
      [name]: value,
    });

    // Clear error when field is edited
    if (formErrors[name as keyof FormErrors]) {
      setFormErrors({
        ...formErrors,
        [name]: undefined,
      });
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const newFiles = Array.from(e.target.files);
      setSelectedFiles([...selectedFiles, ...newFiles]);
      setFormData({
        ...formData,
        files: [...formData.files, ...newFiles],
      });
    }
  };

  const removeFile = (index: number) => {
    const updatedFiles = [...selectedFiles];
    updatedFiles.splice(index, 1);
    setSelectedFiles(updatedFiles);
    setFormData({
      ...formData,
      files: updatedFiles,
    });
  };

  const validateForm = (): boolean => {
    const errors: FormErrors = {};

    if (!formData.reason) {
      errors.reason = 'Reason is required';
    }

    if (!destinationLocationId) {
      errors.to_location = 'Destination location is required';
    }

    if (formData.cost && (isNaN(Number(formData.cost)) || Number(formData.cost) < 0)) {
      errors.cost = 'Cost must be a valid non-negative number';
    }

    // Validate vehicle selection if movement tracking is enabled with vehicle tracking
    if (formData.movement_tracking_enabled && formData.tracking_type === 'vehicle' && !formData.vehicle) {
      errors.vehicle = 'Vehicle is required when vehicle tracking is enabled';
    }

    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Validate custom forms
    const customFormValid = formSchemaRef.current ? formSchemaRef.current.validate() : true;
    if (!customFormValid) {
      console.error('Custom form validation failed');
      return;
    }

    // Validate form fields
    if (!validateForm()) {
      return;
    }

    // Check if we have assets to transfer
    if (mode === 'single' && !selectedAsset) {
      setFormError('Please select an asset to transfer.');
      return;
    }

    if (mode === 'bulk' && selectedAssets.length === 0) {
      setFormErrors({
        ...formErrors,
        reason: 'Please select at least one asset to transfer',
      });
      return;
    }

    // Get asset IDs based on mode
    const assetIds = mode === 'single' && selectedAsset 
      ? [selectedAsset.id]
      : selectedAssets.map((asset: AssetSearchResult) => asset.id);

    // Get target department and custodian, pass empty/null if not provided
    const targetDepartment = formData.department || '';
    const targetCustodian = formData.assigned_to || '';

    // Prepare the data with proper field names
    const transferData = {
      asset_ids: assetIds,
      reason: formData.reason,
      to_location: destinationLocationId,
      target_custodian: targetCustodian,
      target_department: targetDepartment,
      transfer_cost: formData.cost,
      comments: formData.comments || '',
      files: formData.files,
      // Add movement tracking fields
      movement_tracking_enabled: formData.movement_tracking_enabled,
      tracking_type: formData.movement_tracking_enabled ? (formData.tracking_type as "asset" | "vehicle") : undefined,
      vehicle: formData.vehicle || undefined,
      // Add custom form data
      custom_fields: Object.keys(customFormData).length > 0 ? customFormData : undefined,
    };

    // Cast to CreateAssetTransferPayload to satisfy TypeScript
    const typedTransferData = transferData as unknown as CreateAssetTransferPayload;

    try {
      const resultAction = await dispatch(createTransferRequest(typedTransferData));
      
      if (createTransferRequest.fulfilled.match(resultAction)) {
        navigate('/asset-transfer?refresh=true');
      }
    } catch (err) {
      console.error('Failed to create transfer request:', err);
      setFormError('Failed to submit transfer request. Please try again.');
    }
  };

  const handleCancel = () => {
    navigate('/asset-transfer');
  };

  // Don't render if in single mode but no asset selected
  if (mode === 'single' && !selectedAsset) {
    return (
      <Box sx={{ textAlign: 'center', py: 4 }}>
        <Typography variant="body1" color="text.secondary">
          Please select an asset to continue with the transfer request.
        </Typography>
      </Box>
    );
  }

  // Show loading screen until form schema and system fields are ready
  const isFormReady = !isLoadingContentTypes && !isLoadingFormSchema && isSystemFieldsLoaded;

  if (!isFormReady) {
    return (
      <Box sx={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        minHeight: '400px',
        flexDirection: 'column',
        gap: 2
      }}>
        <CircularProgress size={40} />
        <Typography variant="h6" color="text.secondary">
          Loading form configuration...
        </Typography>
        <Typography variant="body2" color="text.secondary">
          {isLoadingContentTypes && 'Loading content types...'}
          {isLoadingFormSchema && 'Loading form schema...'}
          {!isLoadingContentTypes && !isLoadingFormSchema && !isSystemFieldsLoaded && 'Initializing system fields...'}
        </Typography>
      </Box>
    );
  }

  return (
    <Box>
      <div className={`${styles.AssetStepsContainer} bordered`}>
        <h4 className={styles.pageTitle}>
          {mode === 'single' ? 'Transfer Details' : 'Bulk Transfer Details'}
        </h4>

        {/* Form-level error (no asset selected, submit failed, etc.) */}
        {formError && (
          <Typography color="error" sx={{ mb: 2 }}>
            {formError}
          </Typography>
        )}

        <Box component="form" onSubmit={handleSubmit} noValidate>
          <div className={styles.formContainer}>
            {/* Reason field - conditionally rendered based on system field visibility */}
            {!isFieldHidden('reason', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('Reason for Transfer', 'reason', systemFieldsConfig)}</label>
                <AutoCompleteSelect
                  fullwidth
                  options={TRANSFER_REASONS.map(reason => ({
                    label: reason.label,
                    value: reason.value
                  }))}
                  value={formData.reason}
                  onChange={(value) => {
                    setFormData({
                      ...formData,
                      reason: value as string,
                    });
                    
                    // Clear error when field is edited
                    if (formErrors.reason) {
                      setFormErrors({
                        ...formErrors,
                        reason: undefined,
                      });
                    }
                  }}
                  placeholder="Select a reason"
                  multiple={false}
                />
                {formErrors.reason && (
                  <FormHelperText error>{formErrors.reason}</FormHelperText>
                )}
              </div>
            )}

            {/* Destination Location field - conditionally rendered based on system field visibility */}
            {!isFieldHidden('to_location', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('Destination Location', 'to_location', systemFieldsConfig)}</label>
                {lockLocation ? (
                  // Audit flow: destination is fixed to the scanned location and
                  // not editable. The id still drives the transfer API.
                  <TextField
                    fullWidth
                    value={presetLocation?.name || ''}
                    InputProps={{ readOnly: true }}
                    disabled
                    variant="outlined"
                    helperText="Destination is set to the scanned location and cannot be changed."
                  />
                ) : (
                  <FormControl fullWidth error={!!formErrors.to_location}>
                    <TreeSelect
                      items={locationTree}
                      value={formData.to_location}
                      onChange={(value) => {
                        setFormData({ ...formData, to_location: value, assigned_to: '' });
                        if (formErrors.to_location) {
                          setFormErrors({ ...formErrors, to_location: undefined });
                        }
                      }}
                      placeholder="Select a location"
                      searchable
                      searchValue={locationSearch}
                      onSearchChange={handleLocationSearch}
                      isLoading={isLocationsFetching}
                      error={!!formErrors.to_location}
                      helperText={formErrors.to_location || ''}
                    />
                  </FormControl>
                )}
              </div>
            )}

            {/* Target Department field - conditionally rendered based on system field visibility */}
            {!isFieldHidden('target_department', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('Target Department', 'target_department', systemFieldsConfig)}</label>
                <AutoCompleteSelect
                  fullwidth
                  options={departments}
                  value={formData.department}
                  onChange={(value) => {
                    setFormData({ ...formData, department: value as string, assigned_to: '' });
                    if (formErrors.department) {
                      setFormErrors({ ...formErrors, department: undefined });
                    }
                  }}
                  placeholder="Select a department"
                  multiple={false}
                  searchValue={departmentState.search}
                  onSearchChange={(value) => handleDepartmentSearch(value || '')}
                  onScrollEnd={() =>
                    departmentState.hasMore &&
                    !isDepartmentsFetching &&
                    setDepartmentState((prev) => ({ ...prev, page: prev.page + 1 }))
                  }
                  loading={isDepartmentsFetching}
                />
                {formErrors.department && (
                  <FormHelperText error>{formErrors.department}</FormHelperText>
                )}
              </div>
            )}

            {/* Target Custodian field - conditionally rendered based on system field visibility */}
            {!isFieldHidden('target_custodian', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('Target User', 'target_custodian', systemFieldsConfig)}</label>
                <AutoCompleteSelect
                  fullwidth
                  options={users}
                  value={formData.assigned_to || ''}
                  onChange={(value) => {
                    setFormData({ ...formData, assigned_to: value as string });
                    if (formErrors.assigned_to) {
                      setFormErrors({ ...formErrors, assigned_to: undefined });
                    }
                  }}
                  placeholder={
                    !destinationLocationId
                      ? 'Select a location first'
                      : 'Select a user'
                  }
                  disabled={!destinationLocationId}
                  multiple={false}
                  searchValue={userState.search}
                  onSearchChange={(value) => handleUserSearch(value || '')}
                  onScrollEnd={() =>
                    userState.hasMore &&
                    !isUsersFetching &&
                    setUserState((prev) => ({ ...prev, page: prev.page + 1 }))
                  }
                  loading={isUsersFetching}
                />
                {formErrors.assigned_to && (
                  <FormHelperText error>{formErrors.assigned_to}</FormHelperText>
                )}
              </div>
            )}
          </div>

          <div
            style={{
              width: '100%',
              display: 'block',
              clear: 'both',
              marginTop: '20px',
              marginBottom: '20px',
            }}
          >
            {/* Movement Tracking Configuration - conditionally rendered based on system field visibility */}
            {(!isFieldHidden('movement_tracking_enabled', systemFieldsConfig) || !isFieldHidden('tracking_type', systemFieldsConfig)) && (
              <div
                style={{
                  width: '100%',
                  flexBasis: '100%',
                }}
              >
                <div className={styles.movementTrackingSection}>
                  <Typography variant="subtitle1" gutterBottom className={styles.sectionTitle}>
                    Movement Tracking Configuration
                  </Typography>
                  
                  {/* Movement Tracking Enabled field */}
                  {!isFieldHidden('movement_tracking_enabled', systemFieldsConfig) && (
                    <FormControl component="fieldset" sx={{ mb: 2 }}>
                      <FormControlLabel
                        control={
                          <Checkbox
                            checked={formData.movement_tracking_enabled}
                            onChange={(e) => {
                              setFormData({
                                ...formData,
                                movement_tracking_enabled: e.target.checked
                              });
                            }}
                            color="primary"
                          />
                        }
                        label={getFieldLabel('Enable Movement Tracking', 'movement_tracking_enabled', systemFieldsConfig)}
                      />
                      <FormHelperText>
                        Enable RFID movement tracking to automate the check-out and check-in process
                      </FormHelperText>
                    </FormControl>
                  )}
                  
                  {/* Tracking Type field */}
                  {formData.movement_tracking_enabled && !isFieldHidden('tracking_type', systemFieldsConfig) && (
                    <FormControl component="fieldset" sx={{ mb: 2 }}>
                      <FormLabel component="legend" sx={{ mb: 1 }}>
                        {getFieldLabel('Tracking Type', 'tracking_type', systemFieldsConfig)}
                      </FormLabel>
                      <RadioGroup
                        value={formData.tracking_type}
                        onChange={(e) => {
                          setFormData({
                            ...formData,
                            tracking_type: e.target.value
                          });
                        }}
                        sx={{ ml: 2 }}
                      >
                        <FormControlLabel
                          value="vehicle"
                          control={<Radio color="primary" />}
                          label="Vehicle Tracking"
                        />
                        <FormControlLabel
                          value="asset"
                          control={<Radio color="primary" />}
                          label="Asset Tracking"
                        />
                      </RadioGroup>
                      <FormHelperText>
                        Vehicle Tracking: All assets are assumed to be in the vehicle<br />
                        Asset Tracking: Each asset's RFID tag is tracked individually
                      </FormHelperText>
                    </FormControl>
                  )}
                </div>
              </div>
            )}
          </div>

          <div className={styles.formContainer}>
            {/* Vehicle Selection - conditionally rendered based on system field visibility */}
            {!isFieldHidden('vehicle', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>
                  {formData.movement_tracking_enabled && formData.tracking_type === 'vehicle'
                    ? getFieldLabel('Transport Vehicle (Required)', 'vehicle', systemFieldsConfig)
                    : getFieldLabel('Transport Vehicle (Optional)', 'vehicle', systemFieldsConfig)}
                </label>
                <AutoCompleteSelect
                  fullwidth
                  options={[
                    { label: 'None', value: '' },
                    ...vehicles.map(vehicle => ({
                      label: `${vehicle.name} (${vehicle.registration_number})`,
                      value: vehicle.id
                    }))
                  ]}
                  value={formData.vehicle}
                  onChange={(value) => {
                    setFormData({
                      ...formData,
                      vehicle: value as string,
                    });
                    
                    // Clear error when field is edited
                    if (formErrors.vehicle) {
                      setFormErrors({
                        ...formErrors,
                        vehicle: undefined,
                      });
                    }
                  }}
                  placeholder={
                    vehicles.length === 0
                      ? 'No vehicles available'
                      : 'Select a vehicle'
                  }
                  loading={loadingVehicles}
                  disabled={
                    loadingVehicles ||
                    !!vehiclesError ||
                    (formData.movement_tracking_enabled && formData.tracking_type !== 'vehicle')
                  }
                  multiple={false}
                />
                {formErrors.vehicle && (
                  <FormHelperText error>{formErrors.vehicle}</FormHelperText>
                )}
                {vehiclesError && (
                  <FormHelperText error>{vehiclesError}</FormHelperText>
                )}
                {!formErrors.vehicle && !vehiclesError && (
                  <FormHelperText>
                    Select a vehicle for transporting the asset (optional)
                  </FormHelperText>
                )}
              </div>
            )}

            {/* Cost field - conditionally rendered based on system field visibility */}
            {!isFieldHidden('transfer_cost', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('Cost of Transfer', 'transfer_cost', systemFieldsConfig)}</label>
                <TextField
                  fullWidth
                  id="cost"
                  name="cost"
                  type="number"
                  value={formData.cost}
                  onChange={handleInputChange}
                  error={!!formErrors.cost}
                  helperText={formErrors.cost}
                  InputProps={{
                    startAdornment: (
                      <Box component="span" sx={{ mr: 1 }}>
                        {currencySymbol}
                      </Box>
                    ),
                  }}
                  placeholder="Enter transfer cost"
                  variant="outlined"
                />
              </div>
            )}
          </div>

          {/* Comments field - conditionally rendered based on system field visibility */}
          {!isFieldHidden('comments', systemFieldsConfig) && (
            <div className={styles.formContainer}>
              <div className={`${styles.formFields} ${styles.fullWidth}`}>
                <label>{getFieldLabel('Comments', 'comments', systemFieldsConfig)}</label>
                <TextField
                  fullWidth
                  id="comments"
                  name="comments"
                  multiline
                  rows={4}
                  value={formData.comments}
                  onChange={handleInputChange}
                  placeholder="Enter any additional comments"
                  variant="outlined"
                />
              </div>
            </div>
          )}

          {/* Custom Forms Section - MOVED HERE */}
          {transferContentTypeId ? (
            <Box sx={{ mt: 3, mb: 3 }}>
              <FormSchemaRenderer
                ref={formSchemaRef}
                contentTypeId={transferContentTypeId}
                formData={customFormData}
                onChange={setCustomFormData}
                errors={customFormErrors}
                onErrorsChange={setCustomFormErrors}
                disabled={loading}
                onSystemFieldsLoaded={handleSystemFieldsLoaded}
              />
            </Box>
          ) : (contentTypesError || formSchemaError) ? (
            <Box sx={{ p: 2, color: '#f44336' }}>
              Failed to load custom forms configuration
            </Box>
          ) : null}

          {/* File upload section */}
          <div className={styles.fileUploadSection}>
            <Typography variant="subtitle2" gutterBottom>
              Upload Documents
            </Typography>
            <Button variant="outlined" component="label" className={styles.uploadButton}>
              Select Files
              <input type="file" multiple hidden onChange={handleFileChange} />
            </Button>

            {selectedFiles.length > 0 && (
              <div className={styles.selectedFiles}>
                <Typography variant="subtitle2" gutterBottom>
                  Selected Files:
                </Typography>
                <Box component="ul" sx={{ pl: 2 }}>
                  {selectedFiles.map((file, index) => (
                    <div key={index} className={styles.fileItem}>
                      <span>
                        <span className={styles.fileName}>{file.name}</span>
                        <span className={styles.fileSize}>({(file.size / 1024).toFixed(2)} KB)</span>
                      </span>
                      <Button
                        size="small"
                        color="error"
                        onClick={() => removeFile(index)}
                      >
                        Remove
                      </Button>
                    </div>
                  ))}
                </Box>
              </div>
            )}
          </div>

          {error && !hasFieldLevelApiError && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {typeof error === 'object' && error !== null
                ? (error as ErrorResponse).message || JSON.stringify(error)
                : error}
            </Alert>
          )}

          <div className={styles.buttonContainer}>
            <div className={styles.rightButtons}>
              <Button
                variant="outlined"
                onClick={handleCancel}
                disabled={loading}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="contained"
                color="primary"
                disabled={
                  loading ||
                  (mode === 'single' && !selectedAsset) ||
                  (mode === 'bulk' && selectedAssets.length === 0)
                }
              >
                {loading ? (
                  <CircularProgress size={24} />
                ) : (
                  mode === 'single' ? 'Submit Transfer' : 'Submit Bulk Transfer'
                )}
              </Button>
            </div>
          </div>
        </Box>
      </div>
    </Box>
  );
};

export default UnifiedAssetTransferForm;