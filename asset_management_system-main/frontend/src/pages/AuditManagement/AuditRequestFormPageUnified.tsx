import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Box,
  Typography,
  Alert,
  CircularProgress,
} from '@mui/material';
import AuditRequestFormUnified from '../../components/audit/AuditRequestFormUnified';
import {
  AuditRequest,
  AuditRequestFormData,
} from '../../types/audit.types';
import auditService from '../../services/auditService';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { parseApiError } from '@/utils/apiFieldErrors';

const AuditRequestFormPageUnified: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const isEditMode = !!id;
  
  // Auto pagination navigation for back functionality
  const { backToListing, toListing } = useCompletePaginationNavigation(navigate, '/audit/requests');

  const [auditRequest, setAuditRequest] = useState<AuditRequest | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    if (isEditMode) {
      fetchAuditRequest();
    }
  }, [id]);

  const fetchAuditRequest = async () => {
    if (!id) return;

    setLoading(true);
    setError(null);
    try {
      const response = await auditService.getAuditRequestById(id);
      setAuditRequest(response);
    } catch (err) {
      console.error('Error fetching audit request:', err);
      setError('Failed to fetch audit request. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (data: AuditRequestFormData) => {
    setSubmitting(true);
    setSubmitError(null);
    setFieldErrors({});

    try {
      if (isEditMode && id) {
        await auditService.updateAuditRequest(id, data);
      } else {
        await auditService.createAuditRequest(data);
      }

      // Navigate back to the audit requests list with preserved state
      toListing();
    } catch (err: unknown) {
      console.error('Error submitting audit request:', err);
      const { fieldErrors: apiFieldErrors, message } = parseApiError(err);
      if (Object.keys(apiFieldErrors).length > 0) {
        setFieldErrors(apiFieldErrors);
      } else {
        setSubmitError(message || 'Failed to submit audit request. Please try again.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = () => {
    backToListing();
  };

  if (isEditMode && loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (isEditMode && error) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
        <Box sx={{ display: 'flex', justifyContent: 'center' }}>
          <Typography variant="body1">
            Unable to load the audit request. Please try again later.
          </Typography>
        </Box>
      </Box>
    );
  }

  return (
    <>
      {submitError && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {submitError}
        </Alert>
      )}
      
      <AuditRequestFormUnified
        initialData={auditRequest || undefined}
        onSubmit={handleSubmit}
        onCancel={handleCancel}
        loading={submitting}
        fieldErrors={fieldErrors}
      />
    </>
  );
};

export default AuditRequestFormPageUnified;