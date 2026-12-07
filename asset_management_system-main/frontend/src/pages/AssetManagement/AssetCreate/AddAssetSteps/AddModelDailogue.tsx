import React, { useState, useEffect, useMemo, useRef } from 'react';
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
  FormControl,
  FormHelperText,
} from '@mui/material';
import assetService from '@/services/assetService';
import { Model } from '@/types/asset.types';
import toast from '@/utils/toast';
import { showErrorToast } from '@/utils/errorUtils';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';

interface AddModelDialogProps {
  open: boolean;
  onClose: () => void;
  onSuccess: (modelId: string, modelName: string) => void;
}

const AddModelDialog: React.FC<AddModelDialogProps> = ({
  open,
  onClose,
  onSuccess,
}) => {
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const [manufacturerSearch, setManufacturerSearch] = useState('');
  const [manufacturerPage, setManufacturerPage] = useState(1);
  const [allManufacturers, setAllManufacturers] = useState<any[]>([]);
  const [hasMoreManufacturers, setHasMoreManufacturers] = useState(true);
  const [loadingManufacturers, setLoadingManufacturers] = useState(false);
  const manufacturerSearchTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  const [formData, setFormData] = useState<Partial<Model>>({
    name: '',
    code: '',
    manufacturer: '',
    description: '',
    specifications: {},
  });

  // Load manufacturers on initial open
  useEffect(() => {
    if (open) {
      loadManufacturers();
    }
  }, [open]);

  // Load manufacturers on page change
  useEffect(() => {
    if (open && manufacturerPage > 1) {
      loadManufacturers();
    }
  }, [manufacturerPage]);

  // Debounced manufacturer search
  useEffect(() => {
    if (!open) return;

    if (manufacturerSearchTimeoutRef.current) {
      clearTimeout(manufacturerSearchTimeoutRef.current);
    }

    manufacturerSearchTimeoutRef.current = setTimeout(() => {
      loadManufacturers();
    }, 300);

    return () => {
      if (manufacturerSearchTimeoutRef.current) {
        clearTimeout(manufacturerSearchTimeoutRef.current);
      }
    };
  }, [manufacturerSearch]);

  const loadManufacturers = async () => {
    try {
      setLoadingManufacturers(true);
      const response = await assetService.getManufacturersDropdown(
        manufacturerSearch,
        undefined,
        undefined,
        manufacturerPage,
        20
      );
      const results = Array.isArray(response) ? response : [];
      if (manufacturerPage === 1) {
        setAllManufacturers(results);
      } else {
        setAllManufacturers((prev) => [...prev, ...results]);
      }
      setHasMoreManufacturers(results.length === 20);
    } catch (err) {
      console.error('Error loading manufacturers:', err);
      toast.error('Failed to load manufacturers');
    } finally {
      setLoadingManufacturers(false);
    }
  };

  // Handle manufacturer search change
  const handleManufacturerSearchChange = (value: string) => {
    setManufacturerSearch(value);
    setManufacturerPage(1);
  };

  const handleManufacturerScrollEnd = () => {
    if (hasMoreManufacturers && !loadingManufacturers) {
      setManufacturerPage((prev) => prev + 1);
    }
  };

  const manufacturerOptions = useMemo(
    () => (allManufacturers ?? []).map((m) => ({ label: m.name, value: m.id })),
    [allManufacturers]
  );

  const handleInputChange = (
    e: React.ChangeEvent<HTMLInputElement | { name?: string; value: unknown }>
  ) => {
    const { name, value } = e.target;
    if (name) {
      setFormData({
        ...formData,
        [name]: value,
      });

      // Clear error for this field
      if (errors[name]) {
        setErrors((prev) => {
          const newErrors = { ...prev };
          delete newErrors[name];
          return newErrors;
        });
      }
    }
  };

  const handleSwitchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, checked } = e.target;
    setFormData({
      ...formData,
      [name]: checked,
    });
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!formData.name) {
      newErrors.name = 'Model name is required';
    }

    if (!formData.manufacturer) {
      newErrors.manufacturer = 'Manufacturer is required';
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
      const result = await assetService.createModel(formData);

      toast.success('Model created successfully');

      // Reset form
      setFormData({
        name: '',
        code: '',
        manufacturer: '',
        description: '',
        specifications: {},
      });
      setErrors({});

      // Notify parent component
      onSuccess(result.id, result.name);
      onClose();
    } catch (err) {
      console.error('Error creating model:', err);
      showErrorToast(err, 'Failed to create model');
    } finally {
      setSubmitting(false);
    }
  };

  const handleClose = () => {
    if (!submitting) {
      // Reset form on close
      setFormData({
        name: '',
        code: '',
        manufacturer: '',
        description: '',
        specifications: {},
      });
      setErrors({});
      onClose();
    }
  };

  return (
    <>
      <Dialog
        open={open}
        onClose={handleClose}
        fullWidth
        maxWidth="sm"
        scroll="body"
      >
        <DialogTitle sx={{ fontWeight: 600, pb: 1 }}>Add Model</DialogTitle>

        <DialogContent
          dividers
          sx={{
            padding: 2,
            overflow: 'visible',
          }}
        >
          <form onSubmit={handleSubmit}>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              {/* Model Name */}
              <TextField
                fullWidth
                required
                name="name"
                label="Model Name"
                value={formData.name || ''}
                onChange={handleInputChange}
                error={!!errors.name}
                helperText={errors.name}
                autoFocus
              />

              {/* Model Code */}
              <TextField
                fullWidth
                name="code"
                label="Model Code"
                value={formData.code || ''}
                onChange={handleInputChange}
              />

              {/* Manufacturer */}
              <FormControl fullWidth required error={!!errors.manufacturer}>
                <label
                  style={{
                    marginBottom: '8px',
                    display: 'block',
                    fontSize: '12px',
                    color: '#666',
                  }}
                >
                  Manufacturer *
                </label>
                <AutoCompleteSelect
                  fullwidth
                  options={manufacturerOptions}
                  value={formData.manufacturer || ''}
                  loading={loadingManufacturers}
                  onChange={(value) => {
                    setFormData({ ...formData, manufacturer: value as string });
                    if (errors.manufacturer) {
                      setErrors((prev) => {
                        const newErrors = { ...prev };
                        delete newErrors.manufacturer;
                        return newErrors;
                      });
                    }
                  }}
                  placeholder="Select Manufacturer"
                  menuWidth={'auto'}
                  inputValue={manufacturerSearch}
                  onInputChange={handleManufacturerSearchChange}
                  onScrollEnd={handleManufacturerScrollEnd}
                />
                {errors.manufacturer && (
                  <FormHelperText error>{errors.manufacturer}</FormHelperText>
                )}
              </FormControl>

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

            </Box>

            {/* Action Buttons */}
            <Box
              sx={{
                mt: 3,
                display: 'flex',
                justifyContent: 'flex-end',
                gap: 2,
              }}
            >
              <Button
                variant="outlined"
                onClick={handleClose}
                disabled={submitting}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="contained"
                disabled={submitting}
                startIcon={submitting ? <CircularProgress size={20} /> : null}
              >
                Create Model
              </Button>
            </Box>
          </form>
        </DialogContent>
      </Dialog>
    </>
  );
};

export default AddModelDialog;
