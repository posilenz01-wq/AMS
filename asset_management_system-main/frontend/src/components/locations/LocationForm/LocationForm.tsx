import {
  Box,
  Button,
  CircularProgress,
  FormControl,
  FormHelperText,
  TextField,
  Typography,
} from '@mui/material';
import React, { useEffect, useState, useMemo, useRef } from 'react';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import TreeSelect from '@/components/common/TreeSelect';
import { transformToTreeStructure } from '@/utils/treeUtils';
import { Controller, useForm } from 'react-hook-form';
import { useNavigate, useLocation } from 'react-router-dom';
import { useDebounce } from '../../../hooks/useDebounce';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import FormSchemaRenderer from '@/components/customForms/FormSchemaRenderer/FormSchemaRenderer';
import { FormSchemaRendererHandle } from '@/types/customForms.types';
import { useGetEntityContentTypesQuery, useGetEntityFormSchemaQuery } from '@/store/api/customFormsApi';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { getFieldLabel, isFieldHidden } from '@/utils/systemFieldsUtils';
import { parseApiError } from '@/utils/apiFieldErrors';

// Import API services
import {
  useCreateLocationMutation,
  useGetLocationsDropdownQuery,
  useUpdateLocationMutation,
  useGetLocationTypesQuery,
  useGetParentLocationTypesQuery,
  useGetLocationByIdQuery,
} from '../../../store/api/locationApi';
import { useGetSitesDropdownQuery } from '../../../store/api/siteApi';

// Types
import { Location as LocationType, LocationInput, Site } from '../../../types/asset.types';
import { useUpdateWorkflowTransactionMutation } from '@/store/api/workflowTransactionApi';

// Form Data Interface
interface LocationFormData {
  name: string;
  site: Site | null;
  location_type: string;
  parent_location_type?: string;
  description?: string;
  parentLocation?: LocationType | null;
  coordinates?: {
    latitude?: number | null;
    longitude?: number | null;
  };
}

// Maps backend (snake_case) field names to this form's react-hook-form field names,
// for the paths that don't already match 1:1 (e.g. "parent_location" -> "parentLocation",
// flat lat/long -> nested "coordinates.*").
const API_FIELD_TO_FORM_FIELD: Record<string, keyof LocationFormData | 'coordinates.latitude' | 'coordinates.longitude'> = {
  name: 'name',
  site: 'site',
  location_type: 'location_type',
  parent_location_type: 'parent_location_type',
  parent_location: 'parentLocation',
  description: 'description',
  latitude: 'coordinates.latitude',
  longitude: 'coordinates.longitude',
};

interface LocationFormProps {
  isEdit?: boolean;
  locationId?: string;
  initialData?: Partial<LocationType>;
  modifiable?: string[];
  isWorkflowEdit?: boolean;
  workflowTransaction?: string;
  setIsEditWorkflow?: React.Dispatch<React.SetStateAction<boolean>>;
  approvalTaskRefetch?: () => void;
  isDialog?: boolean;
  onSuccess?: (locationId: string, locationName: string) => void;
  onClose?: () => void;
}


const LocationForm: React.FC<LocationFormProps> = ({
  isEdit = false,
  locationId,
  initialData,
  isWorkflowEdit = false,
  modifiable,
  workflowTransaction,
  setIsEditWorkflow,
  approvalTaskRefetch,
  isDialog = false,
  onSuccess,
  onClose
}) => {
  const navigate = useNavigate();
  const location = useLocation();
  const { showToast } = useToast();
  
  // Auto pagination navigation
  const { toListing, backToListing } = useAutoPaginationNavigation(navigate, '/locations');
  
  const [changeReason, setChangeReason] = useState<string>('');
  const [showChangeReasonPrompt, setShowChangeReasonPrompt] = useState<boolean>(false);

  // Custom form state
  const [customFormData, setCustomFormData] = useState<Record<string, any>>({});
  const [customFormErrors, setCustomFormErrors] = useState<Record<string, string>>({});
  const formSchemaRef = useRef<FormSchemaRendererHandle>(null);
  const [systemFieldsConfig, setSystemFieldsConfig] = useState<Record<string, { is_hidden: boolean; is_mandatory: boolean }>>({});
  const [isSystemFieldsLoaded, setIsSystemFieldsLoaded] = useState(false);
  const [originalCustomFormData, setOriginalCustomFormData] = useState<Record<string, any>>({});

  // Dropdown state management
  const [siteState, setSiteState] = useState({
    search: '',
    page: 1,
    data: [] as Site[],
    hasMore: true,
  });
  const [locationState, setLocationState] = useState({
    search: '',
    data: [] as LocationType[],
  });

  // Debounced values
  const debouncedSiteSearch = useDebounce(siteState.search, 300);
  const debouncedLocationSearch = useDebounce(locationState.search, 300);

  // Get return path from navigation state
  const returnTo = (location.state as any)?.returnTo;
  const isDialogMode = (location.state as any)?.isDialog || isDialog;

  // Form setup
  const {
    control,
    handleSubmit,
    watch,
    setValue,
    reset,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<Partial<LocationFormData>>({
    defaultValues: {
      name: '',
      site: null,
      location_type: '',
      parent_location_type: '',
      description: '',
      parentLocation: null,
      coordinates: {
        latitude: null,
        longitude: null,
      },
    },
  });

  const initializedRef = useRef(false);
  const parentLocationInitializedRef = useRef(false);
  const siteInitializedRef = useRef(false);

  // API Queries
  interface PaginatedResponse<T> {
    results: T[];
    count: number;
    next: string | null;
    previous: string | null;
  }


  const { data: sitesResponse, isLoading: isSitesLoading, isFetching: isSitesFetching } = useGetSitesDropdownQuery(
    {
      dropdown: true,
      search: debouncedSiteSearch || undefined,
      page: siteState.page,
      limit: 25,
    }
  );

  // Handle sites data and pagination
  React.useEffect(() => {
    if (sitesResponse) {
      const newSites = Array.isArray(sitesResponse)
        ? sitesResponse
        : (sitesResponse as PaginatedResponse<Site>).results || [];
      
      setSiteState(prev => ({
        ...prev,
        data: prev.page === 1 ? newSites : [...prev.data, ...newSites],
        hasMore: !Array.isArray(sitesResponse) ? !!(sitesResponse as PaginatedResponse<Site>).next : false
      }));
    }
  }, [sitesResponse]);

  // Search handlers
  const handleSiteSearch = (value: string) => {
    setSiteState(prev => ({
      ...prev,
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    }));
  };

  const sites = siteState.data;

  /* ===============================
     WATCHED VALUES
  ================================ */

  const selectedSite = watch('site');
  const selectedLocationType = watch('location_type');
  const selectedParentLocationType = watch('parent_location_type');

  const shouldShowParentLocationTypeDropdown = (selectedLocationType && selectedLocationType !== 'BUILDING') || selectedParentLocationType;
  const shouldShowParentDropdown = selectedLocationType !== 'BUILDING' && selectedParentLocationType;
  /* ===============================
     API CALLS
  ================================ */

  // Get entity content types for dynamic content type ID
  const { data: entityContentTypes, isLoading: isLoadingContentTypes, error: contentTypesError } = useGetEntityContentTypesQuery();
  const locationContentTypeId = entityContentTypes?.find(
    (entity) => entity.value === 'location'
  )?.content_type_id;

  // Get form schema to determine when system fields are ready
  const {
    data: formSchema,
    isLoading: isLoadingFormSchema,
    error: formSchemaError
  } = useGetEntityFormSchemaQuery(locationContentTypeId!, {
    skip: !locationContentTypeId,
    refetchOnMountOrArgChange: true,
  });

  const { data: locationTypes, isLoading: isLocationTypesLoading } = useGetLocationTypesQuery({ dropdown: true });

  const { data: parentLocationTypes, isLoading: isParentLocationTypesLoading } = useGetParentLocationTypesQuery(
    { location_type: selectedLocationType },
    { skip: !selectedLocationType || selectedLocationType === 'BUILDING' }
  );

  const { data: locationsResponse, isLoading: isLocationsLoading, isFetching: isLocationsFetching } =
    useGetLocationsDropdownQuery(
      {
        site: selectedSite?.id || '',
        location_type: selectedParentLocationType || undefined,
        search: debouncedLocationSearch || undefined,
      },
      { skip: !selectedSite || !selectedParentLocationType }
    );

  // Handle locations data
  React.useEffect(() => {
    if (locationsResponse && selectedSite && selectedParentLocationType) {
      const newLocations = Array.isArray(locationsResponse)
        ? locationsResponse
        : locationsResponse?.results || [];
      
      setLocationState(prev => ({
        ...prev,
        data: newLocations,
      }));
    }
  }, [locationsResponse, selectedSite, selectedParentLocationType]);

  // Hybrid search handler: updates local state and triggers API search when needed
  const handleLocationSearch = (value: string) => {
    setLocationState(prev => ({
      ...prev,
      search: value,
    }));
  };

  // Reset locations and search when dependencies change
  React.useEffect(() => {
    setLocationState(prev => ({
      ...prev,
      search: '',
    }));
  }, [selectedSite, selectedParentLocationType, shouldShowParentDropdown]);

  const allLocations: LocationType[] = locationState.data;

  const parentLocations = allLocations
  .filter(loc => {
    // Exclude self
    if (locationId && loc.id === locationId) return false;

      const locSiteId =
      typeof loc.site === 'string' ? loc.site : (loc.site as Site)?.id;

    // Ensure same site
    const siteId = selectedSite && typeof selectedSite === 'object' && 'id' in selectedSite ? selectedSite.id : null;
    if (siteId != null && locSiteId !== siteId) return false;

    return true;
  })
  .sort((a, b) => a.name.localeCompare(b.name));

  const siteOptions = useMemo(
    () => sites.map((s) => ({ label: s.name, value: s.id })),
    [sites]
  );
  const locationTypeOptions = useMemo(
    () => (locationTypes || []).map((t) => ({ label: t.label, value: t.value })),
    [locationTypes]
  );

  const parentLocationTypeOptions = useMemo(() => {
    const options = (parentLocationTypes || []).map((t) => ({ label: t.label, value: t.value }));
    return options;
  }, [parentLocationTypes, selectedLocationType, isParentLocationTypesLoading]);

  // Transform locations to tree structure
  const locationTree = useMemo(() => {
    if (!parentLocations.length) return [];
    return transformToTreeStructure(
      parentLocations.map(loc => ({
        id: loc.id,
        name: loc.name,
        parent_location: loc.parent_location || null,
      }))
    );
  }, [parentLocations]);

  const [createLocation, { isLoading: isCreating }] = useCreateLocationMutation();
  const [updateLocation, { isLoading: isUpdating }] = useUpdateLocationMutation();
  const [updateTransaction] = useUpdateWorkflowTransactionMutation();

  // In workflow edit, initialData typically has parent_location (ID) but not
  // parent_location_detail — fetch the parent location to derive its location_type.
  const needsParentLocationFetch = isWorkflowEdit
    && !!initialData?.parent_location
    && !initialData?.parent_location_detail;

  const { data: fetchedParentLocation, isLoading: isFetchedParentLocationLoading } = useGetLocationByIdQuery(
    initialData?.parent_location || '',
    { skip: !needsParentLocationFetch }
  );

  const modifiers = modifiable || [];

  /* ===============================
     EFFECTS
  ================================ */

  // Handle content types loading error
  React.useEffect(() => {
    if (contentTypesError) {
      showToast('Failed to load content types for custom forms', 'error');
    }
    if (formSchemaError) {
      showToast('Failed to load form schema', 'error');
    }
  }, [contentTypesError, formSchemaError, showToast]);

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

  useEffect(() => {
    // Initialize form only once when editing or workflow-editing and initial data exists.
    if (initializedRef.current) return;
    if ((isEdit && initialData) || (isWorkflowEdit && initialData)) {
      const apiData = initialData as LocationType;

      // Wait for the parent location fetch to resolve (workflow edit case) before
      // initializing, otherwise parent_location_type would be set to '' and the
      // Parent Location field wouldn't render.
      if (needsParentLocationFetch && isFetchedParentLocationLoading) return;

      // Find full parent location from list (parentLocations may be empty initially)
      const fullParentLocation = parentLocations.find(
        (loc) => loc.id === apiData.parent_location
      ) || apiData.parent_location_detail || fetchedParentLocation || null;

      // Determine parent location type — prefer detail from initialData, fall back to
      // the fetched parent location (workflow edit case where detail isn't included).
      const parentLocationType = apiData.parent_location_detail?.location_type
        || fetchedParentLocation?.location_type
        || '';

      // Populate full form state once
      reset({
        name: initialData.name,
        site: apiData.site_detail || null,
        location_type: initialData.location_type || '',
        parent_location_type: parentLocationType,
        description: initialData.description || '',
        parentLocation: fullParentLocation,
        coordinates: {
          latitude: initialData.latitude,
          longitude: initialData.longitude,
        },
      });

      // Load existing custom form data
      if (apiData.custom_fields) {
        setCustomFormData(apiData.custom_fields);
        setOriginalCustomFormData(apiData.custom_fields);
      }

      initializedRef.current = true;
    }
  }, [isEdit, initialData, parentLocations, reset, isWorkflowEdit, needsParentLocationFetch, isFetchedParentLocationLoading, fetchedParentLocation]);

  useEffect(() => {
    if (initialData && sites.length > 0 && !siteInitializedRef.current) {
      const siteFromApi = sites.find((s) => s.id === initialData.site) || null;

      if (siteFromApi) {
        setValue('site', siteFromApi, { shouldValidate: false, shouldDirty: false });
        siteInitializedRef.current = true;
      }
    }
  }, [initialData, sites, setValue]);

  useEffect(() => {
    if (initialData?.parent_location && parentLocations.length > 0 && !parentLocationInitializedRef.current) {
      const parentLocationFromApi = parentLocations.find((loc) => loc.id === initialData.parent_location) || null;

      if (parentLocationFromApi) {
        setValue('parentLocation', parentLocationFromApi, { shouldValidate: false, shouldDirty: false });
        parentLocationInitializedRef.current = true;
      }
    }
  }, [initialData, parentLocations, setValue]);

  /* ===============================
     SUBMIT
  ================================ */


  // Form validation function
  const validateForm = (): boolean => {
    // Validate custom forms
    const customFormValid = formSchemaRef.current ? formSchemaRef.current.validate() : true;
    return customFormValid;
  };

  const onSubmit = async (data: Partial<LocationFormData>) => {
    // Validate the form including custom forms
    if (!validateForm()) {
      return;
    }

    if (isEdit && initialData) {
      // Check for changes in standard form data
      const hasStandardChanges = Object.keys(data).some((key) => {
        const newValue = data[key as keyof LocationFormData];
        const oldValue = initialData[key as keyof LocationType];

        if (key === 'site') {
          return (newValue as Site | null)?.id !== initialData.site;
        }
        if (key === 'parentLocation') {
          return (newValue as LocationType | null)?.id !== initialData.parent_location;
        }
        return newValue !== oldValue;
      });

      // Check for changes in custom form data
      const hasCustomFormChanges = JSON.stringify(customFormData) !== JSON.stringify(originalCustomFormData);

      const hasChanges = hasStandardChanges || hasCustomFormChanges;

      if (hasChanges && !changeReason && !showChangeReasonPrompt) {
         setShowChangeReasonPrompt(true);
        return;
      }
    }
    try {
      if (!data.name || !data.site || !data.location_type) {
        console.error('Missing required fields');
        return;
      }

      // Prepare form data with custom fields
      const locationData: LocationInput = {
        name: data.name,
        site: data.site.id || '',
        location_type: data.location_type,
        description: data.description,
        parent_location: data.parentLocation?.id || null,
        latitude: data.coordinates?.latitude || null,
        longitude: data.coordinates?.longitude || null,
        ...(Object.keys(customFormData).length > 0 && { custom_fields: customFormData })
      };

      let result;
      if (isEdit && locationId) {
        result = await updateLocation({
          id: locationId,
          location: locationData,
          changeReason
        }).unwrap();
        
        // If in dialog mode, use onSuccess callback or navigate back
        if (isDialogMode) {
          if (onSuccess) {
            onSuccess(result.id, result.name ?? locationData.name);
          } else if (returnTo) {
            navigate(returnTo, {
              state: {
                newLocationId: result.id,
                newLocationName: result.name ?? locationData.name
              }
            });
          }
        } else {
          toListing();
        }
      } else if(isWorkflowEdit && workflowTransaction) {
        await updateTransaction({
          id: workflowTransaction,
          formData: locationData,
        }).unwrap();
        if(setIsEditWorkflow) {
          setIsEditWorkflow(false);
        }
        if(approvalTaskRefetch){
          approvalTaskRefetch();
        }
      } else {
        result = await createLocation(locationData).unwrap();

        // If in dialog mode, use onSuccess callback or navigate back
        if (isDialogMode) {
          if (onSuccess) {
            onSuccess(result.id, result.name ?? locationData.name);
          } else if (returnTo) {
            navigate(returnTo, {
              state: {
                newLocationId: result.id,
                newLocationName: result.name ?? locationData.name
              }
            });
          }
        } else {
          toListing();
        }
      }
    } catch (error) {
      console.error('Failed to save location', error);
      const { fieldErrors, message } = parseApiError(error);
      let matched = false;

      Object.entries(fieldErrors).forEach(([apiField, msg]) => {
        const formField = API_FIELD_TO_FORM_FIELD[apiField];
        if (formField) {
          setError(formField as any, { type: 'server', message: msg });
          matched = true;
        }
      });

      showToast(
        matched
          ? message || 'Please fix the highlighted errors and try again'
          : message || 'Failed to save location. Please try again.',
        'error'
      );
    }
  };

  const handleCancel = () => {
    if (isDialogMode) {
      if (onClose) {
        onClose();
      } else if (returnTo) {
        navigate(returnTo);
      }
    } else {
      backToListing();
    }
  };

  // Check if custom forms are ready (but don't block main form)
  const isCustomFormsReady = !isLoadingContentTypes && !isLoadingFormSchema && isSystemFieldsLoaded;

  return (
    <div className={isDialogMode ? "" : "appWrapper"}>
      <div className={isDialogMode ? "" : "appGridContainer"}>
        <div className={isDialogMode ? "" : "gridWrapper"}>
          <div className={isDialogMode ? "" : "formWrapper"}>
            <div className={isDialogMode ? "" : "formContainer"}>
              <form onSubmit={handleSubmit(onSubmit)}>
                {/* Location Information Section */}
                <div className="fieldGroup" style={{ marginTop: '2rem', ...(isDialogMode && { padding: '0 24px' }) }}>
                  <h3 className="formTitle" style={{ marginBottom: '2rem' }}>
                    Location Information
                  </h3>
                  <div className={isDialogMode ? "" : 'fieldWrapper'} style={isDialogMode ? { padding: '0' } : {}}>
                    {/* Location Name */}
                    {(!isCustomFormsReady || !isFieldHidden('name', systemFieldsConfig)) && (
                      <div className={isDialogMode ? "formField" : 'formField'} style={isDialogMode ? { marginBottom: '24px' } : {}}>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          {isCustomFormsReady ? getFieldLabel('Location Name', 'name', systemFieldsConfig) : 'Location Name*'}
                        </Typography>
                        <Controller
                          name="name"
                          control={control}
                          rules={{ required: 'Location name is required' }}
                          render={({ field }) => (
                            <TextField
                              {...field}
                              value={field.value ?? ''}
                              fullWidth
                              variant="outlined"
                              error={!!errors.name}
                              helperText={errors.name?.message}
                              disabled={!modifiers.includes(field.name) && isWorkflowEdit}
                              placeholder="Enter location name"
                            />
                          )}
                        />
                      </div>
                    )}

                    {/* Site */}
                    {(!isCustomFormsReady || !isFieldHidden('site', systemFieldsConfig)) && (
                      <div className='formField'>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          {isCustomFormsReady ? getFieldLabel('Site', 'site', systemFieldsConfig) : 'Site'}
                        </Typography>
                        <Controller
                          name="site"
                          control={control}
                          rules={{ required: 'Site is required' }}
                          render={({ field: { onChange, value, name: fieldName } }) => (
                            <FormControl fullWidth error={!!errors.site}>
                              <AutoCompleteSelect
                                fullwidth
                                options={siteOptions}
                                value={value?.id || ''}
                                onChange={(val) => {
                                  const selected = sites.find((s) => s.id === val);
                                  onChange(selected || null);
                                  setValue('parent_location_type', '');
                                  setValue('parentLocation', null);
                                }}
                                placeholder="Select Site"
                                loading={isSitesLoading || isSitesFetching}
                                disabled={!modifiers.includes(fieldName) && isWorkflowEdit}
                                searchable={true}
                                searchValue={siteState.search}
                                onSearchChange={handleSiteSearch}
                                onScrollEnd={() => {
                                  if (siteState.hasMore && !isSitesLoading && !isSitesFetching) {
                                    setSiteState(prev => ({ ...prev, page: prev.page + 1 }));
                                  }
                                }}
                              />
                              {errors.site && <FormHelperText>{errors.site.message}</FormHelperText>}
                            </FormControl>
                          )}
                        />
                      </div>
                    )}

                    {/* Location Type */}
                    {(!isCustomFormsReady || !isFieldHidden('location_type', systemFieldsConfig)) && (
                      <div className={isDialogMode ? "formField" : 'formField'} style={isDialogMode ? { marginBottom: '24px' } : {}}>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          {isCustomFormsReady ? getFieldLabel('Location Type', 'location_type', systemFieldsConfig) : 'Location Type*'}
                        </Typography>
                        <Controller
                          name="location_type"
                          control={control}
                          rules={{ required: 'Location type is required' }}
                          render={({ field: { onChange, value, name: fieldName } }) => (
                            <FormControl fullWidth error={!!errors.location_type}>
                              <AutoCompleteSelect
                                fullwidth
                                options={locationTypeOptions}
                                value={value || ''}
                                onChange={(val) => {
                                  onChange(val);
                                  setValue('parent_location_type', '');
                                  setValue('parentLocation', null);
                                }}
                                placeholder="Select Location Type"
                                loading={isLocationTypesLoading}
                                disabled={(!modifiers.includes(fieldName) && isWorkflowEdit) || isLocationTypesLoading}
                              />
                              {errors.location_type && <FormHelperText>{errors.location_type.message}</FormHelperText>}
                            </FormControl>
                          )}
                        />
                      </div>
                    )}

                    {/* Parent Location Type */}
                    {shouldShowParentLocationTypeDropdown && (!isCustomFormsReady || !isFieldHidden('parent_location_type', systemFieldsConfig)) && (
                      <div className={isDialogMode ? "formField" : 'formField'} style={isDialogMode ? { marginBottom: '24px' } : {}}>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          {isCustomFormsReady ? getFieldLabel('Parent Location Type', 'parent_location_type', systemFieldsConfig) : 'Parent Location Type*'}
                        </Typography>
                        <Controller
                          name="parent_location_type"
                          control={control}
                          render={({ field: { onChange, value, name: fieldName } }) => (
                            <FormControl fullWidth>
                              <AutoCompleteSelect
                                key={`parent-location-type-${selectedLocationType}-${parentLocationTypes?.length || 0}`}
                                fullwidth
                                options={parentLocationTypeOptions}
                                value={value || ''}
                                onChange={(val) => {
                                  onChange(val);
                                  // Clear parent location when parent location type changes
                                  setValue('parentLocation', null, { shouldValidate: false });
                                }}
                                placeholder="Select Parent Location Type"
                                loading={isParentLocationTypesLoading}
                                disabled={(!modifiers.includes(fieldName) && isWorkflowEdit) || isParentLocationTypesLoading}
                              />
                            </FormControl>
                          )}
                        />
                      </div>
                    )}

                    {/* Parent Location */}
                    <div className={isDialogMode ? "formField" : 'formSplit'} style={isDialogMode ? { marginBottom: '24px' } : {}}>
                      {/* BUILDING → SITE AS PARENT */}
                      {selectedLocationType === 'BUILDING' && (!isCustomFormsReady || !isFieldHidden('parent_location', systemFieldsConfig)) && (
                        <>
                          <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                            {isCustomFormsReady ? getFieldLabel('Parent Location', 'parent_location', systemFieldsConfig) : 'Parent Location'}
                          </Typography>
                          <FormControl fullWidth disabled>
                            <AutoCompleteSelect
                              fullwidth
                              options={siteOptions}
                              value={selectedSite?.id || ''}
                              onChange={() => {}}
                              placeholder="Parent is derived from selected Site"
                              disabled
                            />
                            <FormHelperText>
                              Parent is derived from selected Site
                            </FormHelperText>
                          </FormControl>
                        </>
                      )}

                      {/* NON-BUILDING → LOCATION TREE */}
                      {shouldShowParentDropdown && (!isCustomFormsReady || !isFieldHidden('parent_location', systemFieldsConfig)) && (
                        <>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          {isCustomFormsReady ? getFieldLabel('Parent Location', 'parent_location', systemFieldsConfig) : 'Parent Location*'}
                        </Typography>
                          <Controller
                            name="parentLocation"
                            control={control}
                            render={({ field }) => {
                              if (isLocationsLoading || isLocationsFetching) {
                                return <CircularProgress size={20} />;
                              }    
                              if (!selectedSite) {
                                return (
                                  <TreeSelect
                                    items={[]}
                                    value=""
                                    onChange={() => {}}
                                    placeholder="Please select a site first"
                                    disabled={true}
                                  />
                                );
                              }
                              if (!selectedParentLocationType) {
                                return (
                                  <TreeSelect
                                    items={[]}
                                    value=""
                                    onChange={() => {}}
                                    placeholder="Please select a parent location type first"
                                    disabled={true}
                                  />
                                );
                              }
                              return (
                                <TreeSelect
                                  items={locationTree}
                                  value={field.value?.id || ''}
                                  onChange={(id) => {
                                    const loc = parentLocations.find(l => l.id === id);
                                    field.onChange(loc || null);
                                  }}
                                  placeholder={
                                    locationTree.length === 0
                                      ? "Not available"
                                      : "Select Location"
                                  }
                                  searchable={true}
                                  searchValue={locationState.search}
                                  onSearchChange={handleLocationSearch}
                                  isLoading={isLocationsLoading || isLocationsFetching}
                                />
                              );
                            }}
                          />
                        </>
                      )}
                    </div>

                    {/* Description */}
                    {(!isCustomFormsReady || !isFieldHidden('description', systemFieldsConfig)) && (
                      <div className={isDialogMode ? "formField" : 'formSplit'} style={isDialogMode ? { marginBottom: '24px' } : {}}>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          {isCustomFormsReady ? getFieldLabel('Description', 'description', systemFieldsConfig) : 'Description'}
                        </Typography>
                        <Controller
                          name="description"
                          control={control}
                          render={({ field }) => (
                            <TextField
                              {...field}
                              fullWidth
                              variant="outlined"
                              disabled={!modifiers.includes(field.name) && isWorkflowEdit}
                              multiline
                              rows={3}
                              placeholder="Enter Description"
                            />
                          )}
                        />
                      </div>
                    )}
                  </div>
                </div>

                {/* Address Details Section */}
                <div className="fieldGroup" style={{ marginBottom: '2rem', ...(isDialogMode && { padding: '0 24px' }) }}>
                  {!isDialogMode && (
                    <h3 className="formTitle">Address Details</h3>
                  )}
                  {isDialogMode && (
                    <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 600, color: '#666' }}>
                      Address Details
                    </Typography>
                  )}
                  <div className={isDialogMode ? "" : 'fieldWrapper'} style={isDialogMode ? { padding: '0' } : {}}>
                    {/* Latitude */}
                    {(!isCustomFormsReady || !isFieldHidden('latitude', systemFieldsConfig)) && (
                      <div className={isDialogMode ? "formField" : 'formField'} style={isDialogMode ? { marginBottom: '24px' } : {}}>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          {isCustomFormsReady ? getFieldLabel('Latitude', 'latitude', systemFieldsConfig) : 'Latitude'}
                        </Typography>
                        <Controller
                          name="coordinates.latitude"
                          control={control}
                          render={({ field }) => (
                            <TextField
                              {...field}
                              value={field.value ?? ''}
                              fullWidth
                              variant="outlined"
                              type="number"
                              inputProps={{ step: 'any' }}
                              disabled={!modifiers.includes(field.name) && isWorkflowEdit}
                              placeholder="Enter Latitude"
                            />
                          )}
                        />
                      </div>
                    )}

                    {/* Longitude */}
                    {(!isCustomFormsReady || !isFieldHidden('longitude', systemFieldsConfig)) && (
                      <div className={isDialogMode ? "formField" : 'formField'} style={isDialogMode ? { marginBottom: '24px' } : {}}>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          {isCustomFormsReady ? getFieldLabel('Longitude', 'longitude', systemFieldsConfig) : 'Longitude'}
                        </Typography>
                        <Controller
                          name="coordinates.longitude"
                          control={control}
                          render={({ field }) => (
                            <TextField
                              {...field}
                              value={field.value ?? ''}
                              fullWidth
                              variant="outlined"
                              type="number"
                              inputProps={{ step: 'any' }}
                              disabled={!modifiers.includes(field.name) && isWorkflowEdit}
                              placeholder="Enter Longitude"
                            />
                          )}
                        />
                      </div>
                    )}
                  </div>
                </div>

                {/* Custom Forms Section */}
                {isCustomFormsReady && locationContentTypeId ? (
                  <div className="fieldGroup" style={{ marginBottom: '2rem', ...(isDialogMode && { padding: '0 24px' }) }}>
                    <FormSchemaRenderer
                      ref={formSchemaRef}
                      contentTypeId={locationContentTypeId}
                      formData={customFormData}
                      onChange={setCustomFormData}
                      errors={customFormErrors}
                      onErrorsChange={setCustomFormErrors}
                      disabled={isSubmitting}
                      onSystemFieldsLoaded={handleSystemFieldsLoaded}
                      isWorkflowEdit={isWorkflowEdit}
                      modifiable={modifiers}
                    />
                  </div>
                ) : !isCustomFormsReady && (isLoadingContentTypes || isLoadingFormSchema) ? (
                  <div className="fieldGroup" style={{ marginBottom: '2rem' }}>
                    <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
                      <CircularProgress size={20} />
                      <Typography variant="body2" color="text.secondary" sx={{ ml: 2 }}>
                        Loading custom forms...
                      </Typography>
                    </Box>
                  </div>
                ) : (contentTypesError || formSchemaError) ? (
                  <div style={{ padding: '20px', color: '#f44336' }}>
                    Failed to load custom forms configuration
                  </div>
                ) : null}

                <div className="fieldGroup" style={{ marginBottom: '2rem', ...(isDialogMode && { padding: '0 24px' }) }}>
                  <div className={isDialogMode ? "" : 'fieldWrapper'}>

                    {isEdit && showChangeReasonPrompt && (
                      <div className={isDialogMode ? "formField" : "formField"} style={isDialogMode ? { marginBottom: '24px' } : {}}>
                        <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                          Reason for Change  *
                        </Typography>
                        <TextField
                          fullWidth
                          required
                          name="changeReason"
                          value={changeReason}
                          onChange={(e) => setChangeReason(e.target.value)}
                          error={!changeReason}
                          helperText={
                           !changeReason ? 'Please provide a reason' : ''
                          }
                          placeholder="Enter Reason for Change"
                        />
                      </div>
                    )}
                  </div>
                </div>

                {/* Form Actions */}
                <Box
                  sx={{
                    mt: 3,
                    display: 'flex',
                    justifyContent: 'flex-end',
                    gap: 2,
                    ...(isDialogMode && {
                      borderTop: '1px solid #e0e0e0',
                      pt: 2,
                      px: 3,
                      pb: 2,
                      mx: 0
                    })
                  }}
                >
                  { !isWorkflowEdit &&
                    <Button
                      variant="outlined"
                      color="secondary"
                      onClick={handleCancel}
                      disabled={isSubmitting}
                      className="button button__bordered--primary"
                    >
                      Cancel
                    </Button>
                  }
                  <Button
                    type="submit"
                    variant="contained"
                    color="primary"
                    disabled={isSubmitting || isCreating || isUpdating}
                    className="button button__solid--primary"
                  >
                    {isEdit ? 'Update Location' : isWorkflowEdit ? 'Save' : 'Create Location'}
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

export default LocationForm;