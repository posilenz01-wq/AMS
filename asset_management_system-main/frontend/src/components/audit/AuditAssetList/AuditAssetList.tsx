import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Paper,
  Typography,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Checkbox,
  Button,
  CircularProgress,
  Alert,
  TextField,
  InputAdornment,
  IconButton,
  Pagination,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
} from '@mui/material';
import {
  Add as AddIcon,
  Search as SearchIcon,
  Clear as ClearIcon,
} from '@mui/icons-material';
import { AuditAsset, AuditAssetQueryParams } from '../../../types/audit.types';
import auditService from '../../../services/auditService';
import { buildAuditTransferNavState } from '../../../utils/auditAssetTransfer';
import { formatDate as formatDateUtil } from '@/utils/formatters';

interface AuditAssetListProps {
  auditRequestId: string;
  visibleFields?: string[];
  filter?: 'all' | 'verified' | 'unverified';
  onMarkPresent: (assetId: string, remarks?: string) => void;
  onMarkNotPresent: (assetId: string, remarks?: string) => void;
  auditType?: 'self' | 'aided';
  assignedAuditor?: string | null;
  currentUserId?: string;
}

const AuditAssetList: React.FC<AuditAssetListProps> = ({
  auditRequestId,
  visibleFields = [],
  filter = 'all',
  onMarkPresent,
  onMarkNotPresent,
  auditType,
  assignedAuditor,
  currentUserId,
}) => {
  const navigate = useNavigate();
  const [assets, setAssets] = useState<AuditAsset[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [page, setPage] = useState<number>(1);
  const [totalPages, setTotalPages] = useState<number>(1);
  const [selectedAsset, setSelectedAsset] = useState<AuditAsset | null>(null);
  const [confirmDialogOpen, setConfirmDialogOpen] = useState<boolean>(false);
  const [confirmAction, setConfirmAction] = useState<
    'present' | 'not_present' | null
  >(null);
  const [remarks, setRemarks] = useState<string>('');
  // Audit assets selected for transfer, keyed by audit asset id so the
  // selection survives pagination/search refetches.
  const [selectedForTransfer, setSelectedForTransfer] = useState<
    Record<string, AuditAsset>
  >({});

  const PAGE_SIZE = 10;

  // Only assets flagged transferable by the backend can be selected.
  const transferableAssets = assets.filter((asset) => asset.is_transferable);
  const selectedTransferCount = Object.keys(selectedForTransfer).length;
  const allTransferableSelected =
    transferableAssets.length > 0 &&
    transferableAssets.every((asset) => selectedForTransfer[asset.id]);
  const someTransferableSelected = transferableAssets.some(
    (asset) => selectedForTransfer[asset.id]
  );

  const toggleSelectForTransfer = (asset: AuditAsset) => {
    setSelectedForTransfer((prev) => {
      const next = { ...prev };
      if (next[asset.id]) {
        delete next[asset.id];
      } else {
        next[asset.id] = asset;
      }
      return next;
    });
  };

  const handleSelectAllForTransfer = (checked: boolean) => {
    setSelectedForTransfer((prev) => {
      const next = { ...prev };
      transferableAssets.forEach((asset) => {
        if (checked) {
          next[asset.id] = asset;
        } else {
          delete next[asset.id];
        }
      });
      return next;
    });
  };

  const handleTransfer = () => {
    const navState = buildAuditTransferNavState(
      Object.values(selectedForTransfer)
    );

    if (navState.presetAssets.length === 0) {
      setError(
        'Selected assets are missing an asset reference and cannot be transferred.'
      );
      return;
    }

    // Hand the chosen assets to the bulk transfer screen via route state; that
    // page seeds them and shows only the transfer detail card (no selector).
    navigate('/asset-transfer/bulk', { state: navState });
  };

  useEffect(() => {
    fetchAssets();
  }, [auditRequestId, filter, page]);

  const fetchAssets = async () => {
    setLoading(true);
    setError(null);
    try {
      const params: AuditAssetQueryParams = {
        audit_request_id: auditRequestId,
        page,
        limit: PAGE_SIZE,
      };

      // Apply filter based on verification status
      if (filter === 'verified') {
        params.verification_status = 'present';
      } else if (filter === 'unverified') {
        params.verification_status = 'pending';
      }

      // Apply search term if provided
      if (searchTerm) {
        params.asset_name = searchTerm;
      }

      // Use the auditRequestId directly as it's a UUID string
      const response = await auditService.getAuditAssets(
        auditRequestId,
        params
      );
      setAssets(response.results);
      setTotalPages(Math.ceil(response.count / PAGE_SIZE));
    } catch (err) {
      console.error('Error fetching audit assets:', err);
      setError('Failed to fetch audit assets. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = () => {
    setPage(1); // Reset to first page when searching
    fetchAssets();
  };

  const handleClearSearch = () => {
    setSearchTerm('');
    setPage(1);
    fetchAssets();
  };

  const handlePageChange = (
    event: React.ChangeEvent<unknown>,
    value: number
  ) => {
    setPage(value);
  };

  const handleMarkPresent = (asset: AuditAsset) => {
    setSelectedAsset(asset);
    setConfirmAction('present');
    setConfirmDialogOpen(true);
  };

  const handleMarkNotPresent = (asset: AuditAsset) => {
    setSelectedAsset(asset);
    setConfirmAction('not_present');
    setConfirmDialogOpen(true);
  };

  const handleConfirmAction = () => {
    if (selectedAsset && confirmAction) {
      // Use the audit asset ID directly since the parent handlers now expect audit asset IDs
      const auditAssetId = selectedAsset.id;
      
      if (auditAssetId) {
        if (confirmAction === 'present') {
          onMarkPresent(String(auditAssetId), remarks);
        } else {
          onMarkNotPresent(String(auditAssetId), remarks);
        }
      } else {
        console.error('No valid audit asset ID found for asset:', selectedAsset);
        setError('Unable to identify audit asset. Please try again.');
      }
    }
    setConfirmDialogOpen(false);
    setSelectedAsset(null);
    setConfirmAction(null);
    setRemarks('');
  };

  const handleCancelAction = () => {
    setConfirmDialogOpen(false);
    setSelectedAsset(null);
    setConfirmAction(null);
    setRemarks('');
  };

  const getFilterTitle = () => {
    switch (filter) {
      case 'verified':
        return 'Verified Assets';
      case 'unverified':
        return 'Unverified Assets';
      default:
        return 'All Assets';
    }
  };

  const getFieldLabel = (field: string): string => {
    const fieldLabels: { [key: string]: string } = {
      name: 'Asset Name',
      tag: 'Asset Tag',
      category: 'Category',
      location: 'Location',
      department: 'Department',
      status: 'Asset Status',
      condition: 'Asset Condition',
      serial_number: 'Serial Number',
      manufacturer: 'Manufacturer',
      model: 'Model',
      purchase_date: 'Purchase Date',
      cost: 'Cost',
      warranty_expiration: 'Warranty Expiration',
      assigned_to: 'Assigned To',
    };
    return fieldLabels[field] || field;
  };

  const getFieldValue = (asset: AuditAsset, field: string): string => {
    const fieldMap: { [key: string]: string } = {
      name: asset.asset_name,
      tag: asset.asset_tag || '',
      category: asset.asset_category || '',
      location: asset.location?.name || asset.asset_location || 'N/A',
      department: asset.asset_department || '',
      status: asset.asset_status || '',
      condition: asset.asset_condition || '',
      serial_number: asset.serial_number || '',
      manufacturer: asset.manufacturer || '',
      model: asset.model || '',
      purchase_date: formatDate(asset.purchase_date) || '',
      cost: asset.cost || '',
      warranty_expiration: formatDate(asset.warranty_expiration) || '',
      assigned_to: asset.assigned_to || '',
    };
    return fieldMap[field] || '';
  };

  // Format date for display
  const formatDate = (dateString: string) => formatDateUtil(dateString, 'MMM dd, yyyy', dateString);

  if (loading && assets.length === 0) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <>
      <Paper sx={{ p: 3, mb: 3 }}>
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            mb: 3,
          }}
        >
          <Typography variant="h6">{getFilterTitle()}</Typography>
          {selectedTransferCount > 0 && (
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <Typography variant="body2" color="text.secondary">
                {selectedTransferCount} selected
              </Typography>
              <Button
                variant="contained"
                color="primary"
                startIcon={<AddIcon />}
                onClick={handleTransfer}
              >
                Add Transfer
              </Button>
            </Box>
          )}
        </Box>

        <Box sx={{ display: 'flex', mb: 3 }}>
          <TextField
            fullWidth
            variant="outlined"
            placeholder="Search by asset name or category"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon />
                </InputAdornment>
              ),
              endAdornment: searchTerm && (
                <InputAdornment position="end">
                  <IconButton onClick={handleClearSearch} edge="end">
                    <ClearIcon />
                  </IconButton>
                </InputAdornment>
              ),
            }}
            size="small"
          />
          <Button
            variant="contained"
            color="primary"
            onClick={handleSearch}
            sx={{ ml: 1 }}
          >
            Search
          </Button>
        </Box>

        {error && (
          <Alert severity="error" sx={{ mb: 3 }}>
            {error}
          </Alert>
        )}

        {assets.length === 0 ? (
          <Alert severity="info">
            No assets found.{' '}
            {filter === 'all'
              ? 'Try adjusting your search criteria.'
              : ''}
          </Alert>
        ) : (
          <>
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell padding="checkbox">
                      <Checkbox
                        indeterminate={
                          someTransferableSelected && !allTransferableSelected
                        }
                        checked={allTransferableSelected}
                        onChange={(e) =>
                          handleSelectAllForTransfer(e.target.checked)
                        }
                        disabled={transferableAssets.length === 0}
                      />
                    </TableCell>
                    {visibleFields.length > 0 ? (
                      visibleFields.map((field) => (
                        <TableCell key={field}>
                          {getFieldLabel(field)}
                        </TableCell>
                      ))
                    ) : (
                      <>
                        <TableCell>Asset Name</TableCell>
                        <TableCell>Asset Tag</TableCell>
                        <TableCell>Category</TableCell>
                        <TableCell>Location</TableCell>
                        <TableCell>Department</TableCell>
                        <TableCell>Asset Status</TableCell>
                        <TableCell>Asset Condition</TableCell>
                      </>
                    )}
                    <TableCell>Scanned Tag</TableCell>
                    <TableCell>Scan Type</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Verified By</TableCell>
                    <TableCell>Remarks</TableCell>
                    {(auditType === 'self' ||
                      (auditType === 'aided' &&
                        assignedAuditor === currentUserId)) && (
                      <TableCell align="right">Actions</TableCell>
                    )}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {assets.map((asset) => (
                    <TableRow key={asset.id} selected={!!selectedForTransfer[asset.id]}>
                      <TableCell padding="checkbox">
                        {asset.is_transferable && (
                          <Checkbox
                            checked={!!selectedForTransfer[asset.id]}
                            onChange={() => toggleSelectForTransfer(asset)}
                          />
                        )}
                      </TableCell>
                      {visibleFields.length > 0 ? (
                        visibleFields.map((field) => (
                          <TableCell key={field}>
                            {getFieldValue(asset, field)}
                          </TableCell>
                        ))
                      ) : (
                        <>
                          <TableCell>{asset.asset_name}</TableCell>
                          <TableCell>{asset.asset_tag}</TableCell>
                          <TableCell>{asset.asset_category}</TableCell>
                          <TableCell>
                            {asset.location?.name || asset.asset_location || 'N/A'}
                          </TableCell>
                          <TableCell>{asset.asset_department}</TableCell>
                          <TableCell>{asset.asset_status}</TableCell>
                          <TableCell>{asset.asset_condition}</TableCell>
                        </>
                      )}
                      <TableCell>{asset.scanned_tag || '-'}</TableCell>
                      <TableCell>{asset.scan_type || '-'}</TableCell>
                      <TableCell>
                        <Chip
                          label={
                            asset.verification_status === 'pending'
                              ? 'Pending'
                              : asset.verification_status === 'present'
                                ? 'Present'
                                : asset.verification_status === 'not_present'
                                  ? 'Not Present'
                                  : asset.verification_status === 'invalid'
                                    ? 'Invalid'
                                    : asset.verification_status === 'extra'
                                      ? 'Extra'
                                      : asset.verification_status
                          }
                          color={
                            asset.verification_status === 'present'
                              ? 'success'
                              : asset.verification_status === 'not_present'
                                ? 'error'
                                : asset.verification_status === 'invalid'
                                  ? 'warning'
                                  : asset.verification_status === 'extra'
                                    ? 'secondary'
                                    : 'default'
                          }
                          size="small"
                        />
                      </TableCell>

                      <TableCell>{asset.verified_by_name || '-'}</TableCell>
                      <TableCell>{asset.remarks || '-'}</TableCell>

                      {(auditType === 'self' ||
                        (auditType === 'aided' &&
                          assignedAuditor === currentUserId)) && (
                        <TableCell align="right">
                          {asset.verification_status === 'pending' ? (
                            <Box
                              sx={{
                                display: 'flex',
                                justifyContent: 'flex-end',
                                gap: 1,
                              }}
                            >
                              <Button
                                variant="contained"
                                color="success"
                                size="medium"
                                onClick={() => handleMarkPresent(asset)}
                                sx={{
                                  minWidth: '100px',
                                  height: '40px',
                                  fontSize: '0.875rem',
                                  whiteSpace: 'nowrap'
                                }}
                              >
                                Present
                              </Button>
                              <Button
                                variant="contained"
                                color="error"
                                size="medium"
                                onClick={() => handleMarkNotPresent(asset)}
                                sx={{
                                  minWidth: '100px',
                                  height: '40px',
                                  fontSize: '0.875rem',
                                  whiteSpace: 'nowrap'
                                }}
                              >
                                Not Present
                              </Button>
                            </Box>
                          ) : (
                            <Typography variant="body2" color="text.secondary">
                              -
                            </Typography>
                          )}
                        </TableCell>
                      )}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>

            <Box sx={{ display: 'flex', justifyContent: 'center', mt: 3 }}>
              <Pagination
                count={totalPages}
                page={page}
                onChange={handlePageChange}
                color="primary"
              />
            </Box>
          </>
        )}
      </Paper>

      {/* Confirmation Dialog */}
      <Dialog open={confirmDialogOpen} onClose={handleCancelAction} maxWidth="sm" fullWidth>
        <DialogTitle>
          {confirmAction === 'present'
            ? 'Mark Asset as Present'
            : 'Mark Asset as Not Present'}
        </DialogTitle>
        <DialogContent>
          <Typography gutterBottom>
            Are you sure you want to mark "{selectedAsset?.asset_name}" as{' '}
            {confirmAction === 'present' ? 'present' : 'not present'}?
          </Typography>
          <TextField
            autoFocus
            margin="dense"
            label="Remarks (Optional)"
            type="text"
            fullWidth
            multiline
            rows={3}
            value={remarks}
            onChange={(e) => setRemarks(e.target.value)}
            placeholder="Add any additional comments or observations..."
            sx={{ mt: 2 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCancelAction}>Cancel</Button>
          <Button
            onClick={handleConfirmAction}
            color={confirmAction === 'present' ? 'success' : 'error'}
            variant="contained"
          >
            Confirm
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

export default AuditAssetList;
