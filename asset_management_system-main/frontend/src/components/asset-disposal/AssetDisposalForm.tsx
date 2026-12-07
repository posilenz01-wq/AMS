import React, { useState, useEffect, useMemo, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  Card,
  CardContent,
  CardHeader,
  TextField,
  Typography,
  MenuItem,
  FormControl,
  Select,
  FormHelperText,
  Alert,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { createDisposalRequest, selectCreateDisposalRequest } from '../../store/slices/assetDisposalSlice';
import { AppDispatch } from '../../store/store';
import { DisposalRequest } from '../../services/assetDisposalService';
import AssetTableSelector from '../common/AssetTableSelector';
import FileUploader from '../common/FileUploader';
import TreeSelect from '../common/TreeSelect';
import AutoCompleteSelect from '../common/AutoCompleteSelect';
import { transformToTreeStructure } from '../../utils/treeUtils';
import { Asset, useGetAssetCategoriesDropdownQuery } from '../../store/api/assetApi';
import { useGetLocationsDropdownQuery } from '../../store/api/locationApi';
import { useGetDepartmentsDropdownQuery } from '../../store/api/departmentAPI';
import { useDebounce } from '../../hooks/useDebounce';
import { FormSchemaRendererHandle } from '@/types/customForms.types';
import { useGetEntityContentTypesQuery, useGetEntityFormSchemaQuery } from '../../store/api/customFormsApi';
import { isFieldHidden, SystemFieldsConfig } from '@/utils/systemFieldsUtils';
import FormSchemaRenderer from '../customForms/FormSchemaRenderer/FormSchemaRenderer';
import { parseApiFieldErrors } from '../../utils/apiFieldErrors';

interface AssetDisposalFormProps {
  onSuccess?: (result: DisposalRequest) => void;
  maxAssets?: number;
}

interface AssetValue {
  asset_id: string;
  sold_value: number | null;
  reason: string;
  disposal_date: Date | null;
  calculated_depreciation_value: number | null;
  comments: string;
  supporting_documents: File[];
}

interface FormData {
  individual_values: AssetValue[];
}

interface FormErrors {
  individual_values?: string;
}

const AssetDisposalForm: React.FC<AssetDisposalFormProps> = ({ onSuccess, maxAssets }) => {
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();
  const [selectedAssets, setSelectedAssets] = useState<Asset[]>([]);
  const [formErrors, setFormErrors] = useState<FormErrors>({});
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [refreshTrigger, setRefreshTrigger] = useState<number>(0);

  // Custom Forms Integration
  const formSchemaRef = useRef<FormSchemaRendererHandle>(null);
  const [customFormData, setCustomFormData] = useState<Record<string, any>>({});
  const [customFormErrors, setCustomFormErrors] = useState<Record<string, string>>({});
  const [systemFieldsConfig, setSystemFieldsConfig] = useState<SystemFieldsConfig>({});
  const [isSystemFieldsLoaded, setIsSystemFieldsLoaded] = useState(false);

  // Get entity content type ID for asset_disposal
  const { data: entityContentTypes, isLoading: isLoadingContentTypes, error: contentTypesError }
    = useGetEntityContentTypesQuery();
  const disposalContentTypeId = entityContentTypes?.find(
    (entity) => entity.value === 'asset_disposal'
  )?.content_type_id;

  // Get form schema for asset disposal
  const {
    data: formSchema,
    isLoading: isLoadingFormSchema,
    error: formSchemaError
  } = useGetEntityFormSchemaQuery(disposalContentTypeId!, {
    skip: !disposalContentTypeId,
    refetchOnMountOrArgChange: true,
  });
  console.log("system",systemFieldsConfig);
  // Initialize system fields config when form schema loads
  React.useEffect(() => {
    if (formSchema?.system_sections) {
      const config: SystemFieldsConfig = {};
      
      formSchema.system_sections.forEach(section => {
        section.fields.forEach(field => {
          config[field.slug] = {
            is_hidden: field.is_hidden,
            is_mandatory: field.is_mandatory,
            label: field.label,
            hint_text: field.hint_text
          };
        });
      });
      
      setSystemFieldsConfig(config);
      setIsSystemFieldsLoaded(true);
    } else if (formSchema && !formSchema.system_sections) {
      // If schema loaded but no system sections, still mark as loaded
      setIsSystemFieldsLoaded(true);
    }
  }, [formSchema]);

  // Handle system fields loaded callback from FormSchemaRenderer (for consistency)
  const handleSystemFieldsLoaded = React.useCallback((config: SystemFieldsConfig) => {
    setSystemFieldsConfig(config);
    setIsSystemFieldsLoaded(true);
  }, []);

  // Filter state
  const [categoryFilter, setCategoryFilter] = useState<string[]>([]);
  const [locationFilter, setLocationFilter] = useState<string[]>([]);
  const [departmentFilter, setDepartmentFilter] = useState<string[]>([]);

  // Dropdown state management
  const [categorySearch, setCategorySearch] = useState('');
  const [locationSearch, setLocationSearch] = useState('');
  const [departmentState, setDepartmentState] = useState({
    search: '',
    page: 1,
    data: [] as any[],
    hasMore: true,
  });

  // Debounced search values
  const debouncedCategorySearch = useDebounce(categorySearch, 300);
  const debouncedLocationSearch = useDebounce(locationSearch, 300);
  const debouncedDepartmentSearch = useDebounce(departmentState.search, 300);

  // Fetch categories, locations, and departments
  const { data: categoriesData, isFetching: isCategoriesFetching } =
    useGetAssetCategoriesDropdownQuery({
      search: debouncedCategorySearch,
    });
  const { data: locationsData, isFetching: isLocationsFetching } =
    useGetLocationsDropdownQuery({
      search: debouncedLocationSearch,
    });
  const { data: departmentsData, isFetching: isDepartmentsFetching } =
    useGetDepartmentsDropdownQuery({
      page: departmentState.page,
      limit: 25,
      search: debouncedDepartmentSearch,
    });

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

  // Process departments data
  const departmentOptions = useMemo(() => {
    return departmentState.data.map((dept: any) => ({
      label: `${dept.name}${dept.department_code ? ` (${dept.department_code})` : ''}`,
      value: dept.id,
    }));
  }, [departmentState.data]);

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

  // Search handlers
  const handleCategorySearch = (value: string) => {
    setCategorySearch(value);
  };
  const handleLocationSearch = (value: string) => {
    setLocationSearch(value);
  };
  const handleDepartmentSearch = (value: string) => {
    setDepartmentState(prev => ({
      ...prev,
      search: value,
      page: 1,
      data: [],
    }));
  };

  const filters = React.useMemo(() => ({
    categoryId: categoryFilter.length > 0 ? categoryFilter : [],
    locationId: locationFilter.length > 0 ? locationFilter : [],
    departmentId: departmentFilter.length > 0 ? departmentFilter : []
  }), [categoryFilter, locationFilter, departmentFilter]);

  // Form state
  const [formData, setFormData] = useState<FormData>({
    individual_values: [] as AssetValue[]
  });

  // Get the create disposal request state
  const createDisposalRequestState = useSelector(selectCreateDisposalRequest);
  const error = createDisposalRequestState?.error || null;
  const loading = createDisposalRequestState?.loading || false;

  // Server-side (API) validation errors for the individual_values/"details" rows,
  // keyed by row index -> { field: message }, mapped from the backend's
  // {"details": [{}, {"sold_value": [...]}]} shape.
  const [apiFieldErrors, setApiFieldErrors] = useState<Record<number, Record<string, string>>>({});

  useEffect(() => {
    if (!error) {
      setApiFieldErrors({});
      return;
    }
    const { fieldErrors } = parseApiFieldErrors(error);
    const perRow: Record<number, Record<string, string>> = {};
    Object.entries(fieldErrors).forEach(([path, msg]) => {
      const match = path.match(/^details\[(\d+)\]\.(.+)$/);
      if (match) {
        const index = Number(match[1]);
        perRow[index] = { ...(perRow[index] || {}), [match[2]]: msg };
      }
    });
    setApiFieldErrors(perRow);
  }, [error]);

  const hasRowLevelApiErrors = Object.keys(apiFieldErrors).length > 0;

  // Update individual_values when selectedAssets changes
  useEffect(() => {
    setFormData(prevData => {
      // Keep existing values for already selected assets
      const existingValues = prevData.individual_values;

      // Map selectedAssets to ensure each asset has an entry
      const newIndividualValues = selectedAssets.map(asset => {
        const existing = existingValues.find(v => v.asset_id === asset.id);
        return (
          existing || {
            asset_id: asset.id,
            sold_value: null,
            reason: '',
            disposal_date: new Date(),
            calculated_depreciation_value:
              asset.financial_info_detail?.acc_depreciation != null
                ? Number(asset.financial_info_detail.acc_depreciation)
                : null,
            comments: '',
            supporting_documents: []
          }
        );
      });

      return { ...prevData, individual_values: newIndividualValues };
    });
  }, [selectedAssets]);


  const handleAssetSelect = (assets: Asset[]) => {
    if (maxAssets === 1 && assets.length > 1) {
      setSelectedAssets([assets[assets.length - 1]]);
    } else {
      setSelectedAssets(assets);
    }
  };

  const handleIndividualFieldChange = (
    index: number,
    field: keyof AssetValue,
    value: string | number | Date | File[] | null
  ) => {
    const newIndividualValues = [...formData.individual_values];
    newIndividualValues[index] = {
      ...newIndividualValues[index],
      [field]: value
    };
    setFormData({
      ...formData,
      individual_values: newIndividualValues
    });

    setApiFieldErrors((prev) => {
      if (!prev[index]?.[field]) return prev;
      const next = { ...prev, [index]: { ...prev[index] } };
      delete next[index][field];
      return next;
    });
  };

  const validateForm = (): boolean => {
    let valid = true;

    formData.individual_values.forEach((item) => {
      if (!item.reason || !item.disposal_date) {
        valid = false;
      }
    });


    return valid;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    if (selectedAssets.length === 0) {
      setFormErrors({ individual_values: 'Please select at least one asset' });
      return;
    }

    // Validate custom forms
    if (formSchemaRef.current) {
      const customFormValid = formSchemaRef.current.validate();
      if (!customFormValid) {
        setFormErrors({ individual_values: 'Please fill in all required custom fields' });
        return;
      }
    }

    setSubmitting(true);

    try {
      const disposalData : DisposalRequest[] = formData.individual_values.map(item => ({
          asset: item.asset_id,
          sold_value: item.sold_value,
          reason: item.reason,
          disposal_date: item.disposal_date
            ? item.disposal_date.toISOString().split('T')[0]
            : '',
          calculated_depreciation_value: item.calculated_depreciation_value || null,
          comments: item.comments,
        }));

      try {

        const finalFormData = new FormData();

        finalFormData.append("details", JSON.stringify(disposalData));

        // Add custom form data from state
        if (Object.keys(customFormData).length > 0) {
          finalFormData.append("custom_fields", JSON.stringify(customFormData));
        }

        formData.individual_values.forEach((f, rowIdx: number) => {
          f.supporting_documents.forEach((file: File) => {
            finalFormData.append(`detail_documents_${rowIdx}`, file);
          });
        });
        const resultAction = await dispatch(createDisposalRequest(finalFormData));

        if (createDisposalRequest.fulfilled.match(resultAction)) {
          const result = resultAction.payload;

          // Reset form
          setFormData({
            individual_values: []
          });
          setSelectedAssets([]);
          setRefreshTrigger(prev => prev + 1);

          if (onSuccess) {
            onSuccess(result);
          }
        }
      } catch (err) {
        console.error('Failed to create bulk disposal request', err);
      }
    } catch (outerErr) {
      console.error('Error in form submission:', outerErr);
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = () => {
    navigate('/asset-disposal');
  };

  return (
    <Card>
      <CardHeader
        sx={{ marginBottom: '0px' }}
        title={maxAssets === 1 ? 'Create Asset Disposal Request' : 'Create Bulk Asset Disposal Request'}
      />
      <CardContent>
        {error && !hasRowLevelApiErrors && (
          <Alert severity="error" sx={{ mb: 3 }}>
            {error.message ||
              'An error occurred while creating the bulk disposal request'}
          </Alert>
        )}

        <Box component="form" onSubmit={handleSubmit} noValidate>
          <Box sx={{ mb: 3 }}>
    
            <Box sx={{ mb: 3, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
              <Box sx={{ minWidth: 200, flex: 1 }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Category
                </Typography>
                <TreeSelect
                  label="Category"
                  items={categoryTree}
                  value={categoryFilter}
                  onChange={setCategoryFilter}
                  placeholder="Select Category"
                  multiple
                  searchable
                  searchValue={categorySearch}
                  onSearchChange={handleCategorySearch}
                  isLoading={isCategoriesFetching}
                />
              </Box>
              <Box sx={{ minWidth: 200, flex: 1 }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Location
                </Typography>
                <TreeSelect
                  label="Location"
                  items={locationTree}
                  value={locationFilter}
                  onChange={setLocationFilter}
                  placeholder="Select Location"
                  multiple
                  searchable
                  searchValue={locationSearch}
                  onSearchChange={handleLocationSearch}
                  isLoading={isLocationsFetching}
                />
              </Box>
              <Box sx={{ minWidth: 200, flex: 1 }}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Department
                </Typography>
                <AutoCompleteSelect
                  fullwidth
                  options={departmentOptions}
                  value={departmentFilter}
                  onChange={(value) => setDepartmentFilter(value as string[])}
                  placeholder="Select Department"
                  multiple
                  searchable
                  searchValue={departmentState.search}
                  onSearchChange={(value) => handleDepartmentSearch(value || '')}
                  onScrollEnd={() =>
                    departmentState.hasMore &&
                    !isDepartmentsFetching &&
                    setDepartmentState((prev) => ({
                      ...prev,
                      page: prev.page + 1,
                    }))
                  }
                  loading={isDepartmentsFetching}
                  sx={{
                    '& .MuiOutlinedInput-notchedOutline': {
                      border: 'none',
                    },
                  }}
                />
              </Box>
            </Box>

            <AssetTableSelector
              selectedAssets={selectedAssets}
              onAssetSelect={handleAssetSelect}
              setSelectedAssets={setSelectedAssets}
              filters={filters}
              onClearFilters={() => {
                setCategoryFilter([]);
                setLocationFilter([]);
                setDepartmentFilter([]);
              }}
              maxSelection={maxAssets}
              refreshTrigger={refreshTrigger}
              excludeEngagedAssets
            />
            {selectedAssets.length === 0 && (
              <FormHelperText error>
                Please select at least one asset
              </FormHelperText>
            )}
          </Box>

          {selectedAssets.length > 0 && (
            <Box sx={{ mb: 3 }}>
              <Typography variant="subtitle1" gutterBottom>
                Individual Asset Details
              </Typography>
              <TableContainer component={Paper}>
                <Table
                  size="medium"
                  sx={{ minWidth: { xs: 500, sm: 750 }, tableLayout: 'fixed' }}
                >
                  <TableHead>
                    <TableRow>
                      <TableCell sx={{ width: 200 }}>Asset</TableCell>
                      <TableCell sx={{ width: 300 }}>Reason *</TableCell>
                      <TableCell sx={{ width: 300 }}>Disposal Date *</TableCell>
                      <TableCell sx={{ width: 250 }}>Sold Value</TableCell>
                      <TableCell sx={{ width: 250 }}>
                        Calculated Depreciation Value
                      </TableCell>
                      <TableCell sx={{ width: 320 }}>Comments</TableCell>
                      <TableCell sx={{ width: 320 }}>
                        Supporting Documents
                      </TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {formData.individual_values.map((item, index) => {
                      const asset = selectedAssets.find(
                        (a) => a.id === item.asset_id
                      );
                      return (
                        <TableRow key={item.asset_id}>
                          <TableCell>
                            {asset
                              ? `${asset.asset_name} ${asset.asset_tag ? `(${asset.asset_tag})` : ''}`
                              : item.asset_id}
                          </TableCell>
                          {!isFieldHidden('reason', systemFieldsConfig) && (
                            <TableCell>
                              <FormControl fullWidth>
                                <Select
                                  name="reason"
                                  value={item.reason}
                                  onChange={(e) =>
                                    handleIndividualFieldChange(
                                      index,
                                      'reason',
                                      e.target.value
                                    )
                                  }
                                  displayEmpty
                                  variant="outlined"
                                  error={!item.reason || Boolean(apiFieldErrors[index]?.reason)}
                                >
                                  <MenuItem value="">Select reason</MenuItem>
                                  <MenuItem value="obsolete">Obsolete</MenuItem>
                                  <MenuItem value="damaged">Damaged</MenuItem>
                                  <MenuItem value="sold">Sold</MenuItem>
                                  <MenuItem value="donated">Donated</MenuItem>
                                  <MenuItem value="recycled">Recycled</MenuItem>
                                  <MenuItem value="other">Other</MenuItem>
                                </Select>
                                {(apiFieldErrors[index]?.reason || !item.reason) && (
                                  <FormHelperText error>
                                    {apiFieldErrors[index]?.reason || 'Reason is required'}
                                  </FormHelperText>
                                )}
                              </FormControl>
                            </TableCell>
                          )}
                          {!isFieldHidden('disposal_date', systemFieldsConfig) && (
                            <TableCell>
                              <LocalizationProvider dateAdapter={AdapterDateFns}>
                                <DatePicker
                                  name="disposal_date"
                                  value={item.disposal_date || null}
                                  disablePast
                                  onChange={(date) => {
                                    const validDate =
                                      date && !isNaN(date.getTime())
                                        ? date
                                        : null;
                                    handleIndividualFieldChange(
                                      index,
                                      'disposal_date',
                                      validDate
                                    );
                                  }}
                                  slotProps={{
                                    textField: {
                                      variant: 'outlined',
                                      fullWidth: true,
                                      error: !item.disposal_date || Boolean(apiFieldErrors[index]?.disposal_date),
                                    },
                                    actionBar: {
                                      actions: ['clear'],
                                    },
                                  }}
                                />
                              </LocalizationProvider>
                              {(apiFieldErrors[index]?.disposal_date || !item.disposal_date) && (
                                <FormHelperText error>
                                  {apiFieldErrors[index]?.disposal_date || 'Disposal date is required'}
                                </FormHelperText>
                              )}
                            </TableCell>
                          )}
                          {!isFieldHidden('sold_value', systemFieldsConfig) && (
                            <TableCell>
                              <TextField
                                name="sold_value"
                                type="number"
                                value={
                                  item.sold_value === null ? '' : item.sold_value
                                }
                                onChange={(e) =>
                                  handleIndividualFieldChange(
                                    index,
                                    'sold_value',
                                    e.target.value === ''
                                      ? null
                                      : Number(e.target.value)
                                  )
                                }
                                variant="outlined"
                                fullWidth
                                error={Boolean(apiFieldErrors[index]?.sold_value)}
                                helperText={apiFieldErrors[index]?.sold_value || ''}
                              />
                            </TableCell>
                          )}
                          {!isFieldHidden('calculated_depreciation_value', systemFieldsConfig) && (
                            <TableCell>
                              <TextField
                                name="calculated_depreciation_value"
                                type="number"
                                value={
                                  item.calculated_depreciation_value === null
                                    ? ''
                                    : item.calculated_depreciation_value
                                }
                                variant="outlined"
                                fullWidth
                                InputProps={{
                                  readOnly: true,
                                }}
                              />
                            </TableCell>
                          )}
                          {!isFieldHidden('comments', systemFieldsConfig) && (
                            <TableCell sx={{ height: 150 }}>
                              <TextField
                                name="comments"
                                value={item.comments}
                                onChange={(e) =>
                                  handleIndividualFieldChange(
                                    index,
                                    'comments',
                                    e.target.value
                                  )
                                }
                                variant="outlined"
                                fullWidth
                                placeholder="Enter comments"
                                multiline
                                minRows={4}
                                error={Boolean(apiFieldErrors[index]?.comments)}
                                helperText={apiFieldErrors[index]?.comments || ''}
                              />
                            </TableCell>
                          )}
                          {!isFieldHidden('supporting_documents', systemFieldsConfig) && (
                            <TableCell>
                              <FileUploader
                                files={item.supporting_documents}
                                onChange={(uploadedFiles) =>
                                  handleIndividualFieldChange(
                                    index,
                                    'supporting_documents',
                                    uploadedFiles
                                  )
                                }
                                multiple
                                accept=".pdf,.doc,.docx,.jpg,.jpeg,.png"
                              />
                            </TableCell>
                          )}
                        </TableRow>
                      );
                    })}
                  </TableBody>
                </Table>
              </TableContainer>
            </Box>
          )}

          {/* Custom Forms Section */}
          {disposalContentTypeId && (
            <Box sx={{ mt: 3, mb: 3 }}>
              <FormSchemaRenderer
                ref={formSchemaRef}
                contentTypeId={disposalContentTypeId}
                formData={customFormData}
                onChange={setCustomFormData}
                disabled={submitting}
                onSystemFieldsConfigLoaded={handleSystemFieldsLoaded}
              />
            </Box>
          )}

          <Box sx={{ mt: 3 }} display="flex" justifyContent="flex-end" alignItems="center" gap={1.5}>
            <Button
              variant="outlined"
              color="primary"
              onClick={handleCancel}
              sx={{ alignSelf: { xs: 'flex-start', sm: 'center' } }}
            >
              Cancel
            </Button>
            <Button
              variant="contained"
              color="primary"
              type="submit"
              disabled={submitting || loading}
              fullWidth
              sx={{ maxWidth: { sm: '280px' } }}
            >
              {submitting || loading
                ? 'Submitting...'
                : maxAssets === 1
                ? 'Submit Disposal Request'
                : 'Submit Bulk Disposal Request'}
            </Button>
          </Box>
        </Box>
      </CardContent>
    </Card>
  );
};

export default AssetDisposalForm;