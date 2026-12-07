import React, { useState } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  Box,
  Button,
  CircularProgress,
  TextField,
} from '@mui/material';
import assetService from '@/services/assetService';
import { SupplierInput } from '@/types/asset.types';
import toast from '@/utils/toast';
import { showErrorToast } from '@/utils/errorUtils';

interface AddSupplierDialogProps {
  open: boolean;
  onClose: () => void;
  onSuccess: (supplierId: string, supplierName: string) => void;
}

const AddSupplierDialog: React.FC<AddSupplierDialogProps> = ({
  open,
  onClose,
  onSuccess,
}) => {
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const [formData, setFormData] = useState<SupplierInput>({
    name: '',
    comments: '',
  });

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setFormData({
      ...formData,
      [name]: type === 'checkbox' ? checked : value,
    });

    // Clear error for this field
    if (errors[name]) {
      setErrors((prev) => {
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

    if (!validateForm()) {
      toast.error('Please fix the form errors');
      return;
    }

    try {
      setSubmitting(true);
      const result = await assetService.createSupplier(formData);

      toast.success('Supplier created successfully');

            // Reset form
      setFormData({
        name: '',
        comments: '',
      });
      setErrors({});

      // Notify parent component
      onSuccess(result.id, result.name);
      onClose();
    } catch (err) {
      console.error('Error creating supplier:', err);
      showErrorToast(err, 'Failed to create supplier');
    } finally {
      setSubmitting(false);
    }
  };

    const handleClose = () => {
    if (!submitting) {
      // Reset form on close
      setFormData({
        name: '',
        comments: '',
      });
      setErrors({});
      onClose();
    }
  };

  return (
    <Dialog open={open} onClose={handleClose} fullWidth maxWidth="sm" scroll="body">
      <DialogTitle sx={{ fontWeight: 600, pb: 1 }}>Add Supplier</DialogTitle>

      <DialogContent
        dividers
        sx={{
          padding: 2,
          overflow: 'visible',
        }}
      >
        <form onSubmit={handleSubmit}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            {/* Supplier Name */}
            <TextField
              fullWidth
              required
              name="name"
              label="Supplier Name"
              value={formData.name || ''}
              onChange={handleInputChange}
              error={!!errors.name}
              helperText={errors.name}
              autoFocus
            />

                        {/* Comments */}
            <TextField
              fullWidth
              name="comments"
              label="Comments"
              value={formData.comments || ''}
              onChange={handleInputChange}
              multiline
              rows={3}
            />
          </Box>

          {/* Action Buttons */}
          <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end', gap: 2 }}>
            <Button variant="outlined" onClick={handleClose} disabled={submitting}>
              Cancel
            </Button>
            <Button
              type="submit"
              variant="contained"
              disabled={submitting}
              startIcon={submitting ? <CircularProgress size={20} /> : null}
            >
              Create Supplier
            </Button>
          </Box>
        </form>
      </DialogContent>
    </Dialog>
  );
};

export default AddSupplierDialog;