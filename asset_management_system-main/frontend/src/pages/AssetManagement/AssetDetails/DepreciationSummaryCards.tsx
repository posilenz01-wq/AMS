import React from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Grid,
  CircularProgress,
} from '@mui/material';
import {
  useCalculateAssetNBVQuery,
  useGetAssetDepreciationParametersQuery,
} from '@/store/api/depreciationApi';
import { Asset } from '@/store/api/assetApi';
import { formatDate } from '@/utils/formatters';
import { useGetCurrentUserQuery } from '@/store/api/userApi';
interface DepreciationSummaryCardsProps {
  asset: Asset;
}

const DepreciationSummaryCards: React.FC<DepreciationSummaryCardsProps> = ({ asset }) => {
  // API Hooks
  const {
    data: currentNBV,
    isLoading: nbvLoading,
  } = useCalculateAssetNBVQuery({
    assetId: asset.id,
    asOfDate: new Date().toISOString().split('T')[0],
  });

  const findetails=asset.financial_info_detail;
  const {
    data: depreciationParams,
    isLoading: paramsLoading,
  } = useGetAssetDepreciationParametersQuery(asset.id);

  console.log('Depreciation Parameters:', depreciationParams);

const userdata = useGetCurrentUserQuery();
const currencyCode = userdata?.data?.company_details?.profile?.currency_code || 'USD';
const currencyLocale = 'en-' + currencyCode.slice(0, 2) || 'en-US';
  // Format currency
  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat(currencyLocale, {
      style: 'currency',
      currency: currencyCode,
    }).format(amount);
  };

  const isLoading = nbvLoading || paramsLoading;

  return (
    <Box sx={{ mb: 3 }}>
      <Typography variant="h6" sx={{ mb: 2, fontWeight: 600 }}>
        Depreciation Summary
      </Typography>
      <Grid container spacing={3}>
        <Grid item xs={12} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Current NBV
              </Typography>
              <Typography variant="h5" component="div" sx={{ fontWeight: 600 }}>
                {isLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  formatCurrency(currentNBV?.net_book_value || 0)
                )}
              </Typography>
              <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                Net Book Value
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Accumulated Depreciation
              </Typography>
              <Typography variant="h5" component="div" sx={{ fontWeight: 600 }}>
                {isLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  formatCurrency(currentNBV?.accumulated_depreciation || 0)
                )}
              </Typography>
              <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                Total depreciated amount
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Depreciation Rate
              </Typography>
              <Typography variant="h5" component="div" sx={{ fontWeight: 600 }}>
                {isLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  `${findetails?.depreciation_rate || 0}%`
                )}
              </Typography>
              <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                Annual depreciation rate
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Residual Value
              </Typography>
              <Typography variant="h5" component="div" sx={{ fontWeight: 600 }}>
                {isLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  formatCurrency(currentNBV?.residual_value ?? depreciationParams?.residual_value ?? 0)
                )}
              </Typography>
              <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                Expected residual value
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Depreciation Start Date
              </Typography>
              <Typography variant="h5" component="div" sx={{ fontWeight: 600 }}>
                {isLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  formatDate(depreciationParams?.depreciation_start_date)
                )}
              </Typography>
              <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                Date when depreciation begin
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Expected Date
              </Typography>
              <Typography variant="h5" component="div" sx={{ fontWeight: 600 }}>
                {isLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  formatDate(depreciationParams?.expected_end_date)
                )}
              </Typography>
              <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                Expected date of asset disposal
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Depreciation Status
              </Typography>
              <Typography variant="h5" component="div" sx={{ fontWeight: 600 }}>
                {isLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  depreciationParams?.depreciation_status || 'N/A'
                )}
              </Typography>
              <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                Current depreciation status
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Account Depreciation - Opening Balance
              </Typography>
              <Typography variant="h5" component="div" sx={{ fontWeight: 600 }}>
                {isLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  formatCurrency(depreciationParams?.accumulated_depreciation_opening_balance ?? 0)
                )}
              </Typography>
              <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                Opening balance for depreciation accounting
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default DepreciationSummaryCards;