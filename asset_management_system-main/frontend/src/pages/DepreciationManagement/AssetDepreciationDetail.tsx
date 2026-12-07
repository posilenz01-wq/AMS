import React, { useState, useEffect } from 'react';
import {
  Box,
  Link,
  Card,
  CardContent,
  Typography,
  Alert,
  CircularProgress,
  Autocomplete,
  TextField,
  Divider,
} from '@mui/material';
import {
  Search as SearchIcon,
} from '@mui/icons-material';
import { useNavigate, useParams } from 'react-router-dom';
import Images from '@/assets/Images';
import { useAutoPaginationNavigation } from '@/utils/autoPaginationNavigation';
import { useGetAssetsQuery, useGetAssetByIdQuery } from '@/store/api/assetApi';
import { useGetCurrentUserQuery } from '@/store/api/userApi';
import DepreciationEnhanced from '../AssetManagement/AssetDetails/DepreciationEnhanced';
import CommonLocationTree from '@/components/CommonLocationTree';


const AssetDepreciationDetail: React.FC = () => {
  const navigate = useNavigate();
  const { assetId } = useParams<{ assetId?: string }>();
  const [selectedAsset, setSelectedAsset] = useState<any>(null);
  
  // Auto pagination navigation
  const { backToListing } = useAutoPaginationNavigation(navigate, '/depreciation');

  // Fetch all assets for the autocomplete
  const { data: assetsData, isLoading: assetsLoading } = useGetAssetsQuery({
    limit: 25,
    offset: 0,
  });

  // Fetch specific asset if assetId is in URL
  const { data: assetData, isLoading: assetLoading } = useGetAssetByIdQuery(
    assetId || '',
    { skip: !assetId }
  );

  // Set selected asset when data is loaded
  useEffect(() => {
    if (assetData) {
      setSelectedAsset(assetData);
    } else if (assetId && assetsData?.results) {
      const asset = assetsData.results.find((a: any) => a.id === assetId);
      if (asset) {
        setSelectedAsset(asset);
      }
    }
  }, [assetId, assetsData, assetData]);

  const handleAssetSelect = (asset: any) => {
    setSelectedAsset(asset);
    if (asset) {
      navigate(`/depreciation/asset/${asset.id}`, { replace: true });
    } else {
      navigate('/depreciation');
    }
  };

  const handleBackToDashboard = () => {
    // Use auto pagination navigation to restore saved state
    backToListing();
  };

  const userdata = useGetCurrentUserQuery();
  const currencyCode = userdata?.data?.company_details?.profile?.currency_code || 'USD';
  const currencyLocale = 'en-' + currencyCode.slice(0, 2) || 'en-US';

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat(currencyLocale, {
      style: 'currency',
      currency: currencyCode,
    }).format(amount);
  };

  if (assetLoading) {
    return (
      <div className="appWrapper">
        <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
          <CircularProgress />
        </Box>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={handleBackToDashboard} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Asset Depreciation Details
      </h3>

      {/* Asset Selection */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="h6" sx={{ mb: 2 }}>
            Select Asset
          </Typography>
          <Autocomplete
            options={assetsData?.results || []}
            getOptionLabel={(option) => `${option.asset_tag} - ${option.asset_name}`}
            value={selectedAsset}
            onChange={(event, newValue) => handleAssetSelect(newValue)}
            loading={assetsLoading}
            isOptionEqualToValue={(option, value) => option.id === value?.id}
            renderInput={(params) => (
              <TextField
                {...params}
                label="Search and select an asset"
                placeholder="Type asset tag or name..."
                InputProps={{
                  ...params.InputProps,
                  startAdornment: <SearchIcon sx={{ mr: 1, color: 'text.secondary' }} />,
                  endAdornment: (
                    <>
                      {assetsLoading ? <CircularProgress color="inherit" size={20} /> : null}
                      {params.InputProps.endAdornment}
                    </>
                  ),
                }}
              />
            )}
            renderOption={(props, option) => (
              <Box component="li" {...props} key={option.id}>
                <Box>
                  <Typography variant="body1" sx={{ fontWeight: 500 }}>
                    {option.asset_tag} - {option.asset_name}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Category: {option.asset_category_detail?.name || 'N/A'} | 
                    Status: {option.asset_status_detail?.name || 'N/A'}
                  </Typography>
                </Box>
              </Box>
            )}
            sx={{ width: '100%' }}
          />
        </CardContent>
      </Card>

      {/* Asset Depreciation Details */}
      {selectedAsset ? (
        <Box>
          {/* Asset Information Card */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 2 }}>
                Asset Information
              </Typography>
              <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 2 }}>
                <Box>
                  <Typography variant="body2" color="text.secondary">Asset Tag</Typography>
                  <Typography variant="body1" sx={{ fontWeight: 500 }}>
                    {selectedAsset.asset_tag}
                  </Typography>
                </Box>
                <Box>
                  <Typography variant="body2" color="text.secondary">Asset Name</Typography>
                  <Typography variant="body1" sx={{ fontWeight: 500 }}>
                    {selectedAsset.asset_name}
                  </Typography>
                </Box>
                <Box>
                  <Typography variant="body2" color="text.secondary">Category</Typography>
                  <Typography variant="body1" sx={{ fontWeight: 500 }}>
                    {selectedAsset.asset_category_detail?.name || 'N/A'}
                  </Typography>
                </Box>
                <Box>
                  <Typography variant="body2" color="text.secondary">Purchase Value</Typography>
                  <Typography variant="body1" sx={{ fontWeight: 500 }}>
                    {formatCurrency(parseFloat(selectedAsset.purchase_value || '0'))}
                  </Typography>
                </Box>
                <Box>
                  <Typography variant="body2" color="text.secondary">Current NBV</Typography>
                  <Typography variant="body1" sx={{ fontWeight: 500 }}>
                    {formatCurrency(parseFloat(selectedAsset.current_value || '0'))}
                  </Typography>
                </Box>
                <Box>
                  <Typography variant="body2" color="text.secondary">Location</Typography>
                  <Typography variant="body1" sx={{ fontWeight: 500 }}>
                    {selectedAsset.location_detail ? (
                      selectedAsset.location_detail.location_hierarchy
                    ) : ('-')}
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>

          <Divider sx={{ my: 3 }} />

          {/* Comprehensive Depreciation Component */}
          <DepreciationEnhanced asset={selectedAsset} />
        </Box>
      ) : (
        <Alert severity="info" sx={{ mt: 3 }}>
          Please select an asset to view its depreciation details.
        </Alert>
      )}
    </div>
  );
};

export default AssetDepreciationDetail;