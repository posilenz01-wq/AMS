import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import {
  Box,
  Button,
  Alert,
  CircularProgress,
  Dialog,
  DialogContent,
  Link
} from '@mui/material';
import AuditAssetList from '../../components/audit/AuditAssetList';
import RFIDScannerIntegration from '../../components/audit/RFIDScannerIntegration';
import { AuditRequest } from '../../types/audit.types';
import auditService from '../../services/auditService';
import { useAuth } from '../../hooks/useAuth';
import Images from '../../assets/Images';
import { useCompletePaginationNavigation } from '../../utils/autoPaginationNavigation';

interface AuditAssetsPageProps {
  filter?: 'all' | 'verified' | 'unverified';
}

const AuditAssetsPage: React.FC<AuditAssetsPageProps> = ({ filter = 'all' }) => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAuth();
  
  // Auto pagination navigation for returning to pending audits with preserved state
  const { backToListing } = useCompletePaginationNavigation(navigate, '/audit/pending');
  
  const [auditRequest, setAuditRequest] = useState<AuditRequest | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [rfidScannerDialogOpen, setRfidScannerDialogOpen] = useState<boolean>(false);
  const [refreshAssets, setRefreshAssets] = useState<boolean>(false);

  // Determine the current filter from the URL
  useEffect(() => {
    if (location.pathname.includes('/verified')) {
      filter = 'verified';
    } else if (location.pathname.includes('/unverified')) {
      filter = 'unverified';
    } else {
      filter = 'all';
    }
  }, [location.pathname]);

  // Fetch audit request details
  useEffect(() => {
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
    
    fetchAuditRequest();
  }, [id]);

  // Reset refresh flag after it's been used
  useEffect(() => {
    if (refreshAssets) {
      setRefreshAssets(false);
    }
  }, [refreshAssets]);

  const handleBack = () => {
    // If the user came here from Audit Request Details, always return back there.
    const state = location.state as
      | { fromAuditRequestDetail?: boolean; returnToAuditRequestId?: string }
      | undefined;

    if (state?.fromAuditRequestDetail && state.returnToAuditRequestId) {
      navigate(`/audit/requests/${state.returnToAuditRequestId}`);
      return;
    }

    backToListing();
  };

  const handleMarkPresent = async (auditAssetId: string, remarks?: string) => {
    if (!id) return;
    
    try {
      // Directly mark the audit asset as present using the audit asset ID
      await auditService.markAuditAssetPresent(auditAssetId, remarks || 'Marked as present');
      setRefreshAssets(true);
    } catch (err) {
      console.error('Error marking asset as present:', err);
      setError('Failed to mark asset as present. Please try again.');
    }
  };

  const handleMarkNotPresent = async (auditAssetId: string, remarks?: string) => {
    if (!id) return;
    
    try {
      // Directly mark the audit asset as not present using the audit asset ID
      await auditService.markAuditAssetNotPresent(auditAssetId, remarks || 'Marked as not present');
      setRefreshAssets(true);
    } catch (err) {
      console.error('Error marking asset as not present:', err);
      setError('Failed to mark asset as not present. Please try again.');
    }
  };

  const handleOpenRfidScanner = () => {
    setRfidScannerDialogOpen(true);
  };

  const handleCloseRfidScanner = () => {
    setRfidScannerDialogOpen(false);
  };

  const handleAssetScanned = async (assetId: string) => {
    if (!id) return;
    
    try {
      // For RFID scanning, we need to find the audit asset first, then mark it as present
      // This is different from the direct button clicks which already have the audit asset ID
      const assets = await auditService.getAuditAssets(id, { asset: assetId });
      if (assets.results.length === 0) {
        throw new Error(`Asset ${assetId} not found in audit ${id}`);
      }
      const auditAssetId = assets.results[0].id;
      await auditService.markAuditAssetPresent(auditAssetId, 'Verified via RFID scanner');
      setRefreshAssets(true);
    } catch (err) {
      console.error('Error processing scanned asset:', err);
      setError('Failed to process scanned asset. Please try again.');
    }
  };

  const handleMultipleAssetsScanned = async (assetIds: string[]) => {
    if (!id || assetIds.length === 0) return;
    
    try {
      // Use the optimized batch processing method to avoid N+1 pattern
      const result = await auditService.batchProcessScannedAssets(id, assetIds);
      
      // Handle results
      if (result.processed > 0) {
        setRefreshAssets(true);
        setRfidScannerDialogOpen(false);
        
        // Show success message with details
        if (result.errors.length > 0) {
          setError(`Processed ${result.processed} assets successfully, but ${result.errors.length} failed: ${result.errors.join(', ')}`);
        }
      } else {
        // All failed
        setError(`Failed to process any assets: ${result.errors.join(', ')}`);
      }
    } catch (err) {
      console.error('Error processing scanned assets:', err);
      setError('Failed to process scanned assets. Please try again.');
    }
  };

  const getPageTitle = () => {
    if (!auditRequest) return 'Audit Assets';
    
    let filterText = '';
    switch (filter) {
      case 'verified':
        filterText = 'Verified Assets';
        break;
      case 'unverified':
        filterText = 'Unverified Assets';
        break;
      default:
        filterText = 'All Assets';
    }
    
    return `${auditRequest.name} - ${filterText}`;
  };

  if (loading && !auditRequest) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error && !auditRequest) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
        <Box sx={{ display: 'flex', justifyContent: 'center' }}>
          <Button
            variant="outlined"
            onClick={handleBack}
          >
            Back to Pending Audits
          </Button>
        </Box>
      </Box>
    );
  }

  return (
    <Box sx={{ p: 3 }}>
      <h3 className="pageTitle">
        <Link onClick={handleBack} href="#" className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        {getPageTitle()}
      </h3>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {id && (
        <AuditAssetList
          auditRequestId={id}
          visibleFields={auditRequest?.visible_fields || []}
          filter={filter}
          onMarkPresent={handleMarkPresent}
          onMarkNotPresent={handleMarkNotPresent}
          auditType={auditRequest?.audit_type}
          assignedAuditor={auditRequest?.assigned_auditor_id}
          currentUserId={user?.sub}
          key={refreshAssets ? 'refresh' : 'normal'} // Force re-render when refreshAssets changes
        />
      )}

      {/* RFID Scanner Dialog */}
      <Dialog
        open={rfidScannerDialogOpen}
        onClose={handleCloseRfidScanner}
        maxWidth="md"
        fullWidth
      >
        <DialogContent>
          <RFIDScannerIntegration
            onAssetScanned={handleAssetScanned}
            onMultipleAssetsScanned={handleMultipleAssetsScanned}
            scanMode="batch"
          />
        </DialogContent>
      </Dialog>
    </Box>
  );
};

export default AuditAssetsPage;