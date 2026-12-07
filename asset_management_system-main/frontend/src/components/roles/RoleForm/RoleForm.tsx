import React, { useState, useEffect, useMemo } from 'react';
import {
  Box,
  Button,
  CircularProgress,
  FormControl,
  FormHelperText,
  TextField,
  Typography,
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { Role } from '../../../store/api/roleApi';
import { useGetPermissionsQuery } from '@/store/api/roleApi';
import { useGetAssetCategoriesDropdownQuery, useGetAssetStatusDropdownQuery } from '@/store/api/assetApi';
import { useGetLocationsDropdownQuery } from '@/store/api/locationApi';
import { useGetDepartmentsDropdownQuery } from '@/store/api/departmentAPI';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import TreeSelect from '@/components/common/TreeSelect';
import { transformToTreeStructure } from '../../../utils/treeUtils';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { useDebounce } from '../../../hooks/useDebounce';
import { parseApiError } from '@/utils/apiFieldErrors';

interface RoleFormProps {
  initialData?: Role & {
    permission_ids?: string[];
    category_ids?: string[];
    location_ids?: string[];
    status_ids?: string[];
    department_ids?: string[];
    roleCategoryMapping?: Record<string, string>;
  };
  onSubmit: (roleData: Partial<Role>) => Promise<void>;
  onCancel?: () => void;
  isLoading: boolean;
  title: string;
  submitButtonText: string;
}

const RoleForm: React.FC<RoleFormProps> = (props) => {
  const {
    initialData,
    onSubmit,
    onCancel,
    isLoading,
    title,
    submitButtonText,
  } = props;
  
  const navigate = useNavigate();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [permissionIds, setPermissionIds] = useState<string[]>([]);
  const [categoryIds, setCategoryIds] = useState<string[]>([]);
  const [locationIds, setLocationIds] = useState<string[]>([]);
  const [statusIds, setStatusIds] = useState<string[]>([]);
  const [departmentIds, setDepartmentIds] = useState<string[]>([]);
  const { showToast } = useToast();
  
  // Dropdown state management
  const [permissionState, setPermissionState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });
  const [categorySearch, setCategorySearch] = useState('');
  const [locationSearch, setLocationSearch] = useState('');
  const [statusState, setStatusState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });
  const [departmentSearch, setDepartmentSearch] = useState('');
  
  // Debounced values
  const debouncedCategorySearch = useDebounce(categorySearch, 300);
  const debouncedLocationSearch = useDebounce(locationSearch, 300);
  const debouncedPermissionSearch = useDebounce(permissionState.search, 300);
  const debouncedStatusSearch = useDebounce(statusState.search, 300);
  const debouncedDepartmentSearch = useDebounce(departmentSearch, 300);

  const { data: permissionsData, isFetching: isPermissionsFetching } =
  useGetPermissionsQuery(
    {
      page: permissionState.page,
      dropdown: true,
      limit: 25,
      search: debouncedPermissionSearch,
    },
    {
      refetchOnMountOrArgChange: true,
    }
  );

  const { data: categoriesData, isFetching: isCategoriesFetching } =
    useGetAssetCategoriesDropdownQuery({
      search: debouncedCategorySearch
    });

  const { data: locationsData, isFetching: isLocationsFetching } =
    useGetLocationsDropdownQuery({
      search: debouncedLocationSearch
    });

  const { data: statusesData, isFetching: isStatusesFetching } =
    useGetAssetStatusDropdownQuery({
      page: statusState.page,
      limit: 25,
      search: debouncedStatusSearch
    });

  const { data: departmentsData, isFetching: isDepartmentsFetching } =
    useGetDepartmentsDropdownQuery({
      search: debouncedDepartmentSearch
    });

  // Process permission data
  const permissionOptions = useMemo(() => {
    return permissionState.data.map((p: any) => ({
      label: p.name,
      value: p.id,
    }));
  }, [permissionState.data]);

  // Process categories data
  const categoryTree = React.useMemo(() => {
    const data = categoriesData?.results || [];
    if (!data.length) return [];
    const categoriesWithParent = data.map((cat: any) => ({
      id: cat.id, name: cat.name, parent_category: cat.parent_category || null
    }));
    return transformToTreeStructure(categoriesWithParent);
  }, [categoriesData]);
  
  // Process locations data
  const locationTree = React.useMemo(() => {
    const data = locationsData?.results || [];
    if (!data.length) return [];
    const locationsWithParent = data.map((loc: any) => ({
      id: loc.id, name: loc.name, parent_location: loc.parent_location || null, site_name: loc.site_name || '',
    }));
    return transformToTreeStructure(locationsWithParent);
  }, [locationsData]);
  
  // Process status data
  const statusOptions = useMemo(
    () =>
      statusState.data.map((p) => ({
        label: p.description || p.name,
        value: p.id,
      })),
    [statusState.data]
  );

  // Process departments data
  const departmentOptions = useMemo(() => {
    const data = departmentsData?.results || [];
    return data.map((d: any) => ({ label: d.name, value: d.id }));
  }, [departmentsData]);

  const prevPermissionSearchRef = React.useRef('');

  //Permission pagination
  useEffect(() => {
    if (permissionsData?.results) {
      setPermissionState((prev) => {
        const isNewSearch =
          prevPermissionSearchRef.current !== prev.search;

        prevPermissionSearchRef.current = prev.search;

        return {
          ...prev,
          data: isNewSearch
            ? permissionsData.results   // ✅ replace data on search
            : prev.page === 1
            ? permissionsData.results
            : [...prev.data, ...permissionsData.results],
          hasMore: !!permissionsData.next,
        };
      });
    }
  }, [permissionsData]);

  //Status pagination
  useEffect(() => {
    if (statusesData?.results) {
      setStatusState((prev) => ({
        ...prev,
        data:
          prev.page === 1
            ? statusesData.results
            : [...prev.data, ...statusesData.results],
        hasMore: !!statusesData.next
      }));
    }
  }, [statusesData]);

  // Search handlers
  const handlePermissionSearch = (value: string) => {
    setPermissionState({
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    });
  };
  const handleCategorySearch = (value: string) => setCategorySearch(value);
  const handleLocationSearch = (value: string) => setLocationSearch(value);
  const handleDepartmentSearch = (value: string) => setDepartmentSearch(value);
  const handleStatusSearch = (value: string) => {
    setStatusState((prev: { search: string; page: number; data: any[]; hasMore: boolean }) => ({
      ...prev,
      search: value,
      page: 1,
      data: [],
      hasMore: true,
    }));
  };

  const [errors, setErrors] = useState<{
    name?: string;
    description?: string;
    permission_ids?: string;
    category_ids?: string;
    location_ids?: string;
    status_ids?: string;
    department_ids?: string;
    [key: string]: string | undefined;
  }>({});

  // Alias for better readability
  const formErrors = errors;

  const initializedRef = React.useRef(false);

  // Initialize form with initial data only once (for edit mode)
  useEffect(() => {
    if (initialData && !initializedRef.current) {
      initializedRef.current = true;
      setName(initialData.name || '');
      setDescription(initialData.description || '');
      setPermissionIds(initialData.permission_ids || []);
      setCategoryIds(initialData.category_ids || []);
      setLocationIds(initialData.location_ids || []);
      setStatusIds(initialData.status_ids || []);
      setDepartmentIds(initialData.department_ids || []);
    }
  }, [initialData]);

  // Validate form
  const validateForm = (): boolean => {
    const newErrors: {
      name?: string;
      description?: string;
      permission_ids?: string;
      category_ids?: string;
      location_ids?: string;
      status_ids?: string;
    } = {};
    let isValid = true;

    if (!name.trim()) {
      newErrors.name = 'Role name is required';
      isValid = false;
    } else if (name.length > 50) {
      newErrors.name = 'Role name must be less than 50 characters';
      isValid = false;
    }

    if (description && description.length > 200) {
      newErrors.description = 'Description must be less than 200 characters';
      isValid = false;
    }

    setErrors(newErrors);
    return isValid;
  };

  // Handle form submission
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    try {
      const formData = {
        name,
        description: description || undefined,
        permission_ids: permissionIds,
        category_ids: categoryIds,
        location_ids: locationIds,
        status_ids: statusIds,
        department_ids: departmentIds,
      };
      
      await onSubmit(formData);
    } catch (error: unknown) {
      const { fieldErrors, message } = parseApiError(error);
      if (Object.keys(fieldErrors).length > 0) {
        // Surface server-side (API) validation errors under their field, same
        // as client-side ones.
        setErrors((prev) => ({ ...prev, ...fieldErrors }));
      } else {
        showToast(message || 'Failed to save role. Please try again.', 'error');
      }
    }
  };

  // Handle cancel
  const handleCancel = () => {
    if (onCancel) {
      onCancel();
    } else {
      navigate('/role-management');
    }
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        {title}
      </h3>
      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className="formWrapper">
            <div className="formContainer">
              <form onSubmit={handleSubmit}>
                <h3 className="formTitle">
                  Basic Information
                </h3>
                <div className="fieldWrapper">
                  <div className="formField">
                    <Typography variant="caption" gutterBottom>
                      Role Name *
                    </Typography>
                    <TextField
                      fullWidth
                      placeholder="Role Name"
                      name="name"
                      value={name}
                      onChange={(e: { target: { value: any; }; }) => setName(e.target.value)}
                      error={!!errors.name}
                      helperText={errors.name}
                      disabled={isLoading}
                      autoFocus
                      margin="normal"
                    />
                  </div>
                  
                  <div className="formField">
                    <Typography variant="caption" gutterBottom>
                      Description
                    </Typography>
                    <TextField
                      fullWidth
                      placeholder="Description"
                      name="description"
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      error={!!errors.description}
                      helperText={errors.description}
                      disabled={isLoading}
                      multiline
                      rows={4}
                      margin="normal"
                    />
                  </div>
                </div>
                
                <h3 className="formTitle">
                  Permissions and Access
                </h3>
                <div className="fieldWrapper">
                  <div className="formField">
                    <Box sx={{ mb: 3 }}>
                      <Typography variant="caption" gutterBottom>Permissions</Typography>
                      {/* Permissions Multi-select */}
                      <FormControl 
                        fullWidth 
                        error={!!errors.permission_ids}
                        disabled={isLoading}
                      >
                        <AutoCompleteSelect
                          fullwidth
                          multiple
                          options={permissionOptions}
                          value={permissionIds}
                          loading={isPermissionsFetching}
                          placeholder="Select Permissions"
                          searchable
                          searchValue={permissionState.search}
                          onSearchChange={handlePermissionSearch}
                          onChange={(value) => setPermissionIds(value as string[])}
                          onScrollEnd={() => {
                            if (permissionState.hasMore && !isPermissionsFetching) {
                              setPermissionState((prev) => ({
                                ...prev,
                                page: prev.page + 1,
                              }));
                            }
                          }}
                        />
                        {errors.permission_ids && (
                          <FormHelperText>{errors.permission_ids}</FormHelperText>
                        )}
                      </FormControl>
                    </Box>
                  </div>

                  <div className="formField">
                    {/* Categories Multi-select with TreeSelect */}
                    <Box sx={{ mb: 3 }}>
                      <Typography variant="caption" gutterBottom>Categories</Typography>
                      <FormControl
                        fullWidth
                        error={!!formErrors.category_ids}
                        disabled={isLoading}
                      >
                        <TreeSelect
                          placeholder="Category"
                          items={categoryTree}
                          value={categoryIds}
                          onChange={(value: any) => {
                            if (Array.isArray(value)) setCategoryIds(value);
                            else if (value) setCategoryIds([value]);
                            else setCategoryIds([]);
                          }}
                          placeholder="Select Category"
                          searchable
                          multiple
                          searchValue={categorySearch}
                          onSearchChange={handleCategorySearch}
                          isLoading={isCategoriesFetching}
                        />

                        {formErrors.category_ids && (
                          <FormHelperText>{formErrors.category_ids}</FormHelperText>
                        )}
                      </FormControl>
                    </Box>
                  </div>
                  
                  <div className="formField">
                    {/* Locations Multi-select with TreeSelect */}
                    <Box sx={{ mb: 3 }}>
                      <Typography variant="caption" gutterBottom>Locations</Typography>
                      <FormControl
                        fullWidth
                        error={!!formErrors.location_ids}
                        disabled={isLoading}
                      >
                        <TreeSelect
                          items={locationTree}
                          value={locationIds}
                          onChange={(value: any) => {
                            if (Array.isArray(value)) setLocationIds(value);
                            else if (value) setLocationIds([value]);
                            else setLocationIds([]);
                          }}
                          placeholder="Select Location"
                          searchable
                          multiple
                          searchValue={locationSearch}
                          onSearchChange={handleLocationSearch}
                          isLoading={isLocationsFetching}
                        />

                        {formErrors.location_ids && (
                          <FormHelperText>{formErrors.location_ids}</FormHelperText>
                        )}
                      </FormControl>
                    </Box>
                  </div>
                  
                  <div className="formField">
                    <Box className="formField" sx={{ mb: 3 }}>
                      <Typography variant="caption" gutterBottom>
                        Status
                      </Typography>
                      {/* Statuses Multi-select */}
                      <FormControl
                        fullWidth
                        margin="normal"
                        error={!!errors.status_ids}
                        disabled={isLoading || isStatusesFetching}
                      >
                        <AutoCompleteSelect
                          fullwidth
                          multiple
                          options={statusOptions}
                          value={statusIds}
                          loading={isStatusesFetching}
                          onChange={(value: any) => setStatusIds(value as string[])}
                          placeholder="Select Status"
                          searchable
                          searchValue={statusState.search}
                          onSearchChange={handleStatusSearch}
                        />
                        {errors.status_ids && (
                          <FormHelperText>{errors.status_ids}</FormHelperText>
                        )}
                      </FormControl>
                    </Box>
                  </div>

                  <div className="formField">
                    <Box sx={{ mb: 3 }}>
                      <Typography variant="caption" gutterBottom>Departments</Typography>
                      {/* Departments Multi-select */}
                      <FormControl
                        fullWidth
                        error={!!errors.department_ids}
                        disabled={isLoading}
                      >
                        <AutoCompleteSelect
                          fullwidth
                          multiple
                          options={departmentOptions}
                          value={departmentIds}
                          loading={isDepartmentsFetching}
                          placeholder="Select Departments"
                          searchable
                          searchValue={departmentSearch}
                          onSearchChange={handleDepartmentSearch}
                          onChange={(value: any) => setDepartmentIds(value as string[])}
                        />
                        {errors.department_ids && (
                          <FormHelperText>{errors.department_ids}</FormHelperText>
                        )}
                      </FormControl>
                    </Box>
                  </div>
                </div>

                <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end', gap: 2 }}>
                  <Button
                    variant="outlined"
                    color="secondary"
                    onClick={handleCancel}
                    disabled={isLoading}
                    className="button button__bordered--primary"
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="contained"
                    color="primary"
                    disabled={isLoading}
                    startIcon={isLoading ? <CircularProgress size={20} /> : null}
                    className="button button__solid--primary"
                  >
                    {submitButtonText}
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

export default RoleForm;
