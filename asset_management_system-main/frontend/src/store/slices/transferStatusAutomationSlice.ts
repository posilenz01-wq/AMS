import { createAsyncThunk, createSlice, PayloadAction } from '@reduxjs/toolkit';
import transferStatusAutomationService, {
  StatusHistoryItem,
} from '../../services/transferStatusAutomationService';
import { RootState } from '../store';
import { ScanData } from '../../components/status/RFIDScanNotification';
import { getErrorMessage } from '../../utils/errorUtils';

// Types
interface TransferStatusAutomationState {
  statusFlow: Record<string, string[]>;
  statusHistory: StatusHistoryItem[];
  currentScan: ScanData | null;
  showScanNotification: boolean;
  isWebSocketConnected: boolean;
  loading: boolean;
  error: string | null;
}

// Initial state
const initialState: TransferStatusAutomationState = {
  statusFlow: {},
  statusHistory: [],
  currentScan: null,
  showScanNotification: false,
  isWebSocketConnected: false,
  loading: false,
  error: null,
};

// Async thunks
export const fetchTransferStatusFlow = createAsyncThunk(
  'transferStatusAutomation/fetchTransferStatusFlow',
  async (_, { rejectWithValue }) => {
    try {
      const response = await transferStatusAutomationService.getTransferStatusFlow();
      if (response.error) {
        return rejectWithValue(response.error);
      }
      return response.flow;
    } catch (error: any) {
      return rejectWithValue(error.message || 'Failed to fetch status flow');
    }
  }
);

export const updateTransferStatus = createAsyncThunk(
  'transferStatusAutomation/updateTransferStatus',
  async (
    {
      transferId,
      newStatus,
      reason,
    }: { transferId: string; newStatus: string; reason: string },
    { rejectWithValue }
  ) => {
    try {
      const response = await transferStatusAutomationService.updateTransferStatus(
        transferId,
        newStatus,
        reason
      );
      if (!response.success) {
        return rejectWithValue(response.error || 'Failed to update status');
      }
      return response.transfer;
    } catch (error: any) {
      return rejectWithValue(error.message || 'Failed to update status');
    }
  }
);

export const fetchTransferStatusHistory = createAsyncThunk(
  'transferStatusAutomation/fetchTransferStatusHistory',
  async (transferId: string, { rejectWithValue }) => {
    try {
      const response = await transferStatusAutomationService.getTransferStatusHistory(
        transferId
      );
      return response;
    } catch (error) {
      return rejectWithValue(getErrorMessage(error, 'Failed to fetch status history'));
    }
  }
);

// Slice
const transferStatusAutomationSlice = createSlice({
  name: 'transferStatusAutomation',
  initialState,
  reducers: {
    setWebSocketConnected: (state, action: PayloadAction<boolean>) => {
      state.isWebSocketConnected = action.payload;
    },
    setScanData: (state, action: PayloadAction<ScanData>) => {
      state.currentScan = action.payload;
      state.showScanNotification = true;
    },
    clearScanNotification: (state) => {
      state.showScanNotification = false;
    },
    resetTransferStatusAutomation: (state) => {
      state.statusFlow = {};
      state.statusHistory = [];
      state.currentScan = null;
      state.showScanNotification = false;
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // fetchTransferStatusFlow
      .addCase(fetchTransferStatusFlow.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchTransferStatusFlow.fulfilled, (state, action) => {
        state.loading = false;
        state.statusFlow = action.payload;
      })
      .addCase(fetchTransferStatusFlow.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })

      // updateTransferStatus
      .addCase(updateTransferStatus.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(updateTransferStatus.fulfilled, (state) => {
        state.loading = false;
        // We don't update any state here as we'll refetch the data
      })
      .addCase(updateTransferStatus.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      })

      // fetchTransferStatusHistory
      .addCase(fetchTransferStatusHistory.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchTransferStatusHistory.fulfilled, (state, action) => {
        state.loading = false;
        state.statusHistory = action.payload;
      })
      .addCase(fetchTransferStatusHistory.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload as string;
      });
  },
});

// Actions
export const {
  setWebSocketConnected,
  setScanData,
  clearScanNotification,
  resetTransferStatusAutomation,
} = transferStatusAutomationSlice.actions;

// Selectors
export const selectStatusFlow = (state: RootState) =>
  state.transferStatusAutomation.statusFlow;
export const selectStatusHistory = (state: RootState) =>
  state.transferStatusAutomation.statusHistory;
export const selectCurrentScan = (state: RootState) =>
  state.transferStatusAutomation.currentScan;
export const selectShowScanNotification = (state: RootState) =>
  state.transferStatusAutomation.showScanNotification;
export const selectIsWebSocketConnected = (state: RootState) =>
  state.transferStatusAutomation.isWebSocketConnected;
export const selectLoading = (state: RootState) =>
  state.transferStatusAutomation.loading;
export const selectError = (state: RootState) =>
  state.transferStatusAutomation.error;

export default transferStatusAutomationSlice.reducer;