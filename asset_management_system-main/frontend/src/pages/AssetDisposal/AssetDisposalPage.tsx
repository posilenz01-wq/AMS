import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import AssetDisposalForm from '../../components/asset-disposal/AssetDisposalForm';
import { DisposalRequest } from '../../services/assetDisposalService';
import { Box, Container, Paper, Typography } from '@mui/material';
import Images from '@/assets/Images';

interface AssetDisposalPageProps {
  mode?: 'single' | 'bulk';
}

const AssetDisposalPage: React.FC<AssetDisposalPageProps> = ({ mode = 'bulk' }) => {
  const navigate = useNavigate();
  const isSingle = mode === 'single';

  const handleSuccess = (_result: DisposalRequest) => {
    console.log(`${isSingle ? 'Single' : 'Bulk'} disposal request created successfully`, _result);
    navigate('/asset-disposal');
  };

  return (
    <Container maxWidth="lg">
      <Box sx={{ mt: 2, mb: 4 }}>
        <Box
          display="flex"
          flexDirection={{ xs: 'column', sm: 'row' }}
          justifyContent="space-between"
          alignItems={{ xs: 'flex-start', sm: 'center' }}
          gap={2}
          mb={3}
        >
          <Box display="flex" alignItems="center" gap={1.5}>
            <Link
              onClick={() => navigate(-1)}
              className="back"
              style={{
                display: 'flex',
                alignItems: 'center',
                cursor: 'pointer',
              }}
              to={''}
            >
              <img src={Images.BACK} alt="Back" width="22" />
            </Link>
            <Typography variant="h4" component="h1">
              {isSingle ? 'Asset Disposal' : 'Bulk Asset Disposal'}
            </Typography>
          </Box>
        </Box>

        <Paper elevation={2} sx={{ p: { xs: 2, sm: 3 } }}>
          <AssetDisposalForm 
            onSuccess={handleSuccess} 
            maxAssets={isSingle ? 1 : undefined}
          />
        </Paper>
      </Box>
    </Container>
  );
};

export default AssetDisposalPage;
