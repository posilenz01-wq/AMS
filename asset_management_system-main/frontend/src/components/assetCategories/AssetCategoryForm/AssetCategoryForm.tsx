import React, { useEffect, useState, useMemo, useRef } from 'react';
import TreeSelect from '@/components/common/TreeSelect';
import { transformToTreeStructure } from '@/utils/treeUtils';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import {
  Box,
  Button,
  CircularProgress,
  TextField,
  Typography,
} from '@mui/material';
import assetService from '../../../services/assetService';
import { AssetCategory } from '../../../types/asset.types';
import { useDebounce } from '@/hooks/useDebounce';
import FormSchemaRenderer from '@/components/customForms/FormSchemaRenderer/FormSchemaRenderer';
import { FormSchemaRendererHandle } from '@/types/customForms.types';
import { useGetEntityContentTypesQuery, useGetEntityFormSchemaQuery } from '@/store/api/customFormsApi';
import { assetApi } from '@/store/api/assetApi';
import { useAppDispatch } from '@/hooks/useAppDispatch';
import { useToast } from '@/components/common/Toast/ToastProvider';
import { getFieldLabel, isFieldHidden } from '@/utils/systemFieldsUtils';
import { parseApiError } from '@/utils/apiFieldErrors';

interface AssetCategoryFormProps {
  isEdit?: boolean;
  onSubmit?: (formData: Partial<AssetCategory>) => Promise<void>;
  onSuccess?: (categoryId: string, categoryName: string) => void;
  onClose?: () => void;
  isDialog?: boolean;
}

const AssetCategoryForm: React.FC<AssetCategoryFormProps> = ({
  isEdit = false,
  onSuccess,
  onClose,
  isDialog = false,
}) => {
  const navigate = useNavigate();
  const location = useLocation();
  const { id } = useParams<{ id: string }>();
  const { toListing } = useAutoPaginationNavigation(navigate, '/asset-categories');
  const { showToast } = useToast();
  const dispatch = useAppDispatch();

  const [loading, setLoading] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [showChangeReasonPrompt, setShowChangeReasonPrompt] =
    useState<boolean>(false);

  // Get return path from navigation state
  const returnTo = (location.state as any)?.returnTo;
  const isDialogMode = (location.state as any)?.isDialog || isDialog;

  // Custom form state
  const [customFormData, setCustomFormData] = useState<Record<string, any>>({});
  const [customFormErrors, setCustomFormErrors] = useState<Record<string, string>>({});
  const formSchemaRef = useRef<FormSchemaRendererHandle>(null);
  const [systemFieldsConfig, setSystemFieldsConfig] = useState<Record<string, { is_hidden: boolean; is_mandatory: boolean }>>({});
  const [isSystemFieldsLoaded, setIsSystemFieldsLoaded] = useState(false);

  const [formData, setFormData] = useState<Partial<AssetCategory>>({
    name: '',
    description: '',
    parent_category: '',
    default_depreciation_rate: '',
    default_useful_life_years: null,
    default_residual_value_percentage: '',
  });

  const [categorySearch, setCategorySearch] = useState('');
  const [parentCategories, setParentCategories] = useState<AssetCategory[]>([]);
  const [originalData, setOriginalData] =
    useState<Partial<AssetCategory> | null>(null);
  const [originalCustomFormData, setOriginalCustomFormData] = useState<Record<string, any>>({});
  const [changeReason, setChangeReason] = useState<string>('');
  const [errors, setErrors] = useState<Record<string, string>>({});

  const debouncedCategorySearch = useDebounce(categorySearch, 300);

  // Get entity content types for dynamic content type ID
  const { data: entityContentTypes, isLoading: isLoadingContentTypes, error: contentTypesError } = useGetEntityContentTypesQuery();
  const assetCategoryContentTypeId = entityContentTypes?.find(
    (entity) => entity.value === 'asset_category'
  )?.content_type_id;

  // Get form schema to determine when system fields are ready
  const {
    data: formSchema,
    isLoading: isLoadingFormSchema,
    error: formSchemaError
  } = useGetEntityFormSchemaQuery(assetCategoryContentTypeId!, {
    skip: !assetCategoryContentTypeId,
    refetchOnMountOrArgChange: true,
  });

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
  
  // Transform categories to tree structure
  const categoryTree = useMemo(() => {
    if (!parentCategories || parentCategories.length === 0) return [];
    
    const categoriesWithParent = parentCategories.map((cat: any) => ({
      id: cat.id,
      name: cat.name,
      parent_category: cat.parent_category || null
    }));
    
    return transformToTreeStructure(categoriesWithParent);
  }, [parentCategories]);

  useEffect(() => {
    loadParentCategories(debouncedCategorySearch);
  }, [debouncedCategorySearch]);

  // Load category data if in edit mode
  useEffect(() => {
    if (isEdit && id) {
      loadCategory(id);
    }
  }, [id, isEdit]);

  const loadCategory = async (categoryId: string) => {
    try {
      setLoading(true);
      const data = await assetService.getAssetCategoryById(categoryId);
      setFormData(data);
      setOriginalData(data);
      
      // Load existing custom form data
      if (data.custom_fields) {
        setCustomFormData(data.custom_fields);
        setOriginalCustomFormData(data.custom_fields);
      }
    } catch (err) {
      setError('Failed to load asset category details');
      console.error('Error loading asset category:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadParentCategories = async (search = '') => {
    try {
      const currentId = isEdit && id ? id : undefined;
      const data = await assetService.getAssetCategoriesDropdown(
        search,
      );
      const filteredData = currentId
        ? data.filter(
            (cat) => cat.id !== currentId && !isChildOf(cat, currentId, data)
          )
        : data;
      setParentCategories(filteredData);
    } catch (err) {
      console.error('Error loading parent categories:', err);
    }
  };

  const isChildOf = (category: AssetCategory, parentId: string, allCategories: AssetCategory[]): boolean => {
    if (category.parent_category === parentId) return true;
    const parent = allCategories.find(
      (p) => p.id === category.parent_category
    );
    return parent ? isChildOf(parent, parentId, allCategories) : false;
  };

  const handleInputChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement> | { target: { name: string; value: unknown } }
  ) => {
    const { name, value } = e.target;
    if (name) {
      let processedValue: any = value;
      if (name === 'default_useful_life_years') {
        processedValue = value === '' ? null : parseInt(value as string, 10);
      } else if (name === 'default_depreciation_rate' || name === 'default_residual_value_percentage') {
        processedValue = value === '' ? '' : value;
      }
      
      setFormData((prev) => ({ ...prev, [name]: processedValue }));
      if (errors[name]) {
        setErrors((prev) => ({ ...prev, [name]: '' }));
      }
    }
  };

  const handleCategoryChange = (value: string) => {
    setCategorySearch(value);
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!formData.name) {
      newErrors.name = 'Category name is required';
    }

    if (isEdit && id && formData.parent_category === id) {
      newErrors.parent_category = 'A category cannot be its own parent';
    }

    if (!formData.default_depreciation_rate || formData.default_depreciation_rate === '') {
      newErrors.default_depreciation_rate = 'Default depreciation rate is required';
    } else {
      const rate = parseFloat(formData.default_depreciation_rate as string);
      if (isNaN(rate) || rate <= 0 || rate > 100) {
        newErrors.default_depreciation_rate = 'Depreciation rate must be between 0.01 and 100';
      }
    }

    if (!formData.default_useful_life_years || formData.default_useful_life_years === null) {
      newErrors.default_useful_life_years = 'Default useful life is required';
    } else if (formData.default_useful_life_years <= 0) {
      newErrors.default_useful_life_years = 'Useful life must be greater than 0';
    }

    if (!formData.default_residual_value_percentage || formData.default_residual_value_percentage === '') {
      newErrors.default_residual_value_percentage = 'Default residual value is required';
    } else {
      const residual = parseFloat(formData.default_residual_value_percentage as string);
      if (isNaN(residual) || residual < 0 || residual > 100) {
        newErrors.default_residual_value_percentage = 'Residual value must be between 0 and 100';
      }
    }

    // Validate custom forms
    const customFormValid = formSchemaRef.current ? formSchemaRef.current.validate() : true;

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0 && customFormValid;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateForm()) return;

    if (isEdit && originalData) {
      // Check for changes in standard form data
      const hasStandardChanges = Object.keys(formData).some(
        (key) =>
          formData[key as keyof AssetCategory] !==
          originalData[key as keyof AssetCategory]
      );

      // Check for changes in custom form data
      const hasCustomFormChanges = JSON.stringify(customFormData) !== JSON.stringify(originalCustomFormData);

      const hasChanges = hasStandardChanges || hasCustomFormChanges;

      if (hasChanges && !changeReason && !showChangeReasonPrompt) {
        setShowChangeReasonPrompt(true);
        return;
      }
    }

    try {
      setSubmitting(true);
      setError(null);
      
      // Prepare form data with custom fields
      const submitData = {
        ...formData,
        ...(Object.keys(customFormData).length > 0 && { custom_fields: customFormData })
      };
      
      let result;
      if (isEdit && id) {
        result = await assetService.updateAssetCategory(id, submitData, changeReason);
      } else {
        result = await assetService.createAssetCategory(submitData);
      }

      // Saved via assetService (axios), so drop the RTK category caches or the list stays stale
      dispatch(assetApi.util.invalidateTags(['AssetCategory']));
      showToast(`Asset category ${isEdit ? 'updated' : 'created'} successfully`, 'success');

      // If in dialog mode (opened from asset details), navigate back with the new category
      if (isDialogMode && result && returnTo) {
        navigate(returnTo, {
          state: {
            newCategoryId: result.id,
            newCategoryName: result.name
          }
        });
      } else if (onSuccess && result) {
        // If onSuccess callback exists, use it
        onSuccess(result.id, result.name);
      } else {
        // Otherwise, navigate to categories list with preserved pagination state
        toListing();
      }
    } catch (err: any) {
      console.error('Error saving asset category:', err);
      const { fieldErrors, message } = parseApiError(err);
      if (Object.keys(fieldErrors).length > 0) {
        // Surface server-side (API) validation errors under their field, same
        // as client-side ones. Editing the field again clears it via handleInputChange.
        setErrors((prev) => ({ ...prev, ...fieldErrors }));
        setError(null);
      } else {
        setError(message || err.message || 'Failed to save asset category');
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = () => {
    if (isDialogMode && returnTo) {
      // Navigate back to the return path without any state
      navigate(returnTo);
    } else if (onClose) {
      onClose();
    } else {
      // Return to categories list with preserved pagination state
      toListing();
    }
  };

  // Show loading screen until form schema and system fields are ready
  const isFormReady = !isLoadingContentTypes && !isLoadingFormSchema && isSystemFieldsLoaded;

  if (loading || !isFormReady) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
        {!isFormReady && (
          <Typography variant="body2" color="text.secondary" sx={{ ml: 2 }}>
            Loading form configuration...
          </Typography>
        )}
      </Box>
    );
  }

  return (
    <div className={isDialogMode ? "" : "formWrapper"}>
      <div className={isDialogMode ? "" : "formContainer"}>
        <form onSubmit={handleSubmit}>
          {!isDialogMode && (
            <h3 className="formTitle">
              {isEdit ? 'Edit Asset Category' : 'Create Asset Category'}
            </h3>
          )}
          {isDialogMode && (
            <Box sx={{
              borderBottom: '1px solid #e0e0e0',
              pb: 2,
              mb: 3,
              px: 3,
              pt: 3
            }}>
              <Typography variant="h6" sx={{ fontWeight: 600 }}>
                {isEdit ? 'Edit Asset Category' : 'Add Asset Category'}
              </Typography>
            </Box>
          )}

          {error && (
            <div className={isDialogMode ? "" : "error-message"}>
              {isDialogMode ? (
                <Box sx={{
                  color: '#f44336',
                  backgroundColor: '#ffebee',
                  border: '1px solid #ffcdd2',
                  borderRadius: 1,
                  p: 2,
                  mx: 3,
                  mb: 2
                }}>
                  {error}
                </Box>
              ) : (
                error
              )}
            </div>
          )}

          <div className={isDialogMode ? "" : "fieldWrapper"} style={isDialogMode ? { padding: '0 24px' } : {}}>
            {/* Category Name */}
            {!isFieldHidden('name', systemFieldsConfig) && (
              <div className="formField">
                <Typography component="label" variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  {getFieldLabel('Category Name', 'name', systemFieldsConfig)}
                </Typography>
                <TextField
                  fullWidth
                  name="name"
                  value={formData.name || ''}
                  onChange={handleInputChange}
                  error={!!errors.name}
                  helperText={errors.name}
                  placeholder="Category Name"
                />
              </div>
            )}

            {/* Parent Category Field */}
            {!isFieldHidden('parent_category', systemFieldsConfig) && (
              <div className="formField">
                <Typography component="label" variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  {getFieldLabel('Parent Category', 'parent_category', systemFieldsConfig)}
                </Typography>
                <TreeSelect
                  items={categoryTree}
                  value={formData.parent_category || ''}
                  onChange={(value) => {
                    handleInputChange({
                      target: { name: 'parent_category', value },
                    });
                  }}
                  error={!!errors.parent_category}
                  helperText={
                    errors.parent_category ||
                    'Select a parent category (optional)'
                  }
                  placeholder="None (Top-Level Category)"
                  searchable
                  searchValue={categorySearch}
                  onSearchChange={handleCategoryChange}
                  isLoading={loading}
                />
              </div>
            )}

            {/* Description */}
            {!isFieldHidden('description', systemFieldsConfig) && (
              <div className="formField">
                <Typography component="label" variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  {getFieldLabel('Description', 'description', systemFieldsConfig)}
                </Typography>
                <TextField
                  fullWidth
                  name="description"
                  value={formData.description || ''}
                  onChange={handleInputChange}
                  multiline
                  rows={3}
                  placeholder="Enter Description"
                />
              </div>
            )}
          </div>

          {/* Depreciation Settings Section */}
          <div className={isDialogMode ? "" : "formTitle"} style={isDialogMode ? {
            fontSize: '16px',
            fontWeight: 600,
            margin: '24px 24px 16px 24px',
            color: '#333',
            borderBottom: '1px solid #e0e0e0',
            paddingBottom: '8px'
          } : {}}>
            Default Depreciation Settings
          </div>

          <div className={isDialogMode ? "" : "fieldWrapper"} style={isDialogMode ? { padding: '0 24px' } : {}}>
            {/* Default Depreciation Rate */}
            {!isFieldHidden('default_depreciation_rate', systemFieldsConfig) && (
              <div className="formField">
                <Typography component="label" variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  {getFieldLabel('Default Depreciation Rate (%)', 'default_depreciation_rate', systemFieldsConfig)}
                </Typography>
                <TextField
                  fullWidth
                  name="default_depreciation_rate"
                  type="number"
                  value={formData.default_depreciation_rate || ''}
                  onChange={handleInputChange}
                  inputProps={{ min: 0, max: 100, step: 0.01 }}
                  error={!!errors.default_depreciation_rate}
                  helperText={
                    errors.default_depreciation_rate ||
                    'Annual depreciation rate as a percentage (e.g., 10.00 for 10%)'
                  }
                />
              </div>
            )}

            {/* Default Useful Life Years */}
            {!isFieldHidden('default_useful_life_years', systemFieldsConfig) && (
              <div className="formField">
                <Typography component="label" variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  {getFieldLabel('Default Useful Life (Years)', 'default_useful_life_years', systemFieldsConfig)}
                </Typography>
                <TextField
                  fullWidth
                  name="default_useful_life_years"
                  type="number"
                  value={formData.default_useful_life_years || ''}
                  onChange={handleInputChange}
                  inputProps={{ min: 1, step: 1 }}
                  error={!!errors.default_useful_life_years}
                  helperText={
                    errors.default_useful_life_years ||
                    'Expected useful life in years'
                  }
                  placeholder="Enter Useful Life"
                />
              </div>
            )}

            {/* Default Residual Value Percentage */}
            {!isFieldHidden('default_residual_value_percentage', systemFieldsConfig) && (
              <div className="formField">
                <Typography component="label" variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  {getFieldLabel('Default Residual Value (%)', 'default_residual_value_percentage', systemFieldsConfig)}
                </Typography>
                <TextField
                  fullWidth
                  name="default_residual_value_percentage"
                  type="number"
                  value={formData.default_residual_value_percentage || ''}
                  onChange={handleInputChange}
                  inputProps={{ min: 0, max: 100, step: 0.01 }}
                  error={!!errors.default_residual_value_percentage}
                  helperText={
                    errors.default_residual_value_percentage ||
                    'Residual value as percentage of purchase price (e.g., 10.00 for 10%)'
                  }
                  placeholder="Enter Default Residual Value"
                />
              </div>
            )}
          </div>

          {/* Custom Forms Section */}
          {assetCategoryContentTypeId ? (
            <div style={{padding: isDialogMode ? '0 24px' : '0'}}>
              <FormSchemaRenderer
                ref={formSchemaRef}
                contentTypeId={assetCategoryContentTypeId}
                formData={customFormData}
                onChange={setCustomFormData}
                errors={customFormErrors}
                onErrorsChange={setCustomFormErrors}
                disabled={submitting}
                onSystemFieldsLoaded={handleSystemFieldsLoaded}
              />
            </div>
          ) : (contentTypesError || formSchemaError) ? (
            <div style={{ padding: '20px', color: '#f44336' }}>
              Failed to load custom forms configuration
            </div>
          ) : null}

          {/* Change Reason (only shown when editing and changes exist) */}
          {isEdit && showChangeReasonPrompt && (
            <div className={isDialogMode ? "" : "fieldWrapper"} style={isDialogMode ? { padding: '0 24px' } : {}}>
              <div className="formField">
                <Typography component="label" variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Reason for Change *
                </Typography>
                <TextField
                  fullWidth
                  required
                  name="changeReason"
                  value={changeReason}
                  onChange={(e) => setChangeReason(e.target.value)}
                  error={!changeReason}
                  helperText={!changeReason ? 'Please provide a reason' : ''}
                  placeholder="Enter reason for change"
                />
              </div>
            </div>
          )}

          {/* Form Actions */}
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'flex-end',
              gap: 2,
              mt: 3,
              ...(isDialogMode && {
                borderTop: '1px solid #e0e0e0',
                pt: 2,
                px: 3,
                pb: 2,
                mx: 0
              })
            }}
          >
            <Button
              variant="outlined"
              onClick={handleCancel}
              disabled={submitting}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              variant="contained"
              color="primary"
              disabled={submitting}
              startIcon={submitting && <CircularProgress size={20} />}
            >
              {isEdit ? 'Update' : 'Create'}
            </Button>
          </Box>
        </form>
      </div>
    </div>
  );
};

export default AssetCategoryForm;