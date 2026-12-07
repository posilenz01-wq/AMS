import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  TextField,
  Switch,
  FormControlLabel,
  Paper,
  Typography,
  CircularProgress,
  Alert,
} from '@mui/material';
import { useNavigate, useParams } from 'react-router-dom';
import assetStatusesService, {
  AssetStatusesInput,
} from '../../../services/assetStatusesService';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

interface AssetStatusFormProps {
  isEdit?: boolean;
}

const AssetStatusForm: React.FC<AssetStatusFormProps> = ({
  isEdit = false,
}) => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  // Use the complete pagination navigation hook
  const { toListing } = useCompletePaginationNavigation(navigate, '/asset-statuses');

  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [changeReason, setChangeReason] = useState<string>('');
  const [showChangeReasonPrompt, setShowChangeReasonPrompt] =
    useState<boolean>(false);
  const [initialData, setInitialData] = useState<AssetStatusesInput | null>(
    null
  );

  const [formData, setFormData] = useState<AssetStatusesInput>({
    name: '',
    description: '',
    include_in_utilization: false,
  });

  useEffect(() => {
    if (isEdit && id) {
      loadAssetStatus(id);
    }
  }, [isEdit, id]);

  const loadAssetStatus = async (statusId: string) => {
    try {
      setLoading(true);
      const data = await assetStatusesService.getAssetStatusesById(statusId);
      const formattedData: AssetStatusesInput = {
        name: data.name,
        description: data.description || '',
        include_in_utilization: data.include_in_utilization ?? false,
      };
      setFormData(formattedData);
      setInitialData(formattedData);
    } catch (err) {
      setError('Failed to load asset status details');
      console.error('Error loading asset status:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = e.target;
    setFormData({
      ...formData,
      [name]: type === 'checkbox' ? checked : value
    });
    if (fieldErrors[name]) {
      setFieldErrors((prev) => ({ ...prev, [name]: '' }));
    }
  };

  const validateForm = (): boolean => {
    if (!formData.name.trim()) {
      setError('Asset status name is required');
      return false;
    }
    return true;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!validateForm()) {
      return;
    }

    if (isEdit && initialData) {
      const hasChanges = Object.keys(formData).some(
        (key) =>
          formData[key as keyof AssetStatusesInput] !==
          initialData[key as keyof AssetStatusesInput]
      );

      if (hasChanges && !changeReason && !showChangeReasonPrompt) {
        setShowChangeReasonPrompt(true);
        return;
      }
    }

    try {
      setSubmitting(true);
      setError(null);
      setFieldErrors({});

      if (isEdit && id) {
        await assetStatusesService.updateAssetStatuses(id, formData, changeReason);
      } else {
        await assetStatusesService.createAssetStatuses(formData);
      }

      toListing();
    } catch (err: any) {
      console.error('Error saving asset status:', err);
      const { fieldErrors: apiFieldErrors, message } = parseApiError(err);
      if (Object.keys(apiFieldErrors).length > 0) {
        setFieldErrors(apiFieldErrors);
      } else {
        setError(message || err.message || 'Failed to save asset status');
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = () => {
    toListing();
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        {isEdit ? 'Edit Asset Status' : 'Create Asset Status'}
      </h3>
      <div className="appGridContainer">
        <div className="gridWrapper">
          {error && Object.keys(fieldErrors).length === 0 && (
            <Alert severity="error" sx={{ mb: 3 }}>
              {error}
            </Alert>
          )}

          <Paper sx={{ p: 3 }}>
            <form onSubmit={handleSubmit}>
              <Typography variant="h5" sx={{ mb: 3 }}>
                Basic Information
              </Typography>
              <Box sx={{ display: 'flex',flexWrap: 'wrap', gap: 8 }}>
              <div className="formField" style={{flex:'0 0 40%'}}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Asset Status Name*
                </Typography>
                <TextField
                  fullWidth
                  name="name"
                  value={formData.name}
                  onChange={handleInputChange}
                  error={!formData.name || Boolean(fieldErrors.name)}
                  helperText={
                    fieldErrors.name || (!formData.name ? 'Name is required' : '')
                  }
                  placeholder="Asset Status"
                />
              </div>

              <div className="formField" style={{flex:'0 0 40%'}}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Description
                </Typography>
                <TextField
                  fullWidth
                  name="description"
                  value={formData.description}
                  onChange={handleInputChange}
                  multiline
                  rows={3}
                  placeholder="Description"
                />
              </div>
              <FormControlLabel
                control={
                  <Switch
                    checked={formData.include_in_utilization}
                    onChange={handleInputChange}
                    name="include_in_utilization"
                    color="primary"
                  />
                }
                label="Include in Utilization"
                sx={{ mt: 2, mb: 3 }}
              />
              </Box>

              {isEdit && showChangeReasonPrompt && (
                <div className="formField">
                  <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                    Reason for change*
                  </Typography>
                  <TextField
                    fullWidth
                    name="changeReason"
                    value={changeReason}
                    onChange={(e) => setChangeReason(e.target.value)}
                    error={!changeReason}
                    helperText={!changeReason ? 'Please provide a reason' : ''}
                    placeholder="Reason for change"
                  />
                </div>
              )}

              <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 2 }}>
                <Button
                  variant="outlined"
                  onClick={handleCancel}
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
                  {submitting ? 'Saving...' : isEdit ? 'Update' : 'Create'}
                </Button>
              </Box>
            </form>
          </Paper>
        </div>
      </div>
    </div>
  );
};

export default AssetStatusForm;
