import * as yup from 'yup';
import { useEffect, useState } from 'react';
import { singleWarrantySchema } from '../validationSchemas';
import useAppDispatch from '@/hooks/useAppDispatch';
import useAppSelector from '@/hooks/useAppSelector';
import { AssetFormState, updateWarrantyDetails, Warranties } from '@/store/slices/assetCreateSlice';
import { FormControl, FormHelperText, Tooltip } from '@mui/material';
import styles from '../AssetCreate.module.scss';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import Images from '@/assets/Images';
import { isFieldEnabled } from '@/utils/helpers';
import { Delete as DeleteIcon } from '@mui/icons-material';
import { formatFileSize } from '@/utils/formatters';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import { isFieldHidden, getFieldLabel, SystemFieldsConfig } from '@/utils/systemFieldsUtils';

interface WarrantyDetailsProps {
  isWorkflowEdit?: boolean;
  modifiable?: string[];
  showAllErrors: Boolean;
  supplierData?: { label: string; value: string }[];
  supplierSearch?: string;
  onSupplierSearchChange?: (value: string) => void;
  supplierPage?: number;
  setSupplierPage?: React.Dispatch<React.SetStateAction<number>>;
  isLoadingSuppliers?: boolean;
  hasMoreSuppliers?: boolean;
  loadSuppliers?: (search?: string, page?: number) => Promise<void>;
  systemFieldsConfig?: SystemFieldsConfig;
  apiErrors?: Record<number, Record<string, string>>;
}

const WarrantyDetails: React.FC<WarrantyDetailsProps> = ({
  isWorkflowEdit,
  modifiable,
  showAllErrors = false,
  supplierData = [],
  supplierSearch = '',
  onSupplierSearchChange,
  supplierPage: _supplierPage = 1,
  setSupplierPage,
  isLoadingSuppliers = false,
  hasMoreSuppliers = true,
  loadSuppliers: _loadSuppliersProp,
  systemFieldsConfig = {},
  apiErrors,
}) => {
  const dispatch = useAppDispatch();
  const { warranties } = useAppSelector((state: { assetCreate: AssetFormState }) => state.assetCreate);
  const [touched, setTouched] = useState<Record<number, Record<string, boolean>>>({});
  const [errors, setErrors] = useState<Record<number, Record<string, string>>>({});

  const formResetTrigger = useAppSelector(s => s.assetCreate.formResetTrigger);
  
  useEffect(() => {
    setErrors({});
    setTouched({});
  }, [formResetTrigger]);

  // Surface server-side (API) validation errors under their field, per
  // warranty row; editing a field re-validates it locally and naturally
  // overwrites/clears the server message for that row.
  useEffect(() => {
    if (apiErrors && Object.keys(apiErrors).length > 0) {
      setErrors((prev) => {
        const next = { ...prev };
        Object.entries(apiErrors).forEach(([index, fieldMap]) => {
          next[Number(index)] = { ...next[Number(index)], ...fieldMap };
        });
        return next;
      });
      setTouched((prev) => {
        const next = { ...prev };
        Object.entries(apiErrors).forEach(([index, fieldMap]) => {
          const idx = Number(index);
          next[idx] = { ...next[idx] };
          Object.keys(fieldMap).forEach((field) => {
            next[idx][field] = true;
          });
        });
        return next;
      });
    }
  }, [apiErrors]);

  const warrantiesToRender = warranties.length > 0
    ? warranties
    : [
        {
          warranty_from: '',
          warranty_to: '',
          warrantyDocument: null,
          amc_vendor: '',
          warranty_vendor: '',
          insurance_start_date: '',
          insurance_end_date: '',
          amc_start_date: '',
          amc_end_date: '',
        },
      ];

  useEffect(() => {
    if (showAllErrors) {
      validateAllFields();
    }
  }, [showAllErrors, warranties]);

  const validateAllFields = async () => {
    const newErrors: Record<number, Record<string, string>> = {};
    
    for (let index = 0; index < warrantiesToRender.length; index++) {
      try {
        await singleWarrantySchema.validate(warrantiesToRender[index], { abortEarly: false });
        newErrors[index] = {};
      } catch (error) {
        if (error instanceof yup.ValidationError) {
          const warrantyErrors: Record<string, string> = {};
          error.inner.forEach((err) => {
            if (err.path) {
              warrantyErrors[err.path] = err.message;
            }
          });
          newErrors[index] = warrantyErrors;
        }
      }
    }
    
    setErrors(newErrors);
    
    const allTouched: Record<number, Record<string, boolean>> = {};
    for (let index = 0; index < warrantiesToRender.length; index++) {
      allTouched[index] = {};
      Object.keys(singleWarrantySchema.fields).forEach((key) => {
        allTouched[index][key] = true;
      });
    }
    setTouched(allTouched);
  };

  const validateField = async (
    index: number,
    name: string,
    options?: { overrideData?: Record<string, any> }
  ) => {
    const dataToValidate = options?.overrideData ?? { ...warrantiesToRender[index] };
    try {
      await singleWarrantySchema.validateAt(name, dataToValidate, { abortEarly: false });
      setErrors((prev) => ({
        ...prev,
        [index]: {
          ...prev[index],
          [name]: '',
        },
      }));
    } catch (err: unknown) {
      const message = err instanceof yup.ValidationError ? err.message : '';
      if (message) {
        setErrors((prev) => ({
          ...prev,
          [index]: {
            ...prev[index],
            [name]: message,
          },
        }));
      }
    }
  };

  const handleFieldChange = (index: number, field: keyof Warranties, value: any) => {
    const updatedWarranty = {
      ...warrantiesToRender[index],
      [field]: value,
    };

    dispatch(updateWarrantyDetails({ index, data: { [field]: value } }));

    setTouched((prev) => ({
      ...prev,
      [index]: {
        ...prev[index],
        [field]: true,
      },
    }));

    validateField(index, field, { overrideData: updatedWarranty });
  };

  const handleFileChange = (index: number, e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      const file = e.target.files[0];
      handleFieldChange(index, 'warrantyDocument', file);
    }
  };

  const handleRemoveDocument = (index: number) => {
    handleFieldChange(index, 'warrantyDocument', null);
  };


  return (
    <>
      {warrantiesToRender.map((warranty, index) => (
        <div key={index} className={`${styles.AssetStepsContainer} bordered`}>
          <h4 className={`${styles.pageTitle}`}>Warranty Details</h4>
          <div className={styles.formContainer}>

            {!isFieldHidden('warranties[*].warranty_from', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('Warranty From', 'warranties[*].warranty_from', systemFieldsConfig)}</label>
                <LocalizationProvider dateAdapter={AdapterDateFns}>
                  <DatePicker
                    value={warranty.warranty_from ? new Date(warranty.warranty_from) : null}
                    onChange={(date) => {
                      if (date && !isNaN(date.getTime())) {
                        const value = date.toLocaleDateString('sv-SE');
                        handleFieldChange(index, 'warranty_from', value);
                      } else {
                        handleFieldChange(index, 'warranty_from', '');
                      }
                    }}
                    slotProps={{
                      textField: {
                        fullWidth: true,
                        error: (touched[index]?.warranty_from || showAllErrors) && !!errors[index]?.warranty_from,
                        helperText: (touched[index]?.warranty_from || showAllErrors) && errors[index]?.warranty_from,
                        onBlur: () => {
                          setTouched((prev) => ({
                            ...prev,
                            [index]: { ...prev[index], warranty_from: true },
                          }));
                          validateField(index, 'warranty_from');
                        },
                      },
                      actionBar: {
                        actions: ['clear'],
                      },
                    }}
                    disabled={isWorkflowEdit && !isFieldEnabled("warranty_from", modifiable)}
                  />
                </LocalizationProvider>
              </div>
            )}

            {!isFieldHidden('warranties[*].warranty_to', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('Warranty Till', 'warranties[*].warranty_to', systemFieldsConfig)}</label>
                <LocalizationProvider dateAdapter={AdapterDateFns}>
                  <DatePicker
                    value={warranty.warranty_to ? new Date(warranty.warranty_to) : null}
                    onChange={(date) => {
                      if (date && !isNaN(date.getTime())) {
                        const value = date.toLocaleDateString('sv-SE');
                        handleFieldChange(index, 'warranty_to', value);
                      } else {
                        handleFieldChange(index, 'warranty_to', '');
                      }
                    }}
                    slotProps={{
                      textField: {
                        fullWidth: true,
                        error: (touched[index]?.warranty_to || showAllErrors) && !!errors[index]?.warranty_to,
                        helperText: (touched[index]?.warranty_to || showAllErrors) && errors[index]?.warranty_to,
                        onBlur: () => {
                          setTouched((prev) => ({
                            ...prev,
                            [index]: { ...prev[index], warranty_to: true },
                          }));
                          validateField(index, 'warranty_to');
                        },
                      },
                      actionBar: {
                        actions: ['clear'],
                      },
                    }}
                    disabled={isWorkflowEdit && !isFieldEnabled("warranty_to", modifiable)}
                  />
                </LocalizationProvider>
              </div>
            )}

            {!isFieldHidden('warranties[*].warranty_vendor', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('Warranty Vendor', 'warranties[*].warranty_vendor', systemFieldsConfig)}</label>
                <FormControl fullWidth error={(touched[index]?.warranty_vendor || showAllErrors) && !!errors[index]?.warranty_vendor}>
                  <AutoCompleteSelect
                    fullwidth
                    options={supplierData || []}
                    value={warranty.warranty_vendor || ''}
                    loading={isLoadingSuppliers}
                    disabled={isWorkflowEdit && !isFieldEnabled("warranty_vendor", modifiable)}
                    onChange={(value) => handleFieldChange(index, 'warranty_vendor', value as string)}
                    onBlur={() => {
                      setTouched((prev) => ({
                        ...prev,
                        [index]: { ...prev[index], warranty_vendor: true },
                      }));
                      validateField(index, 'warranty_vendor');
                    }}
                    placeholder="Select Warranty Vendor"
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
                  {(touched[index]?.warranty_vendor || showAllErrors) && errors[index]?.warranty_vendor && (
                    <FormHelperText>{errors[index].warranty_vendor}</FormHelperText>
                  )}
                </FormControl>
              </div>
            )}

            {!isFieldHidden('warranties[*].amc_vendor', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('AMC Vendor', 'warranties[*].amc_vendor', systemFieldsConfig)}</label>
                <FormControl fullWidth error={(touched[index]?.amc_vendor || showAllErrors) && !!errors[index]?.amc_vendor}>
                  <AutoCompleteSelect
                    fullwidth
                    options={supplierData || []}
                    value={warranty.amc_vendor || ''}
                    loading={isLoadingSuppliers}
                    disabled={isWorkflowEdit && !isFieldEnabled("amc_vendor", modifiable)}
                    onChange={(value) => handleFieldChange(index, 'amc_vendor', value as string)}
                    onBlur={() => {
                      setTouched((prev) => ({
                        ...prev,
                        [index]: { ...prev[index], amc_vendor: true },
                      }));
                      validateField(index, 'amc_vendor');
                    }}
                    placeholder="Select AMC Vendor"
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
                  {(touched[index]?.amc_vendor || showAllErrors) && errors[index]?.amc_vendor && (
                    <FormHelperText>{errors[index].amc_vendor}</FormHelperText>
                  )}
                </FormControl>
              </div>
            )}

            {!isFieldHidden('warranties[*].insurance_start_date', systemFieldsConfig) && (
              <div className={styles.formFields}>
                <label>{getFieldLabel('Insurance Start Date', 'warranties[*].insurance_start_date', systemFieldsConfig)}</label>
                <LocalizationProvider dateAdapter={AdapterDateFns}>
                  <DatePicker
                    value={warranty.insurance_start_date ? new Date(warranty.insurance_start_date) : null}
                  onChange={(date) => {
                    if (date && !isNaN(date.getTime())) {
                      const value = date.toLocaleDateString('sv-SE');
                      handleFieldChange(index, 'insurance_start_date', value);
                    } else {
                      handleFieldChange(index, 'insurance_start_date', '');
                    }
                  }}
                  slotProps={{
                    textField: {
                      fullWidth: true,
                      error: (touched[index]?.insurance_start_date || showAllErrors) && !!errors[index]?.insurance_start_date,
                      helperText: (touched[index]?.insurance_start_date || showAllErrors) && errors[index]?.insurance_start_date,
                      onBlur: () => {
                        setTouched((prev) => ({
                          ...prev,
                          [index]: { ...prev[index], insurance_start_date: true },
                        }));
                        validateField(index, 'insurance_start_date');
                      },
                    },
                    actionBar: {
                      actions: ['clear'],
                    },
                  }}
                  disabled={isWorkflowEdit && !isFieldEnabled("insurance_start_date", modifiable)}
                />
              </LocalizationProvider>
            </div>
            )}

            {!isFieldHidden('warranties[*].insurance_end_date', systemFieldsConfig) && (
            <div className={styles.formFields}>
              <label>{getFieldLabel('Insurance End Date', 'warranties[*].insurance_end_date', systemFieldsConfig)}</label>
              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <DatePicker
                  value={warranty.insurance_end_date ? new Date(warranty.insurance_end_date) : null}
                  onChange={(date) => {
                    if (date && !isNaN(date.getTime())) {
                      const value = date.toLocaleDateString('sv-SE');
                      handleFieldChange(index, 'insurance_end_date', value);
                    } else {
                      handleFieldChange(index, 'insurance_end_date', '');
                    }
                  }}
                  slotProps={{
                    textField: {
                      fullWidth: true,
                      error: (touched[index]?.insurance_end_date || showAllErrors) && !!errors[index]?.insurance_end_date,
                      helperText: (touched[index]?.insurance_end_date || showAllErrors) && errors[index]?.insurance_end_date,
                      onBlur: () => {
                        setTouched((prev) => ({
                          ...prev,
                          [index]: { ...prev[index], insurance_end_date: true },
                        }));
                        validateField(index, 'insurance_end_date');
                      },
                    },
                    actionBar: {
                      actions: ['clear'],
                    },
                  }}
                  disabled={isWorkflowEdit && !isFieldEnabled("insurance_end_date", modifiable)}
                />
              </LocalizationProvider>
            </div>
            )}

            {!isFieldHidden('warranties[*].amc_start_date', systemFieldsConfig) && (
            <div className={styles.formFields}>
              <label>{getFieldLabel('AMC Start Date', 'warranties[*].amc_start_date', systemFieldsConfig)}</label>
              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <DatePicker
                  value={warranty.amc_start_date ? new Date(warranty.amc_start_date) : null}
                  onChange={(date) => {
                    if (date && !isNaN(date.getTime())) {
                      const value = date.toLocaleDateString('sv-SE');
                      handleFieldChange(index, 'amc_start_date', value);
                    } else {
                      handleFieldChange(index, 'amc_start_date', '');
                    }
                  }}
                  slotProps={{
                    textField: {
                      fullWidth: true,
                      error: (touched[index]?.amc_start_date || showAllErrors) && !!errors[index]?.amc_start_date,
                      helperText: (touched[index]?.amc_start_date || showAllErrors) && errors[index]?.amc_start_date,
                      onBlur: () => {
                        setTouched((prev) => ({
                          ...prev,
                          [index]: { ...prev[index], amc_start_date: true },
                        }));
                        validateField(index, 'amc_start_date');
                      },
                    },
                    actionBar: {
                      actions: ['clear'],
                    },
                  }}
                  disabled={isWorkflowEdit && !isFieldEnabled("amc_start_date", modifiable)}
                />
              </LocalizationProvider>
            </div>
            )}

            {!isFieldHidden('warranties[*].amc_end_date', systemFieldsConfig) && (
            <div className={styles.formFields}>
              <label>{getFieldLabel('AMC End Date', 'warranties[*].amc_end_date', systemFieldsConfig)}</label>
              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <DatePicker
                  value={warranty.amc_end_date ? new Date(warranty.amc_end_date) : null}
                  onChange={(date) => {
                    if (date && !isNaN(date.getTime())) {
                      const value = date.toLocaleDateString('sv-SE');
                      handleFieldChange(index, 'amc_end_date', value);
                    } else {
                      handleFieldChange(index, 'amc_end_date', '');
                    }
                  }}
                  slotProps={{
                    textField: {
                      fullWidth: true,
                      error: (touched[index]?.amc_end_date || showAllErrors) && !!errors[index]?.amc_end_date,
                      helperText: (touched[index]?.amc_end_date || showAllErrors) && errors[index]?.amc_end_date,
                      onBlur: () => {
                        setTouched((prev) => ({
                          ...prev,
                          [index]: { ...prev[index], amc_end_date: true },
                        }));
                        validateField(index, 'amc_end_date');
                      },
                    },
                    actionBar: {
                      actions: ['clear'],
                    },
                  }}
                  disabled={isWorkflowEdit && !isFieldEnabled("amc_end_date", modifiable)}
                />
              </LocalizationProvider>
            </div>
            )}

            <div className={styles.formFields}>
              <label className={styles.fieldLabel}>Warranty Coverage Document</label>
              <div className={styles.documentInputRow}>
                <label htmlFor={`warrantyDocument-${index}`} className={styles.uploadBox}>
                  <img src={Images.UPLOAD} alt="Upload" width="20" />
                  <input
                    id={`warrantyDocument-${index}`}
                    type="file"
                    onChange={(e) => handleFileChange(index, e)}
                    className={styles.hiddenInput}
                    disabled={isWorkflowEdit && !isFieldEnabled("warrantyDocument", modifiable)}
                  />
                </label>
                <Tooltip
                  title={
                    warranty.warrantyDocument instanceof File
                      ? warranty.warrantyDocument.name
                      : (warranty.warrantyDocument as any)?.filename || 
                        warranty.warrantyDocument?.name ||
                        ''
                  }
                >
                  <span className={styles.fileName}>
                    {warranty.warrantyDocument instanceof File
                      ? warranty.warrantyDocument?.name
                      : (warranty.warrantyDocument as any)?.filename ||
                        warranty.warrantyDocument?.name ||
                        'No file selected'
                    }
                    {(warranty.warrantyDocument instanceof File || 
                      (warranty.warrantyDocument && typeof warranty.warrantyDocument === 'object' && 'id' in warranty.warrantyDocument)) && (
                      <button
                        type="button"
                        className={styles.removeButton}
                        onClick={() => handleRemoveDocument(index)}
                        disabled={isWorkflowEdit && !isFieldEnabled("warrantyDocument", modifiable)}
                      >
                        <DeleteIcon fontSize='medium' />
                      </button>
                    )}
                  </span>
                </Tooltip>

                {warranty.warrantyDocument instanceof File && (
                  <span className={styles.fileSize}>{formatFileSize(warranty.warrantyDocument.size)}</span>
                )}
                {warranty.warrantyDocument && !(warranty.warrantyDocument instanceof File) && (
                  <span className={styles.fileSize}>{formatFileSize((warranty.warrantyDocument as any)?.file_size ?? (warranty.warrantyDocument as any)?.size)}</span>
                )}
              </div>
              {(touched[index]?.warrantyDocument || showAllErrors) && errors[index]?.warrantyDocument && (
                <FormHelperText error>{errors[index].warrantyDocument}</FormHelperText>
              )}
            </div>
          </div>
        </div>
      ))}
    </>
  );
};

export default WarrantyDetails;
