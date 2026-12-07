import { configureStore } from '@reduxjs/toolkit';
import { combineReducers } from 'redux';
import assetTransferReducer from './slices/assetTransferSlice';
import assetDisposalReducer from './slices/assetDisposalSlice';
import authReducer from './slices/authSlice';
import rfidScannerReducer from './slices/rfidScannerSlice';
import transferStatusAutomationReducer from './slices/transferStatusAutomationSlice';

// Define the root reducer
const rootReducer = combineReducers({
  assetTransfer: assetTransferReducer,
  assetDisposal: assetDisposalReducer,
  auth: authReducer,
  rfidScanner: rfidScannerReducer,
  transferStatusAutomation: transferStatusAutomationReducer,
  // Add other reducers here as needed
});

// Create the store
export const store = configureStore({
  reducer: rootReducer,
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        // Ignore these action types
        ignoredActions: [
          'assetTransfer/uploadTransferDocument/pending',
          'assetDisposal/uploadDisposalDocument/pending',
          'transferStatusAutomation/setScanData'
        ],
        // Ignore these field paths in all actions
        ignoredActionPaths: ['meta.arg.file'],
        // Ignore these paths in the state
        ignoredPaths: [],
      },
    }),
});

// Export types
export type RootState = ReturnType<typeof rootReducer>;
export type AppDispatch = typeof store.dispatch;

export default store;