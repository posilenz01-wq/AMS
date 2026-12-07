import React, { useState, useEffect, useMemo } from 'react';
import {
  Box,
  CircularProgress,
  FormControl,
  FormHelperText,
  TextField,
  Chip,
  FormControlLabel,
  Checkbox,
  Typography,
  Alert,
} from '@mui/material';
import { Autocomplete } from '@mui/material';
import AutoCompleteSelect from '../common/AutoCompleteSelect';
import VehicleSelector from '../rfid/VehicleSelector';
import {
  useGetActivityTypesDropdownQuery,
  useGetUserGroupsDropdownQuery,
  useGetCostTemplatesDropdownQuery,
  useGetChecklistTemplatesDropdownQuery,
} from '../../store/api/scheduleApi';
import { useGetSchedulableAssetsDropdownQuery } from '../../store/api/assetApi';
import type { Asset } from '../../store/api/assetApi';
import {
  AssetSearchResult,
} from '../../types/schedule.types';
import { OneOffActivityCreateInput } from '../../services/activityService';
import styles from '../../pages/AssetManagement/AssetCreate/AssetCreate.module.scss';
import { useDebounce } from '../../hooks/useDebounce';
import { parseApiError } from '../../utils/apiFieldErrors';

interface OneOffActivityFormProps {
  onSubmit: (data: OneOffActivityCreateInput) => Promise<void>;
  isSubmitting: boolean;
  formRef?: React.RefObject<HTMLFormElement>;
}

const OneOffActivityForm: React.FC<OneOffActivityFormProps> = ({ onSubmit, isSubmitting, formRef }) => {
  const [formData, setFormData] = useState<OneOffActivityCreateInput>({
    name: '',
    asset_ids: [],
    activity_type_id: '',
    user_group_id: '',
    start_date: '',
    execution_before: 0,
    cost_template_id: '',
    checklist_template_id: '',
    // Movement tracking fields
    movement_tracking_required: false,
    tracking_type: null,
    // Required when tracking_type is 'vehicle' - one-off activities have no
    // later generation step, so the vehicle must be chosen at creation.
    vehicle_id: null,
  });

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [assetSearchTerm, setAssetSearchTerm] = useState('');
  const [selectedAssets, setSelectedAssets] = useState<AssetSearchResult[]>([]);
  const [currentAssetSelection, setCurrentAssetSelection] = useState<AssetSearchResult | null>(null);

  const [activityTypeState, setActivityTypeState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });
  const [userGroupState, setUserGroupState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });
  const [costTemplateState, setCostTemplateState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });
  const [checklistTemplateState, setChecklistTemplateState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  const debouncedActivityTypeSearch = useDebounce(activityTypeState.search, 300);
  const debouncedUserGroupSearch = useDebounce(userGroupState.search, 300);
  const debouncedCostTemplateSearch = useDebounce(costTemplateState.search, 300);
  const debouncedChecklistTemplateSearch = useDebounce(checklistTemplateState.search, 300);

  // API hooks - all dropdown-based
  const {
    data: activityTypeData,
    isLoading: isLoadingActivityTypes,
    isFetching: isActivityTypeFetching
  } = useGetActivityTypesDropdownQuery({ 
    page: activityTypeState.page, 
    dropdown: true,
    limit: 25, 
    search: debouncedActivityTypeSearch || undefined
  });

  const {
    data: userGroupData,
    isLoading: isLoadingUserGroups,
    isFetching: isUserGroupFetching
  } = useGetUserGroupsDropdownQuery({ 
    page: userGroupState.page, 
    dropdown: true,
    limit: 25, 
    search: debouncedUserGroupSearch || undefined
  });

  const {
    data: costTemplateData,
    isLoading: isLoadingCostTemplates,
    isFetching: isCostTemplateFetching
  } = useGetCostTemplatesDropdownQuery({ 
    page: costTemplateState.page, 
    dropdown: true,
    limit: 25, 
    search: debouncedCostTemplateSearch || undefined
  });

  const {
    data: checklistTemplateData,
    isLoading: isLoadingChecklistTemplates,
    isFetching: isChecklistTemplateFetching
  } = useGetChecklistTemplatesDropdownQuery({ 
    page: checklistTemplateState.page, 
    dropdown: true,
    limit: 25, 
    search: debouncedChecklistTemplateSearch || undefined
  });

  const assetSearchTooShort = !assetSearchTerm || assetSearchTerm.length < 2;
  const { data: assetsDropdownData, isLoading: isLoadingAssets, isError: isAssetsError } =
    useGetSchedulableAssetsDropdownQuery(
      {
        search: assetSearchTerm || undefined,
        limit: 50,
      },
      {
        skip: assetSearchTooShort,
      }
    );
  const assetDropdownOptions: AssetSearchResult[] = useMemo(() => {
    if (assetSearchTooShort) return [];
    const results = assetsDropdownData?.results ?? [];
    return results.map((asset: Asset) => ({
      id: asset.id,
      asset_tag: asset.asset_tag,
      asset_name: asset.asset_name,
      location: { id: '', name: '' },
    }));
  }, [assetsDropdownData?.results, assetSearchTooShort]);
  
  // Options for AutoCompleteSelect dropdowns
  const activityTypeOptions = useMemo(() => {
    return activityTypeState.data.map((user: any) => ({
      label: user.name || 'Unknown User',
      value: user.id,
    }));
  }, [activityTypeState.data]);

  const userGroupOptions = useMemo(() => {
    return userGroupState.data.map((user: any) => ({
      label: user.name || 'Unknown User',
      value: user.id,
    }));
  }, [userGroupState.data]);

  const costTemplateOptions = useMemo(() => {
    return costTemplateState.data.map((item: any) => ({
      label: item.name || 'Unknown',
      value: item.id,
    }));
  }, [costTemplateState.data]);

  const checklistTemplateOptions = useMemo(() => {
    return checklistTemplateState.data.map((item: any) => ({
      label: item.name || 'Unknown',
      value: item.id,
    }));
  }, [checklistTemplateState.data]);

  useEffect(() => {
    if (!activityTypeData) return;

    setActivityTypeState((prev) => {
      const merged =
        prev.page === 1
          ? [...activityTypeData]
          : [...prev.data, ...activityTypeData];

      const unique = merged.filter(
        (item, index, self) =>
          index === self.findIndex((i) => i.id === item.id)
      );

      return {
        ...prev,
        data: unique,
        hasMore: activityTypeData.length === 25, // since limit = 25
      };
    });
  }, [activityTypeData]);

  useEffect(() => {
    if (!userGroupData?.results) return;

    setUserGroupState((prev) => {
      const merged =
        prev.page === 1
          ? [...userGroupData.results]
          : [...prev.data, ...userGroupData.results];

      const unique = merged.filter(
        (item, index, self) =>
          index === self.findIndex((i) => i.id === item.id)
      );

      return {
        ...prev,
        data: unique,
        hasMore: !!userGroupData.next,
      };
    });
  }, [userGroupData]);

  useEffect(() => {
    if (!costTemplateData?.results) return;

    setCostTemplateState((prev) => {
      const merged =
        prev.page === 1
          ? [...costTemplateData.results]
          : [...prev.data, ...costTemplateData.results];

      const unique = merged.filter(
        (item, index, self) =>
          index === self.findIndex((i) => i.id === item.id)
      );

      return {
        ...prev,
        data: unique,
        hasMore: !!costTemplateData.next,
      };
    });
  }, [costTemplateData]);

  useEffect(() => {
    if (!checklistTemplateData?.results) return;

    setChecklistTemplateState((prev) => {
      const merged =
        prev.page === 1
          ? [...checklistTemplateData.results]
          : [...prev.data, ...checklistTemplateData.results];

      const unique = merged.filter(
        (item, index, self) =>
          index === self.findIndex((i) => i.id === item.id)
      );

      return {
        ...prev,
        data: unique,
        hasMore: !!checklistTemplateData.next,
      };
    });
  }, [checklistTemplateData]);
  
  const handleActivityTypeSearch = (value: string) => {
    setActivityTypeState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleUserGroupSearch = (value: string) => {
    setUserGroupState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleCostTemplateSearch = (value: string) => {
    setCostTemplateState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleChecklistTemplateSearch = (value: string) => {
    setChecklistTemplateState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };

  const handleActivityTypeScrollEnd = () => {
    if (activityTypeState.hasMore && !isLoadingActivityTypes && !isActivityTypeFetching) {
      setActivityTypeState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };

  const handleUserGroupScrollEnd = () => {
    if (userGroupState.hasMore && !isLoadingUserGroups && !isUserGroupFetching) {
      setUserGroupState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };

  const handleCostTemplateScrollEnd = () => {
    if (costTemplateState.hasMore && !isLoadingCostTemplates && !isCostTemplateFetching) {
      setCostTemplateState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };

  const handleChecklistTemplateScrollEnd = () => {
    if (checklistTemplateState.hasMore && !isLoadingChecklistTemplates && !isChecklistTemplateFetching) {
      setChecklistTemplateState(prev => ({
        ...prev,
        page: prev.page + 1
      }));
    }
  };

  const trackingTypeOptions = [
    { label: 'Asset Tracking', value: 'asset' },
    { label: 'Vehicle Tracking', value: 'vehicle' },
  ];

  // Handle form input changes
  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | { name?: string; value: unknown }>
  ) => {
    const { name, value } = e.target;
    if (name) {
      // Parse/coerce field values based on field type
      let parsedValue: any = value;
      
      // Convert numeric fields to numbers
      if (name === 'execution_before') {
        parsedValue = value === '' ? 0 : Number(value);
      }
      
      setFormData((prev) => ({ ...prev, [name]: parsedValue }));

      // Clear error when field is updated
      if (errors[name]) {
        setErrors((prev) => ({ ...prev, [name]: '' }));
      }
    }
  };


  // Handle asset selection
  const handleAssetSelect = (asset: AssetSearchResult | null) => {
    if (asset && !selectedAssets.some(a => a.id === asset.id)) {
      const updatedAssets = [...selectedAssets, asset];
      setSelectedAssets(updatedAssets);
      setFormData((prev) => ({
        ...prev,
        asset_ids: updatedAssets.map(a => a.id)
      }));

      // Clear error when assets are selected
      if (errors.asset_ids) {
        setErrors((prev) => ({ ...prev, asset_ids: '' }));
      }
    }
    
    // Reset the current selection after adding to the list
    setCurrentAssetSelection(null);
    setAssetSearchTerm('');
  };

  // Handle asset removal
  const handleAssetRemove = (assetId: string) => {
    const updatedAssets = selectedAssets.filter(asset => asset.id !== assetId);
    setSelectedAssets(updatedAssets);
    setFormData((prev) => ({ 
      ...prev, 
      asset_ids: updatedAssets.map(a => a.id) 
    }));
  };

  // Validate form
  const validateForm = () => {
    const newErrors: Record<string, string> = {};

    if (!formData.name.trim()) {
      newErrors.name = 'Activity name is required';
    }

    if (!formData.activity_type_id) {
      newErrors.activity_type_id = 'Activity type is required';
    }

    if (!formData.asset_ids.length) {
      newErrors.asset_ids = 'At least one asset is required';
    }

    if (!formData.cost_template_id) {
      newErrors.cost_template_id = 'Cost template is required';
    }

    if (!formData.checklist_template_id) {
      newErrors.checklist_template_id = 'Checklist template is required';
    }

    // Movement tracking validation
    if (formData.movement_tracking_required) {
      if (!formData.tracking_type) {
        newErrors.tracking_type = 'Tracking type is required when movement tracking is enabled';
      }
      
      if (formData.tracking_type === 'vehicle' && !formData.vehicle_id) {
        newErrors.vehicle_id = 'Vehicle is required for vehicle tracking';
      }

      if (formData.tracking_type === 'asset' && (!formData.asset_ids || formData.asset_ids.length === 0)) {
        newErrors.asset_ids = 'At least one asset is required for asset tracking';
      }
    }

    if (!formData.user_group_id) {
      newErrors.user_group_id = 'User group is required';
    }

    if (!formData.start_date) {
      newErrors.start_date = 'Start date is required';
    }

    // Validate that start date is not in the past
    if (formData.start_date) {
      const today = new Date();
      today.setHours(0, 0, 0, 0);
      const startDate = new Date(formData.start_date);
      if (startDate < today) {
        newErrors.start_date = 'Start date cannot be in the past';
      }
    }

    if (formData.execution_before < 0) {
      newErrors.execution_before = 'Execution before must be a non-negative number';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  // Handle form submission
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    setSubmitError(null);

    onSubmit(formData).catch((error: unknown) => {
      console.error('Failed to create one-off activity:', error);
      const { fieldErrors, message } = parseApiError(error);
      if (Object.keys(fieldErrors).length > 0) {
        setErrors((prev) => ({ ...prev, ...fieldErrors }));
      } else {
        setSubmitError(message || 'Failed to create one-off activity. Please try again.');
      }
    });
  };

  return (
    <form ref={formRef} onSubmit={handleSubmit} style={{display:'flex', gap:'20px', flexDirection:'column'}}>
      {submitError && (
        <Alert severity="error">{submitError}</Alert>
      )}

      {/* Basic Information Section */}
      <div className={`${styles.AssetStepsContainer} bordered`}>
        <h4 className={styles.pageTitle}>Basic Information</h4>
        <div className={styles.formContainer}>
          
          {/* Activity Name */}
          <div className={styles.formFields}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              Activity Name*
            </Typography>
            <TextField
              fullWidth
              name="name"
              variant="outlined"
              value={formData.name}
              onChange={handleChange}
              error={!!errors.name}
              helperText={errors.name}
              placeholder="Activity Name"
            />
          </div>

          {/* Activity Type */}
          <div className={styles.formFields}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              Activity Type*
            </Typography>
            <FormControl fullWidth error={!!errors.activity_type_id}>
              <AutoCompleteSelect
                fullwidth
                options={activityTypeOptions}
                loading={isLoadingActivityTypes || isActivityTypeFetching}
                placeholder="Select Activity type"
                searchable
                searchValue={activityTypeState.search}
                onSearchChange={handleActivityTypeSearch}
                value={formData.activity_type_id || ''}
                onChange={(value) =>
                  setFormData(prev => ({
                    ...prev,
                    activity_type_id: value as string
                  }))
                }
                onScrollEnd={handleActivityTypeScrollEnd}
                placeholder="Activity Type"
              />
              {errors.activity_type_id && (
                <FormHelperText>
                  {errors.activity_type_id}
                </FormHelperText>
              )}
            </FormControl>
          </div>

          {/* User Group */}
          <div className={styles.formFields}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              User Group*
            </Typography>
            <FormControl fullWidth error={!!errors.user_group_id}>
              <AutoCompleteSelect
                fullwidth
                options={userGroupOptions}
                loading={isLoadingUserGroups || isUserGroupFetching}
                placeholder="Select User Group"
                searchable
                searchValue={userGroupState.search}
                onSearchChange={handleUserGroupSearch}
                value={formData.user_group_id || ''}
                onChange={(value) =>
                  setFormData(prev => ({
                    ...prev,
                    user_group_id: value as string
                  }))
                }
                onScrollEnd={handleUserGroupScrollEnd}
                placeholder="User Group"
              />
              {errors.user_group_id && (
                <FormHelperText>
                  {errors.user_group_id}
                </FormHelperText>
              )}
            </FormControl>
          </div>

          {/* Start Date */}
          <div className={styles.formFields}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              Start Date*
            </Typography>
            <TextField
              fullWidth
              name="start_date"
              type="date"
              value={formData.start_date}
              onChange={handleChange}
              error={!!errors.start_date}
              helperText={errors.start_date || "Select a date that is not in the past"}
              InputLabelProps={{ shrink: true }}
              inputProps={{
                min: new Date().toISOString().split('T')[0]
              }}
            />
          </div>

          {/* Execution Before */}
          <div className={styles.formFields}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              Execution Before (days)
            </Typography>
            <TextField
              fullWidth
              name="execution_before"
              type="number"
              value={formData.execution_before}
              onChange={handleChange}
              error={!!errors.execution_before}
              helperText="Days before due date to start execution"
              inputProps={{ min: 0 }}
              placeholder="Enter days"
            />
          </div>
        </div>
      </div>

      {/* Asset Selection Section */}
      <div className={`${styles.AssetStepsContainer} bordered`}>
        <h4 className={styles.pageTitle}>Asset Selection</h4>
        <div className={styles.formContainer}>
          
          {/* Asset Search and Select */}
          <div className={styles.formFields}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              Assets*
            </Typography>
            <Autocomplete
              options={assetDropdownOptions.filter(
                (asset) => !selectedAssets.some((a) => a.id === asset.id)
              )}
              getOptionLabel={(option: AssetSearchResult) =>
                `${option.asset_name} (${option.asset_tag})`
              }
              loading={isLoadingAssets}
              value={currentAssetSelection}
              onChange={(_: unknown, newValue: AssetSearchResult | null) => handleAssetSelect(newValue)}
              onInputChange={(_: unknown, newInputValue: string) => {
                setAssetSearchTerm(newInputValue);
              }}
              placeholder="Enter Assets"
              filterOptions={(x: AssetSearchResult[]) => x}
              noOptionsText={
                assetSearchTooShort
                  ? 'Type at least 2 characters to search'
                  : isLoadingAssets
                    ? 'Loading...'
                    : isAssetsError
                      ? 'Failed to load assets'
                      : 'No assets found'
              }
              renderInput={(params) => (
                <TextField
                  {...params}
                  error={!!errors.asset_ids || isAssetsError}
                  helperText={
                    errors.asset_ids ||
                    (isAssetsError ? 'Failed to load assets. Please try again.' : undefined) ||
                    (assetSearchTooShort ? 'Type at least 2 characters to search' : 'Select from dropdown or type to filter')
                  }
                  InputProps={{
                    ...params.InputProps,
                    endAdornment: (
                      <>
                        {isLoadingAssets ? (
                          <CircularProgress color="inherit" size={20} />
                        ) : null}
                        {params.InputProps.endAdornment}
                      </>
                    ),
                  }}
                />
              )}
            />
          </div>

          {/* Selected Assets Display */}
          <div className={`${styles.formFields} ${styles.fullWidth}`}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              Selected Assets:
            </Typography>
            {selectedAssets.length > 0 ? (
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mt: 1 }}>
                {selectedAssets.map((asset) => (
                  <Chip
                    key={asset.id}
                    label={`${asset.asset_name} (${asset.asset_tag})`}
                    onDelete={() => handleAssetRemove(asset.id)}
                    color="primary"
                  />
                ))}
              </Box>
            ) : (
              <Box sx={{ color: 'text.secondary', mt: 1 }}>
                No assets selected. Please search and select at least one asset.
              </Box>
            )}
          </div>
        </div>
      </div>

      {/* Movement Tracking Section */}
      <div className={`${styles.AssetStepsContainer} bordered`}>
        <h4 className={styles.pageTitle}>Movement Tracking</h4>
        <div className={styles.formContainer}>
          
          {/* Movement Tracking Required */}
          <div className={`${styles.formFields} ${styles.fullWidth}`}>
            <FormControlLabel
              control={
                <Checkbox
                  checked={formData.movement_tracking_required}
                  onChange={(e) => {
                    setFormData((prev) => ({
                      ...prev,
                      movement_tracking_required: e.target.checked,
                      tracking_type: e.target.checked ? prev.tracking_type : null,
                      vehicle_id: e.target.checked ? prev.vehicle_id : null,
                    }));
                  }}
                  name="movement_tracking_required"
                />
              }
              label="Asset Movement Tracking Required"
            />
          </div>

          {/* Tracking Type */}
          {formData.movement_tracking_required && (
            <div className={`${styles.formFields} ${styles.fullWidth}`}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Tracking Type *
              </Typography>
              <FormControl fullWidth error={!!errors.tracking_type}>
                <AutoCompleteSelect
                  fullwidth
                  options={trackingTypeOptions}
                  value={formData.tracking_type || ''}
                  onChange={(value) => {
                    setFormData((prev) => ({
                      ...prev,
                      tracking_type: value as 'vehicle' | 'asset',
                      vehicle_id: value === 'asset' ? null : prev.vehicle_id,
                    }));
                    if (errors.tracking_type) setErrors((prev) => ({ ...prev, tracking_type: '' }));
                  }}
                  placeholder="Select Tracking Type"
                />
                {errors.tracking_type && (
                  <FormHelperText>{errors.tracking_type}</FormHelperText>
                )}
              </FormControl>
            </div>
          )}

          {/* Vehicle - required at creation for one-off activities (no later
              generation step to assign it during, unlike schedule-generated
              activities). */}
          {formData.movement_tracking_required && formData.tracking_type === 'vehicle' && (
            <div className={`${styles.formFields} ${styles.fullWidth}`}>
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Vehicle *
              </Typography>
              <VehicleSelector
                value={formData.vehicle_id || ''}
                onChange={(vehicleId) => {
                  setFormData((prev) => ({ ...prev, vehicle_id: vehicleId || null }));
                  if (errors.vehicle_id) setErrors((prev) => ({ ...prev, vehicle_id: '' }));
                }}
                label="Select Vehicle"
                required={true}
                error={errors.vehicle_id}
              />
            </div>
          )}
        </div>
      </div>

      {/* Templates Section */}
      <div className={`${styles.AssetStepsContainer} bordered`}>
        <h4 className={styles.pageTitle}>Templates</h4>
        <div className={styles.formContainer}>
          
          {/* Cost Templates */}
          <div className={styles.formFields}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              Cost Template*
            </Typography>
            <FormControl fullWidth error={!!errors.cost_template_id}>
              <AutoCompleteSelect
                fullwidth
                options={costTemplateOptions}
                loading={isLoadingCostTemplates || isCostTemplateFetching}
                placeholder="Select Cost Template"
                searchable
                searchValue={costTemplateState.search}
                onSearchChange={handleCostTemplateSearch}
                value={formData.cost_template_id || ''}
                onChange={(value) => {
                  setFormData(prev => ({
                    ...prev,
                    cost_template_id: value as string
                  }));
                  // Clear error when field is updated
                  if (errors.cost_template_id) {
                    setErrors((prev) => ({ ...prev, cost_template_id: '' }));
                  }
                }}
                onScrollEnd={handleCostTemplateScrollEnd}
              />
              {errors.cost_template_id && (
                <FormHelperText>{errors.cost_template_id}</FormHelperText>
              )}
            </FormControl>
          </div>

          {/* Checklist Templates */}
          <div className={styles.formFields}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              Checklist Template*
            </Typography>
            <FormControl fullWidth error={!!errors.checklist_template_id}>
              <AutoCompleteSelect
                fullwidth
                options={checklistTemplateOptions}
                loading={isLoadingChecklistTemplates || isChecklistTemplateFetching}
                placeholder="Select Checklist Template"
                searchable
                searchValue={checklistTemplateState.search}
                onSearchChange={handleChecklistTemplateSearch}
                value={formData.checklist_template_id || ''}
                onChange={(value) => {
                  setFormData(prev => ({
                    ...prev,
                    checklist_template_id: value as string
                  }));
                  // Clear error when field is updated
                  if (errors.checklist_template_id) {
                    setErrors((prev) => ({ ...prev, checklist_template_id: '' }));
                  }
                }}
                onScrollEnd={handleChecklistTemplateScrollEnd}
              />
              {errors.checklist_template_id && (
                <FormHelperText>{errors.checklist_template_id}</FormHelperText>
              )}
            </FormControl>
          </div>
        </div>
      </div>

      {/* Description Section */}
      <div className={`${styles.AssetStepsContainer} bordered`}>
        <h4 className={styles.pageTitle}>Description</h4>
        <div className={styles.formContainer}>
          {/* Description - Updated to 2 rows for better UI - Moved after Templates */}
          <div className={`${styles.formFields} ${styles.fullWidth}`}>
            <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
              Description
            </Typography>
            <TextField
              fullWidth
              name="description"
              value={formData.description || ''}
              onChange={handleChange}
              multiline
              rows={2}
              placeholder="Enter activity description..."
            />
          </div>
        </div>
      </div>
    </form>
  );
};

export default OneOffActivityForm;