import React, { useState } from 'react';
import { TextField, FormControl, FormHelperText, InputAdornment } from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import styles from '../AssetCreate.module.scss';
import * as yup from 'yup';
import { financialInformationSchema } from '../validationSchemas';
import { AssetFormState, FinancialInfo, updateFinancialInformation } from '@/store/slices/assetCreateSlice';
import useAppSelector from '@/hooks/useAppSelector';
import useAppDispatch from '@/hooks/useAppDispatch';
import { isFieldEnabled } from '@/utils/helpers';
import { format } from 'date-fns';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import { isFieldHidden, getFieldLabel, SystemFieldsConfig } from '@/utils/systemFieldsUtils';
interface FieldError {
  [key: string]: string;
}

export interface FinancialInfoProps {
  isWorkflowEdit?: boolean;
  modifiable?: string[];
  showAllErrors: Boolean;
  depreciationStatusOptions?: { label: string; value: string }[];
  isDepreciationStatusLoading?: boolean;
  isDepreciationStatusError?: boolean;
  systemFieldsConfig?: SystemFieldsConfig;
  apiErrors?: Record<string, string>;
}

const FinancialInformation: React.FC<FinancialInfoProps> = ({
  isWorkflowEdit,
  modifiable,
  showAllErrors = false,
  depreciationStatusOptions = [],
  isDepreciationStatusLoading = false,
  isDepreciationStatusError = false,
  systemFieldsConfig = {},
  apiErrors,
}) => {
  const dispatch = useAppDispatch();
  const formState = useAppSelector(
    (state: { assetCreate: AssetFormState }) => state.assetCreate
  );

  const [errors, setErrors] = useState<FieldError>({});
  const [touched, setTouched] = useState<{ [key: string]: boolean }>({});

  const formResetTrigger = useAppSelector(s => s.assetCreate.formResetTrigger);
  
  React.useEffect(() => {
    setErrors({});
    setTouched({});
  }, [formResetTrigger]);

  // Surface server-side (API) validation errors under their field, same as
  // client-side ones; editing the field re-validates it locally and
  // naturally overwrites/clears the server message.
  React.useEffect(() => {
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

  React.useEffect(() => {
   if (showAllErrors) {
     validateAllFields();
   }
  }, [showAllErrors, formState]);

  const validateAllFields = async () => {
      const newErrors: FieldError = {};
      
      try {
        await financialInformationSchema.validate(formState, { abortEarly: false });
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
      Object.keys(financialInformationSchema.fields).forEach((key) => {
        allTouched[key] = true;
      });
      setTouched(allTouched);
    };

  // Validate individual field
  const validateField = async (name: string, value: unknown) => {
    try {
      const schema = yup.reach(financialInformationSchema, name) as yup.Schema<unknown>;
      await schema.validate(value);
      setErrors(prev => ({ ...prev, [name]: '' }));
    } catch (error) {
      if (error instanceof yup.ValidationError) {
        setErrors(prev => ({ ...prev, [name]: error.message }));
      }
    }
  };

  const handleTextChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
      if (name) {
        dispatch(updateFinancialInformation({ [name]: value }));
        setTouched((prev) => ({ ...prev, [name]: true }));
        validateField(name, value);
      }
  };

  const handleSelectChange = (name: string, value: string) => {
    dispatch(updateFinancialInformation({ [name]: value }));
    setTouched((prev) => ({ ...prev, [name]: true }));
    validateField(name, value);
  };

  const handleDateChange = (name: keyof FinancialInfo, date: Date | null) => {
    if (date && !isNaN(date.getTime())) {
      const dateString = format(date, 'yyyy-MM-dd');
      dispatch(updateFinancialInformation({ [name]: dateString }));
      setTouched(prev => ({ ...prev, [name]: true }));
      validateField(name, dateString);
    } else {
      dispatch(updateFinancialInformation({ [name]: '' }));
      setTouched(prev => ({ ...prev, [name]: true }));
      validateField(name, '');
    }
  };


  return (
    <div className={`${styles.AssetStepsContainer} bordered`}>
      <h4 className={`${styles.pageTitle}`}>Depreciation Details</h4>
      <div className={styles.formContainer}>
        {!isFieldHidden('financial_info.depreciation_rate', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Depreciation Rate', 'financial_info.depreciation_rate', systemFieldsConfig)}</label>
            <TextField
              fullWidth
              name="depreciation_rate"
              variant="outlined"
              value={formState.depreciation_rate}
              onChange={handleTextChange}
              onBlur={() => validateField('depreciation_rate', formState.depreciation_rate)}
              error={Boolean(
                (touched.depreciation_rate && Boolean(errors.depreciation_rate)) ||
                (showAllErrors && errors.depreciation_rate)
              )}
              helperText={
                (touched.depreciation_rate || showAllErrors) && errors.depreciation_rate ||
                (!formState.depreciation_rate ? 'Enter depreciation rate as a percentage' : '')
              }
              disabled= {isWorkflowEdit && !isFieldEnabled("depreciation_rate", modifiable)}
              InputProps={{
                endAdornment: (
                  <InputAdornment position="end">
                    %
                  </InputAdornment>
                ),
              }}
              />
            </div>
          )}

        {!isFieldHidden('financial_info.depreciation_start_date', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Depreciation Start Date', 'financial_info.depreciation_start_date', systemFieldsConfig)}</label>
          <LocalizationProvider dateAdapter={AdapterDateFns}>
            <DatePicker
              value={formState.depreciation_start_date ? new Date(formState.depreciation_start_date) : null}
              onChange={(date) => handleDateChange('depreciation_start_date', date)}
              slotProps={{
                textField: {
                  fullWidth: true,
                  variant: 'outlined',
                  error: Boolean((touched.depreciation_start_date || showAllErrors) && errors.depreciation_start_date),
                  helperText: (touched.depreciation_start_date || showAllErrors) && errors.depreciation_start_date || '',
                },
                actionBar: {
                    actions: ['clear'],
                },
              }}
              disabled= {isWorkflowEdit && !isFieldEnabled("depreciation_start_date", modifiable)}
            />
          </LocalizationProvider>
        </div>
        )}

        {!isFieldHidden('financial_info.expected_end_date', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Expected Date', 'financial_info.expected_end_date', systemFieldsConfig)}</label>
            <LocalizationProvider dateAdapter={AdapterDateFns}>
              <DatePicker
                value={formState.expected_date ? new Date(formState.expected_date) : null}
                onChange={(date) => handleDateChange('expected_date', date)}
                slotProps={{
                  textField: {
                    fullWidth: true,
                    variant: 'outlined',
                    error: Boolean((touched.expected_date || showAllErrors) && errors.expected_date),
                    helperText: (touched.expected_date || showAllErrors) && errors.expected_date || '',
                  },
                  actionBar: {
                    actions: ['clear'],
                  },
                }}
                disabled= {isWorkflowEdit && !isFieldEnabled("expected_date", modifiable)}
              />
            </LocalizationProvider>
        </div>
        )}

        {!isFieldHidden('financial_info.residual_value', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Residual Value', 'financial_info.residual_value', systemFieldsConfig)}</label>
            <TextField
              fullWidth
              name="residual_value"
              variant="outlined"
              value={formState.residual_value}
              onChange={handleTextChange}
              onBlur={() => validateField('residual_value', formState.residual_value)}
              error={Boolean((touched.residual_value || showAllErrors) && errors.residual_value)}
              helperText={
                (touched.residual_value || showAllErrors) && errors.residual_value ||
                ''
              }
              disabled= {isWorkflowEdit && !isFieldEnabled("residual_value", modifiable)}
              />
          </div>
        )}

        {!isFieldHidden('financial_info.depreciation_status', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Depreciation Status', 'financial_info.depreciation_status', systemFieldsConfig)}</label>
            <FormControl fullWidth error={Boolean((touched.depreciation_status || showAllErrors) && errors.depreciation_status)}>
              <AutoCompleteSelect
                fullwidth
                options={depreciationStatusOptions}
                value={formState.depreciation_status || ''}
                disabled={isDepreciationStatusLoading || isDepreciationStatusError || (isWorkflowEdit && !isFieldEnabled("depreciation_status", modifiable))}
              onChange={(value) => handleSelectChange('depreciation_status', value as string)}
              onBlur={() => {
                setTouched(prev => ({ ...prev, depreciation_status: true }));
                validateField('depreciation_status', formState.depreciation_status);
              }}
              placeholder={isDepreciationStatusLoading ? "Loading..." : isDepreciationStatusError ? "Error loading options" : "Select Depreciation Status"}
            />
            {((touched.depreciation_status || showAllErrors) && errors.depreciation_status) && (
              <FormHelperText>{errors.depreciation_status}</FormHelperText>
            )}
            {isDepreciationStatusError && (
              <FormHelperText error>Failed to load depreciation status options</FormHelperText>
            )}
          </FormControl>
        </div>
          )}

        {!isFieldHidden('financial_info.acc_depreciation', systemFieldsConfig) && (
        <div className={styles.formFields}>
          <label>{getFieldLabel('Acc Depreciation - Opening Balance', 'financial_info.acc_depreciation', systemFieldsConfig)}</label>
          <TextField
            fullWidth
            name="acc_depreciation"
            variant="outlined"
            value={formState.acc_depreciation}
            onChange={handleTextChange}
            onBlur={() => validateField('acc_depreciation', formState.acc_depreciation)}
            error={Boolean((touched.acc_depreciation || showAllErrors) && errors.acc_depreciation)}
            helperText={
              (touched.acc_depreciation || showAllErrors) && errors.acc_depreciation ||
              ''
            }
            disabled={isWorkflowEdit && !isFieldEnabled("acc_depreciation", modifiable)}
          />
        </div>
        )}
      </div>
    </div>
  );
};

export default FinancialInformation;
