
import React, { useState, useEffect, useMemo, useRef } from 'react';
import UnifiedAssetSelector from '../../assetTransfer/UnifiedAssetSelector';
import {
  Button,
  Checkbox,
  CircularProgress,
  FormControl,
  FormControlLabel,
  FormHelperText,
  MenuItem,
  Paper,
  Select,
  TextField,
  Typography,
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { format, isAfter, parseISO } from 'date-fns';

import styles from '../../../pages/AssetManagement/AssetCreate/AssetCreate.module.scss';
import TreeSelect from '../../common/TreeSelect/TreeSelect';
import AutoCompleteSelect from '../../common/AutoCompleteSelect/AutoCompleteSelect';
import { transformToTreeStructure } from '../../../utils/treeUtils';
import { useDebounce } from '../../../hooks/useDebounce';

import { AuditAsset, AuditRequest, AuditRequestFormData, AuditType } from '../../../types/audit.types';
import { ASSET_FIELDS } from '../../../constants/auditConstants';
import userService from '../../../services/userService';
import auditService from '../../../services/auditService';
import useAuth from '../../../hooks/useAuth';
import FormSchemaRenderer from '../../customForms/FormSchemaRenderer/FormSchemaRenderer';
import { FormSchemaRendererHandle } from '../../../types/customForms.types';

import {
  useGetLocationsDropdownQuery,
} from '../../../store/api/locationApi';
import {
  useGetAssetCategoriesDropdownQuery,
  useGetAssetConditionsDropdownQuery,
  useGetAssetStatusDropdownQuery,
} from '../../../store/api/assetApi';
import { useGetDepartmentsDropdownQuery } from '../../../store/api/departmentAPI';
import { useGetEntityContentTypesQuery, useGetEntityFormSchemaQuery } from '../../../store/api/customFormsApi';
import { isFieldHidden, getFieldLabel, SystemFieldsConfig, isFieldMandatory } from '../../../utils/systemFieldsUtils';

const PAGE_SIZE = 25;
const DEBOUNCE_MS = 350;

type OptionItem = { label: string; value: string };
type CategoryRaw = {
  id: string;
  name: string;
  parent_category?: string | null;
};
type LocationRaw = {
  id: string;
  name: string;
  parent_location?: string | null;
};

interface Asset {
  id: string;
  name: string;
  asset_code?: string;
  category?: string;
  location?: string;
  department?: string;
  custodian?: string;
}

interface UserOption {
  id: string;
  name: string;
  email: string;
}

interface FormErrors {
  name?: string;
  type?: string;
  start_date?: string;
  end_date?: string;
  visible_fields?: string;
  assigned_to?: string;
  re_verifier?: string;
  assets?: string;
  categories?: string;
}

interface AuditRequestFormUnifiedProps {
  initialData?: AuditRequest;
  onSubmit: (data: AuditRequestFormData) => void;
  onCancel: () => void;
  loading?: boolean;
  /** Field-level errors from a failed API submit, keyed by backend field name */
  fieldErrors?: Record<string, string>;
}

// Backend field name -> local form error key
const API_TO_FORM_FIELD: Record<string, keyof FormErrors> = {
  name: 'name',
  audit_type: 'type',
  start_date: 'start_date',
  end_date: 'end_date',
  visible_fields: 'visible_fields',
  assigned_auditor: 'assigned_to',
  re_verifier: 're_verifier',
};

const AuditRequestFormUnified: React.FC<AuditRequestFormUnifiedProps> = ({
  initialData,
  onSubmit,
  onCancel,
  loading = false,
  fieldErrors,
}) => {
  const isEditMode = !!initialData;
  const { user: loggedUser } = useAuth();

  // Custom form state
  const [customFormData, setCustomFormData] = useState<Record<string, any>>({});
  const [customFormErrors, setCustomFormErrors] = useState<Record<string, string>>({});
  const formSchemaRef = useRef<FormSchemaRendererHandle>(null);
  const [systemFieldsConfig, setSystemFieldsConfig] = useState<SystemFieldsConfig>({});

  // Form state
  const [formData, setFormData] = useState<AuditRequestFormData>({
    name: '',
    type: 'self',
    start_date: '',
    end_date: '',
    is_specific_asset: false,
    visible_fields: [],
    assigned_to: '',
    re_verifier: '',
    assets: [],
    categories: [],
    locations: [],
    departments: [],
    statuses: [],
    conditions: []
  });

  const [formErrors, setFormErrors] = useState<FormErrors>({});

  // Surface server-side (API) validation errors under their field, same as client-side ones
  useEffect(() => {
    if (!fieldErrors) return;
    const mapped: FormErrors = {};
    Object.entries(fieldErrors).forEach(([apiField, msg]) => {
      const formField = API_TO_FORM_FIELD[apiField];
      if (formField) mapped[formField] = msg;
    });
    if (Object.keys(mapped).length > 0) {
      setFormErrors(prev => ({ ...prev, ...mapped }));
    }
  }, [fieldErrors]);
  const [selectedAssets, setSelectedAssets] = useState<any[]>([]);
  const [users, setUsers] = useState<UserOption[]>([]);
  const [loadingUsers, setLoadingUsers] = useState<boolean>(false);
  const [userSearch, setUserSearch] = useState('');
  const [userPage, setUserPage] = useState(1);
  const [hasMoreUsers, setHasMoreUsers] = useState(true);
  
  // Re-verifier users state
  const [reVerifierUsers, setReVerifierUsers] = useState<UserOption[]>([]);
  const [loadingReVerifierUsers, setLoadingReVerifierUsers] = useState<boolean>(false);
  const [reVerifierSearch, setReVerifierSearch] = useState('');
  const [reVerifierPage, setReVerifierPage] = useState(1);
  const [hasMoreReVerifierUsers, setHasMoreReVerifierUsers] = useState(true);
  
  // Visible fields search state
  const [visibleFieldsSearch, setVisibleFieldsSearch] = useState('');

  // Search states
  const [categoriesSearch, setCategoriesSearch] = useState('');
  const [categoriesOptions, setCategoriesOptions] = useState<CategoryRaw[]>([]);

  const [locationsSearch, setLocationsSearch] = useState('');
  const [locationsOptions, setLocationsOptions] = useState<LocationRaw[]>([]);

  const [departmentSearch, setDepartmentSearch] = useState('');
  const [departmentPage, setDepartmentPage] = useState(1);
  const [departmentOptionsList, setDepartmentOptionsList] = useState<OptionItem[]>([]);

  const [statusSearch, setStatusSearch] = useState('');
  const [statusPage, setStatusPage] = useState(1);
  const [statusOptionsList, setStatusOptionsList] = useState<OptionItem[]>([]);

  const [conditionSearch, setConditionSearch] = useState('');
  const [conditionPage, setConditionPage] = useState(1);
  const [conditionOptionsList, setConditionOptionsList] = useState<OptionItem[]>([]);

  // Custom forms queries
  const { data: entityContentTypes } = useGetEntityContentTypesQuery();
  const auditContentType = entityContentTypes?.find(
    (entity) => entity.label === 'Audit' || entity.value === 'audit'
  );
  const auditContentTypeId = auditContentType?.content_type_id;
  const {
    data: formSchema,
    isLoading: isLoadingFormSchema,
  } = useGetEntityFormSchemaQuery(auditContentTypeId || '', {
    skip: !auditContentTypeId,
  });

  // Initialize system fields config when form schema loads
  React.useEffect(() => {
    if (formSchema?.system_sections) {
      const config: SystemFieldsConfig = {};
      
      formSchema.system_sections.forEach(section => {
        section.fields.forEach(field => {
          config[field.slug] = {
            is_hidden: field.is_hidden,
            is_mandatory: field.is_mandatory
          };
        });
      });
      
      setSystemFieldsConfig(config);
    }
  }, [formSchema]);

  // Handle system fields loaded callback from FormSchemaRenderer (for consistency)
  const handleSystemFieldsLoaded = React.useCallback((config: SystemFieldsConfig) => {
    setSystemFieldsConfig(config);
  }, []);

  const debouncedCategoriesSearch = useDebounce(categoriesSearch, DEBOUNCE_MS);
  const debouncedLocationsSearch = useDebounce(locationsSearch, DEBOUNCE_MS);
  const debouncedDepartmentSearch = useDebounce(departmentSearch, DEBOUNCE_MS);
  const debouncedStatusSearch = useDebounce(statusSearch, DEBOUNCE_MS);
  const debouncedConditionSearch = useDebounce(conditionSearch, DEBOUNCE_MS);

  // API queries
  const {
    data: categoriesData,
    isLoading: categoriesLoading,
  } = useGetAssetCategoriesDropdownQuery({
    search: debouncedCategoriesSearch || undefined,
  });

  const {
    data: locationsData,
    isLoading: locationsLoading,
  } = useGetLocationsDropdownQuery({
    include_tree: true,
    search: debouncedLocationsSearch || undefined,
  });

  const {
    data: departmentsData,
    isLoading: departmentLoading,
  } = useGetDepartmentsDropdownQuery({
    page: departmentPage,
    limit: PAGE_SIZE,
    search: debouncedDepartmentSearch || undefined,
  });

  const {
    data: statusesData,
    isLoading: statusLoading,
  } = useGetAssetStatusDropdownQuery({
    search: debouncedStatusSearch || undefined,
    page: statusPage,
    limit: PAGE_SIZE,
  });

  const {
    data: conditionsData,
    isLoading: conditionLoading,
  } = useGetAssetConditionsDropdownQuery({
    search: debouncedConditionSearch || undefined,
    page: conditionPage,
    limit: PAGE_SIZE,
  });


  // Reset page when search changes
  useEffect(() => setDepartmentPage(1), [debouncedDepartmentSearch]);
  useEffect(() => setStatusPage(1), [debouncedStatusSearch]);
  useEffect(() => setConditionPage(1), [debouncedConditionSearch]);

  // Sync options from query results
  useEffect(() => {
    if (categoriesData?.results) {
      const results = categoriesData.results as CategoryRaw[];
      setCategoriesOptions(results);
    }
  }, [categoriesData]);

  useEffect(() => {
    if (locationsData?.results) {
      const results = locationsData.results as LocationRaw[];
      setLocationsOptions(results);
    }
  }, [locationsData]);

  useEffect(() => {
    if (departmentsData?.results) {
      const results = departmentsData.results.map(
        (d: { id: string; name: string }) => ({ label: d.name, value: d.id })
      );
      if (departmentPage === 1) setDepartmentOptionsList(results);
      else setDepartmentOptionsList((prev) => [...prev, ...results]);
    }
  }, [departmentsData, departmentPage]);

  useEffect(() => {
    if (statusesData?.results) {
      const results = statusesData.results.map(
        (s: { id: string; name: string }) => ({ label: s.name, value: s.id })
      );
      if (statusPage === 1) setStatusOptionsList(results);
      else setStatusOptionsList((prev) => [...prev, ...results]);
    }
  }, [statusesData, statusPage]);

  useEffect(() => {
    if (conditionsData?.results) {
      const results = conditionsData.results.map(
        (c: { id: string; name: string }) => ({ label: c.name, value: c.id })
      );
      if (conditionPage === 1) setConditionOptionsList(results);
      else setConditionOptionsList((prev) => [...prev, ...results]);
    }
  }, [conditionsData, conditionPage]);

  // Initialize form with initial data
  useEffect(() => {
    if (initialData) {
      // Backend exposes filter IDs at the top level, but older payloads only had them
      // nested under detailed_config (or its alias `config`). Fall back through both.
      const cfg = initialData.detailed_config || initialData.config || null;
      const pick = (key: 'categories' | 'locations' | 'departments' | 'statuses' | 'conditions') =>
        initialData[key] || cfg?.[key] || [];

      setFormData({
        name: initialData.name,
        type: initialData.audit_type as AuditType,
        start_date: initialData.start_date,
        end_date: initialData.end_date,
        is_specific_asset: initialData.audit_scope === 'specific',
        visible_fields: initialData.visible_fields,
        assigned_to: initialData.assigned_auditor || '',
        re_verifier: initialData.re_verifier || '',
        assets: [], // Will be populated by fetchAssetsForEdit
        categories: pick('categories'),
        locations: pick('locations'),
        departments: pick('departments'),
        statuses: pick('statuses'),
        conditions: pick('conditions')
      });

      // Initialize custom form data if available
      if (initialData.custom_fields) {
        setCustomFormData(initialData.custom_fields);
      }

      // If this is a specific asset audit, fetch the audit assets for display
      if (initialData.audit_scope === 'specific') {
        fetchAssetsForEdit(initialData.id);
      }

      // Fetch selected categories and locations to ensure they're available in the tree
      const resolvedCategories = pick('categories');
      const resolvedLocations = pick('locations');
      if (resolvedCategories.length > 0) {
        fetchSelectedCategories(resolvedCategories);
      }
      if (resolvedLocations.length > 0) {
        fetchSelectedLocations(resolvedLocations);
      }
    }
  }, [initialData]);

  // Fetch asset details for edit mode from audit assets
  const fetchAssetsForEdit = async (auditRequestId: string) => {
    try {
      const response = await auditService.getAuditAssets(auditRequestId, {
        page: 1,
        limit: 100 // Get all assets for this audit
      });

      // Transform audit assets to the format expected by AssetSelector
      const assets = response.results.map((auditAsset: AuditAsset) => ({
        id: auditAsset.asset,
        name: auditAsset.asset_name,
        asset_tag: auditAsset.asset_tag,
        serial_number: auditAsset.serial_number,
      }));

      setSelectedAssets(assets);
      
      // Also update the form data with asset IDs
      setFormData(prev => ({
        ...prev,
        assets: assets.map((asset: any) => asset.id)
      }));
    } catch (error) {
      console.error('Error fetching audit assets for edit mode:', error);
    }
  };

  // Fetch selected categories to ensure they're available in the tree
  const fetchSelectedCategories = async (categoryIds: string[]) => {
    try {
      const selectedCategories = await auditService.getCategoriesForEdit(categoryIds);
      
      // Merge with existing options, avoiding duplicates
      setCategoriesOptions(prev => {
        const existingIds = new Set(prev.map(cat => cat.id));
        const newCategories = selectedCategories.filter(cat => !existingIds.has(cat.id));
        return [...prev, ...newCategories];
      });
    } catch (error) {
      console.error('Error fetching selected categories:', error);
    }
  };

  // Fetch selected locations to ensure they're available in the tree
  const fetchSelectedLocations = async (locationIds: string[]) => {
    try {
      const selectedLocations = await auditService.getLocationsForEdit(locationIds);
      
      // Merge with existing options, avoiding duplicates
      setLocationsOptions(prev => {
        const existingIds = new Set(prev.map(loc => loc.id));
        const newLocations = selectedLocations.filter(loc => !existingIds.has(loc.id));
        return [...prev, ...newLocations];
      });
    } catch (error) {
      console.error('Error fetching selected locations:', error);
    }
  };

  // Debounce user search
  const debouncedUserSearch = useDebounce(userSearch, DEBOUNCE_MS);
  const userSearchRef = useRef(debouncedUserSearch);

  useEffect(() => {
    const searchChanged = debouncedUserSearch !== userSearchRef.current;
    userSearchRef.current = debouncedUserSearch;

    // If search changed and we're not on page 1, reset to page 1.
    // The page state change will re-trigger this effect with page=1.
    if (searchChanged && userPage !== 1) {
      setUserPage(1);
      setUsers([]);
      return;
    }

    // Clear list immediately when search changes (page already 1)
    if (searchChanged) {
      setUsers([]);
    }

    let cancelled = false;
    const fetchAuditUsers = async () => {
      setLoadingUsers(true);
      try {
        const response = await userService.fetchAuditUsers({
          page: userPage,
          limit: 10,
          search: debouncedUserSearch || undefined,
        });
        if (cancelled) return;
        const userOptions: UserOption[] = response.results.map(user => ({
          id: user.id,
          name: user.name,
          email: user.email,
        }));
        setUsers(prev => userPage === 1 ? userOptions : [...prev, ...userOptions]);
        setHasMoreUsers(response.next !== null);
      } catch (error) {
        if (!cancelled) console.error('Error fetching users:', error);
      } finally {
        if (!cancelled) setLoadingUsers(false);
      }
    };
    fetchAuditUsers();
    return () => { cancelled = true; };
  }, [userPage, debouncedUserSearch]);

  // Debounce re-verifier search
  const debouncedReVerifierSearch = useDebounce(reVerifierSearch, DEBOUNCE_MS);
  const reVerifierSearchRef = useRef(debouncedReVerifierSearch);

  useEffect(() => {
    const searchChanged = debouncedReVerifierSearch !== reVerifierSearchRef.current;
    reVerifierSearchRef.current = debouncedReVerifierSearch;

    // If search changed and we're not on page 1, reset to page 1.
    if (searchChanged && reVerifierPage !== 1) {
      setReVerifierPage(1);
      setReVerifierUsers([]);
      return;
    }

    // Clear list immediately when search changes (page already 1)
    if (searchChanged) {
      setReVerifierUsers([]);
    }

    let cancelled = false;
    const fetchReVerifierUsers = async () => {
      setLoadingReVerifierUsers(true);
      try {
        const response = await userService.fetchAuditUsers({
          page: reVerifierPage,
          limit: 10,
          search: debouncedReVerifierSearch || undefined,
        });
        if (cancelled) return;
        const userOptions: UserOption[] = response.results.map(user => ({
          id: user.id,
          name: user.name,
          email: user.email,
        }));
        setReVerifierUsers(prev => reVerifierPage === 1 ? userOptions : [...prev, ...userOptions]);
        setHasMoreReVerifierUsers(response.next !== null);
      } catch (error) {
        if (!cancelled) console.error('Error fetching re-verifier users:', error);
      } finally {
        if (!cancelled) setLoadingReVerifierUsers(false);
      }
    };
    fetchReVerifierUsers();
    return () => { cancelled = true; };
  }, [reVerifierPage, debouncedReVerifierSearch]);

  // Trees for TreeSelect
  const categoryTree = useMemo(() => {
    if (!categoriesOptions.length) return [];
    const withParent = categoriesOptions.map((cat) => ({
      id: cat.id,
      name: cat.name,
      parent_category: cat.parent_category ?? null,
    }));
    return transformToTreeStructure(withParent);
  }, [categoriesOptions]);

  const locationTree = useMemo(() => {
    if (!locationsOptions.length) return [];
    const withParent = locationsOptions.map((loc) => ({
      id: loc.id,
      name: loc.name,
      parent_location: loc.parent_location ?? null,
    }));
    return transformToTreeStructure(withParent);
  }, [locationsOptions]);

  // Transform ASSET_FIELDS to tree structure for TreeSelect
  const visibleFieldsTree = useMemo(() => {
    return ASSET_FIELDS.map(field => ({
      id: field.value,
      name: field.label,
      parent_category: null, // Flat structure, no parent
    }));
  }, []);

  // Event handlers
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    if (formErrors[name as keyof FormErrors]) {
      setFormErrors(prev => ({ ...prev, [name]: undefined }));
    }
  };

  const handleSelectChange = (e: React.ChangeEvent<HTMLInputElement> | { target: { name: string; value: string } }) => {
    const name = e.target.name as keyof AuditRequestFormData;
    const value = e.target.value;

    setFormData(prev => {
      const updated = { ...prev, [name]: value };
      if (name === 'type' && value === 'self') {
        updated.assigned_to = '';
      }
      return updated;
    });

    if (name in formErrors) {
      setFormErrors(prev => ({ ...prev, [name]: undefined }));
    }
  };

  const handleDateChange = (name: 'start_date' | 'end_date', date: Date | null) => {
    if (date && !isNaN(date.getTime())) {
      const formattedDate = format(date, 'yyyy-MM-dd');
      setFormData(prev => {
        const updated = { ...prev, [name]: formattedDate };
        
        // When start_date is set/changed, clear or auto-adjust end_date if it's before the new start date
        if (name === 'start_date' && prev.end_date) {
          const endDate = parseISO(prev.end_date);
          if (isAfter(date, endDate)) {
            updated.end_date = '';
          }
        }
        
        return updated;
      });
      
      // Clear validation errors when user selects a valid date
      if (name in formErrors) {
        setFormErrors(prev => ({ ...prev, [name]: undefined }));
      }
      
      // If we cleared end_date due to start_date change, also clear end_date validation error
      if (name === 'start_date' && formData.end_date && isAfter(date, parseISO(formData.end_date))) {
        setFormErrors(prev => ({ ...prev, end_date: undefined }));
      }
    } else {
      // Handle case when date is cleared/null
      setFormData(prev => {
        const updated = { ...prev, [name]: '' };
        
        // Clear end_date when start_date is cleared
        if (name === 'start_date') {
          updated.end_date = '';
        }
        
        return updated;
      });
      
      // Clear validation errors for both dates when start_date is cleared
      if (name === 'start_date') {
        setFormErrors(prev => ({ ...prev, start_date: undefined, end_date: undefined }));
      } else if (name in formErrors) {
        setFormErrors(prev => ({ ...prev, [name]: undefined }));
      }
    }
  };

  const handleCheckboxChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, checked } = e.target;
    setFormData(prev => ({ ...prev, [name]: checked }));
  };

  // Validation
  const validateForm = (): boolean => {
    const errors: FormErrors = {};

    // Validate system fields based on configuration - only for fields that exist in system fields
    if (!isFieldHidden('name', systemFieldsConfig) && !formData.name.trim()) {
      errors.name = 'Audit name is required';
    }
    if (!isFieldHidden('audit_type', systemFieldsConfig) && isFieldMandatory('audit_type', systemFieldsConfig) && !formData.type) {
      errors.type = 'Audit type is required';
    }
    
    // Enhanced date validation
    if (!isFieldHidden('start_date', systemFieldsConfig) && isFieldMandatory('start_date', systemFieldsConfig) && !formData.start_date) {
      errors.start_date = 'Start date is required';
    }
    
    if (!isFieldHidden('end_date', systemFieldsConfig) && isFieldMandatory('end_date', systemFieldsConfig) && !formData.end_date) {
      errors.end_date = 'End date is required';
    } else if (formData.start_date && formData.end_date) {
      // Both dates are present, validate that end date is not before start date
      const startDate = parseISO(formData.start_date);
      const endDate = parseISO(formData.end_date);
      
      if (isAfter(startDate, endDate)) {
        errors.end_date = 'End date cannot be before start date';
      }
    }
    
    if (!isFieldHidden('visible_fields', systemFieldsConfig) && isFieldMandatory('visible_fields', systemFieldsConfig) && formData.visible_fields.length === 0) {
      errors.visible_fields = 'At least one visible field must be selected';
    }
    if (formData.type === 'aided' && !formData.assigned_to) errors.assigned_to = 'Assigned user is required for aided audits';

    if (formData.is_specific_asset) {
      if (selectedAssets.length === 0) errors.assets = 'At least one asset must be selected for specific asset audit';
      // if (!isFieldHidden('re_verifier', systemFieldsConfig )) {
      //   if (formData.type !== 'self' && !formData.re_verifier) errors.re_verifier = 'Re-verifier is required for aided specific asset audits';
      // }
    } else {
      if (
        (formData.categories || []).length === 0 &&
        (formData.locations || []).length === 0 &&
        (formData.departments || []).length === 0 &&
        (formData.statuses || []).length === 0 &&
        (formData.conditions || []).length === 0
      ) {
        errors.categories = 'At least one filter must be selected for detailed audit';
      }
    }

    // Validate custom fields
    let customFieldsValid = true;
    if (formSchemaRef.current) {
      customFieldsValid = formSchemaRef.current.validate();
      
      // If custom fields validation fails, add a general error message
      if (!customFieldsValid) {
        errors.categories = errors.categories || 'Please fill in all required custom fields in the Additional Information section';
      }
    }
    
    setFormErrors(errors);
    return Object.keys(errors).length === 0 && customFieldsValid;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const updatedFormData = {
      ...formData,
      assets: selectedAssets.map((a: any) => a.id),
      custom_fields: customFormData,
    };

    if (!validateForm()) return;

    onSubmit(updatedFormData);
  };

  return (
    <div className={`appWrapper ${styles.addAssetContainer}`}>
      <h3 className="pageTitle">{isEditMode ? 'Edit Audit Request' : 'Create Audit Request'}</h3>

      <div className={styles.singlePageForm}>
        <div className={styles.formContent}>
          {/* Basic Information */}
          <Paper className={styles.AssetStepsContainer}>
            <Typography variant="h6" className={styles.pageTitle}>
              Basic Information
            </Typography>
            
            <div className={styles.formContainer}>
              {!isFieldHidden('name', systemFieldsConfig) && (
                <div className={styles.formFields}>
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                    {getFieldLabel('Audit Name', 'name', systemFieldsConfig)}
                  </Typography>
                  <TextField
                    fullWidth
                    name="name"
                    value={formData.name}
                    onChange={handleInputChange}
                    error={!!formErrors.name}
                    helperText={formErrors.name}
                    disabled={isEditMode}
                    size="small"
                    placeholder="Audit Name"
                  />
                </div>
              )}

              {!isFieldHidden('audit_type', systemFieldsConfig) && (
                <div className={styles.formFields}>
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                    {getFieldLabel('Audit Type', 'audit_type', systemFieldsConfig)}
                  </Typography>
                  <FormControl fullWidth error={!!formErrors.type} size="small">
                    <Select
                      name="type"
                      value={formData.type}
                      onChange={handleSelectChange}
                      placeholder="Audit Type"
                    >
                      <MenuItem value="self">Self Audit</MenuItem>
                      <MenuItem value="aided">Aided Audit</MenuItem>
                    </Select>
                    {formErrors.type && <FormHelperText>{formErrors.type}</FormHelperText>}
                  </FormControl>
                </div>
              )}
            </div>

            <div className={styles.formContainer}>
              {!isFieldHidden('start_date', systemFieldsConfig) && (
                <div className={styles.formFields}>
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                    {getFieldLabel('Start Date', 'start_date', systemFieldsConfig)}
                  </Typography>
                  <LocalizationProvider dateAdapter={AdapterDateFns}>
                    <DatePicker
                      value={formData.start_date ? parseISO(formData.start_date) : null}
                      onChange={(date) => handleDateChange('start_date', date)}
                      minDate={new Date()}
                      slotProps={{
                        textField: {
                          fullWidth: true,
                          error: !!formErrors.start_date,
                          helperText: formErrors.start_date || 'Start date cannot be in the past',
                          size: 'small'
                        },
                        actionBar: {
                          actions: ['clear'],
                        },
                      }}
                    />
                  </LocalizationProvider>
                </div>
              )}

              {!isFieldHidden('end_date', systemFieldsConfig) && (
                <div className={styles.formFields}>
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                    {getFieldLabel('End Date', 'end_date', systemFieldsConfig)}
                  </Typography>
                  <LocalizationProvider dateAdapter={AdapterDateFns}>
                    <DatePicker
                      value={formData.end_date ? parseISO(formData.end_date) : null}
                      onChange={(date) => handleDateChange('end_date', date)}
                      minDate={formData.start_date ? parseISO(formData.start_date) : undefined}
                      disabled={!formData.start_date}
                      slotProps={{
                        textField: {
                          fullWidth: true,
                          error: !!formErrors.end_date,
                          helperText: formErrors.end_date || (!formData.start_date ? 'Please select start date first' : 'End date must be after start date'),
                          size: 'small'
                        },
                        actionBar: {
                          actions: ['clear'],
                        },       
                      }}
                    />
                  </LocalizationProvider>
                </div>
              )}
            </div>

            <div className={styles.formContainer}>
              <div className={styles.formFields}>
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={formData.is_specific_asset}
                      onChange={handleCheckboxChange}
                      name="is_specific_asset"
                      color="primary"
                      disabled={isEditMode}
                    />
                  }
                  label="Specific Asset Audit (if unchecked, this will be a Detailed Audit)"
                />
              </div>
            </div>

            {!isFieldHidden('visible_fields', systemFieldsConfig) && (
              <div className={styles.formContainer}>
                <div className={styles.formFields}>
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                    {getFieldLabel('Visible Fields', 'visible_fields', systemFieldsConfig)}
                  </Typography>
                  <FormControl fullWidth error={!!formErrors.visible_fields}>
                    <TreeSelect
                      label="Visible Fields"
                      items={visibleFieldsTree}
                      value={formData.visible_fields || []}
                      onChange={(value) => {
                        setFormData(prev => ({
                          ...prev,
                          visible_fields: Array.isArray(value) ? value : [value].filter(Boolean),
                        }));
                        if (formErrors.visible_fields) {
                          setFormErrors(prev => ({ ...prev, visible_fields: undefined }));
                        }
                      }}
                      placeholder="Select Visible Fields"
                      multiple
                      searchable
                      searchValue={visibleFieldsSearch}
                      onSearchChange={(v) => setVisibleFieldsSearch(v)}
                      isLoading={false}
                      disabled={false}
                    />
                    {formErrors.visible_fields && (
                      <FormHelperText>{formErrors.visible_fields}</FormHelperText>
                    )}
                  </FormControl>
                </div>
              </div>
            )}

            {formData.type === 'aided' && (
              <div className={styles.formContainer}>
                <div className={styles.formFields}>
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                    Assigned To*
                  </Typography>
                  <AutoCompleteSelect
                    fullwidth
                    options={users
                      .filter((u) => u.email !== loggedUser?.email)
                      .map((u) => ({ label: u.name, value: u.id }))}
                    value={formData.assigned_to || ''}
                    onChange={(value) => {
                      setFormData(prev => ({ ...prev, assigned_to: value as string }));
                      if (formErrors.assigned_to) {
                        setFormErrors(prev => ({ ...prev, assigned_to: undefined }));
                      }
                    }}
                    placeholder="Select assigned user"
                    loading={loadingUsers}
                    disabled={false}
                    searchable
                    searchValue={userSearch}
                    onSearchChange={setUserSearch}
                    onScrollEnd={() => {
                      if (hasMoreUsers && !loadingUsers) {
                        setUserPage(prev => prev + 1);
                      }
                    }}
                  />
                  {formErrors.assigned_to && (
                    <FormHelperText error>{formErrors.assigned_to}</FormHelperText>
                  )}
                </div>

                {!isFieldHidden('re_verifier', systemFieldsConfig) && (
                  <div className={styles.formFields}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      {getFieldLabel('Re-Verifier', 're_verifier', systemFieldsConfig)}
                    </Typography>
                    <AutoCompleteSelect
                      fullwidth
                      options={reVerifierUsers
                        .filter((u) => u.email !== loggedUser?.email)
                        .map((u) => ({ label: u.name, value: u.id }))}
                      value={formData.re_verifier || ''}
                      onChange={(value) => {
                        setFormData(prev => ({ ...prev, re_verifier: value as string }));
                        if (formErrors.re_verifier) {
                          setFormErrors(prev => ({ ...prev, re_verifier: undefined }));
                        }
                      }}
                      placeholder="Select re-verifier"
                      loading={loadingReVerifierUsers}
                      disabled={false}
                      searchable
                      searchValue={reVerifierSearch}
                      onSearchChange={setReVerifierSearch}
                      onScrollEnd={() => {
                        if (hasMoreReVerifierUsers && !loadingReVerifierUsers) {
                          setReVerifierPage(prev => prev + 1);
                        }
                      }}
                    />
                    {formErrors.re_verifier && (
                      <FormHelperText error>{formErrors.re_verifier}</FormHelperText>
                    )}
                  </div>
                )}
              </div>
            )}
          </Paper>

          {/* Configuration Section */}
          <Paper className={styles.AssetStepsContainer}>
            <Typography variant="h6" className={styles.pageTitle}>
              {formData.is_specific_asset ? 'Specific Asset Configuration' : 'Detailed Configuration'}
            </Typography>

            {formData.is_specific_asset ? (
              <>
                <div className={styles.formContainer}>
                  <div className={styles.formFields + ' ' + styles.fullWidth}>
                    <UnifiedAssetSelector
                      mode="bulk"
                      selectedAssets={selectedAssets}
                      onAssetSelect={(assets) => setSelectedAssets(assets)}
                    />
                    {formErrors.assets && (
                      <FormHelperText error sx={{ mt: 1 }}>
                        {formErrors.assets}
                      </FormHelperText>
                    )}
                  </div>
                </div>

              </>
            ) : (
              <>
                <div className={styles.formContainer}
                  style={{
                    display: 'flex',
                    flexDirection: 'row',
                    gap: '16px',
                    width: '100%',
                    flexWrap: 'nowrap',
                  }}
                >
                  <div className={styles.formFields} style={{flex: 1,minWidth: 0}}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Categories
                    </Typography>
                    <FormControl fullWidth error={!!formErrors.categories}>
                      <TreeSelect
                        items={categoryTree}
                        value={formData.categories || []}
                        onChange={(value) => {
                          setFormData(prev => ({
                            ...prev,
                            categories: Array.isArray(value) ? value : [value].filter(Boolean),
                          }));
                          if (formErrors.categories) {
                            setFormErrors(prev => ({ ...prev, categories: undefined }));
                          }
                        }}
                        placeholder="Select Categories"
                        multiple
                        searchable
                        searchValue={categoriesSearch}
                        onSearchChange={(v) => setCategoriesSearch(v)}
                        isLoading={categoriesLoading}
                        disabled={categoriesLoading}
                      />
                      {formErrors.categories && (
                        <FormHelperText>{formErrors.categories}</FormHelperText>
                      )}
                    </FormControl>
                  </div>

                  <div className={styles.formFields} style={{flex: 1,minWidth: 0}}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Locations
                    </Typography>
                    <FormControl fullWidth>
                      <TreeSelect
                        items={locationTree}
                        value={formData.locations || []}
                        onChange={(value) => {
                          setFormData(prev => ({
                            ...prev,
                            locations: Array.isArray(value) ? value : [value].filter(Boolean),
                          }));
                        }}
                        placeholder="Select Locations"
                        multiple
                        searchable
                        searchValue={locationsSearch}
                        onSearchChange={(v) => setLocationsSearch(v)}
                        isLoading={locationsLoading}
                        disabled={locationsLoading}
                      />
                    </FormControl>
                  </div>

                  <div className={styles.formFields} style={{flex: 1,minWidth: 0}}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Departments
                    </Typography>
                    <FormControl fullWidth>
                      <AutoCompleteSelect
                        fullwidth
                        multiple
                        searchable
                        options={departmentOptionsList}
                        value={formData.departments || []}
                        onChange={(value) => {
                          setFormData(prev => ({
                            ...prev,
                            departments: value as string[],
                          }));
                        }}
                        searchValue={departmentSearch}
                        onSearchChange={setDepartmentSearch}
                        placeholder="Type to search..."
                        loading={departmentLoading}
                        onScrollEnd={() => {
                          if (departmentsData?.next && !departmentLoading) {
                            setDepartmentPage(p => p + 1);
                          }
                        }}
                        sx={{
                          '& .MuiOutlinedInput-notchedOutline': {
                            border: 'none',
                          },
                        }}
                      />
                    </FormControl>
                  </div>
                </div>

                <div className={styles.formContainer}
                  style={{
                    display: 'flex',
                    flexDirection: 'row',
                    gap: '16px',
                    width: '100%',
                    flexWrap: 'nowrap',
                    marginTop: '16px',
                  }}
                >
                  <div className={styles.formFields} style={{flex: 1,minWidth: 0}}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Asset Statuses
                    </Typography>
                    <FormControl fullWidth>
                      <AutoCompleteSelect
                        fullwidth
                        multiple
                        searchable
                        options={statusOptionsList}
                        value={formData.statuses || []}
                        onChange={(value) => {
                          setFormData(prev => ({
                            ...prev,
                            statuses: value as string[],
                          }));
                        }}
                        searchValue={statusSearch}
                        onSearchChange={setStatusSearch}
                        placeholder="Type to search..."
                        loading={statusLoading}
                        onScrollEnd={() => {
                          if (statusesData?.next && !statusLoading) {
                            setStatusPage(p => p + 1);
                          }
                        }}
                      />
                    </FormControl>
                  </div>
                
                  <div className={styles.formFields} style={{flex: 1,minWidth: 0}}>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Asset Conditions
                    </Typography>
                    <FormControl fullWidth>
                      <AutoCompleteSelect
                        fullwidth
                        multiple
                        searchable
                        options={conditionOptionsList}
                        value={formData.conditions || []}
                        onChange={(value) => {
                          setFormData(prev => ({
                            ...prev,
                            conditions: value as string[],
                          }));
                        }}
                        searchValue={conditionSearch}
                        onSearchChange={setConditionSearch}
                        placeholder="Type to search..."
                        loading={conditionLoading}
                        onScrollEnd={() => {
                          if (conditionsData?.next && !conditionLoading) {
                            setConditionPage(p => p + 1);
                          }
                        }}
                      />
                    </FormControl>
                  </div>
                </div>
              </>
            )}
          </Paper>

          {/* Custom Fields Section */}
          {formSchema && !isLoadingFormSchema && (
              <FormSchemaRenderer
                ref={formSchemaRef}
                contentTypeId={auditContentTypeId || ''}
                formData={customFormData}
                onChange={setCustomFormData}
                errors={customFormErrors}
                onErrorsChange={setCustomFormErrors}
                disabled={loading}
                onSystemFieldsLoaded={handleSystemFieldsLoaded}
              />
          )}
        </div>

        {/* Sticky Footer */}
        <div className={styles.stickyFooter}>
          <Button variant="outlined" onClick={onCancel} disabled={loading}>
            Cancel
          </Button>
          <Button
            variant="contained"
            onClick={handleSubmit}
            disabled={loading}
            className="button button__solid--primary"
          >
            {loading ? (
              <CircularProgress size={24} />
            ) : isEditMode ? (
              'Update Audit Request'
            ) : (
              'Create Audit Request'
            )}
          </Button>
        </div>
      </div>
    </div>
  );
};

export default AuditRequestFormUnified;
