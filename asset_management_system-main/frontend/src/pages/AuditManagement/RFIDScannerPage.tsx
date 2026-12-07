import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Typography,
  Button,
  Alert,
  CircularProgress,
  Paper,
  Divider,
  Grid,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  IconButton,
  Chip
} from '@mui/material';
import { ArrowBack as ArrowBackIcon, Delete as DeleteIcon } from '@mui/icons-material';
import RFIDScannerIntegration from '../../components/audit/RFIDScannerIntegration';
import { RootState } from '../../store/store';
import { AuditRequest } from '../../types/audit.types';
import {
  addScannedAsset,
  removeScannedAsset,
  clearScannedAssets,
  updateAssetStatus,
  ScannedAsset
} from '../../store/slices/rfidScannerSlice';
import auditService from '../../services/auditService';

const RFIDScannerPage: React.FC = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();
  
  // Get RFID scanner state from Redux
  const {
    isConnected,
    scannedAssets,
    scanMode
  } = useSelector((state: RootState) => state.rfidScanner);
  
  // Local state
  const [selectedAuditId, setSelectedAuditId] = useState<string | null>(null);
  const [pendingAudits, setPendingAudits] = useState<AuditRequest[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [processingAssets, setProcessingAssets] = useState<boolean>(false);
  
  // Fetch pending audits
  useEffect(() => {
    const fetchPendingAudits = async () => {
      setLoading(true);
      setError(null);
      
      try {
        const response = await auditService.getPendingAudits();
        setPendingAudits(response);
      } catch (err) {
        console.error('Error fetching pending audits:', err);
        setError('Failed to fetch pending audits. Please try again.');
      } finally {
        setLoading(false);
      }
    };
    
    fetchPendingAudits();
  }, []);
  
  // Handle back button
  const handleBack = () => {
    navigate('/audit/pending');
  };
  
  // Handle audit selection
  const handleSelectAudit = (auditId: string) => {
    setSelectedAuditId(auditId);
  };
  
  // Handle asset scanned
  const handleAssetScanned = (assetId: string) => {
    dispatch(addScannedAsset(assetId));
  };
  
  // Handle multiple assets scanned
  const handleMultipleAssetsScanned = (assetIds: string[]) => {
    assetIds.forEach(assetId => {
      dispatch(addScannedAsset(assetId));
    });
  };
  
  // Handle remove scanned asset
  const handleRemoveAsset = (assetId: string) => {
    dispatch(removeScannedAsset(assetId));
  };
  
  // Handle clear all scanned assets
  const handleClearAssets = () => {
    dispatch(clearScannedAssets());
  };
  
  // Handle process scanned assets
  const handleProcessAssets = async () => {
    if (!selectedAuditId || scannedAssets.length === 0) return;
    
    setProcessingAssets(true);
    setError(null);
    
    try {
      // Process each asset
      for (const asset of scannedAssets) {
        if (asset.status === 'pending') {
          try {
            await auditService.markAssetPresent(
              selectedAuditId,
              asset.id,
              'Verified via RFID scanner'
            );
            
            // Update asset status in Redux
            dispatch(updateAssetStatus({
              id: asset.id,
              status: 'verified'
            }));
          } catch (err) {
            console.error(`Error processing asset ${asset.id}:`, err);
            
            // Update asset status in Redux
            dispatch(updateAssetStatus({
              id: asset.id,
              status: 'error',
              errorMessage: 'Failed to verify asset'
            }));
          }
        }
      }
      
      // Show success message
      setError(null);
    } catch (err) {
      console.error('Error processing assets:', err);
      setError('Failed to process some assets. Please check the list for details.');
    } finally {
      setProcessingAssets(false);
    }
  };
  
  // Render asset status chip
  const renderStatusChip = (status: ScannedAsset['status']) => {
    switch (status) {
      case 'pending':
        return <Chip size="small" label="Pending" color="warning" />;
      case 'verified':
        return <Chip size="small" label="Verified" color="success" />;
      case 'error':
        return <Chip size="small" label="Error" color="error" />;
      default:
        return null;
    }
  };
  
  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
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
        {/* <Typography variant="h4">RFID Scanner</Typography> */}
      </Box>
      
      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}
      
      <Grid container spacing={3}>
        <Grid xs={12} md={6}>
          <Paper elevation={2} sx={{ p: 3, mb: 3 }}>
            <Typography variant="h6" gutterBottom>
              Select Audit
            </Typography>
            <Divider sx={{ mb: 2 }} />
            
            {pendingAudits.length === 0 ? (
              <Alert severity="info">
                No pending audits available. Please create an audit first.
              </Alert>
            ) : (
              <List>
                {pendingAudits.map((audit) => (
                  <Box
                    key={audit.id}
                    component="li"
                    onClick={() => handleSelectAudit(audit.id)}
                    sx={{
                      borderRadius: 1,
                      mb: 1,
                      backgroundColor: selectedAuditId === audit.id ? 'rgba(25, 118, 210, 0.08)' : 'transparent',
                      cursor: 'pointer',
                      padding: '8px 16px',
                    }}
                  >
                    <ListItemText
                      primary={audit.name}
                      secondary={`Status: ${audit.status} | Due: ${new Date(audit.end_date).toLocaleDateString('en-US')}`}
                    />
                  </Box>
                ))}
              </List>
            )}
          </Paper>
          
          <RFIDScannerIntegration
            onAssetScanned={handleAssetScanned}
            onMultipleAssetsScanned={handleMultipleAssetsScanned}
            isConnected={isConnected}
            scanMode={scanMode}
            disabled={!selectedAuditId}
          />
        </Grid>
        
        <Grid xs={12} md={6}>
          <Paper elevation={2} sx={{ p: 3, mb: 3 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
              <Typography variant="h6">
                Scanned Assets ({scannedAssets.length})
              </Typography>
              <Box>
                <Button
                  variant="outlined"
                  color="error"
                  size="small"
                  onClick={handleClearAssets}
                  disabled={scannedAssets.length === 0 || processingAssets}
                  sx={{ mr: 1 }}
                >
                  Clear All
                </Button>
                <Button
                  variant="contained"
                  color="primary"
                  onClick={handleProcessAssets}
                  disabled={!selectedAuditId || scannedAssets.length === 0 || processingAssets}
                >
                  {processingAssets ? (
                    <>
                      <CircularProgress size={20} sx={{ mr: 1 }} />
                      Processing...
                    </>
                  ) : (
                    'Process Assets'
                  )}
                </Button>
              </Box>
            </Box>
            <Divider sx={{ mb: 2 }} />
            
            {scannedAssets.length === 0 ? (
              <Alert severity="info">
                No assets scanned yet. Use the RFID scanner to scan assets.
              </Alert>
            ) : (
              <List sx={{ maxHeight: 400, overflow: 'auto' }}>
                {scannedAssets.map((asset) => (
                  <ListItem
                    key={asset.id}
                    sx={{
                      borderRadius: 1,
                      mb: 1,
                      backgroundColor: 
                        asset.status === 'verified' 
                          ? 'rgba(76, 175, 80, 0.08)' 
                          : asset.status === 'error'
                            ? 'rgba(244, 67, 54, 0.08)'
                            : 'transparent',
                    }}
                  >
                    <ListItemText
                      primary={
                        <Box sx={{ display: 'flex', alignItems: 'center' }}>
                          <Typography variant="body1" sx={{ mr: 1 }}>
                            {asset.id}
                          </Typography>
                          {renderStatusChip(asset.status)}
                        </Box>
                      }
                      secondary={
                        asset.errorMessage || 
                        `Scanned: ${new Date(asset.timestamp).toLocaleTimeString()}`
                      }
                    />
                    <ListItemSecondaryAction>
                      <IconButton
                        edge="end"
                        aria-label="delete"
                        onClick={() => handleRemoveAsset(asset.id)}
                        disabled={processingAssets}
                      >
                        <DeleteIcon />
                      </IconButton>
                    </ListItemSecondaryAction>
                  </ListItem>
                ))}
              </List>
            )}
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
};

export default RFIDScannerPage;