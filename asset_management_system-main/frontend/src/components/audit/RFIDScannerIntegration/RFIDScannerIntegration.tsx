import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Button,
  TextField,
  CircularProgress,
  Alert,
  Paper,
  Switch,
  FormControlLabel,
  Divider,
  List,
  ListItem,
  ListItemText,
  IconButton,
  Tooltip
} from '@mui/material';
import {
  QrCode as QrCodeIcon,
  Wifi as WifiIcon,
  WifiOff as WifiOffIcon,
  Refresh as RefreshIcon,
  Check as CheckIcon,
  Close as CloseIcon
} from '@mui/icons-material';

interface RFIDScannerIntegrationProps {
  onAssetScanned: (assetId: string) => void;
  onMultipleAssetsScanned?: (assetIds: string[]) => void;
  isConnected?: boolean;
  scanMode?: 'single' | 'batch';
  disabled?: boolean;
}

const RFIDScannerIntegration: React.FC<RFIDScannerIntegrationProps> = ({
  onAssetScanned,
  onMultipleAssetsScanned,
  isConnected: externalIsConnected,
  scanMode = 'single',
  disabled = false
}) => {
  // State for scanner connection
  const [isConnected, setIsConnected] = useState<boolean>(externalIsConnected || false);
  const [isConnecting, setIsConnecting] = useState<boolean>(false);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  
  // State for manual entry
  const [manualAssetId, setManualAssetId] = useState<string>('');
  const [manualEntryMode, setManualEntryMode] = useState<boolean>(false);
  
  // State for batch scanning
  const [batchMode, setBatchMode] = useState<boolean>(scanMode === 'batch');
  const [scannedAssets, setScannedAssets] = useState<string[]>([]);
  const [isScanning, setIsScanning] = useState<boolean>(false);

  // Effect to handle external connection state changes
  useEffect(() => {
    if (externalIsConnected !== undefined) {
      setIsConnected(externalIsConnected);
    }
  }, [externalIsConnected]);

  // Mock function to simulate connecting to an RFID scanner
  const connectToScanner = async () => {
    if (disabled) return;
    
    setIsConnecting(true);
    setConnectionError(null);
    
    try {
      // Simulate API call to connect to scanner
      await new Promise(resolve => setTimeout(resolve, 1500));
      
      // Randomly succeed or fail for demo purposes
      const success = Math.random() > 0.3;
      
      if (success) {
        setIsConnected(true);
        // Start listening for scans if connected successfully
        startListeningForScans();
      } else {
        throw new Error('Could not connect to RFID scanner. Please check if the device is powered on and in range.');
      }
    } catch (error) {
      setConnectionError(error instanceof Error ? error.message : 'Unknown error connecting to scanner');
      setIsConnected(false);
    } finally {
      setIsConnecting(false);
    }
  };

  // Mock function to simulate disconnecting from an RFID scanner
  const disconnectFromScanner = () => {
    if (disabled) return;
    
    setIsConnected(false);
    setConnectionError(null);
    stopListeningForScans();
  };

  // Mock function to simulate starting to listen for RFID scans
  const startListeningForScans = () => {
    if (disabled || !isConnected) return;
    
    // In a real implementation, this would set up event listeners for the RFID scanner
    // For demo purposes, we'll simulate random scans
    if (batchMode) {
      setIsScanning(true);
      simulateBatchScan();
    }
  };

  // Mock function to simulate stopping listening for RFID scans
  const stopListeningForScans = () => {
    setIsScanning(false);
    // In a real implementation, this would remove event listeners
  };

  // Mock function to simulate a batch scan
  const simulateBatchScan = () => {
    if (!isConnected || !batchMode || disabled) return;
    
    // Simulate scanning multiple assets over time
    const interval = setInterval(() => {
      const assetId = `RFID-${Math.floor(Math.random() * 10000)}`;
      
      setScannedAssets(prev => {
        const newAssets = [...prev, assetId];
        return newAssets;
      });
    }, 2000);
    
    // Stop after a certain time
    setTimeout(() => {
      clearInterval(interval);
      setIsScanning(false);
    }, 10000);
    
    return () => clearInterval(interval);
  };

  // Handle manual asset ID entry
  const handleManualSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!manualAssetId.trim() || disabled) return;
    
    if (batchMode) {
      setScannedAssets(prev => [...prev, manualAssetId]);
    } else {
      onAssetScanned(manualAssetId);
    }
    
    setManualAssetId('');
  };

  // Handle submitting batch of scanned assets
  const handleSubmitBatch = () => {
    if (scannedAssets.length === 0 || disabled) return;
    
    if (onMultipleAssetsScanned) {
      onMultipleAssetsScanned(scannedAssets);
    } else {
      // If no batch handler provided, call single handler for each asset
      scannedAssets.forEach(assetId => onAssetScanned(assetId));
    }
    
    setScannedAssets([]);
  };

  // Handle removing an asset from the batch
  const handleRemoveAsset = (assetId: string) => {
    setScannedAssets(prev => prev.filter(id => id !== assetId));
  };

  // Toggle between single and batch mode
  const handleToggleBatchMode = (event: React.ChangeEvent<HTMLInputElement>) => {
    const newBatchMode = event.target.checked;
    setBatchMode(newBatchMode);
    setScannedAssets([]);
    
    if (newBatchMode && isConnected) {
      startListeningForScans();
    } else {
      stopListeningForScans();
    }
  };

  return (
    <Paper elevation={2} sx={{ p: 3, mb: 3, opacity: disabled ? 0.7 : 1 }}>
      <Typography variant="h6" gutterBottom>
        RFID Scanner Integration
      </Typography>
      
      <Divider sx={{ mb: 2 }} />
      
      {/* Scanner Connection Status */}
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
        <Typography variant="body1" sx={{ mr: 2 }}>
          Scanner Status:
        </Typography>
        {isConnected ? (
          <>
            <WifiIcon color="success" sx={{ mr: 1 }} />
            <Typography color="success.main">Connected</Typography>
          </>
        ) : (
          <>
            <WifiOffIcon color="error" sx={{ mr: 1 }} />
            <Typography color="error.main">Disconnected</Typography>
          </>
        )}
      </Box>
      
      {/* Connection Controls */}
      <Box sx={{ mb: 3 }}>
        {isConnected ? (
          <Button 
            variant="outlined" 
            color="error" 
            onClick={disconnectFromScanner}
            disabled={disabled}
            startIcon={<CloseIcon />}
          >
            Disconnect Scanner
          </Button>
        ) : (
          <Button 
            variant="contained" 
            color="primary" 
            onClick={connectToScanner}
            disabled={isConnecting || disabled}
            startIcon={isConnecting ? <CircularProgress size={20} /> : <WifiIcon />}
          >
            {isConnecting ? 'Connecting...' : 'Connect Scanner'}
          </Button>
        )}
      </Box>
      
      {/* Connection Error */}
      {connectionError && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {connectionError}
        </Alert>
      )}
      
      {/* Mode Selection */}
      <Box sx={{ mb: 3 }}>
        <FormControlLabel
          control={
            <Switch 
              checked={batchMode} 
              onChange={handleToggleBatchMode}
              disabled={disabled}
            />
          }
          label="Batch Scanning Mode"
        />
        
        <Tooltip title="In batch mode, multiple assets can be scanned before submitting">
          <IconButton size="small">
            <RefreshIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      </Box>
      
      {/* Manual Entry Option */}
      <Box sx={{ mb: 3 }}>
        <FormControlLabel
          control={
            <Switch 
              checked={manualEntryMode} 
              onChange={(e) => setManualEntryMode(e.target.checked)}
              disabled={disabled}
            />
          }
          label="Manual Asset ID Entry"
        />
      </Box>
      
      {/* Manual Entry Form */}
      {manualEntryMode && (
        <Box component="form" onSubmit={handleManualSubmit} sx={{ mb: 3 }}>
          <TextField
            label="Asset ID"
            variant="outlined"
            fullWidth
            value={manualAssetId}
            onChange={(e) => setManualAssetId(e.target.value)}
            disabled={disabled}
            sx={{ mb: 2 }}
          />
          <Button 
            type="submit" 
            variant="contained" 
            color="primary"
            disabled={!manualAssetId.trim() || disabled}
            startIcon={<QrCodeIcon />}
          >
            Add Asset ID
          </Button>
        </Box>
      )}
      
      {/* Batch Scanning UI */}
      {batchMode && (
        <>
          <Box sx={{ mb: 2 }}>
            <Typography variant="subtitle1">
              Scanned Assets: {scannedAssets.length}
            </Typography>
            {isScanning && (
              <Box sx={{ display: 'flex', alignItems: 'center', mt: 1 }}>
                <CircularProgress size={20} sx={{ mr: 1 }} />
                <Typography variant="body2" color="text.secondary">
                  Scanning in progress...
                </Typography>
              </Box>
            )}
          </Box>
          
          {scannedAssets.length > 0 && (
            <>
              <List dense sx={{ maxHeight: 200, overflow: 'auto', mb: 2, border: '1px solid #eee' }}>
                {scannedAssets.map((assetId, index) => (
                  <ListItem
                    key={`${assetId}-${index}`}
                    secondaryAction={
                      <IconButton 
                        edge="end" 
                        aria-label="remove" 
                        onClick={() => handleRemoveAsset(assetId)}
                        disabled={disabled}
                      >
                        <CloseIcon />
                      </IconButton>
                    }
                  >
                    <ListItemText primary={assetId} />
                  </ListItem>
                ))}
              </List>
              
              <Button 
                variant="contained" 
                color="primary" 
                onClick={handleSubmitBatch}
                disabled={scannedAssets.length === 0 || disabled}
                startIcon={<CheckIcon />}
              >
                Submit {scannedAssets.length} Assets
              </Button>
            </>
          )}
        </>
      )}
      
      {/* Scanning Controls */}
      {isConnected && batchMode && !isScanning && (
        <Button 
          variant="outlined" 
          color="primary" 
          onClick={simulateBatchScan}
          disabled={disabled}
          sx={{ mt: 2 }}
          startIcon={<RefreshIcon />}
        >
          Start Scanning
        </Button>
      )}
    </Paper>
  );
};

export default RFIDScannerIntegration;