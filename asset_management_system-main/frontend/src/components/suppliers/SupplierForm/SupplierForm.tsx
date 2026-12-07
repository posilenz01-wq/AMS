import {
  Box,
  Button,
  CircularProgress,
  Container,
  Paper,
  TextField,
  Typography
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
import assetService from '../../../services/assetService';
import { SupplierInput } from '../../../types/asset.types';
import { useUpdateWorkflowTransactionMutation } from '@/store/api/workflowTransactionApi';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

interface SupplierFormProps {
  isEdit?: boolean;
  initialData?: SupplierInput;
  isWorkflowEdit?: boolean;
  modifiable?: string[];
  workflowTransaction?: string;
  setIsEditWorkflow?: React.Dispatch<React.SetStateAction<boolean>>;
  approvalTaskRefetch?: () => void;
}

const SupplierForm: React.FC<SupplierFormProps> = ({
  isEdit = false,
  isWorkflowEdit = false,
  initialData,
  modifiable,
  workflowTransaction,
  setIsEditWorkflow,
  approvalTaskRefetch
}) => {

  const navigate = useNavigate();
  const location = useLocation();
  const { id } = useParams<{ id: string }>();

  const { backToListing, toListing } = useCompletePaginationNavigation(
    navigate,
    '/suppliers'
  );

  const [loading, setLoading] = useState<boolean>(false);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const returnTo = (location.state as any)?.returnTo;
  const isDialogMode = (location.state as any)?.isDialog;

  const [formData, setFormData] = useState<SupplierInput>({
    name: '',
    description: '',
  });

  const [updateTransaction] = useUpdateWorkflowTransactionMutation();

  const [changeReason, setChangeReason] = useState<string>('');
  const [showChangeReasonPrompt, setShowChangeReasonPrompt] =
    useState<boolean>(false);

  const [originalData, setOriginalData] = useState<SupplierInput | null>(null);

  useEffect(() => {
    if (isWorkflowEdit && initialData) {
      setFormData(initialData);
    }
  }, [isWorkflowEdit, initialData]);

  useEffect(() => {
    if (isEdit && id && !isWorkflowEdit) {
      loadSupplier(id);
    }
  }, [isEdit, id, isWorkflowEdit]);

  const loadSupplier = async (supplierId: string) => {
    try {

      setLoading(true);
      setError(null);

      const data = await assetService.getSupplierById(supplierId);

      const mappedData: SupplierInput = {
        name: data.name,
        description: data.comments || '',
      };

      setFormData(mappedData);
      setOriginalData(mappedData);

      setLoading(false);

    } catch (err) {

      setLoading(false);
      setError('Failed to load supplier details');
      console.error('Error loading supplier:', err);

    }
  };

  const isFieldEnabled = (fieldName: string) => {
    return modifiable && modifiable.includes(fieldName);
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {

    const { name, value, type, checked } = e.target;

    setFormData({
      ...formData,
      [name]: type === 'checkbox' ? checked : value
    });

    if (errors[name]) {
      setErrors(prev => {
        const newErrors = { ...prev };
        delete newErrors[name];
        return newErrors;
      });
    }

  };

  const validateForm = (): boolean => {

    const newErrors: Record<string, string> = {};

    if (!formData.name) {
      newErrors.name = 'Supplier name is required';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {

    e.preventDefault();

    if (!validateForm()) return;

    if (isEdit && formData) {

      const hasChanges = Object.keys(formData).some((key) => {

        const newValue = formData[key as keyof SupplierInput];
        const oldValue = originalData && originalData[key as keyof SupplierInput];

        return newValue !== oldValue;

      });

      if (hasChanges && !changeReason && !showChangeReasonPrompt) {

        setShowChangeReasonPrompt(true);
        return;

      }
    }

    try {

      setSubmitting(true);
      setError(null);

      const payload = {
        ...formData,
        comments: formData.description
      };

      let result;

      if (isEdit && id) {

        result = await assetService.updateSupplier(id, payload, changeReason);

      } else if (isWorkflowEdit && initialData && workflowTransaction) {

        await updateTransaction({
          id: workflowTransaction,
          formData: payload
        }).unwrap();

        if (setIsEditWorkflow) setIsEditWorkflow(false);
        if (approvalTaskRefetch) approvalTaskRefetch();

      } else {

        result = await assetService.createSupplier(payload);

      }

      setSubmitting(false);

      if (isDialogMode && result && returnTo) {

        navigate(returnTo, {
          state: {
            newVendorId: result.id,
            newVendorName: result.name
          }
        });

      } else if (!isWorkflowEdit) {

        if (isEdit) {
          backToListing();
        } else {
          toListing();
        }

      }

    } catch (err: unknown) {

      setSubmitting(false);
      console.error('Error saving supplier:', err);

      const { fieldErrors, message } = parseApiError(err);
      if (Object.keys(fieldErrors).length > 0) {
        // Surface server-side (API) validation errors under their field, same
        // as client-side ones; don't also flip to the full-page error screen.
        setErrors((prev) => ({ ...prev, ...fieldErrors }));
      } else {
        setError(message || (err instanceof Error ? err.message : 'Failed to save supplier'));
      }

    }
  };

  const handleCancel = () => {

    if (isDialogMode && returnTo) {

      navigate(returnTo);

    } else {

      backToListing();

    }

  };

  if (loading) {

    return (
      <Container maxWidth="md">
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <CircularProgress />
        </Box>
      </Container>
    );

  }

  if (error) {

    return (
      <Container maxWidth="md">
        <Paper sx={{ p: 3, mt: 3, bgcolor: 'error.light', color: 'error.contrastText' }}>
          <Typography>{error}</Typography>
          <Button onClick={() => window.location.reload()} sx={{ mt: 2 }}>
            Try Again
          </Button>
        </Paper>
      </Container>
    );

  }

  return (

    <div className='appWrapper'>

      <h3 className='pageTitle'>
        {isEdit ? 'Edit Supplier' : 'Create Supplier'}
      </h3>

      <div className='appGridContainer'>

        <div className='gridWrapper'>

          <div className='formWrapper'>

            <div className='formContainer'>

              <form onSubmit={handleSubmit}>

                <h3 className='formTitle'>Basic Information</h3>

                <div className='fieldWrapper'>

                  <div className='formField'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Supplier Name*
                    </Typography>
                    <TextField
                      fullWidth
                      name="name"
                      value={formData.name}
                      onChange={handleInputChange}
                      variant="outlined"
                      error={!!errors.name}
                      helperText={errors.name}
                      disabled={isWorkflowEdit && !isFieldEnabled('name')}
                      placeholder="Enter Supplier Name"
                    />
                  </div>

                  <div className='formField'>
                    <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                      Description
                    </Typography>
                    <TextField
                      fullWidth
                      name="description"
                      value={formData.description || ''}
                      onChange={handleInputChange}
                      variant="outlined"
                      multiline
                      rows={3}
                      error={!!errors.description}
                      helperText={errors.description}
                      disabled={isWorkflowEdit && !isFieldEnabled('description')}
                      placeholder="Enter Description"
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

                <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end', gap: 2 }}>

                  {!isWorkflowEdit &&

                    <Button
                      variant="outlined"
                      color="secondary"
                      onClick={handleCancel}
                      disabled={submitting}
                      className='button button__bordered--primary'
                    >
                      Cancel
                    </Button>

                  }

                  <Button
                    type="submit"
                    variant="contained"
                    color="primary"
                    disabled={submitting}
                    startIcon={submitting ? <CircularProgress size={20} /> : null}
                    className='button button__solid--primary'
                  >
                    {submitting
                      ? 'Saving...'
                      : isEdit
                      ? 'Update Supplier'
                      : isWorkflowEdit
                      ? 'Save'
                      : 'Create Supplier'}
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

export default SupplierForm;