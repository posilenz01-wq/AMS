import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Typography,
  Checkbox,
  Chip,
  Alert,
  CircularProgress,
  Link,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions
} from '@mui/material';
import {
  Add as AddIcon,
} from '@mui/icons-material';
import { AuditRequest, AuditStatus, AuditAsset } from '../../../types/audit.types';
import auditService from '../../../services/auditService';
import { useNavigate } from 'react-router-dom';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';
import { ASSET_FIELDS } from '@/constants/auditConstants';
import Images from '@/assets/Images';
import styles from './AuditRequestDetail.module.scss';
import CustomFieldsDisplay from '../../common/CustomFieldsDisplay/CustomFieldsDisplay';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import toast from '../../../utils/toast';
import { buildAuditTransferNavState } from '../../../utils/auditAssetTransfer';
import { formatDate as formatDateUtil } from '@/utils/formatters';

// Status chip colors
const STATUS_COLORS: Record<AuditStatus, string> = {
  pending: 'warning',
  in_progress: 'info',
  pending_reverifier: 'secondary',
  completed: 'success',
  expired: 'error'
};

// Status labels
const STATUS_LABELS: Record<AuditStatus, string> = {
  pending: 'Pending',
  in_progress: 'In Progress',
  pending_reverifier: 'Pending with Re-verifier',
  completed: 'Completed',
  expired: 'Expired'
};

// Asset status colors
const ASSET_STATUS_COLORS: Record<string, string> = {
  present: 'success',
  not_present: 'error',
  pending: 'default',
  no_action: 'default',
  invalid: 'warning',
  extra: 'secondary',
};

interface AuditRequestDetailProps {
  auditRequestId: string;
}

const AuditRequestDetail: React.FC<AuditRequestDetailProps> = ({ auditRequestId }) => {
  const navigate = useNavigate();

  // Auto pagination navigation for back functionality
  const { backToListing } = useCompletePaginationNavigation(navigate, '/audit/requests');
  const [auditRequest, setAuditRequest] = useState<AuditRequest | null>(null);
  const [auditAssets, setAuditAssets] = useState<AuditAsset[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [assetsLoading, setAssetsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [assetsError, setAssetsError] = useState<string | null>(null);
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);
  const [totalAssets, setTotalAssets] = useState(0);
  const [downloading, setDownloading] = useState(false);
  const [closing, setClosing] = useState(false);
  const [showCloseConfirm, setShowCloseConfirm] = useState(false);
  // Audit assets selected for transfer, keyed by audit asset id so the
  // selection survives pagination refetches.
  const [selectedForTransfer, setSelectedForTransfer] = useState<
    Record<string, AuditAsset>
  >({});

  // Only assets flagged transferable by the backend can be selected.
  const transferableAssets = auditAssets.filter((asset) => asset.is_transferable);
  const selectedTransferCount = Object.keys(selectedForTransfer).length;
  const allAssetsSelected =
    transferableAssets.length > 0 &&
    transferableAssets.every((asset) => selectedForTransfer[asset.id]);
  const someAssetsSelected = transferableAssets.some(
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
      setAssetsError(
        'Selected assets are missing an asset reference and cannot be transferred.'
      );
      return;
    }

    // Hand the chosen assets to the bulk transfer screen via route state; that
    // page seeds them and shows only the transfer detail card (no selector).
    navigate('/asset-transfer/bulk', { state: navState });
  };
  
  useEffect(() => {
    fetchAuditRequest();
  }, [auditRequestId]);

  useEffect(() => {
    fetchAuditAssets();
  }, [auditRequestId, page, rowsPerPage]);
  
  const fetchAuditRequest = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await auditService.getAuditRequestById(auditRequestId);
      setAuditRequest(response);
    } catch (error) {
      console.error('Error fetching audit request:', error);
      setError('Failed to fetch audit request. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const fetchAuditAssets = async () => {
    setAssetsLoading(true);
    setAssetsError(null);
    
    try {
      const response = await auditService.getAuditAssets(auditRequestId, {
        page: page + 1,
        page_size: rowsPerPage
      });
      setAuditAssets(response.results);
      setTotalAssets(response.count);
    } catch (error) {
      console.error('Error fetching audit assets:', error);
      setAssetsError('Failed to fetch audit assets. Please try again.');
    } finally {
      setAssetsLoading(false);
    }
  };

  const handleViewAllAssets = () => {
    navigate(`/audit/${auditRequestId}/assets`, {
      state: { fromAuditRequestDetail: true, returnToAuditRequestId: auditRequestId },
    });
  };

  const handleChangePage = (_event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  const handleCloseAudit = async () => {
    setClosing(true);
    try {
      const result = await auditService.closeAudit(auditRequestId);
      toast.success(result.detail);
      fetchAuditRequest();
      fetchAuditAssets();
    } catch (error) {
      toast.error('Failed to close audit. Please try again.');
    } finally {
      setClosing(false);
      setShowCloseConfirm(false);
    }
  };

  const handleDownloadReport = async () => {
    setDownloading(true);
    try {
      await auditService.downloadReport(auditRequestId);
      toast.success('Report generation started. You will be notified when it is ready for download.');
    } catch (error) {
      console.error('Error triggering report download:', error);
      toast.error('Failed to start report generation. Please try again.');
    } finally {
      setDownloading(false);
    }
  };

  
  // Format date for display
  const formatDate = (dateString: string) => formatDateUtil(dateString, 'MM-dd-yyyy', dateString);

  // Format datetime for display
  const formatDateTime = (dateString: string) => formatDateUtil(dateString, 'MM-dd-yyyy HH:mm', dateString);
  
  if (loading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={backToListing} href="#" className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Audit Request Details
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }
  
  if (error || !auditRequest) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={backToListing} href="#" className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Audit Request Details
        </h3>
        <Alert severity="error">
          Error loading audit request details. Please try again later.
        </Alert>
      </div>
    );
  }
  
  return (
    <>
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={backToListing} href="#" className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Audit Request Details
      </h3>
      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className={`${styles.auditDetWrapper}`}>
            <div className={`${styles.auditDetContainer} bordered r10`}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                <h4 style={{ margin: 0 }}>
                  {auditRequest.name}
                </h4>
                <div style={{ display: 'flex', gap: '8px' }}>
                  {(auditRequest.status === 'pending' || auditRequest.status === 'in_progress') && (
                    <button
                      className="button button__outlined--danger"
                      onClick={() => setShowCloseConfirm(true)}
                      disabled={closing}
                    >
                      Close Audit
                    </button>
                  )}
                  <button
                    className="button button__solid--primary"
                    onClick={handleDownloadReport}
                    disabled={downloading}
                  >
                    {downloading ? 'Downloading...' : 'Download Report'}
                  </button>
                </div>
              </div>
              
              <section className={`border_bottom ${styles.auditBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Audit Name</label>
                    <h5 className="body1">
                      {auditRequest.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Audit Type</label>
                    <h5 className="body1">
                      {auditRequest.audit_type === 'self' ? 'Self Audit' : 'Aided Audit'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Status</label>
                    <h5 className="body1">
                      <Chip
                        label={STATUS_LABELS[auditRequest.status]}
                        color={STATUS_COLORS[auditRequest.status] as "warning" | "info" | "secondary" | "success" | "error"}
                        size="small"
                      />
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Audit Scope</label>
                    <h5 className="body1">
                      {auditRequest.audit_scope === 'specific' ? 'Specific Asset Audit' : 'Detailed Audit'}
                    </h5>
                  </div>
                </div>
              </section>

              <section>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Start Date</label>
                    <h5 className="body1">
                      {formatDate(auditRequest.start_date)}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">End Date</label>
                    <h5 className="body1">
                      {formatDate(auditRequest.end_date)}
                    </h5>
                  </div>
                  {auditRequest.audit_type === 'aided' && (
                    <div className="col_33 mt_10 mb_10">
                      <label className="label">Assigned To</label>
                      <h5 className="body1">
                        {auditRequest.assigned_auditor_name || 'Not assigned'}
                      </h5>
                    </div>
                  )}
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Re-verifier</label>
                    <h5 className="body1">
                      {auditRequest.re_verifier_name || 'Not assigned'}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_100 mt_10 mb_10">
                    <label className="label">Visible Fields</label>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginTop: '8px' }}>
                      {auditRequest.visible_fields.map((field) => {
                        const assetField = ASSET_FIELDS.find(f => f.value === field);
                        return (
                          <Chip key={field} label={assetField?.label || field} size="small" />
                        );
                      })}
                    </div>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col mt_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">{auditRequest.created_at ? formatDateTime(auditRequest.created_at) : '--'}</h5>
                  </div>
                  <div className="col mt_10">
                    <label className="label">Last Updated</label>
                    <h5 className="body1">{auditRequest.updated_at ? formatDateTime(auditRequest.updated_at) : '--'}</h5>
                  </div>
                </div>
              </section>

              {/* Custom Fields Section for Asset Disposal and Transfer */}
              {auditRequest.custom_fields_detail && Object.keys(auditRequest.custom_fields_detail).length > 0 && (
                      <CustomFieldsDisplay
                        customFields={auditRequest.custom_fields_detail}
                        entityType="audit"
                      />
              )}

              {auditRequest.status === 'pending_reverifier' && (
                <section className="pb_30 pt_30">
                  <div className="d_flex wrap">
                    <div className="col_100 mt_10 mb_10">
                      <div style={{ 
                        padding: '16px', 
                        backgroundColor: '#f5f5f5', 
                        borderRadius: '4px',
                        border: '1px solid #e0e0e0'
                      }}>
                        <Typography variant="subtitle2" color="primary" gutterBottom>
                          Reverification Required
                        </Typography>
                        <Typography variant="body2">
                          This audit has been completed by the assigned auditor and is awaiting review by the re-verifier.
                        </Typography>
                      </div>
                    </div>
                  </div>
                </section>
              )}
            </div>

            {/* Show Detailed Configuration Criteria when audit_scope is NOT 'specific' (i.e., 'detailed') */}
            {auditRequest.audit_scope !== 'specific' && (auditRequest.detailed_config || auditRequest.config) && (
              <section className="mt_30">
                <div className={`${styles.auditDetContainer} bordered r10`}>
                  <h4 style={{ marginBottom: '20px' }}>
                    Detailed Configuration
                  </h4>
                  <div style={{
                    padding: '16px',
                    backgroundColor: '#f8f9fa',
                    borderRadius: '8px',
                    border: '1px solid #e9ecef',
                    marginBottom: '20px'
                  }}>
                    <Typography variant="body2" color="text.secondary" style={{ marginBottom: '16px' }}>
                      Assets are filtered based on the following criteria selected during audit creation:
                    </Typography>
                    
                    <div className="d_flex wrap">
                      {(() => {
                        // Primary: Use detailed_config (contains resolved names from backend serializer)
                        // Fallback: Use config (contains raw IDs) - kept for backward compatibility with older audit requests
                        // Note: Backend serializer only provides detailed_config for new requests, but older requests may still have config
                        const configData = auditRequest.detailed_config || auditRequest.config;
                        
                        return (
                          <>
                            {configData.categories && configData.categories.length > 0 && (
                              <div className="col_50 mt_10 mb_10">
                                <label className="label">Categories</label>
                                <div style={{ marginTop: '8px' }}>
                                  {Array.isArray(configData.categories) ? configData.categories.join(', ') : 'No categories selected'}
                                </div>
                              </div>
                            )}
                            
                            {configData.locations && configData.locations.length > 0 && (
                              <div className="col_50 mt_10 mb_10">
                                <label className="label">Locations</label>
                                <div style={{ marginTop: '8px' }}>
                                  {Array.isArray(configData.locations) ? configData.locations.join(', ') : 'No locations selected'}
                                </div>
                              </div>
                            )}
                            
                            {configData.departments && configData.departments.length > 0 && (
                              <div className="col_50 mt_10 mb_10">
                                <label className="label">Departments</label>
                                <div style={{ marginTop: '8px' }}>
                                  {Array.isArray(configData.departments) ? configData.departments.join(', ') : 'No departments selected'}
                                </div>
                              </div>
                            )}
                            
                            {configData.statuses && configData.statuses.length > 0 && (
                              <div className="col_50 mt_10 mb_10">
                                <label className="label">Asset Statuses</label>
                                <div style={{ marginTop: '8px' }}>
                                  {Array.isArray(configData.statuses) ? configData.statuses.join(', ') : 'No statuses selected'}
                                </div>
                              </div>
                            )}
                            
                            {configData.conditions && configData.conditions.length > 0 && (
                              <div className="col_50 mt_10 mb_10">
                                <label className="label">Asset Conditions</label>
                                <div style={{ marginTop: '8px' }}>
                                  {Array.isArray(configData.conditions) ? configData.conditions.join(', ') : 'No conditions selected'}
                                </div>
                              </div>
                            )}
                          </>
                        );
                      })()}
                    </div>
                    
                    {/* Show message if no criteria are set */}
                    {(() => {
                      const configData = auditRequest.detailed_config || auditRequest.config;
                      const hasNoCriteria = !configData?.categories?.length &&
                        !configData?.locations?.length &&
                        !configData?.departments?.length &&
                        !configData?.statuses?.length &&
                        !configData?.conditions?.length;
                      
                      return hasNoCriteria && (
                        <div style={{
                          padding: '16px',
                          backgroundColor: '#fff3cd',
                          borderRadius: '4px',
                          border: '1px solid #ffeaa7',
                          textAlign: 'center'
                        }}>
                          <Typography variant="body2" color="text.secondary">
                            No specific criteria configured. All assets in the company are included in this audit.
                          </Typography>
                        </div>
                      );
                    })()}
                  </div>
                </div>
              </section>
            )}

            <section className="mt_30">
              <div className={`${styles.auditDetContainer} bordered r10`}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                  <Typography variant="h6" component="h4" style={{ margin: 0 }}>
                    Audit Assets ({totalAssets})
                  </Typography>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    {selectedTransferCount > 0 && (
                      <>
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
                      </>
                    )}
                    <button
                      className="button button__solid--primary"
                      onClick={handleViewAllAssets}
                    >
                      View All Assets
                    </button>
                  </Box>
                </div>

                {assetsError && (
                  <Alert severity="error" sx={{ mb: 3 }}>
                    {assetsError}
                  </Alert>
                )}

                {assetsLoading ? (
                  <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 120 }}>
                    <CircularProgress />
                  </Box>
                ) : (
                  <>
                    <TableContainer>
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell padding="checkbox">
                              <Checkbox
                                indeterminate={
                                  someAssetsSelected && !allAssetsSelected
                                }
                                checked={allAssetsSelected}
                                onChange={(e) =>
                                  handleSelectAllForTransfer(e.target.checked)
                                }
                                disabled={transferableAssets.length === 0}
                              />
                            </TableCell>
                            <TableCell>Asset Name</TableCell>
                            <TableCell>Asset Tag</TableCell>
                            <TableCell>Category</TableCell>
                            <TableCell>Location</TableCell>
                            <TableCell>Department</TableCell>
                            <TableCell>Asset Status</TableCell>
                            <TableCell>Asset Condition</TableCell>
                            <TableCell>Scanned Tag</TableCell>
                            <TableCell>Scan Type</TableCell>
                            <TableCell>Status</TableCell>
                            <TableCell>Verification Date</TableCell>
                            <TableCell>Verified By</TableCell>
                            <TableCell>Remarks</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {auditAssets.length === 0 ? (
                            <TableRow>
                              <TableCell colSpan={12} align="center">
                                No assets found for this audit
                              </TableCell>
                            </TableRow>
                          ) : (
                            auditAssets.map((asset) => (
                              <TableRow key={asset.id} selected={!!selectedForTransfer[asset.id]}>
                                <TableCell padding="checkbox">
                                  {asset.is_transferable && (
                                    <Checkbox
                                      checked={!!selectedForTransfer[asset.id]}
                                      onChange={() => toggleSelectForTransfer(asset)}
                                    />
                                  )}
                                </TableCell>
                                <TableCell>{asset.asset_name}</TableCell>
                                <TableCell>{asset.asset_tag || '-'}</TableCell>
                                <TableCell>{asset.asset_category || '-'}</TableCell>
                                <TableCell>{asset.location?.location_hierarchy || asset.asset_location || '-'}</TableCell>
                                <TableCell>{asset.asset_department || '-'}</TableCell>
                                <TableCell>{asset.asset_status || '-'}</TableCell>
                                <TableCell>{asset.asset_condition || '-'}</TableCell>
                                <TableCell>{asset.scanned_tag || '-'}</TableCell>
                                <TableCell>{asset.scan_type || '-'}</TableCell>
                                <TableCell>
                                  <Chip
                                    label={asset.status_display}
                                    color={ASSET_STATUS_COLORS[asset.status] as "default" | "success" | "error"}
                                    size="small"
                                  />
                                </TableCell>
                                <TableCell>{asset.verified_at ? formatDateTime(asset.verified_at) : '-'}</TableCell>
                                <TableCell>{asset.verified_by_name || '-'}</TableCell>
                                <TableCell>{asset.remarks || '-'}</TableCell>
                              </TableRow>
                            ))
                          )}
                        </TableBody>
                      </Table>
                    </TableContainer>
                    <TablePagination
                      rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                      component="div"
                      count={totalAssets}
                      rowsPerPage={rowsPerPage}
                      page={page}
                      onPageChange={handleChangePage}
                      onRowsPerPageChange={handleChangeRowsPerPage}
                    />
                  </>
                )}
              </div>
            </section>
          </div>
        </div>
      </div>
    </div>

    <Dialog open={showCloseConfirm} onClose={() => setShowCloseConfirm(false)}>
      <DialogTitle>Close Audit</DialogTitle>
      <DialogContent>
        <Typography>
          This will mark all unmarked assets as "Not Present" and complete the audit.
          This action cannot be undone.
        </Typography>
      </DialogContent>
      <DialogActions>
        <Button onClick={() => setShowCloseConfirm(false)} disabled={closing}>Cancel</Button>
        <Button
          variant="contained"
          color="error"
          onClick={handleCloseAudit}
          disabled={closing}
        >
          {closing ? 'Closing...' : 'Confirm Close'}
        </Button>
      </DialogActions>
    </Dialog>
    </>
  );
};

export default AuditRequestDetail;