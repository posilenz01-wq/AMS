import React, { useMemo, useState, useEffect } from 'react';
import {
  FormHelperText,
  FormControl,
  Tooltip,
} from '@mui/material';
import { Add } from '@mui/icons-material';
import { PermissionIconButton } from '@/components/common/PermissionButton/PermissionButton';
import styles from '../AssetCreate.module.scss';
import useAppDispatch from '@/hooks/useAppDispatch';
import useAppSelector from '@/hooks/useAppSelector';
import { updateLocationDetails, AssetFormState } from '@/store/slices/assetCreateSlice';
import { locationSchema } from '../validationSchemas';
import * as yup from 'yup';
import { CompanyIdProps } from './AssetDetails';
import { isFieldEnabled } from '@/utils/helpers';
import AddDepartmentDialog from './AddDepartmentDailog';
import toast from '@/utils/toast';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';
import { isFieldHidden, getFieldLabel, SystemFieldsConfig } from '@/utils/systemFieldsUtils';

interface FieldError {
  [key: string]: string;
}

export interface LocationProps extends CompanyIdProps {
  departments?: Array<{ id: string; name: string }>;
  departmentSearch?: string;
  onDepartmentSearchChange?: (value: string) => void;
  departmentPage?: number;
  setDepartmentPage?: React.Dispatch<React.SetStateAction<number>>;
  isLoadingDepartments?: boolean;
  hasMoreDepartments?: boolean;
  departmentsError?: boolean;
  loadDepartments?: (search?: string, page?: number) => Promise<void>;
  systemFieldsConfig?: SystemFieldsConfig;
  apiErrors?: Record<string, string>;
}

const Location: React.FC<LocationProps> = ({
  isWorkflowEdit,
  modifiable,
  showAllErrors = false,
  userList,
  isLoadingUsers,
  isUsersError,
  userSearch: externalUserSearch,
  onUserSearchChange,
  onUserScrollEnd,
  departments = [],
  departmentSearch = '',
  onDepartmentSearchChange,
  departmentPage = 1,
  setDepartmentPage,
  isLoadingDepartments = false,
  hasMoreDepartments = true,
  departmentsError = false,
  loadDepartments: loadDepartmentsProp,
  systemFieldsConfig = {},
  apiErrors,
}) => {
  const dispatch = useAppDispatch();
  const formState = useAppSelector((state: { assetCreate: AssetFormState }) => state.assetCreate);
  
  const [errors, setErrors] = useState<FieldError>({});
  const [touched, setTouched] = useState<{ [key: string]: boolean }>({});
  
  const assignUsers = useMemo(
    () =>
      userList.map((item) => ({
        label: item.name || 'Unknown User',
        value: item.id,
      })),
    [userList]
  );

  const departmentOptions = useMemo(
    () =>
      departments.map((dept) => ({
        label: dept.name,
        value: dept.id,
      })),
    [departments]
  );

  const [openDepartmentDialog, setOpenDepartmentDialog] = useState(false);
  const formResetTrigger = useAppSelector(s => s.assetCreate.formResetTrigger);
  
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

  const handleDepartmentCreated = async (departmentId: string, departmentName: string) => {
    onDepartmentSearchChange?.('');
    setDepartmentPage?.(1);
    if (loadDepartmentsProp) await loadDepartmentsProp('', 1);
    dispatch(updateLocationDetails({ department: departmentId }));
    setTouched(prev => ({ ...prev, department: true }));
    validateField('department', departmentId);
    toast.success(`Department "${departmentName}" created and selected`);
  };

  useEffect(() => {
    if (showAllErrors) {
      validateAllFields();
    }
  }, [showAllErrors, formState]);

  const validateAllFields = async () => {
    const newErrors: FieldError = {};
    
    try {
      await locationSchema.validate(formState, { abortEarly: false });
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
    Object.keys(locationSchema.fields).forEach((key) => {
      allTouched[key] = true;
    });
    setTouched(allTouched);
  };

  // Validate field on blur
  const validateField = async (name: string, value: unknown) => {
    try {
      const schema = yup.reach(locationSchema, name) as yup.Schema<unknown>;
      await schema.validate(value);
      setErrors(prev => ({ ...prev, [name]: '' }));
    } catch (error) {
      if (error instanceof yup.ValidationError) {
        setErrors(prev => ({ ...prev, [name]: error.message }));
      }
    }
  };

  // Handle select field change
  const handleSelectChange = (name: string, value: string) => {
    dispatch(updateLocationDetails({ [name]: value }));
    setTouched(prev => ({ ...prev, [name]: true }));
    validateField(name, value);
  };

  return (
    <div className={`${styles.AssetStepsContainer} bordered`}>
      <h4 className={`${styles.pageTitle}`}>Location</h4>
      <div className={styles.formContainer}>

        {/* Department Field */}
        {!isFieldHidden('department', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Department', 'department', systemFieldsConfig)}</label>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'flex-start' }}>
            <FormControl 
              fullWidth 
              error={Boolean((touched.department || showAllErrors) && errors.department)}
              style={{ flex: 1 }}
            >
              <AutoCompleteSelect
                options={departmentOptions}
                value={formState.department || ''}
                loading={isLoadingDepartments}
                disabled={isWorkflowEdit && !isFieldEnabled("department", modifiable)}
                onChange={(value) => handleSelectChange('department', value as string)}
                onBlur={() => {
                  setTouched(prev => ({ ...prev, department: true }));
                  validateField('department', formState.department);
                }}
                placeholder="Select Department"
                searchable
                searchValue={departmentSearch}
                onSearchChange={(value) => {
                  onDepartmentSearchChange?.(value);
                }}
                onScrollEnd={() => {
                  if (hasMoreDepartments && !isLoadingDepartments && setDepartmentPage) {
                    setDepartmentPage(prev => prev + 1);
                  }
                }}
              />
              {((touched.department || showAllErrors) && errors.department) && (
                <FormHelperText>{errors.department}</FormHelperText>
              )}
            </FormControl>
            
            <Tooltip title="Add Department" arrow>
              <span>
                <PermissionIconButton
                  module="department"
                  permissionAction="add"
                  onClick={() => setOpenDepartmentDialog(true)}
                  disabled={isWorkflowEdit && !isFieldEnabled("department", modifiable)}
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

        {/* Assigned To Field */}
        {!isFieldHidden('assigned_to', systemFieldsConfig) && (
          <div className={styles.formFields}>
            <label>{getFieldLabel('Assigned To', 'assigned_to', systemFieldsConfig)}</label>
          <FormControl
            fullWidth
            error={Boolean((touched.assigned_to || showAllErrors) && errors.assigned_to)}
          >
            <AutoCompleteSelect
              options={assignUsers}
              value={formState.assigned_to || ''}
              loading={isLoadingUsers}
              disabled={
                (isWorkflowEdit && !isFieldEnabled("assigned_to", modifiable))
                || Boolean(isUsersError)
              }
              onChange={(value) => handleSelectChange('assigned_to', value as string)}
              onBlur={() => {
                setTouched(prev => ({ ...prev, assigned_to: true }));
                validateField('assigned_to', formState.assigned_to);
              }}
              placeholder="Select User"
              searchable
              searchValue={externalUserSearch || ''}
              onSearchChange={onUserSearchChange}
              onScrollEnd={onUserScrollEnd}
            />
            {((touched.assigned_to || showAllErrors) && errors.assigned_to) && (
              <FormHelperText>{errors.assigned_to}</FormHelperText>
            )}
            </FormControl>
          </div>
        )}
      </div>

      <AddDepartmentDialog
        open={openDepartmentDialog}
        onClose={() => setOpenDepartmentDialog(false)}
        onSuccess={handleDepartmentCreated}
        userList={userList}
        isLoadingUsers={isLoadingUsers}
        isUsersError={isUsersError}
        userSearch={externalUserSearch}
        onUserSearchChange={onUserSearchChange}
        onUserScrollEnd={onUserScrollEnd}
      />
    </div>
  );
};

export default Location;