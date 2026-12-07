import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  TextField,
  Paper,
  Typography,
  CircularProgress,
  Alert
} from '@mui/material';
import { useNavigate, useParams } from 'react-router-dom';
import assetConditionService, { AssetConditionInput } from '../../../services/assetConditionService';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

interface AssetConditionFormProps {
  isEdit?: boolean;
}

const AssetConditionForm: React.FC<AssetConditionFormProps> = ({ isEdit = false }) => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  const { backToListing, toListing } = useCompletePaginationNavigation(
    navigate,
    '/asset-conditions'
  );

  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const [formData, setFormData] = useState<AssetConditionInput>({
    name: '',
    description: '',
  });
  const [changeReason, setChangeReason] = useState<string>('');
  const [showChangeReasonPrompt, setShowChangeReasonPrompt] =
    useState<boolean>(false);
  const [initialData, setInitialData] = useState<AssetConditionInput | null>(
    null
  );

  useEffect(() => {
    if (isEdit && id) {
      loadAssetCondition(id);
    }
  }, [isEdit, id]);

  const loadAssetCondition = async (conditionId: string) => {
    try {
      setLoading(true);
      const data = await assetConditionService.getAssetConditionById(conditionId);
      const formattedData: AssetConditionInput = {
        name: data.name,
        description: data.description || '',
      };
      setFormData(formattedData);
      setInitialData(formattedData);
    } catch (err) {
      setError('Failed to load asset condition details');
      console.error('Error loading asset condition:', err);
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
      setError('Asset condition name is required');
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
          formData[key as keyof AssetConditionInput] !==
          initialData[key as keyof AssetConditionInput]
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
        await assetConditionService.updateAssetCondition(id, formData, changeReason);
      } else {
        await assetConditionService.createAssetCondition(formData);
      }

      if (isEdit) {
        backToListing();
      } else {
        toListing();
      }
    } catch (err: any) {
      console.error('Error saving asset condition:', err);
      const { fieldErrors: apiFieldErrors, message } = parseApiError(err);
      if (Object.keys(apiFieldErrors).length > 0) {
        setFieldErrors(apiFieldErrors);
      } else {
        setError(message || err.message || 'Failed to save asset condition');
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = () => {
    backToListing();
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
        {isEdit ? 'Edit Asset Condition' : 'Create Asset Condition'}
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
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              <div className="formField" style={{flex: '0 0 40%'}}>
                <Typography variant="caption" sx={{ mb: 1, fontWeight: 500 }}>
                  Asset Condition Name*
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
                  placeholder="Enter asset condition name"
                />
              </div>

              <div className="formField" style={{flex: '0 0 40%'}}>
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
                  placeholder="Enter asset condition description"
                />
              </div>
              </Box>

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
                    placeholder="Enter reason for change"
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

export default AssetConditionForm;
