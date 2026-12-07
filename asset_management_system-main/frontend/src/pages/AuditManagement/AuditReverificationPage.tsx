import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Button,
  Alert,
  CircularProgress,
  Paper,
  Divider,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
} from '@mui/material';
import { ArrowBack as ArrowBackIcon } from '@mui/icons-material';
import { format, parseISO } from 'date-fns';
import ReverificationActions from '../../components/audit/AuditReverification/ReverificationActions';
import { AuditRequest, AuditAsset } from '../../types/audit.types';
import auditService from '../../services/auditService';
import { useAutoPaginationNavigation } from '../../utils/autoPaginationNavigation';

const AuditReverificationPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { backToListing } = useAutoPaginationNavigation(navigate, '/audit/reverifier');

  const [auditRequest, setAuditRequest] = useState<AuditRequest | null>(null);
  const [auditAssets, setAuditAssets] = useState<AuditAsset[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [assetsLoading, setAssetsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [assetsError, setAssetsError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  useEffect(() => {
    fetchAuditRequest();
    fetchAuditAssets();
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

  const fetchAuditAssets = async () => {
    if (!id) return;

    setAssetsLoading(true);
    setAssetsError(null);

    try {
      const response = await auditService.getAuditAssets(id, {});
      setAuditAssets(response.results);
    } catch (err) {
      console.error('Error fetching audit assets:', err);
      setAssetsError('Failed to fetch audit assets. Please try again.');
    } finally {
      setAssetsLoading(false);
    }
  };

  const handleApprove = async () => {
    if (!id) return;

    setSubmitError(null);

    try {
      await auditService.approveAudit(id);
      navigate('/audit/requests');
    } catch (err) {
      console.error('Error approving audit:', err);
      setSubmitError('Failed to approve audit. Please try again.');
    }
  };

  const handleDecline = async (revisedEndDate: string, comments: string) => {
    if (!id) return;

    setSubmitError(null);

    try {
      await auditService.declineAudit(id, revisedEndDate, comments);
      backToListing();
    } catch (err) {
      console.error('Error declining audit:', err);
      setSubmitError('Failed to decline audit. Please try again.');
    }
  };

  const handleBack = () => {
    backToListing();
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
        <Box sx={{ display: 'flex', justifyContent: 'center' }}>
          <Button
            variant="outlined"
            startIcon={<ArrowBackIcon />}
            onClick={handleBack}
          >
            Back to Audit Requests
          </Button>
        </Box>
      </Box>
    );
  }

  if (!auditRequest) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="warning" sx={{ mb: 3 }}>
          Audit request not found
        </Alert>
        <Box sx={{ display: 'flex', justifyContent: 'center' }}>
          <Button
            variant="outlined"
            startIcon={<ArrowBackIcon />}
            onClick={handleBack}
          >
            Back to Audit Requests
          </Button>
        </Box>
      </Box>
    );
  }

  // Check if the audit is in the correct status for re-verification
  if (auditRequest.status !== 'pending_reverifier') {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="warning" sx={{ mb: 3 }}>
          This audit is not currently pending re-verification
        </Alert>
        <Box sx={{ display: 'flex', justifyContent: 'center' }}>
          <Button
            variant="outlined"
            startIcon={<ArrowBackIcon />}
            onClick={handleBack}
          >
            Back to Audit Requests
          </Button>
        </Box>
      </Box>
    );
  }

  return (
    <Box sx={{ p: 3 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
        <Button
          variant="outlined"
          startIcon={<ArrowBackIcon />}
          onClick={handleBack}
          sx={{ mr: 2 }}
        >
          Back
        </Button>
        <Typography variant="h4">Re-verify Audit</Typography>
      </Box>

      {submitError && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {submitError}
        </Alert>
      )}

      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" gutterBottom>
          Audit Details
        </Typography>
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: 'repeat(12, 1fr)',
            gap: 2,
          }}
        >
          <Box sx={{ gridColumn: 'span 4' }}>
            <Typography variant="subtitle2" color="text.secondary">
              Audit Name
            </Typography>
            <Typography variant="body1">{auditRequest.name}</Typography>
          </Box>
          {/* <Box sx={{ gridColumn: 'span 4' }}>
            <Typography variant="subtitle2" color="text.secondary">
              Audit Code
            </Typography>
            <Typography variant="body1">
              {auditRequest.code}
            </Typography>
          </Box> */}
          <Box sx={{ gridColumn: 'span 4' }}>
            <Typography variant="subtitle2" color="text.secondary">
              Audit Type
            </Typography>
            <Typography variant="body1">
              {auditRequest.audit_type === 'self'
                ? 'Self Audit'
                : 'Aided Audit'}
            </Typography>
          </Box>
        </Box>
      </Paper>

      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" gutterBottom>
          Audit Assets
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
          Review the assets that have been verified in this audit.
        </Typography>

        {assetsLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
            <CircularProgress />
          </Box>
        ) : assetsError ? (
          <Alert severity="error" sx={{ mb: 3 }}>
            {assetsError}
          </Alert>
        ) : (
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Asset Tag</TableCell>
                  <TableCell>Asset Name</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Verification Date</TableCell>
                  <TableCell>Verified By</TableCell>
                  <TableCell>Remarks</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {auditAssets.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={6} align="center">
                      No assets found for this audit
                    </TableCell>
                  </TableRow>
                ) : (
                  auditAssets.map((asset) => (
                    <TableRow key={asset.id}>
                      <TableCell>{asset.asset}</TableCell>
                      <TableCell>{asset.asset_name}</TableCell>
                      <TableCell>
                        <Chip
                          label={asset.status_display}
                          color={
                            asset.status === 'present'
                              ? 'success'
                              : asset.status === 'not_present'
                                ? 'error'
                                : asset.status === 'invalid'
                                  ? 'warning'
                                  : asset.status === 'extra'
                                    ? 'secondary'
                                    : 'default'
                          }
                          size="small"
                        />
                      </TableCell>
                      <TableCell>
                        {asset.verified_at
                          ? format(
                              parseISO(asset.verified_at),
                              'MMM dd, yyyy HH:mm'
                            )
                          : '-'}
                      </TableCell>
                      <TableCell>{asset.verified_by_name || '-'}</TableCell>
                      <TableCell>{asset.remarks || '-'}</TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>

      <Divider sx={{ my: 3 }} />

      <Typography variant="h6" gutterBottom>
        Reverification Decision
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Please review the audit results and either approve them or decline them
        with a revised end date.
      </Typography>

      <ReverificationActions
        onApprove={handleApprove}
        onDecline={handleDecline}
        onCancel={handleBack}
        enableAction={auditAssets.length === 0}
      />
    </Box>
  );
};

export default AuditReverificationPage;
