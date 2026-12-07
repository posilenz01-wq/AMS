import React, { useEffect, useState } from 'react';
import {
  TextField,
  FormHelperText,
  FormControl,
  InputAdornment,
  Tooltip
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import styles from '../AssetCreate.module.scss';
import useAppDispatch from '@/hooks/useAppDispatch';
import useAppSelector from '@/hooks/useAppSelector';
import { updatePurchaseDetails, AssetFormState } from '@/store/slices/assetCreateSlice';
import { purchaseDetailsSchema } from '../validationSchemas';
import * as yup from 'yup';
import { isFieldEnabled } from '@/utils/helpers';
import { format } from 'date-fns';
import { Add } from '@mui/icons-material';
import { PermissionIconButton } from '@/components/common/PermissionButton/PermissionButton';
import AddManufacturerDialog from './AddManufractureDailogue';
import AddModelDialog from './AddModelDailogue';
import AddSupplierDialog from './AddSuplierDailogue';
import toast from '@/utils/toast';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import { UserDropDown } from '@/types/user.types';
import { useCurrency } from '@/components/common/CurrencyFormat';
import { isFieldHidden, getFieldLabel, SystemFieldsConfig } from '@/utils/systemFieldsUtils';
interface FieldError {
  [key: string]: string;
}

interface PurchaseDetailProps {
  isWorkflowEdit?: boolean;
  modifiable?: string[];
  showAllErrors: Boolean;
  userList: UserDropDown[];
  isLoadingUsers: boolean;
  isUsersError?: boolean;
  userSearch?: string;
  onUserSearchChange?: (value: string) => void;
  onUserScrollEnd?: () => void;
  manufacturerData?: { label: string; value: string }[];
  manufacturerSearch?: string;
  onManufacturerSearchChange?: (value: string) => void;
  manufacturerPage?: number;
  setManufacturerPage?: React.Dispatch<React.SetStateAction<number>>;
  isLoadingManufacturers?: boolean;
  hasMoreManufacturers?: boolean;
  manufacturersError?: boolean;
  refetchManufacturers?: () => void;
  loadManufacturers?: (search?: string, page?: number) => Promise<void>;
  modelList?: { label: string; value: string }[];
  modelSearch?: string;
  onModelSearchChange?: (value: string) => void;
  modelPage?: number;
  setModelPage?: React.Dispatch<React.SetStateAction<number>>;
  isLoadingModels?: boolean;
  hasMoreModels?: boolean;
  modelsError?: boolean;
  refetchModels?: () => void;
  loadModels?: (search?: string, page?: number, manufacturerId?: string) => Promise<void>;
  supplierData?: { label: string; value: string }[];
  supplierSearch?: string;
  onSupplierSearchChange?: (value: string) => void;
  supplierPage?: number;
  setSupplierPage?: React.Dispatch<React.SetStateAction<number>>;
  isLoadingSuppliers?: boolean;
  hasMoreSuppliers?: boolean;
  suppliersError?: boolean;
  loadSuppliers?: (search?: string, page?: number) => Promise<void>;
  systemFieldsConfig?: SystemFieldsConfig;
  apiErrors?: Record<string, string>;
}

const PurchaseDetail: React.FC<PurchaseDetailProps> = ({
  isWorkflowEdit,
  modifiable,
  showAllErrors = false,
  userList,
  isLoadingUsers,
  isUsersError,
  userSearch,
  onUserSearchChange,
  onUserScrollEnd,
  manufacturerData = [],
  manufacturerSearch = '',
  onManufacturerSearchChange,
  manufacturerPage = 1,
  setManufacturerPage,
  isLoadingManufacturers = false,
  hasMoreManufacturers = true,
  manufacturersError = false,
  refetchManufacturers,
  loadManufacturers,
  modelList = [],
  modelSearch = '',
  onModelSearchChange,
  modelPage = 1,
  setModelPage,
  isLoadingModels = false,
  hasMoreModels = true,
  modelsError = false,
  refetchModels,
  loadModels,
  supplierData = [],
  supplierSearch = '',
  onSupplierSearchChange,
  supplierPage = 1,
  setSupplierPage,
  isLoadingSuppliers = false,
  hasMoreSuppliers = true,
  suppliersError = false,
  loadSuppliers,
  systemFieldsConfig = {},
  apiErrors,
}) => {
  const dispatch = useAppDispatch();
  const formState = useAppSelector((state: { assetCreate: AssetFormState }) => state.assetCreate);
  
  const [errors, setErrors] = useState<FieldError>({});
  const [touched, setTouched] = useState<{ [key: string]: boolean }>({});

  const [openManufacturerDialog, setOpenManufacturerDialog] = useState(false);
  const [openModelDialog, setOpenModelDialog] = useState(false);
  const [openSupplierDialog, setOpenSupplierDialog] = useState(false);

  const formResetTrigger = useAppSelector(s => s.assetCreate.formResetTrigger);

  const currencySymbol = useCurrency().currencySymbol;
  // Handlers for successful creation
  const handleManufacturerCreated = async (manufacturerId: string, manufacturerName: string) => {
    if (refetchManufacturers) await refetchManufacturers();
    onManufacturerSearchChange?.('');
    setManufacturerPage?.(1);
    if (loadManufacturers) await loadManufacturers('', 1);
    dispatch(updatePurchaseDetails({ manufacturer: manufacturerId }));
    setTouched(prev => ({ ...prev, manufacturer: true }));
    validateField('manufacturer', manufacturerId);
    toast.success(`Manufacturer "${manufacturerName}" created and selected`);
  };

  const handleModelCreated = async (modelId: string, modelName: string) => {
    if (refetchModels) await refetchModels();
    onModelSearchChange?.('');
    setModelPage?.(1);
    if (loadModels) await loadModels('', 1, formState.manufacturer);
    dispatch(updatePurchaseDetails({ model: modelId }));
    setTouched(prev => ({ ...prev, model: true }));
    validateField('model', modelId);
    toast.success(`Model "${modelName}" created and selected`);
  };

  const handleSupplierCreated = async (supplierId: string, supplierName: string) => {
    onSupplierSearchChange?.('');
    setSupplierPage?.(1);
    if (loadSuppliers) await loadSuppliers('', 1);
    dispatch(updatePurchaseDetails({ vendor: supplierId }));
    setTouched(prev => ({ ...prev, vendor: true }));
    validateField('vendor', supplierId);
    toast.success(`Supplier "${supplierName}" created and selected`);
  };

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

  // Validate field on blur
  const validateField = async (name: string, value: unknown) => {
    try {
      const schema = yup.reach(purchaseDetailsSchema, name) as yup.Schema<unknown>;
      await schema.validate(value);
      setErrors(prev => ({ ...prev, [name]: '' }));
    } catch (error) {
      if (error instanceof yup.ValidationError) {
        setErrors(prev => ({ ...prev, [name]: error.message }));
      }
    }
  };

  const validateAllFields = async () => {
    const newErrors: FieldError = {};
    
    try {
      await purchaseDetailsSchema.validate(formState, { abortEarly: false });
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
    Object.keys(purchaseDetailsSchema.fields).forEach((key) => {
      allTouched[key] = true;
    });
    setTouched(allTouched);
  };

  useEffect(() => {
    if (showAllErrors) {
      validateAllFields();
    }
  }, [showAllErrors, formState]);

  // Handle text field change
  const handleTextChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    if (name) {
      dispatch(updatePurchaseDetails({ [name]: value }));
      setTouched(prev => ({ ...prev, [name]: true }));
      validateField(name, value);
    }
  };

  // Handle numeric field change (for purchase_value and current_value)
  const handleNumericChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    
    // Allow empty value, numbers, and decimal points
    if (value === '' || /^\d*\.?\d*$/.test(value)) {
      dispatch(updatePurchaseDetails({ [name]: value }));
      setTouched(prev => ({ ...prev, [name]: true }));
      validateField(name, value);
    }
  };

  // Handle select field change
  const handleSelectChange = (name: string, value: string) => {
    dispatch(updatePurchaseDetails({ [name]: value }));
    setTouched(prev => ({ ...prev, [name]: true }));
    validateField(name, value);
  };

  // Handle date change
  const handleDateChange = (name: keyof Partial<AssetFormState>, date: Date | null) => {
   if (date && !isNaN(date.getTime())) {
      const dateString = format(date, 'yyyy-MM-dd');
      dispatch(updatePurchaseDetails({ [name]: dateString }));
      setTouched(prev => ({ ...prev, [name]: true }));
      validateField(name, dateString);
    } else {
      dispatch(updatePurchaseDetails({ [name]: '' }));
      setTouched(prev => ({ ...prev, [name]: true }));
      validateField(name, '');
    }
  };

  return (
    <div className={`${styles.AssetStepsContainer} bordered`}>
      <h4 className={`${styles.pageTitle}`}>Purchase Details</h4>
      <div className={styles.formContainer}>
        {/* Manufacturer Field */}
        {!isFieldHidden('manufacturer', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Manufacturer', 'manufacturer', systemFieldsConfig)}</label>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'flex-start' }}>
            <FormControl 
              fullWidth 
              error={Boolean((touched.manufacturer || showAllErrors) && errors.manufacturer)} 
              style={{ flex: 1 }}
            >
              <AutoCompleteSelect
                fullwidth
                options={manufacturerData || []}
                value={formState.manufacturer || ''}
                loading={isLoadingManufacturers}
                disabled={isWorkflowEdit && !isFieldEnabled("manufacturer", modifiable)}
                onChange={(value) => {
                  handleSelectChange('manufacturer', value as string);
                  if (formState.model) {
                    dispatch(updatePurchaseDetails({ model: '' }));
                    setTouched(prev => ({ ...prev, model: false }));
                    setErrors(prev => ({ ...prev, model: '' }));
                  }
                  onModelSearchChange?.('');
                  setModelPage?.(1);
                }}
                onBlur={() => {
                  setTouched(prev => ({ ...prev, manufacturer: true }));
                  validateField('manufacturer', formState.manufacturer);
                }}
                placeholder="Select Manufacturer"
                searchable
                searchValue={manufacturerSearch}
                onSearchChange={(value) => {
                  onManufacturerSearchChange?.(value);
                }}
                onScrollEnd={() => {
                  if (hasMoreManufacturers && !isLoadingManufacturers && setManufacturerPage) {
                    setManufacturerPage(prev => prev + 1);
                  }
                }}
              />
              {((touched.manufacturer || showAllErrors) && errors.manufacturer) && (
                <FormHelperText>{errors.manufacturer}</FormHelperText>
              )}
              {manufacturersError && (
                <FormHelperText error>Failed to load manufacturers.</FormHelperText>
              )}
            </FormControl>
            
            <Tooltip title="Add Manufacturer" arrow>
              <span>
                <PermissionIconButton
                  module="manufacturer"
                  permissionAction="add"
                  onClick={() => setOpenManufacturerDialog(true)}
                  disabled={isWorkflowEdit && !isFieldEnabled("manufacturer", modifiable)}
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
                    }
                  }}
                >
                  <Add />
                </PermissionIconButton>
              </span>
            </Tooltip>
            </div>
          </div>
        )}

        {/* Model Field */}
        {!isFieldHidden('model', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Model', 'model', systemFieldsConfig)}</label>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'flex-start' }}>
            <FormControl 
              fullWidth 
              error={Boolean((touched.model || showAllErrors) && errors.model)} 
              style={{ flex: 1 }}
            >
              <AutoCompleteSelect
                key={`model-${formState.manufacturer || 'none'}`}
                fullwidth
                options={modelList || []}
                value={formState.model || ''}
                loading={isLoadingModels}
                disabled={isWorkflowEdit && !isFieldEnabled("model", modifiable)}
                onChange={(value) => handleSelectChange('model', value as string)}
                onBlur={() => {
                  setTouched(prev => ({ ...prev, model: true }));
                  validateField('model', formState.model);
                }}
                placeholder="Select Model"
                searchable
                searchValue={modelSearch}
                onSearchChange={(value) => {
                  onModelSearchChange?.(value);
                }}
                onScrollEnd={() => {
                  if (hasMoreModels && !isLoadingModels && setModelPage) {
                    setModelPage(prev => prev + 1);
                  }
                }}
              />
              {((touched.model || showAllErrors) && errors.model) && (
                <FormHelperText>{errors.model}</FormHelperText>
              )}
              {modelsError && (
                <FormHelperText error>Failed to load models.</FormHelperText>
              )}
            </FormControl>
            
            <Tooltip title="Add Model" arrow>
              <span>
                <PermissionIconButton
                  module="model"
                  permissionAction="add"
                  onClick={() => setOpenModelDialog(true)}
                  disabled={isWorkflowEdit && !isFieldEnabled("model", modifiable)}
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
                    }
                  }}
                >
                  <Add />
                </PermissionIconButton>
              </span>
            </Tooltip>
            </div>
          </div>
        )}

        {/* Purchase Value Field */}
        {!isFieldHidden('purchase_value', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Purchase Value', 'purchase_value', systemFieldsConfig)}</label>
          <TextField
            fullWidth
            type='text'
            name="purchase_value"
            variant="outlined"
            value={formState.purchase_value}
            onChange={handleNumericChange}
            onBlur={(e) => {
              setTouched(prev => ({ ...prev, purchase_value: true }));
              validateField('purchase_value', e.target.value);
            }}
            error={Boolean((touched.purchase_value || showAllErrors) && errors.purchase_value)}
            helperText={
              (touched.purchase_value || showAllErrors) && errors.purchase_value ||
              ''
            }
            InputProps={{
              startAdornment: <InputAdornment position="start">{currencySymbol}</InputAdornment>,
            }}
            disabled={isWorkflowEdit && !isFieldEnabled("purchase_value", modifiable)}
            />
          </div>
        )}
        
        {/* Current Value Field */}
        {!isFieldHidden('current_value', systemFieldsConfig) && (
        <div className={styles.formFields}>
          <label>{getFieldLabel('Current Value', 'current_value', systemFieldsConfig)}</label>
          <TextField
            fullWidth
            type='text'
            name="current_value"
            variant="outlined"
            value={formState.current_value}
            onChange={handleNumericChange}
            onBlur={(e) => {
              setTouched(prev => ({ ...prev, current_value: true }));
              validateField('current_value', e.target.value);
            }}
            error={Boolean((touched.current_value || showAllErrors) && errors.current_value)}
            helperText={
              (touched.current_value || showAllErrors) && errors.current_value ||
              ''
            }
            InputProps={{
              startAdornment: <InputAdornment position="start">{currencySymbol}</InputAdornment>,
            }}
            disabled={isWorkflowEdit && !isFieldEnabled("current_value", modifiable)}
          />
        </div>
        )}
        
        {/* Purchase Date Field */}
        {!isFieldHidden('purchase_date', systemFieldsConfig) && (
        <div className={styles.formFields}>
          <label>{getFieldLabel('Purchase Date', 'purchase_date', systemFieldsConfig)}</label>
          <LocalizationProvider dateAdapter={AdapterDateFns}>
            <DatePicker
              value={formState.purchase_date ? new Date(formState.purchase_date) : null}
              onChange={(date) => handleDateChange('purchase_date', date)}
              slotProps={{
                textField: {
                  fullWidth: true,
                  variant: 'outlined',
                  error: Boolean((touched.purchase_date || showAllErrors) && errors.purchase_date),
                  helperText: (touched.purchase_date || showAllErrors) && errors.purchase_date || '',
                  onBlur: () => {
                    setTouched(prev => ({ ...prev, purchase_date: true }));
                    validateField('purchase_date', formState.purchase_date);
                  }
                },
                actionBar: {
                    actions: ['clear'],
                },
              }}
              disabled={isWorkflowEdit && !isFieldEnabled("purchase_date", modifiable)}
            />
          </LocalizationProvider>
        </div>
        )}

        {/* Vendor Field */}
        {!isFieldHidden('purchase_info.vendor', systemFieldsConfig) && (
        <div className={styles.formFields}>
          <label>{getFieldLabel('Vendor Name', 'purchase_info.vendor', systemFieldsConfig)}</label>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'flex-start' }}>
            <FormControl 
              fullWidth 
              error={Boolean((touched.vendor || showAllErrors) && errors.vendor)} 
              style={{ flex: 1 }}
            >
              <AutoCompleteSelect
                fullwidth
                options={supplierData || []}
                value={formState.vendor || ''}
                loading={isLoadingSuppliers}
                disabled={isWorkflowEdit && !isFieldEnabled("vendor", modifiable)}
                onChange={(value) => handleSelectChange('vendor', value as string)}
                onBlur={() => {
                  setTouched(prev => ({ ...prev, vendor: true }));
                  validateField('vendor', formState.vendor);
                }}
                placeholder="Select Vendor"
                searchable
                searchValue={supplierSearch}
                onSearchChange={(value) => {
                  onSupplierSearchChange?.(value);
                }}
                onScrollEnd={() => {
                  if (hasMoreSuppliers && !isLoadingSuppliers && setSupplierPage) {
                    setSupplierPage(prev => prev + 1);
                  }
                }}
              />
              {((touched.vendor || showAllErrors) && errors.vendor) && (
                <FormHelperText>{errors.vendor}</FormHelperText>
              )}
              {suppliersError && (
                <FormHelperText error>Failed to load suppliers.</FormHelperText>
              )}
            </FormControl>
            
            <Tooltip title="Add Supplier" arrow>
              <span>
                <PermissionIconButton
                  module="supplier"
                  permissionAction="add"
                  onClick={() => setOpenSupplierDialog(true)}
                  disabled={isWorkflowEdit && !isFieldEnabled("vendor", modifiable)}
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
                    }
                  }}
                >
                  <Add />
                </PermissionIconButton>
              </span>
            </Tooltip>
          </div>
        </div>
        )}

        {/* Invoice Number Field */}
        {!isFieldHidden('purchase_info.invoice_number', systemFieldsConfig) && (
        <div className={styles.formFields}>
          <label>{getFieldLabel('Invoice Number', 'purchase_info.invoice_number', systemFieldsConfig)}</label>
          <TextField
            fullWidth
            name="invoice_number"
            variant="outlined"
            value={formState.invoice_number}
            onChange={handleTextChange}
            onBlur={(e) => {
              setTouched(prev => ({ ...prev, invoice_number: true }));
              validateField('invoice_number', e.target.value);
            }}
            error={Boolean((touched.invoice_number || showAllErrors) && errors.invoice_number)}
            helperText={
              (touched.invoice_number || showAllErrors) && errors.invoice_number ||
              ''
            }
            disabled={isWorkflowEdit && !isFieldEnabled("invoice_number", modifiable)}
          />
        </div>
        )}

        {/* Invoice Date Field */}
        {!isFieldHidden('purchase_info.invoice_date', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Invoice Date', 'purchase_info.invoice_date', systemFieldsConfig)}</label>
            <LocalizationProvider dateAdapter={AdapterDateFns}>
              <DatePicker
                value={formState.invoice_date ? new Date(formState.invoice_date) : null}
              onChange={(date) => handleDateChange('invoice_date', date)}
              slotProps={{
                textField: {
                  fullWidth: true,
                  variant: 'outlined',
                  error: Boolean((touched.invoice_date || showAllErrors) && errors.invoice_date),
                  helperText: (touched.invoice_date || showAllErrors) && errors.invoice_date || '',
                  onBlur: () => {
                    setTouched(prev => ({ ...prev, invoice_date: true }));
                    validateField('invoice_date', formState.invoice_date);
                  }
                },
                actionBar: {
                    actions: ['clear'],
                },
              }}
              disabled={isWorkflowEdit && !isFieldEnabled("invoice_date", modifiable)}
            />
          </LocalizationProvider>
        </div>
        )}
        
      </div>

      {/* Dialogs */}
      <AddManufacturerDialog
        open={openManufacturerDialog}
        onClose={() => setOpenManufacturerDialog(false)}
        onSuccess={handleManufacturerCreated}
      />

      <AddModelDialog
        open={openModelDialog}
        onClose={() => setOpenModelDialog(false)}
        onSuccess={handleModelCreated}
      />

            <AddSupplierDialog
        open={openSupplierDialog}
        onClose={() => setOpenSupplierDialog(false)}
        onSuccess={handleSupplierCreated}
      />
    </div>
  );
};

export default PurchaseDetail;