import React, { useState, useEffect } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  Box,
  Button,
  CircularProgress,
  TextField,
  FormControlLabel,
  Switch,
} from '@mui/material';
import { useForm, Controller } from 'react-hook-form';
import assetService from '@/services/assetService';
import { Manufacturer } from '@/types/asset.types';
import toast from '@/utils/toast';
import { showErrorToast } from '@/utils/errorUtils';
import PhoneInput from '@/components/common/PhoneInput/PhoneInput';
import { useGetPhoneCountryCodesQuery } from '@/store/api/phoneCodeApi';

interface AddManufacturerDialogProps {
  open: boolean;
  onClose: () => void;
  onSuccess: (manufacturerId: string, manufacturerName: string) => void;
}

const AddManufacturerDialog: React.FC<AddManufacturerDialogProps> = ({
  open,
  onClose,
  onSuccess,
}) => {
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const { control, setValue, watch, trigger, formState: { errors: formErrors } } = useForm({
    defaultValues: { contact_phone: '' }
  });

  const watchedPhone = watch('contact_phone');

  const { data: phoneCountryCodes = [], isLoading: isPhoneCodesLoading, error: phoneCodesError } = useGetPhoneCountryCodesQuery();

  const [formData, setFormData] = useState<Partial<Manufacturer>>({
    name: '',
    description: '',
    website: '',
    contact_email: '',
    contact_phone: '',
  });

  useEffect(() => {
    if (watchedPhone !== undefined && watchedPhone !== formData.contact_phone) {
      setFormData(prev => ({ ...prev, contact_phone: watchedPhone }));
    }
  }, [watchedPhone]);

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
      newErrors.name = 'Manufacturer name is required';
    }

    if (formData.contact_email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.contact_email)) {
      newErrors.contact_email = 'Invalid email format';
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

    // Validate phone input
    const isPhoneValid = await trigger('contact_phone');
    if (!isPhoneValid) {
      toast.error('Please fix the phone number validation errors');
      return;
    }

    try {
      setSubmitting(true);
      const result = await assetService.createManufacturer(formData);

      toast.success('Manufacturer created successfully');

      // Reset form
      setFormData({
        name: '',
        description: '',
        website: '',
        contact_email: '',
        contact_phone: '',
      });
      setValue('contact_phone', '');
      setErrors({});

      // Notify parent component
      onSuccess(result.id, result.name);
      onClose();
    } catch (err) {
      console.error('Error creating manufacturer:', err);
      showErrorToast(err, 'Failed to create manufacturer');
    } finally {
      setSubmitting(false);
    }
  };

  const handleClose = () => {
    if (!submitting) {
      // Reset form on close
      setFormData({
        name: '',
        description: '',
        website: '',
        contact_email: '',
        contact_phone: '',
      });
      setValue('contact_phone', '');
      setErrors({});
      onClose();
    }
  };

  return (
    <Dialog open={open} onClose={handleClose} fullWidth maxWidth="sm" scroll="body">
      <DialogTitle sx={{ fontWeight: 600, pb: 1 }}>Add Manufacturer</DialogTitle>

      <DialogContent
        dividers
        sx={{
          padding: 2,
          overflow: 'visible',
        }}
      >
        <form onSubmit={handleSubmit}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            {/* Manufacturer Name */}
            <TextField
              fullWidth
              required
              name="name"
              label="Manufacturer Name"
              value={formData.name || ''}
              onChange={handleInputChange}
              error={!!errors.name}
              helperText={errors.name}
              autoFocus
            />

            {/* Description */}
            <TextField
              fullWidth
              name="description"
              label="Description"
              value={formData.description || ''}
              onChange={handleInputChange}
              multiline
              rows={3}
            />

            {/* Website */}
            <TextField
              fullWidth
              name="website"
              label="Website"
              value={formData.website || ''}
              onChange={handleInputChange}
              placeholder="https://example.com"
            />

            {/* Contact Email */}
            <TextField
              fullWidth
              name="contact_email"
              label="Contact Email"
              type="email"
              value={formData.contact_email || ''}
              onChange={handleInputChange}
              error={!!errors.contact_email}
              helperText={errors.contact_email}
            />

            {/* Contact Phone */}
            <PhoneInput
              control={control}
              name="contact_phone"
              countryCodes={phoneCountryCodes.map((country) => ({
                code: country.dial_code,
                flag: country.region,
              }))}
              label="Contact Phone"
              isLoading={isPhoneCodesLoading}
              hasError={!!phoneCodesError}
              error={formErrors.contact_phone}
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
              Create Manufacturer
            </Button>
          </Box>
        </form>
      </DialogContent>
    </Dialog>
  );
};

export default AddManufacturerDialog;