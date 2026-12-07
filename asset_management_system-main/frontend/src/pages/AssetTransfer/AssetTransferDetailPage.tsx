import {
  Alert,
  Box,
  CircularProgress,
  IconButton,
  Typography,
} from '@mui/material';
import React, { useEffect, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate, useParams } from 'react-router-dom';
import TransferDetail from '../../components/assetTransfer/TransferDetail';
import {
  fetchTransferRequestById,
  selectCurrentTransferRequest,
  selectError,
  selectLoading,
} from '../../store/slices/assetTransferSlice';
import { AppDispatch } from '../../store/store';
import Images from '@/assets/Images';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

// Error response interface
interface ErrorResponse {
  status?: number;
  code?: string;
  message?: string;
}

const AssetTransferDetailPage: React.FC = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch<AppDispatch>();
  const { id } = useParams<{ id: string }>();

  const { backToListing } = useCompletePaginationNavigation(
    navigate,
    '/asset-transfer'
  );

  const transferRequest = useSelector(selectCurrentTransferRequest);
  const loading = useSelector(selectLoading);
  const error = useSelector(selectError);

  // Use a ref to track if we've already fetched this transfer request
  const fetchedRef = useRef<string | null>(null);

  useEffect(() => {
    // Only fetch if id exists and either:
    // 1. We haven't fetched this id before, or
    // 2. The current transfer request doesn't match this id
    if (
      id &&
      (fetchedRef.current !== id ||
        (transferRequest && transferRequest.id !== id))
    ) {
      dispatch(fetchTransferRequestById(id));
      fetchedRef.current = id;
    }
  }, [id, dispatch, transferRequest]);

  return (
    <Box sx={{ padding: 3 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
        {/* Use a button/icon button for back navigation to avoid conflicting Link behaviors */}
        <IconButton
          aria-label="Back"
          onClick={() => backToListing()}
          sx={{ mr: 1 }}
        >
          <img src={Images.BACK} alt="Back" width="22" />
        </IconButton>

        <Typography variant="h4" component="h1" gutterBottom>
          Asset Transfer Details
        </Typography>
      </Box>

      <Box sx={{ bgcolor: 'background.paper', p: 3, borderRadius: 1 }}>
        {loading && !transferRequest ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
            <CircularProgress />
          </Box>
        ) : error ? (
          <Alert severity="error" sx={{ mb: 3 }}>
            {typeof error === 'object' && error !== null
              ? (error as ErrorResponse).message || JSON.stringify(error)
              : error}
          </Alert>
        ) : !id ? (
          <Alert severity="error" sx={{ mb: 3 }}>
            No transfer ID provided
          </Alert>
        ) : (
          <TransferDetail transferId={id} />
        )}
      </Box>
    </Box>
  );
};

export default AssetTransferDetailPage;
