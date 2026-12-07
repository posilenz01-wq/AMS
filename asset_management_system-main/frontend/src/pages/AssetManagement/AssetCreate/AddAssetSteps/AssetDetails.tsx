import React, {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';
import {
  TextField,
  FormHelperText,
  FormControl,
  IconButton,
  Tooltip,
  CircularProgress,
} from '@mui/material';
import styles from '../AssetCreate.module.scss';
import { useAppDispatch } from '@/hooks/useAppDispatch';
import useAppSelector from '@/hooks/useAppSelector';
import {
  updateAssetDetails,
  AssetFormState,
} from '@/store/slices/assetCreateSlice';
import { assetDetailsSchema } from '../validationSchemas';
import * as yup from 'yup';
import Images from '@/assets/Images';
import { isFieldEnabled } from '@/utils/helpers';
import { ClearRounded, Add } from '@mui/icons-material';
import { PermissionIconButton } from '@/components/common/PermissionButton/PermissionButton';
import AddCategoryDialog from './AddCategoryDailog';
import toast from '@/utils/toast';
import AddLocationDialog from './AddLocationDailog';
import { getDocumentUrls } from '@/services/documentService';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import TreeSelect from '@/components/common/TreeSelect';
import { UserDropDown } from '@/types/user.types';
import { TreeSelectItem } from '@/components/common/TreeSelect';
import { isFieldHidden, getFieldLabel, SystemFieldsConfig } from '@/utils/systemFieldsUtils';

interface FieldError {
  [key: string]: string;
}

export interface CompanyIdProps {
  isWorkflowEdit?: boolean;
  modifiable?: string[];
  showAllErrors: Boolean;
  userList: UserDropDown[];
  isLoadingUsers: boolean;
  isUsersError?: boolean;
  userSearch?: string;
  onUserSearchChange?: (value: string) => void;
  onUserScrollEnd?: () => void;
  categoryTree?: TreeSelectItem[];
  categorySearch?: string;
  onCategorySearchChange?: (value: string) => void;
  isCategoriesLoading?: boolean;
  isCategoriesFetching?: boolean;
  isCategoriesError?: boolean;
  refetchCategories?: () => void;
  locationTree?: TreeSelectItem[];
  locationSearch?: string;
  onLocationSearchChange?: (value: string) => void;
  isLocationsLoading?: boolean;
  isLocationsFetching?: boolean;
  isLocationsError?: boolean;
  refetchLocations?: () => void;
  assetStatusOptions?: { label: string; value: string }[];
  statusSearch?: string;
  onStatusSearchChange?: (value: string) => void;
  statusPage?: number;
  setStatusPage?: React.Dispatch<React.SetStateAction<number>>;
  isAssetStatusLoading?: boolean;
  isAssetStatusFetching?: boolean;
  isAssetStatusError?: boolean;
  hasMoreStatuses?: boolean;
  assetConditionsOptions?: { label: string; value: string }[];
  conditionSearch?: string;
  onConditionSearchChange?: (value: string) => void;
  conditionPage?: number;
  setConditionPage?: React.Dispatch<React.SetStateAction<number>>;
  isAssetConditionsLoading?: boolean;
  isAssetConditionsFetching?: boolean;
  isAssetConditionsError?: boolean;
  hasMoreConditions?: boolean;
  parentAssetOptions?: { label: string; value: string }[];
  assetSearch?: string;
  onAssetSearchChange?: (value: string) => void;
  assetPage?: number;
  setAssetPage?: React.Dispatch<React.SetStateAction<number>>;
  assetLoading?: boolean;
  assetFetching?: boolean;
  assetError?: boolean;
  hasMoreAssets?: boolean;
  systemFieldsConfig?: SystemFieldsConfig;
  apiErrors?: Record<string, string>;
}

const AssetDetail: React.FC<CompanyIdProps> = ({
  isWorkflowEdit,
  modifiable,
  showAllErrors = false,
  userList,
  isLoadingUsers,
  isUsersError,
  userSearch,
  onUserSearchChange,
  onUserScrollEnd,
  categoryTree = [],
  categorySearch = '',
  onCategorySearchChange,
  isCategoriesLoading = false,
  isCategoriesFetching = false,
  isCategoriesError = false,
  refetchCategories,
  locationTree = [],
  locationSearch = '',
  onLocationSearchChange,
  isLocationsLoading = false,
  isLocationsFetching = false,
  isLocationsError = false,
  refetchLocations,
  assetStatusOptions = [],
  statusSearch = '',
  onStatusSearchChange,
  statusPage: _statusPage = 1,
  setStatusPage,
  isAssetStatusLoading = false,
  isAssetStatusFetching = false,
  isAssetStatusError = false,
  hasMoreStatuses = true,
  assetConditionsOptions = [],
  conditionSearch = '',
  onConditionSearchChange,
  conditionPage: _conditionPage = 1,
  setConditionPage,
  isAssetConditionsLoading = false,
  isAssetConditionsFetching = false,
  isAssetConditionsError = false,
  hasMoreConditions = true,
  parentAssetOptions = [],
  assetSearch = '',
  onAssetSearchChange,
  assetPage: _assetPage = 1,
  setAssetPage,
  assetLoading = false,
  assetFetching = false,
  assetError = false,
  hasMoreAssets = true,
  systemFieldsConfig = {},
  apiErrors,
}) => {
  const dispatch = useAppDispatch();

  const formState = useAppSelector(
    (state: { assetCreate: AssetFormState }) => state.assetCreate
  );

  const [openAddCategory, setOpenAddCategory] = useState(false);
  const [errors, setErrors] = useState<FieldError>({});
  const [touched, setTouched] = useState<{ [key: string]: boolean }>({});

  const [assetImageUrls, setAssetImageUrls] = useState<string[]>([]);
  const [imageLoading, setImageLoading] = useState<boolean[]>([]);
  const urlCache = useRef<Map<File | string, string>>(new Map());

  const [openLocationDialog, setOpenLocationDialog] = useState(false);

  const formResetTrigger = useAppSelector(
    (s) => s.assetCreate.formResetTrigger
  );

  const serverImageIds = useMemo(
    () =>
      formState.images
        ?.map((img: any) => img.id)
        .filter(Boolean)
        .join(','),
    [formState.images]
  );

  // Handler for successful category creation
  const handleCategoryCreated = async (
    categoryId: string,
    categoryName: string
  ) => {
    if (refetchCategories) await refetchCategories();
    dispatch(updateAssetDetails({ asset_category: categoryId }));
    setTouched((prev) => ({ ...prev, asset_category: true }));
    validateField('asset_category', categoryId);
    toast.success(`Category "${categoryName}" created and selected`);
  };

  const handleLocationCreated = async (
    locationId: string,
    locationName: string
  ) => {
    if (refetchLocations) await refetchLocations();
    dispatch(updateAssetDetails({ location: locationId }));
    setTouched((prev) => ({ ...prev, location: true }));
    validateField('location', locationId);
    toast.success(`Location "${locationName}" created and selected`);
  };

  useEffect(() => {
    if (showAllErrors) {
      validateAllFields();
    }
  }, [showAllErrors, formState]);

  useEffect(() => {
    setErrors({});
    setTouched({});
  }, [formResetTrigger]);

  // Surface server-side (API) validation errors under their field, same as
  // client-side ones; editing the field re-validates it locally and
  // naturally overwrites/clears the server message.
  useEffect(() => {
    if (apiErrors && Object.keys(apiErrors).length > 0) {
      setErrors((prev) => ({ ...prev, ...apiErrors }));
      setTouched((prev) => {
        const next = { ...prev };
        Object.keys(apiErrors).forEach((key) => {
          next[key] = true;
        });
        return next;
      });
    }
  }, [apiErrors]);

  const handleStatusScrollEnd = () => {
    if (hasMoreStatuses && !isAssetStatusLoading && !isAssetStatusFetching && setStatusPage) {
      setStatusPage((prev) => prev + 1);
    }
  };
  const handleConditionScrollEnd = () => {
    if (hasMoreConditions && !isAssetConditionsLoading && !isAssetConditionsFetching && setConditionPage) {
      setConditionPage((prev) => prev + 1);
    }
  };
  const handleAssetScrollEnd = () => {
    if (hasMoreAssets && !assetLoading && !assetFetching && setAssetPage) {
      setAssetPage((prev) => prev + 1);
    }
  };

  const handleCategorySearchChange = (value: string) => {
    onCategorySearchChange?.(value);
  };
  const handleLocationSearchChange = (value: string) => {
    onLocationSearchChange?.(value);
  };
  const handleStatusSearchChange = (value: string) => {
    onStatusSearchChange?.(value);
  };
  const handleConditionSearchChange = (value: string) => {
    onConditionSearchChange?.(value);
  };
  const handleAssetSearchChange = (value: string) => {
    onAssetSearchChange?.(value);
  };

  useEffect(() => {
    let isActive = true;

    const loadImages = async () => {
      if (!formState.images?.length) {
        if (isActive) {
          setAssetImageUrls([]);
          setImageLoading([]);
        }
        return;
      }

      const currentUrls: string[] = [];
      const currentLoading: boolean[] = [];
      const idsToFetch: string[] = [];
      const idsToFetchIndices: number[] = [];

      formState.images.forEach((img: any, index: number) => {
        if (img instanceof File) {
          let url = urlCache.current.get(img);
          if (!url) {
            url = URL.createObjectURL(img);
            urlCache.current.set(img, url);
          }
          currentUrls.push(url);
          currentLoading.push(false);
        } else if (img.id) {
          const url = urlCache.current.get(img.id);
          if (url) {
            currentUrls.push(url);
            currentLoading.push(false);
          } else {
            currentUrls.push('');
            currentLoading.push(true);
            idsToFetch.push(img.id);
            idsToFetchIndices.push(index);
          }
        }
      });

      if (isActive) {
        setAssetImageUrls(currentUrls);
        setImageLoading(currentLoading);
      }

      if (idsToFetch.length > 0) {
        try {
          const fetchedUrls = await getDocumentUrls(idsToFetch);
          if (!isActive) return;

          const updatedUrls = [...currentUrls];
          const updatedLoading = [...currentLoading];

          idsToFetch.forEach((id, i) => {
            const url = fetchedUrls[i] || '';
            urlCache.current.set(id, url);
            const index = idsToFetchIndices[i];
            updatedUrls[index] = url;
            updatedLoading[index] = false;
          });

          setAssetImageUrls(updatedUrls);
          setImageLoading(updatedLoading);
        } catch (error) {
          console.error('Error fetching image URLs:', error);
          if (isActive) {
            const updatedLoading = [...currentLoading];
            idsToFetchIndices.forEach((idx) => {
              updatedLoading[idx] = false;
            });
            setImageLoading(updatedLoading);
          }
        }
      }
    };

    loadImages();

    return () => {
      isActive = false;
    };
  }, [formState.images, serverImageIds]);

  // Clean up cache on unmount or reset
  useEffect(() => {
    return () => {
      urlCache.current.forEach((url, key) => {
        if (key instanceof File) {
          URL.revokeObjectURL(url);
        }
      });
      urlCache.current.clear();
    };
  }, [formResetTrigger]);

  const validateAllFields = async () => {
    const newErrors: FieldError = {};

    try {
      await assetDetailsSchema.validate(formState, { abortEarly: false });
    } catch (error) {
      if (error instanceof yup.ValidationError) {
        error.inner.forEach((err) => {
          if (err.path) {
            newErrors[err.path] = err.message;
          }
        });
      }
    }

    setErrors(newErrors);
    const allTouched: { [key: string]: boolean } = {};
    Object.keys(assetDetailsSchema.fields).forEach((key) => {
      allTouched[key] = true;
    });
    setTouched(allTouched);
  };

  // Validate field on blur
  const validateField = async (name: string, value: unknown) => {
    try {
      const schema = yup.reach(assetDetailsSchema, name) as yup.Schema<unknown>;
      await schema.validate(value);
      setErrors((prev) => ({ ...prev, [name]: '' }));
    } catch (error: unknown) {
      if (error instanceof yup.ValidationError) {
        setErrors((prev) => ({ ...prev, [name]: error.message }));
      }
    }
  };

  // Handle text field change
  const handleTextChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    if (name) {
      dispatch(updateAssetDetails({ [name]: value }));
      setTouched((prev) => ({ ...prev, [name]: true }));
      validateField(name, value);
    }
  };

  // Handle field blur
  const handleBlur = (e: React.FocusEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setTouched((prev) => ({ ...prev, [name]: true }));
    validateField(name, value);
  };

  // Handle image upload
  const handleImageUpload = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;

      const newImages = [...(formState.images || []), file];
      dispatch(updateAssetDetails({ images: newImages }));

      e.target.value = '';
    },
    [formState.images, dispatch]
  );

  const handleRemoveImage = useCallback(
    (index: number) => {
      const updatedImages = formState.images.filter((_, i) => i !== index);
      dispatch(updateAssetDetails({ images: updatedImages }));
    },
    [formState.images, dispatch]
  );

  const getImageSrc = useCallback(
    (index: number) => {
      return assetImageUrls[index] || '';
    },
    [assetImageUrls]
  );

  return (
    <div className={`${styles.AssetStepsContainer} bordered`}>
      <h4 className={`${styles.pageTitle}`}>Asset Details</h4>
      <div className={styles.formContainer}>
        {/* Asset Name Field */}
        {!isFieldHidden('asset_name', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Asset Name', 'asset_name', systemFieldsConfig)}</label>
            <TextField
              fullWidth
              name="asset_name"
              variant="outlined"
              value={formState.asset_name}
              onChange={handleTextChange}
              onBlur={handleBlur}
              error={
                (touched.asset_name || showAllErrors) &&
                Boolean(errors.asset_name)
              }
              helperText={
                (touched.asset_name || showAllErrors) && errors.asset_name || ''
              }
              disabled={isWorkflowEdit && !isFieldEnabled('asset_name', modifiable)}
            />
          </div>
        )}

        {/* Asset Tag Field */}
        {!isFieldHidden('asset_tag', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Asset Tag', 'asset_tag', systemFieldsConfig)}</label>
            <TextField
              fullWidth
              name="asset_tag"
              variant="outlined"
              value={formState.asset_tag ?? ''}
              onChange={handleTextChange}
              onBlur={handleBlur}
              error={
                (touched.asset_tag || showAllErrors) && Boolean(errors.asset_tag)
              }
              helperText={
                ((touched.asset_tag || showAllErrors) && errors.asset_tag)
                  ? errors.asset_tag
                  : 'Leave empty for auto-generation or enter alphanumeric characters only (2-50 characters)'
              }
              disabled={
                isWorkflowEdit && !isFieldEnabled('asset_tag', modifiable)
              }
            />
          </div>
        )}

        {/* Serial Number Field */}
        {!isFieldHidden('serial_number', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Serial Number', 'serial_number', systemFieldsConfig)}</label>
            <TextField
              fullWidth
              name="serial_number"
              variant="outlined"
              value={formState.serial_number || ''}
              onChange={handleTextChange}
              onBlur={handleBlur}
              error={
                (touched.serial_number || showAllErrors) &&
                Boolean(errors.serial_number)
              }
              helperText={
                ((touched.serial_number || showAllErrors) && errors.serial_number) || ''
              }
              placeholder="Enter Serial Number"
              disabled={
                isWorkflowEdit &&
                !isFieldEnabled('serial_number', modifiable)
              }
            />
          </div>
        )}

        {/* Asset Category Field with Add Button */}
        {!isFieldHidden('asset_category', systemFieldsConfig) && (
        <div className={styles.formFields}>
          <label>{getFieldLabel('Asset Category', 'asset_category', systemFieldsConfig)}</label>
          <div
            style={{ display: 'flex', gap: '8px', alignItems: 'flex-start' }}
          >
            <FormControl
              fullWidth
              error={Boolean((touched.asset_category || showAllErrors) && errors.asset_category)}
              style={{ flex: 1 }}
            >
              <TreeSelect
                items={categoryTree}
                value={formState.asset_category}
                label="Asset Category"
                placeholder="Select Asset Category"
                disabled={
                  isWorkflowEdit &&
                  !isFieldEnabled('asset_category', modifiable)
                }
                error={
                  (touched.asset_category || showAllErrors) &&
                  Boolean(errors.asset_category)
                }
                helperText={
                  (touched.asset_category || showAllErrors) && errors.asset_category
                    ? errors.asset_category
                    : ''
                }
                onChange={(value: string) => {
                  dispatch(updateAssetDetails({ asset_category: value }));
                  setTouched((prev) => ({ ...prev, asset_category: true }));
                  validateField('asset_category', value);
                }}
                onBlur={() => {
                  setTouched((prev) => ({ ...prev, asset_category: true }));
                  validateField('asset_category', formState.asset_category);
                }}
                isLoading={isCategoriesLoading || isCategoriesFetching}
                menuWidth={320}
                searchable
                searchValue={categorySearch}
                onSearchChange={handleCategorySearchChange}
              />
              {isCategoriesError && (
                <FormHelperText error>
                  Failed to load categories.
                </FormHelperText>
              )}
            </FormControl>

            {/* Add Category Button */}
            <Tooltip title="Add Category" arrow>
              <span>
                <PermissionIconButton
                  module="asset_category"
                  permissionAction="add"
                  onClick={() => setOpenAddCategory(true)}
                  disabled={
                    isCategoriesLoading ||
                    (isWorkflowEdit &&
                      !isFieldEnabled('asset_category', modifiable))
                  }
                  sx={{
                    backgroundColor: 'primary.main',
                    color: 'white',
                    width: '40px',
                    height: '40px',
                    borderRadius: '4px',
                    '&:hover': {
                      backgroundColor: 'primary.dark',
                    },
                    '&:disabled': {
                      backgroundColor: 'primary.light',
                      color: 'primary.contrastText',
                    },
                  }}
                >
                  <Add />
                </PermissionIconButton>
              </span>
            </Tooltip>
          </div>
        </div>
        )}

        {/* Parent Asset Field */}
        {!isFieldHidden('parent_asset', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Parent Asset', 'parent_asset', systemFieldsConfig)}</label>
            <FormControl fullWidth>
              <AutoCompleteSelect
                fullwidth
              options={parentAssetOptions}
              value={formState.parent_asset || ''}
              loading={assetLoading || assetFetching}
              disabled={
                isWorkflowEdit && !isFieldEnabled('parent_asset', modifiable)
              }
              onChange={(value) => {
                dispatch(updateAssetDetails({ parent_asset: value as string }));
              }}
              placeholder="Select Parent Asset"
              searchable
              searchValue={assetSearch}
              onSearchChange={handleAssetSearchChange}
              onScrollEnd={handleAssetScrollEnd}
            />
            {assetError && (
              <FormHelperText error>
                Failed to load parent assets.
              </FormHelperText>
            )}
          </FormControl>
        </div>
        )}

        {/* Asset Status Field */}
        {!isFieldHidden('asset_status', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Asset Status', 'asset_status', systemFieldsConfig)}</label>
            <FormControl
              fullWidth
              error={Boolean((touched.asset_status || showAllErrors) && errors.asset_status)}
          >
            <AutoCompleteSelect
              fullwidth
              options={assetStatusOptions}
              value={formState.asset_status}
              loading={isAssetStatusLoading || isAssetStatusFetching}
              disabled={
                isWorkflowEdit && !isFieldEnabled('asset_status', modifiable)
              }
              onChange={(value) => {
                dispatch(updateAssetDetails({ asset_status: value as string }));
                setTouched((prev) => ({ ...prev, asset_status: true }));
                validateField('asset_status', value);
              }}
              onBlur={() => {
                setTouched((prev) => ({ ...prev, asset_status: true }));
                validateField('asset_status', formState.asset_status);
              }}
              searchable
              placeholder="Select Asset Status"
              searchValue={statusSearch}
              onSearchChange={handleStatusSearchChange}
              onScrollEnd={handleStatusScrollEnd}
            />

            {((touched.asset_status || showAllErrors) && errors.asset_status) && (
              <FormHelperText error>{errors.asset_status}</FormHelperText>
            )}
            {isAssetStatusError && (
              <FormHelperText error>
                Failed to load asset status.
              </FormHelperText>
            )}
          </FormControl>
        </div>
        )}

        {/* Location Field with Add Button */}
        {!isFieldHidden('location', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Location', 'location', systemFieldsConfig)}</label>
            <div
              style={{ display: 'flex', gap: '8px', alignItems: 'flex-start' }}
            >
            <FormControl
              fullWidth
              error={Boolean((touched.location || showAllErrors) && errors.location)}
              style={{ flex: 1 }}
            >
              <TreeSelect
                items={locationTree || []}
                value={formState.location}
                onChange={(value) => {
                  dispatch(updateAssetDetails({ location: value }));
                  setTouched((prev) => ({ ...prev, location: true }));
                  validateField('location', value);
                }}
                onBlur={() => {
                  setTouched((prev) => ({ ...prev, location: true }));
                  validateField('location', formState.location);
                }}
                label="Location"
                error={
                  (touched.location || showAllErrors) &&
                  Boolean(errors.location)
                }
                helperText={
                  (touched.location || showAllErrors) && errors.location ? errors.location : ''
                }
                placeholder="Select a location"
                multiple={false}
                disabled={
                  isWorkflowEdit && !isFieldEnabled('location', modifiable)
                }
                isLoading={isLocationsLoading || isLocationsFetching}
                searchable
                searchValue={locationSearch}
                onSearchChange={handleLocationSearchChange}
                height={400}
              />

              {isLocationsError && (
                <FormHelperText error>
                  Failed to load locations.{' '}
                  <span
                    style={{ cursor: 'pointer', textDecoration: 'underline' }}
                    onClick={refetchLocations}
                  >
                    Retry
                  </span>
                </FormHelperText>
              )}
            </FormControl>

            <Tooltip title="Add Location" arrow>
              <span>
                <PermissionIconButton
                  module="location"
                  permissionAction="add"
                  onClick={() => setOpenLocationDialog(true)}
                  disabled={
                    isWorkflowEdit && !isFieldEnabled('location', modifiable)
                  }
                  sx={{
                    backgroundColor: 'primary.main',
                    color: 'white',
                    width: '40px',
                    height: '40px',
                    borderRadius: '4px',
                    '&:hover': {
                      backgroundColor: 'primary.dark',
                    },
                    '&:disabled': {
                      backgroundColor: 'primary.light',
                      color: 'primary.contrastText',
                    },
                  }}
                >
                  <Add />
                </PermissionIconButton>
              </span>
            </Tooltip>
          </div>
        </div>
        )}

        {/* RFID EPC-ID Field */}
         {!isFieldHidden('rfid_epc_id', systemFieldsConfig) && (
        <div className={styles.formFields}>
          <label>{getFieldLabel('RFID EPC-ID', 'rfid_epc_id', systemFieldsConfig)}</label>
          <TextField
            fullWidth
            name="rfid_epc_id"
            variant="outlined"
            value={formState.rfid_epc_id || ''}
            onChange={handleTextChange}
            onBlur={handleBlur}
            error={
              (touched.rfid_epc_id || showAllErrors) &&
              Boolean(errors.rfid_epc_id)
            }
            helperText={
              ((touched.rfid_epc_id || showAllErrors) && errors.rfid_epc_id) ||
              'Electronic Product Code ID for RFID tracking'
            }
            disabled={
              isWorkflowEdit && !isFieldEnabled('rfid_epc_id', modifiable)
            }
          />
        </div>
         )}

        {/* Asset Condition Field */}
        {!isFieldHidden('asset_condition', systemFieldsConfig) && (
        <div className={styles.formFields}>
          <div className={styles.formContainer}>
            <div className={`${styles.formFields} ${styles.fullWidth}`}>
              <label>{getFieldLabel('Asset Condition', 'asset_condition', systemFieldsConfig)}</label>
              <FormControl
                fullWidth
                error={
                  Boolean((touched.asset_condition || showAllErrors) && errors.asset_condition)
                }
              >
                <AutoCompleteSelect
                  fullwidth
                  options={assetConditionsOptions}
                  value={formState.asset_condition}
                  loading={
                    isAssetConditionsLoading || isAssetConditionsFetching
                  }
                  disabled={
                    isWorkflowEdit &&
                    !isFieldEnabled('asset_condition', modifiable)
                  }
                  onChange={(value) => {
                    dispatch(
                      updateAssetDetails({ asset_condition: value as string })
                    );
                    setTouched((prev) => ({ ...prev, asset_condition: true }));
                    validateField('asset_condition', value);
                  }}
                  onBlur={() => {
                    setTouched((prev) => ({ ...prev, asset_condition: true }));
                    validateField('asset_condition', formState.asset_condition);
                  }}
                  placeholder="Select Asset Condition"
                  searchable
                  searchValue={conditionSearch}
                  onSearchChange={handleConditionSearchChange}
                  onScrollEnd={handleConditionScrollEnd}
                />
                {((touched.asset_condition || showAllErrors) &&
                  errors.asset_condition) && (
                  <FormHelperText error>
                    {errors.asset_condition}
                  </FormHelperText>
                )}
                {isAssetConditionsError && (
                  <FormHelperText error>
                    Failed to load asset condition.
                  </FormHelperText>
                )}
              </FormControl>
            </div>
          </div>
        </div>
        )}


        {/* Images Upload Section */}
        <div className={styles.formFields}>
          <label>Images</label>
          <div className={styles.assetImageContainer}>
            <input
              type="file"
              name="images"
              accept="image/*"
              id="asset-image-upload"
              style={{ display: 'none' }}
              onChange={handleImageUpload}
              disabled={isWorkflowEdit && !isFieldEnabled('images', modifiable)}
            />
            <label htmlFor="asset-image-upload">
              <IconButton
                color="primary"
                component="span"
                className={styles.uploadButton}
                disabled={
                  isWorkflowEdit && !isFieldEnabled('images', modifiable)
                }
              >
                <img src={Images.UPLOAD} alt="upload"></img>
              </IconButton>
            </label>
            {formState.images && formState.images.length > 0 ? (
              <div className={styles.imagePreviewContainer}>
                {formState.images?.map((file, idx) => {
                  const isLoading = imageLoading[idx] ?? false;
                  return (
                    <div key={idx} className={styles.imagePreview}>
                      <div
                        key={`image-${idx}-${typeof file === 'object' && file !== null && 'id' in file ? file.id : (file as File).name || idx}`}
                        className={styles.imageWrapper}
                        style={{ position: 'relative' }}
                      >
                        <img
                          src={getImageSrc(idx)}
                          alt={`Asset ${idx}`}
                          className={styles.previewImage}
                          onLoad={() =>
                            setImageLoading((prev) => {
                              const next = [...prev];
                              next[idx] = false;
                              return next;
                            })
                          }
                          onError={() =>
                            setImageLoading((prev) => {
                              const next = [...prev];
                              next[idx] = false;
                              return next;
                            })
                          }
                          style={{
                            visibility: isLoading ? 'hidden' : 'visible',
                          }}
                        />

                        {isLoading && (
                          <div className={styles.imageWrapperWithLoader}>
                            <CircularProgress size={24} />
                          </div>
                        )}

                        {!isLoading && (
                          <IconButton
                            size="small"
                            onClick={() => handleRemoveImage(idx)}
                            className={styles.removeButton}
                            disabled={
                              isWorkflowEdit &&
                              !isFieldEnabled('images', modifiable)
                            }
                            style={{ zIndex: 2 }}
                          >
                            <ClearRounded fontSize="inherit" />
                          </IconButton>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className={styles.noImages}>Drop image here or browse</div>
            )}
          </div>
        </div>
      </div>

      {/* Add Category Dialog */}
      <AddCategoryDialog
        open={openAddCategory}
        onClose={() => setOpenAddCategory(false)}
        onSuccess={handleCategoryCreated}
      />

      <AddLocationDialog
        open={openLocationDialog}
        onClose={() => setOpenLocationDialog(false)}
        onSuccess={handleLocationCreated}
      />
    </div>
  );
};

export default AssetDetail;
