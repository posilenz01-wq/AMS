import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Button,
  CircularProgress,
  Grid,
  TextField,
  Typography,
} from '@mui/material';
import { Department } from '../../../types/asset.types';
import { useUpdateWorkflowTransactionMutation } from '@/store/api/workflowTransactionApi';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

interface DepartmentFormProps {
  initialData?: Partial<Department>;
  isEdit?: boolean;
  onSubmit?: (
    data: Partial<Department>,
    changeReason?: string
  ) => Promise<Department | void>;
  isWorkflowEdit?: boolean;
  modifiable?: string[];
  workflowTransaction?: string;
  setIsEditWorkflow?: React.Dispatch<React.SetStateAction<boolean>>;
  approvalTaskRefetch?: () => void;
}

const DepartmentForm: React.FC<DepartmentFormProps> = ({
  initialData = {},
  isEdit = false,
  onSubmit,
  isWorkflowEdit = false,
  modifiable,
  workflowTransaction,
  setIsEditWorkflow,
  approvalTaskRefetch,
}) => {
  const navigate = useNavigate();
  const location = useLocation();
  
  // Auto pagination navigation
  const { toListing, backToListing } = useAutoPaginationNavigation(navigate, '/departments');

  // Get return path from navigation state
  const returnTo = (location.state as any)?.returnTo;
  const isDialogMode = (location.state as any)?.isDialog;

  const [formData, setFormData] = useState<Partial<Department>>({
    department_code: initialData.department_code || '',
    name: initialData.name || '',
    description: initialData.description || '',
  });

  const [submitting, setSubmitting] = useState<boolean>(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [updateTransaction] = useUpdateWorkflowTransactionMutation();
  const [changeReason, setChangeReason] = useState<string>('');
  const [showChangeReasonPrompt, setShowChangeReasonPrompt] =
    useState<boolean>(false);

  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | { name?: string; value: unknown }>
  ) => {
    const { name, value } = e.target;
    if (name) {
      setFormData((prev) => ({ ...prev, [name]: value }));
      if (errors[name]) {
        setErrors((prev) => ({ ...prev, [name]: '' }));
      }
    }
  };

  const handleSwitchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, checked } = e.target;
    setFormData((prev) => ({ ...prev, [name]: checked }));
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!formData.department_code) {
      newErrors.department_code = 'Department code is required';
    } else if (!/^[A-Z0-9]{3}$/.test(formData.department_code)) {
      newErrors.department_code =
        'Code must be exactly 3 characters and contain only uppercase letters and numbers';
    }

    if (!formData.name) {
      newErrors.name = 'Department name is required';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateForm()) return;

    if (isEdit && initialData) {
      const hasChanges = Object.keys(formData).some(
        (key) =>
          formData[key as keyof Department] !==
          initialData[key as keyof Department]
      );

      if (hasChanges && !changeReason && !showChangeReasonPrompt) {
        setShowChangeReasonPrompt(true);
        return;
      }
    }

    try {
      setSubmitting(true);

      const payload = {
        ...formData,
      };

      if (isWorkflowEdit && initialData && workflowTransaction) {
        await updateTransaction({
          id: workflowTransaction,
          formData: payload,
        }).unwrap();
        if (setIsEditWorkflow) {
          setIsEditWorkflow(false);
        }
        if (approvalTaskRefetch) {
          approvalTaskRefetch();
        }
      } else {
        // Call the provided onSubmit function and get the response
        const result = await onSubmit?.(payload, changeReason);

        // If in dialog mode, navigate back with the department data
        if (isDialogMode && returnTo) {
          // Get the actual ID from the result
          const departmentId = (result as Department)?.id || initialData?.id;
          const departmentName = (result as Department)?.name || formData.name;

          navigate(returnTo, {
            state: {
              newDepartmentId: departmentId,
              newDepartmentName: departmentName,
            },
            replace: true,
          });
        } else {
          // Navigation logic depends on context
          if (isEdit) {
            // For edit, preserve pagination state
            backToListing();
          } else {
            // For create, go to default list to see new item
            toListing();
          }
        }
      }
    } catch (err) {
      console.error('Error submitting department:', err);
      const { fieldErrors, message } = parseApiError(err);
      if (Object.keys(fieldErrors).length > 0) {
        // Surface server-side (API) validation errors under their field, same
        // as client-side ones. Editing the field again clears it via handleChange.
        setErrors((prev) => ({ ...prev, ...fieldErrors }));
      } else {
        setErrors((prev) => ({
          ...prev,
          form: message || 'Failed to submit department. Please try again.',
        }));
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = () => {
    if (isDialogMode && returnTo) {
      navigate(returnTo);
    } else {
      backToListing();
    }
  };

  const isFieldEnabled = (fieldName: string) => {
    return modifiable && modifiable.includes(fieldName);
  };

  return (
    <div className="formWrapper">
      <div className="formContainer">
        <form onSubmit={handleSubmit}>
          <h3 className="formTitle">
            {isEdit ? 'Edit Department' : 'Create New Department'}
          </h3>

          {errors.form && <div className="error-message">{errors.form}</div>}

          <div className="fieldWrapper">
            {/* Department Name */}
            <div className="formField">
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Department Name*
              </Typography>
              <TextField
                fullWidth
                name="name"
                value={formData.name}
                onChange={handleChange}
                error={!!errors.name}
                helperText={errors.name}
                disabled={isWorkflowEdit && !isFieldEnabled('name')}
                placeholder="Enter Department"
              />
            </div>

            {/* Department Code */}
            <div className="formField">
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Department Code*
              </Typography>
              <TextField
                fullWidth
                name="department_code"
                value={formData.department_code}
                onChange={handleChange}
                error={!!errors.department_code}
                helperText={errors.department_code || '3 characters'}
                inputProps={{ maxLength: 3 }}
                disabled={isWorkflowEdit && !isFieldEnabled('department_code')}
                placeholder="Enter Department Code"
              />
            </div>

            {/* Description */}
            <div className="formSplit">
              <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                Description
              </Typography>
              <TextField
                fullWidth
                name="description"
                value={formData.description || ''}
                onChange={handleChange}
                multiline
                rows={3}
                disabled={isWorkflowEdit && !isFieldEnabled('description')}
              />
            </div>

            {isEdit && showChangeReasonPrompt && (
              <div className="formField">
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Reason for Change *
                </Typography>
                <TextField
                  fullWidth
                  name="changeReason"
                  value={changeReason}
                  onChange={(e) => setChangeReason(e.target.value)}
                  error={!changeReason}
                  helperText={!changeReason ? 'Please provide a reason' : ''}
                  placeholder="Enter Reason for Change"
                />
              </div>
            )}
          </div>

          {/* Form Actions */}
          <Grid container justifyContent="flex-end" spacing={2} sx={{ mt: 2 }}>
            <Grid item>
              {!isWorkflowEdit && (
                <Button
                  variant="outlined"
                  onClick={handleCancel}
                  disabled={submitting}
                >
                  Cancel
                </Button>
              )}
            </Grid>
            <Grid item>
              <Button
                type="submit"
                variant="contained"
                color="primary"
                disabled={submitting}
                startIcon={submitting && <CircularProgress size={20} />}
              >
                {isEdit ? 'Update' : isWorkflowEdit ? 'Save' : 'Create'}
              </Button>
            </Grid>
          </Grid>
        </form>
      </div>
    </div>
  );
};

export default DepartmentForm;
