import React, { useEffect, useMemo, useState } from 'react';
import axios from 'axios';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Box,
  Link,
  CircularProgress,
  Alert,
  Paper,
  Typography,
  Button,
} from '@mui/material';
import Tab from '@mui/material/Tab';
import { TabContext, TabList, TabPanel } from '@mui/lab';
import Images from '@/assets/Images';
import styles from './AssetDetails.module.scss';
import { Barcode } from '@/components/barcodes';
import DepreciationSummaryCards from './DepreciationSummaryCards';
import WarrantyDetails from './WarrantyDetails';
import TransferHistory from './TransferHistory';
import { useGetAssetByIdQuery } from '@/store/api/assetApi';
import type { Asset as ApiAsset } from '@/store/api/assetApi';
import PrintStickerDialog from '@/components/common/PrintStickerDialog';
import { formatDate as formatDateUtil, formatDateTime } from '@/utils/formatters';
import AuditTasks from './AuditTasks';
import ScheduleActivity from './ScheduleActivity';
import assetService from '@/services/assetService';
import { useCurrency } from '@/components/common/CurrencyFormat';
import CustomFieldsDisplay from '@/components/common/CustomFieldsDisplay';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { ImageGallery } from '@/components/common/ImageGallery';

const getDeepestLocationPath = (node: any): any[] => {
  if (!node) return [];

  if (!node.children || node.children.length === 0) {
    return [node];
  }

  let longestPath: any[] = [];

  for (const child of node.children) {
    const childPath = getDeepestLocationPath(child);
    if (childPath.length > longestPath.length) {
      longestPath = childPath;
    }
  }

  return [node, ...longestPath];
};


type LocationTreeNode = {
  id: string | number;
  name: string;
  children?: LocationTreeNode[];
};

// Define Asset type inline if '@/types/asset' does not exist
type Asset = {
  id: string | number;
  asset_tag: string;
  asset_name: string;
  asset_category_detail?: { name: string };
  asset_status_detail?: { name: string };
  asset_condition_detail?: { name: string };
  images_detail?: { id: string }[];
  assigned_to_detail?: { name: string; email?: string };
  manufacturer_detail?: { name: string };
  model_detail?: { name: string };
  serial_number?: string;
  parent_asset_detail?: { asset_name: string };
  total_expense?: number;
  current_value?: number;
  purchase_value?: number;
  department_detail?: { name: string };
  purchase_info_detail?: {
    vendor?: string;
    invoice_number?: string;
    invoice_date?: string;
  };
  purchase_date?: string;
  created_at?: string;
  updated_at?: string;
  assigned_to_email?: string;
  description?: string;
  location_tree?: any;
  custom_fields_detail?: Record<string, any>;
  location?: string;
  location_detail?: { id: string; name: string; location_type?: string; location_hierarchy?: string };
  // Populated by RFID warehouse-tracking scans, not user-entered.
  last_scanned_location?: string | null;
  last_scanned_location_detail?: { id: string; name: string; location_type?: string; location_hierarchy?: string } | null;
  last_scanned_at?: string | null;
};

type AssetWithLocationTree = Asset & Pick<ApiAsset, 'warranties_detail'> & {
  location_tree?: LocationTreeNode;
};

const AssetDetails: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  const { backToListing, toEdit } = useCompletePaginationNavigation(
    navigate,
    '/assets'
  );

  // Fetch asset data
  const { data: asset, isLoading, error } = useGetAssetByIdQuery(id || '') as { data: AssetWithLocationTree | undefined, isLoading: boolean, error: any };

  const [assetTransferHistory, setAssetTransferHistory] = useState<any>([]);
  const [assetTransferHistoryLoading, setAssetTransferHistoryLoading] = useState<boolean>(false);
  const [assetAuditRequests, setAssetAuditRequests] = useState<any>([]);
  const [assetAuditRequestsLoading, setAssetAuditRequestsLoading] = useState<boolean>(false);
  const [assetScheduledActivities, setAssetScheduledActivities] = useState<any>([]);
  const [assetScheduledActivitiesLoading, setAssetScheduledActivitiesLoading] = useState<boolean>(false);
  const currencySymbol = useCurrency().currencySymbol;

  const [value, setValue] = React.useState('1');

  const handleChange = (event: React.SyntheticEvent, newValue: string) => {
    setValue(newValue);
  };

  const [printDialogOpen, setPrintDialogOpen] = useState(false);
  const [locationMismatchDismissed, setLocationMismatchDismissed] = useState(false);

  const handlePrint = () => {
    setPrintDialogOpen(true);
  };

  // Format date function
  const formatDate = (dateString?: string) => {
    if (!dateString) return '--';
    return formatDateUtil(dateString, 'MM-dd-yyyy', dateString);
  };
  
  const fetchAssetTransferHistory = async () => {
    if (!id || assetTransferHistoryLoading || assetTransferHistory.length > 0) return;
    setAssetTransferHistoryLoading(true);
    try {
      const transferHistory = await assetService.getAssetTransferHistoryById(id);
      setAssetTransferHistory(transferHistory.results);
    } finally {
      setAssetTransferHistoryLoading(false);
    }
  };

  const fetchAuditRequests = async () => {
    if (!id || assetAuditRequestsLoading || assetAuditRequests.length > 0) return;
    setAssetAuditRequestsLoading(true);
    try {
      const auditRequests = await assetService.getAssetAuditRequestsById(id);
      setAssetAuditRequests(auditRequests.results);
    } finally {
      setAssetAuditRequestsLoading(false);
    }
  };

  const fetchScheduledActivities = async () => {
    if (!id || assetScheduledActivitiesLoading || assetScheduledActivities.length > 0) return;
    setAssetScheduledActivitiesLoading(true);
    try {
      const scheduledActivities = await assetService.getAssetScheduledActivitiesById(id);
      setAssetScheduledActivities(scheduledActivities.results);
    } finally {
      setAssetScheduledActivitiesLoading(false);
    }
  };


  useEffect(() => {
    fetchAssetTransferHistory();
  }, [id]);

  useEffect(() => {
    return () => {
      setAssetTransferHistory([]);
      setAssetTransferHistoryLoading(false);
      setAssetAuditRequests([]);
      setAssetAuditRequestsLoading(false);
      setAssetScheduledActivities([]);
      setAssetScheduledActivitiesLoading(false);
    };
  }, []);

  // Loading state
  if (isLoading) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Asset View
        </h3>
        <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
          <CircularProgress />
        </Box>
      </div>
    );
  }

  // Error state
  if (error || !asset) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => backToListing()} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Asset View
        </h3>
        <Alert severity="error">
          Error loading asset details. Please try again later.
        </Alert>
      </div>
    );
  }

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={() => backToListing()} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Asset View
      </h3>
      {asset.last_scanned_location_detail
        && asset.last_scanned_location !== asset.location
        && !locationMismatchDismissed && (
        <Alert
          severity="warning"
          onClose={() => setLocationMismatchDismissed(true)}
          sx={{ position: 'sticky', top: 0, zIndex: 10, mb: 2 }}
        >
          We detected this asset in {asset.last_scanned_location_detail.location_hierarchy || asset.last_scanned_location_detail.name} at {formatDateTime(asset.last_scanned_at)}
        </Alert>
      )}
      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className={`${styles.assetDetWrapper}`}>
            <div className={`${styles.assetDetContainer} bordered r10`}>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <h4>{asset.asset_tag} - {asset.asset_name}</h4>

                <div
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    gap: 12,
                  }}
                >
                  <div style={{ display: 'flex', gap: 10 }}>
                    <Button
                      variant="contained"
                      size="small"
                      onClick={() => handlePrint()}
                    >
                      Generate Sticker
                    </Button>
                  </div>

                  <Paper
                    elevation={1}
                    sx={{ p: 1, display: 'flex', justifyContent: 'center' }}
                  >
                    <Barcode
                      value={asset.asset_tag}
                      format="CODE128"
                      width={1}
                      height={50}
                      displayValue={true}
                    />
                  </Paper>
                </div>
              </div>
              <section className={`border_bottom ${styles.assetBasic}`}>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">Asset Category</label>
                    <h5 className="body1">
                      {asset.asset_category_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Asset Status</label>
                    <h5 className="body1">
                      {asset.asset_status_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Asset Condition</label>
                    <h5 className="body1">
                      {asset.asset_condition_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">Image</label>
                    <div>
                      {asset.images_detail && Array.isArray(asset.images_detail) && asset.images_detail.length > 0 ? (
                        <ImageGallery 
                          images={asset.images_detail} 
                          width="120px" 
                          height="80px" 
                        />
                      ) : (
                        "--"
                      )}
                    </div>
                  </div>
                </div>
              </section>

              <section>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Assigned To</label>
                    <h5 className="body1">
                      {asset.assigned_to_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                      <label className="label">Manufacturer</label>
                    <h5 className="body1">
                      {asset.manufacturer_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Model</label>
                    <h5 className="body1">
                      {asset.model_detail?.name || '--'}
                    </h5>
                  </div>

                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Serial Number</label>
                    <h5 className="body1">{asset.serial_number || '--'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Parent Asset</label>
                    <h5 className="body1">
                      {asset.parent_asset_detail?.asset_name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Total Expense</label>
                    <h5 className="body1">
                      {asset.total_expense
                        ? `${currencySymbol}${asset.total_expense.toLocaleString()}`
                        : '--'}
                    </h5>
                  </div>

                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Current Value</label>
                    <h5 className="body1">
                      {asset.current_value ? `${currencySymbol}${asset.current_value}` : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Purchase Value</label>
                    <h5 className="body1">
                      {asset.purchase_value ? `${currencySymbol}${asset.purchase_value}` : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Department</label>
                    <h5 className="body1">
                      {asset.department_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Vendor Name</label>
                    <h5 className="body1">
                      {asset?.purchase_info_detail?.vendor_detail?.name || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Invoice Number</label>
                    <h5 className="body1">
                      {asset?.purchase_info_detail?.invoice_number || '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Invoice Date</label>
                    <h5 className="body1">
                      {asset?.purchase_info_detail?.invoice_date || '--'}
                    </h5>
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col mt_10">
                    <label className="label">Purchase Date</label>
                    <h5 className="body1">{formatDate(asset.purchase_date)}</h5>
                  </div>
                  <div className="col mt_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">{formatDate(asset.created_at)}</h5>
                  </div>
                  <div className="col mt_10">
                    <label className="label">Created By</label>
                    <h5 className="body1">{asset.created_by_detail?.name || '--'}</h5>
                  </div>
                  <div className="col mt_10">
                    <label className="label">Updated At</label>
                    <h5 className="body1">{formatDate(asset.updated_at)}</h5>
                  </div>
                  <div className="col mt_10">
                    <label className="label">Updated By</label>
                    <h5 className="body1">{asset.updated_by_detail?.name || '--'}</h5>
                  </div>
                  <div className="col mt_10">
                  </div>
                </div>
              </section>

              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_25 mt_10 mb_10">
                    <label className="label">Assigned To Email</label>
                    <h5 className="body1">
                      {asset.assigned_to_detail?.email ||
                        asset.assigned_to_email ||
                        '--'}
                    </h5>
                  </div>
                  <div className="col_25 mt_10 mb_10">
                    <label className="label">Description</label>
                    <h5 className="body1">{asset.description || '--'}</h5>
                  </div>
                  <div className="col_25 mt_10 mb_10">
                    <label className="label">RFID-EPC ID</label>
                    <h5 className="body1">{asset.rfid_epc_id || '--'}</h5>
                  </div>
                </div>
              </section>
              
              <section className="border_bottom pb_30 pt_30">
                <div className="d_flex wrap">
                  <div className="col_100 mt_10 mb_10">
                    <label className="label">Location</label>
                    <h5 className="body1">
                      <Typography>{asset.location_detail?.location_hierarchy || '--'}</Typography>
                    </h5>
                  </div>
                </div>
              </section>

              <CustomFieldsDisplay
                customFields={asset.custom_fields_detail || {}}
                sectionClassName="border_top pb_30 pt_30"
                entityType="asset"
              />

              {/* <section className="table_container pt_30">
                <label className="label mb_20 d_inline_block">
                  FAR/EAM Integration
                </label>
                <FarEamIntegration />
              </section> */}
            </div>
            {/* <section className={`${styles.docListCont} bordered r10 mt_30`}>
              <div className="gridHeader">
                <div className="gridHeadLeft">
                  <div className="fields">
                    <TextField
                      placeholder=""
                      sx={{ maxWidth: 500 }}
                      InputProps={{
                        startAdornment: (
                          <InputAdornment position="start">
                            <img src={Images.SEARCH} alt="Search" width="20" />
                          </InputAdornment>
                        ),
                      }}
                    />
                  </div>
                </div>
                <div className="gridHeadRight">
                  <ul className="iconsList">
                    <li>
                      <a>
                        <img src={Images.UPLOAD} alt="Upload" width="22" />
                      </a>
                    </li>
                    <li>
                      <Button
                        variant="outlined"
                        color="secondary"
                        className="button button__solid--primary"
                      >
                        Add Document
                      </Button>
                    </li>
                  </ul>
                </div>
              </div>

              <div className="gridWrapper">
                <div className="pl_20 pr_20 pb_20">
                  <DocumentList />
                </div>
              </div>
            </section> */}
            {/* Depreciation Summary Cards */}
            <section className="mt_30">
              <DepreciationSummaryCards asset={asset} />
            </section>

            <section className="tab_container mt_30">
              <TabContext value={value}>
                <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
                  <TabList
                    onChange={handleChange}
                    aria-label="lab API tabs example"
                  >
                    <Tab label="Transfer History" value="1" />
                    <Tab label="Warranty Details" value="2" />
                    <Tab label="Audit Tasks" value="3"  onClick={() => fetchAuditRequests()}/>
                    <Tab label="Schedule Activity" value="4"  onClick={() => fetchScheduledActivities()}/>
                  </TabList>
                </Box>
                <TabPanel value="1">
                  {assetTransferHistoryLoading ? (
                    <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 120 }}>
                      <CircularProgress />
                    </Box>
                  ) : (
                    <TransferHistory transferHistory={assetTransferHistory} />
                  )}
                </TabPanel>
                <TabPanel value="2">
                  <WarrantyDetails warrantyDetails={asset.warranties_detail ? [asset.warranties_detail] : []} />
                </TabPanel>
                <TabPanel value="3">
                  {assetAuditRequestsLoading ? (
                    <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 120 }}>
                      <CircularProgress />
                    </Box>
                  ) : (
                    <AuditTasks audit_requests={assetAuditRequests} />
                  )}
                </TabPanel>
                <TabPanel value="4">
                  {assetScheduledActivitiesLoading ? (
                    <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 120 }}>
                      <CircularProgress />
                    </Box>
                  ) : (
                    <ScheduleActivity scheduled_activities={assetScheduledActivities} />
                  )}
                </TabPanel>
              </TabContext>
            </section>
          </div>
        </div>
      </div>
      <PrintStickerDialog
        open={printDialogOpen}
        assetIds={asset?.id ? [String(asset.id)] : []}
        onClose={() => setPrintDialogOpen(false)}
      />
    </div>
  );
};

export default AssetDetails;
