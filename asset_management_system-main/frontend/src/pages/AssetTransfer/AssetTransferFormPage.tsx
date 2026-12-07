import { Box, Divider, Typography } from '@mui/material';
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import UnifiedAssetSelector from '../../components/assetTransfer/UnifiedAssetSelector';
import UnifiedAssetTransferForm from '../../components/assetTransfer/UnifiedAssetTransferForm';
import { AssetSearchResult } from '../../services/assetTransferService';
import { Asset } from '@/store/api/assetApi';
import Images from '@/assets/Images';

const AssetTransferFormPage: React.FC = () => {
  const [selectedAssets, setSelectedAssets] = useState<Asset[]>([]);

  const handleAssetSelect = (assets: Asset[]) => {
    setSelectedAssets(assets);
  };

  // Convert Asset to AssetSearchResult for the UnifiedAssetTransferForm
  const selectedAsset = selectedAssets.length > 0 ? {
    id: selectedAssets[0].id,
    code: selectedAssets[0].asset_tag || selectedAssets[0].serial_number || '',
    name: selectedAssets[0].asset_name || '',
    category: selectedAssets[0].asset_category_detail?.name || '',
    location: selectedAssets[0].location_detail?.name || '',
    department: selectedAssets[0].department_detail?.name || '',
    custodian: selectedAssets[0].assigned_to_detail?.name || '',
    purchase_value: selectedAssets[0].purchase_value || '',
    serial_number: selectedAssets[0].serial_number || '',
    asset_tag: selectedAssets[0].asset_tag || '',
    asset_category_detail: selectedAssets[0].asset_category_detail,
    location_detail: selectedAssets[0].location_detail,
    department_detail: selectedAssets[0].department_detail,
    assigned_to_detail: selectedAssets[0].assigned_to_detail,
  } as AssetSearchResult : undefined;

  return (
    <Box sx={{ padding: 3 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
        <Link
          className="back"
          style={{
            display: 'flex',
            alignItems: 'center',
            cursor: 'pointer',
            marginRight: 5,
          }}
          to={"/asset-transfer"}
        >
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        <Typography variant="h4">New Asset Transfer</Typography>
      </Box>

      <Box sx={{ bgcolor: 'background.paper', p: 3, borderRadius: 1 }}>
        <Box sx={{ mb: 4 }}>
          <UnifiedAssetSelector
            mode="single"
            selectedAssets={selectedAssets}
            onAssetSelect={handleAssetSelect}
            setSelectedAssets={setSelectedAssets}
            excludeEngagedAssets
          />
        </Box>

        {selectedAsset && (
          <>
            <Divider sx={{ my: 3 }} />
            <UnifiedAssetTransferForm
              mode="single"
              selectedAsset={selectedAsset}
            />
          </>
        )}
      </Box>
    </Box>
  );
};

export default AssetTransferFormPage;
