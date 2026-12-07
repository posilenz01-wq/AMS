import {
  Box,
  Divider,
  IconButton,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from '@mui/material';
import { Delete as DeleteIcon } from '@mui/icons-material';
import React, { useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import UnifiedAssetSelector from '../../components/assetTransfer/UnifiedAssetSelector';
import UnifiedAssetTransferForm from '../../components/assetTransfer/UnifiedAssetTransferForm';
import {
  addSelectedAsset,
  clearSelectedAssets,
  removeSelectedAsset,
  resetTransferState,
  selectSelectedAssets,
} from '../../store/slices/assetTransferSlice';
import { AppDispatch } from '../../store/store';
import { AuditTransferNavState } from '../../utils/auditAssetTransfer';
import Images from '@/assets/Images';

const BulkAssetTransferPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const dispatch = useDispatch<AppDispatch>();
  const selectedAssets = useSelector(selectSelectedAssets);

  // When reached from an audit flow the selected assets travel in route state.
  // We seed them into Redux on mount and show only the transfer detail card
  // (no asset selector).
  const navState = location.state as AuditTransferNavState | null;
  const hideAssetSelector =
    !!navState?.hideAssetSelector && !!navState?.presetAssets?.length;

  // Seed the preset assets on mount, and clear the selection on unmount. Both
  // run in one effect so React StrictMode's mount/unmount/mount cycle re-seeds
  // rather than leaving the selection wiped.
  useEffect(() => {
    // Clear any error left over from a previous transfer submission so it
    // doesn't show up when the page is revisited.
    dispatch(resetTransferState());
    const presetAssets = navState?.presetAssets;
    if (presetAssets && presetAssets.length > 0) {
      dispatch(clearSelectedAssets());
      presetAssets.forEach((asset) => dispatch(addSelectedAsset(asset as any)));
    }
    return () => {
      dispatch(clearSelectedAssets());
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dispatch]);

  return (
    <Box sx={{ padding: 3 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
        <Link
          onClick={() => navigate(-1)}
          className="back"
          style={{
            display: 'flex',
            alignItems: 'center',
            cursor: 'pointer',
            marginRight: 5,
          }}
          to={''}
        >
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        <Typography variant="h4">Bulk Asset Transfer</Typography>
      </Box>

      <Box sx={{ bgcolor: 'background.paper', p: 3, borderRadius: 1 }}>
        {!hideAssetSelector && (
          <Box sx={{ mb: 4 }}>
            <UnifiedAssetSelector mode="bulk" excludeEngagedAssets />
          </Box>
        )}

        {/* When reached from an audit flow the asset selector is hidden, so we
            render a read-only list of the selected assets here, each with a
            remove action, so the user can review and adjust the selection. */}
        {hideAssetSelector && (
          <Box sx={{ mb: 4 }}>
            <Typography variant="h6" gutterBottom>
              Selected Assets ({selectedAssets.length})
            </Typography>
            {selectedAssets.length === 0 ? (
              <Typography variant="body2" color="text.secondary" sx={{ py: 2 }}>
                No assets selected. Go back to the audit to select assets to
                transfer.
              </Typography>
            ) : (
              <TableContainer component={Paper}>
                <Table aria-label="selected assets table">
                  <TableHead>
                    <TableRow sx={{ backgroundColor: '#f5f5f5' }}>
                      <TableCell sx={{ fontWeight: 'bold' }}>
                        Asset Name
                      </TableCell>
                      <TableCell sx={{ fontWeight: 'bold' }}>Asset Tag</TableCell>
                      <TableCell sx={{ fontWeight: 'bold' }}>Category</TableCell>
                      <TableCell sx={{ fontWeight: 'bold' }}>Location</TableCell>
                      <TableCell sx={{ fontWeight: 'bold' }} align="right">
                        Action
                      </TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {selectedAssets.map((asset: any) => (
                      <TableRow key={asset.id}>
                        <TableCell>
                          {asset.asset_name || asset.name || 'N/A'}
                        </TableCell>
                        <TableCell>
                          {asset.asset_tag || asset.code || 'N/A'}
                        </TableCell>
                        <TableCell>
                          {asset.category ||
                            asset.asset_category_detail?.name ||
                            'N/A'}
                        </TableCell>
                        <TableCell>
                          {asset.location_detail?.name || 'N/A'}
                        </TableCell>
                        <TableCell align="right">
                          <Tooltip title="Remove asset">
                            <IconButton
                              size="small"
                              color="error"
                              onClick={() =>
                                dispatch(removeSelectedAsset(asset.id))
                              }
                              aria-label={`Remove ${
                                asset.asset_tag || asset.asset_name || 'asset'
                              }`}
                            >
                              <DeleteIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
          </Box>
        )}

        {selectedAssets.length > 0 && (
          <>
            <Divider sx={{ my: 4 }} />
            <UnifiedAssetTransferForm
              mode="bulk"
              presetLocation={navState?.presetDestinationLocation}
              lockLocation={hideAssetSelector}
            />
          </>
        )}
      </Box>
    </Box>
  );
};

export default BulkAssetTransferPage;
