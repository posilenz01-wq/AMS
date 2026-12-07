import React from 'react';
import { Box, Typography, Container, IconButton } from '@mui/material';
import { useParams, useNavigate } from 'react-router-dom';
import { useDispatch } from 'react-redux';
import {
  fetchDisposalRequestById,
  fetchDisposalDocuments,
} from '../../store/slices/assetDisposalSlice';
import { AppDispatch } from '../../store/store';
import DisposalDetail from '../../components/asset-disposal/DisposalDetail';
import Images from '@/assets/Images';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';

const AssetDisposalDetailPage: React.FC = () => {
  const params = useParams<{ id: string }>();
  const idParam = params?.id ?? '';
  const id = String(idParam); // normalize to string
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();

  const { backToListing } = useCompletePaginationNavigation(
    navigate,
    '/asset-disposal'
  );

  // Pre-fetch the disposal request (and optionally documents) when the component mounts or id changes
  React.useEffect(() => {
    if (id) {
      dispatch(fetchDisposalRequestById(id));
      // If documents are needed initially as well, keep this:
      // dispatch(fetchDisposalDocuments(id));
    }
  }, [dispatch, id]);

  // Handler for document upload success
  const handleUploadSuccess = React.useCallback(() => {
    if (id) {
      dispatch(fetchDisposalRequestById(id));
      dispatch(fetchDisposalDocuments(id));
    }
  }, [dispatch, id]);

  if (!id) {
    return (
      <Container maxWidth="lg">
        <Box sx={{ mt: 4, mb: 4 }}>
          <Typography variant="h4" component="h1" gutterBottom>
            Asset Disposal Details
          </Typography>
          <Typography variant="body1" color="error">
            No disposal request ID provided
          </Typography>
        </Box>
      </Container>
    );
  }

  return (
    <Container maxWidth="lg">
      <Box sx={{ mt: { xs: 2, sm: 3, md: 4, lg: 3 }, mb: { xs: 2, sm: 4 } }}>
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
            Asset Disposal Details
          </Typography>
        </Box>

        <DisposalDetail id={id} onUploadSuccess={handleUploadSuccess} />
      </Box>
    </Container>
  );
};

export default AssetDisposalDetailPage;
