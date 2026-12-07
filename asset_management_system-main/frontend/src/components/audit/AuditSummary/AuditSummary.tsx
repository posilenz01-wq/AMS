import React, { useEffect, useState } from 'react';
import {
  Box,
  Typography,
  CircularProgress,
  Alert,
  Button,
  Chip
} from '@mui/material';
import auditService from '../../../services/auditService';
import { AuditSummaryData } from '../../../types/audit.types';
import { formatDate as formatDateUtil } from '@/utils/formatters';

interface AuditSummaryProps {
  auditRequestId: string;
}

const AuditSummary: React.FC<AuditSummaryProps> = ({ auditRequestId }) => {
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [summaryData, setSummaryData] = useState<AuditSummaryData | null>(null);

  const fetchAuditSummary = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const apiData = await auditService.getAuditSummary(auditRequestId);
      
      if (!apiData) {
        throw new Error('No data returned from API');
      }
      
      const transformedData: AuditSummaryData = {
        auditRequestId: apiData.id || auditRequestId,
        status: apiData.status || 'COMPLETED',
        totalAssets: apiData.total_assets || 0,
        verifiedCount: apiData.verified_assets || 0,
        missingCount: apiData.status_counts?.not_present || 0,
        // When we implement the extra assets related metrics then enable this
        // extraCount: apiData.extra_assets_count || 0,
        discrepancyCount: apiData.status_counts?.invalid || 0,
        completionDate: null,
        durationDays: 0,
        auditorName: apiData.assigned_auditor || 'Not Assigned',
        reverifierName: apiData.re_verifier || 'Not Assigned',
        verificationPercentage: apiData.verification_percentage || 0,
        latestStatusChange: apiData.latest_status_change ? {
          status: apiData.latest_status_change.status || '',
          changedAt: apiData.latest_status_change.changed_at || '',
          changedBy: apiData.latest_status_change.changed_by || '',
          comments: apiData.latest_status_change.comments || ''
        } : null,
        issues: []
      };
              
      setSummaryData(transformedData);
    } catch (err: unknown) {
      console.error('Error fetching audit summary:', err);
      setError('Failed to load audit summary data. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAuditSummary();
  }, [auditRequestId]);

  const formatDateTime = (dateString: string) => formatDateUtil(dateString, 'MMM dd, yyyy HH:mm', dateString);

  const getStatusBadge = (status: string) => {
    switch (status.toLowerCase()) {
      case 'completed':
        return <Chip label="Completed" color="success" size="small" />;
      case 'pending_reverifier':
      case 'pending_with_reverifier':
        return <Chip label="Pending Re-verification" color="secondary" size="small" />;
      case 'in_progress':
        return <Chip label="In Progress" color="info" size="small" />;
      case 'pending':
        return <Chip label="Pending" color="warning" size="small" />;
      case 'expired':
        return <Chip label="Expired" color="error" size="small" />;
      default:
        return <Chip label={status} color="default" size="small" />;
    }
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ mt: 2 }}>
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
        <Button
          variant="outlined"
          onClick={() => {
            fetchAuditSummary();
          }}
        >
          Retry
        </Button>
      </Box>
    );
  }

  if (!summaryData) {
    return null;
  }

  return (
    <div className="appGridContainer" style={{ marginTop: '24px' }}>
      <div className="gridWrapper">
        <div style={{ padding: '0px 20px 20px' }}>
          <div className="bordered r10" style={{ minHeight: '100px', padding: '20px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '15px' }}>
              <h4 style={{ margin: 0 }}>Audit Summary</h4>
              {getStatusBadge(summaryData.status)}
            </div>
            
            {/* Status Banner */}
            {summaryData.status.toLowerCase() === 'in_progress' && (
              <div style={{ 
                padding: '12px', 
                backgroundColor: '#e3f2fd', 
                borderRadius: '4px',
                border: '1px solid #2196f3',
                marginBottom: '20px'
              }}>
                <Typography variant="body2" style={{ color: '#1976d2' }}>
                  This audit is in progress. {summaryData.verifiedCount} out of {summaryData.totalAssets} assets have been verified. 
                  The verification percentage is {summaryData.verificationPercentage}%.
                </Typography>
              </div>
            )}

            {/* Overall Statistics */}
            <section className="border_bottom" style={{ paddingBottom: '20px', marginBottom: '20px' }}>
              <div className="d_flex">
                <div className="col">
                  <label className="label">Total Assets</label>
                  <h5 className="body1">{summaryData.totalAssets}</h5>
                </div>
                <div className="col">
                  <label className="label">Verification %</label>
                  <h5 className="body1">{summaryData.verificationPercentage}%</h5>
                </div>
                <div className="col">
                  <label className="label">Auditor</label>
                  <h5 className="body1">{summaryData.auditorName}</h5>
                </div>
                <div className="col">
                  <label className="label">Re-verifier</label>
                  <h5 className="body1">{summaryData.reverifierName}</h5>
                </div>
              </div>
            </section>

            {/* Verification Status */}
            <section>
              <div className="d_flex wrap">
                <div className="col_25 mt_10 mb_10">
                  <label className="label">✅ Verified</label>
                  <h5 className="body1">{summaryData.verifiedCount}</h5>
                </div>
                <div className="col_25 mt_10 mb_10">
                  <label className="label">❌ Missing</label>
                  <h5 className="body1">{summaryData.missingCount}</h5>
                </div>
                {/* Below lines can be enabled when we implement the extra assets related metrics
                <div className="col_25 mt_10 mb_10">
                  <label className="label">⚠️ Extra</label>
                  <h5 className="body1">{summaryData.extraCount}</h5>
                </div>
                */}
                <div className="col_25 mt_10 mb_10">
                  <label className="label">🔺 Discrepancy</label>
                  <h5 className="body1">{summaryData.discrepancyCount}</h5>
                </div>
              </div>
            </section>

            {/* Latest Status Change */}
            {summaryData.latestStatusChange && (
              <section className="border_bottom pb_30 pt_30">
                <h5 style={{ marginBottom: '15px' }}>Latest Status Change</h5>
                <div className="d_flex wrap">
                  <div className="col_25 mt_10 mb_10">
                    <label className="label">Status</label>
                    <h5 className="body1">{summaryData.latestStatusChange.status}</h5>
                  </div>
                  <div className="col_25 mt_10 mb_10">
                    <label className="label">Changed By</label>
                    <h5 className="body1">{summaryData.latestStatusChange.changedBy}</h5>
                  </div>
                  <div className="col_25 mt_10 mb_10">
                    <label className="label">Changed At</label>
                    <h5 className="body1">{formatDateTime(summaryData.latestStatusChange.changedAt)}</h5>
                  </div>
                  <div className="col_25 mt_10 mb_10">
                    <label className="label">Comments</label>
                    <h5 className="body1">{summaryData.latestStatusChange.comments}</h5>
                  </div>
                </div>
              </section>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuditSummary;