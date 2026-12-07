import React, { useState, useMemo } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  Box,
  Button,
  CircularProgress,
  TextField,
  FormControl,
  FormHelperText,
} from '@mui/material';
import assetService from '@/services/assetService';
import { Department } from '@/types/asset.types';
import useCompanyContext from '@/hooks/useCompanyContext';
import toast from '@/utils/toast';
import { showErrorToast } from '@/utils/errorUtils';
import { UserDropDown } from '@/types/user.types';
import AutoCompleteSelect from '@/components/common/AutoCompleteSelect';

interface AddDepartmentDialogProps {
  open: boolean;
  onClose: () => void;
  onSuccess: (departmentId: string, departmentName: string) => void;
  userList: UserDropDown[];
  isLoadingUsers: boolean;
  isUsersError?: boolean;
  userSearch?: string;
  onUserSearchChange?: (value: string) => void;
  onUserScrollEnd?: () => void;
}

const AddDepartmentDialog: React.FC<AddDepartmentDialogProps> = ({
  open,
  onClose,
  onSuccess,
  userList,
  isLoadingUsers,
  isUsersError,
  userSearch,
  onUserSearchChange,
  onUserScrollEnd,
}) => {
  const { companyId } = useCompanyContext();
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const userOptions = useMemo(
    () => userList.map((user) => ({ label: user.name || 'Unknown User', value: user.id })),
    [userList]
  );

  const [formData, setFormData] = useState<Partial<Department>>({
    company: companyId || '',
    department_code: '',
    name: '',
    description: '',
    contact_person: '',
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

  const handleSelectChange = (name: string, value: string) => {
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
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!formData.department_code) {
      newErrors.department_code = 'Department code is required';
    } else if (formData.department_code.length !== 3) {
      newErrors.department_code = 'Code must be exactly 3 characters';
    }

    if (!formData.name) {
      newErrors.name = 'Department name is required';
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

      const departmentData: Partial<Department> = {
        company: companyId || '',
        department_code: formData.department_code,
        name: formData.name,
        description: formData.description,
        contact_person: formData.contact_person,
      };

      const result = await assetService.createDepartment(departmentData);

      toast.success('Department created successfully');

      // Reset form
      setFormData({
        company: companyId || '',
        department_code: '',
        name: '',
        description: '',
        contact_person: '',
      });
      setErrors({});

      // Notify parent component
      onSuccess(result.id, result.name);
      onClose();
    } catch (err) {
      console.error('Error creating department:', err);
      showErrorToast(err, 'Failed to create department');
    } finally {
      setSubmitting(false);
    }
  };

  const handleClose = () => {
    if (!submitting) {
      // Reset form on close
      setFormData({
        company: companyId || '',
        department_code: '',
        name: '',
        description: '',
        contact_person: '',
      });
      setErrors({});
      onClose();
    }
  };

  return (
    <Dialog open={open} onClose={handleClose} fullWidth maxWidth="sm" scroll="body">
      <DialogTitle sx={{ fontWeight: 600, pb: 1 }}>Add Department</DialogTitle>

      <DialogContent
        dividers
        sx={{
          padding: 2,
          overflow: 'visible',
        }}
      >
        <form onSubmit={handleSubmit}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            {/* Department Code */}
            <TextField
              fullWidth
              required
              name="department_code"
              label="Department Code"
              value={formData.department_code || ''}
              onChange={handleInputChange}
              error={!!errors.department_code}
              helperText={errors.department_code || '3 characters'}
              inputProps={{ maxLength: 3 }}
              autoFocus
            />

            {/* Department Name */}
            <TextField
              fullWidth
              required
              name="name"
              label="Department Name"
              value={formData.name || ''}
              onChange={handleInputChange}
              error={!!errors.name}
              helperText={errors.name}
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

            {/* Contact Person */}
            <FormControl fullWidth error={Boolean(isUsersError)}>
              <label style={{ marginBottom: '8px', display: 'block', fontSize: '12px', color: '#666' }}>Contact Person</label>
              <AutoCompleteSelect
                fullwidth
                options={userOptions}
                value={formData.contact_person || ''}
                loading={isLoadingUsers}
                disabled={Boolean(isUsersError)}
                onChange={(value) => handleSelectChange('contact_person', value as string)}
                placeholder="Select Contact Person"
                menuWidth={'auto'}
                inputValue={userSearch}
                onInputChange={onUserSearchChange}
                onScrollEnd={onUserScrollEnd}
              />
              {isUsersError && (
                <FormHelperText>Unable to load users</FormHelperText>
              )}
            </FormControl>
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
              Create Department
            </Button>
          </Box>
        </form>
      </DialogContent>
    </Dialog>
  );
};
export default AddDepartmentDialog;