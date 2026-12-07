import { createSlice, PayloadAction } from '@reduxjs/toolkit';

// Define the types for our state
export interface ScannedAsset {
  id: string;
  timestamp: number;
  status: 'pending' | 'verified' | 'error';
  errorMessage?: string;
}

export interface RFIDScannerState {
  isConnected: boolean;
  isScanning: boolean;
  connectionError: string | null;
  scannedAssets: ScannedAsset[];
  scanMode: 'single' | 'batch';
  lastScanTime: number | null;
}

// Define the initial state
const initialState: RFIDScannerState = {
  isConnected: false,
  isScanning: false,
  connectionError: null,
  scannedAssets: [],
  scanMode: 'single',
  lastScanTime: null,
};

// Create the slice
const rfidScannerSlice = createSlice({
  name: 'rfidScanner',
  initialState,
  reducers: {
    // Connection management
    connectScanner: (state) => {
      state.isConnected = true;
      state.connectionError = null;
    },
    disconnectScanner: (state) => {
      state.isConnected = false;
      state.isScanning = false;
    },
    setConnectionError: (state, action: PayloadAction<string>) => {
      state.connectionError = action.payload;
      state.isConnected = false;
    },
    
    // Scanning management
    startScanning: (state) => {
      if (state.isConnected) {
        state.isScanning = true;
      }
    },
    stopScanning: (state) => {
      state.isScanning = false;
    },
    
    // Asset management
    addScannedAsset: (state, action: PayloadAction<string>) => {
      const assetId = action.payload;
      const timestamp = Date.now();
      
      // Check if asset already exists
      const existingAssetIndex = state.scannedAssets.findIndex(
        (asset) => asset.id === assetId
      );
      
      if (existingAssetIndex >= 0) {
        // Update existing asset
        state.scannedAssets[existingAssetIndex] = {
          ...state.scannedAssets[existingAssetIndex],
          timestamp,
          status: 'pending',
        };
      } else {
        // Add new asset
        state.scannedAssets.push({
          id: assetId,
          timestamp,
          status: 'pending',
        });
      }
      
      state.lastScanTime = timestamp;
      
      // If in single mode, stop scanning after one asset
      if (state.scanMode === 'single') {
        state.isScanning = false;
      }
    },
    
    updateAssetStatus: (
      state,
      action: PayloadAction<{ id: string; status: 'verified' | 'error'; errorMessage?: string }>
    ) => {
      const { id, status, errorMessage } = action.payload;
      const assetIndex = state.scannedAssets.findIndex((asset) => asset.id === id);
      
      if (assetIndex >= 0) {
        state.scannedAssets[assetIndex] = {
          ...state.scannedAssets[assetIndex],
          status,
          errorMessage,
        };
      }
    },
    
    removeScannedAsset: (state, action: PayloadAction<string>) => {
      const assetId = action.payload;
      state.scannedAssets = state.scannedAssets.filter((asset) => asset.id !== assetId);
    },
    
    clearScannedAssets: (state) => {
      state.scannedAssets = [];
    },
    
    // Mode management
    setScanMode: (state, action: PayloadAction<'single' | 'batch'>) => {
      state.scanMode = action.payload;
    },
  },
});

// Export actions and reducer
export const {
  connectScanner,
  disconnectScanner,
  setConnectionError,
  startScanning,
  stopScanning,
  addScannedAsset,
  updateAssetStatus,
  removeScannedAsset,
  clearScannedAssets,
  setScanMode,
} = rfidScannerSlice.actions;

export default rfidScannerSlice.reducer;