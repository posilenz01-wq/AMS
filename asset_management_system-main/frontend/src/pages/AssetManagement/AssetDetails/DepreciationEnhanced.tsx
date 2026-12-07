import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  CardHeader,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControl,
  Grid,
  IconButton,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
  Alert,
  CircularProgress,
  Tabs,
  Tab,
  Tooltip,
} from '@mui/material';
import {
  Edit as EditIcon,
  History as HistoryIcon,
  Calculate as CalculateIcon,
  TrendingUp as TrendingUpIcon,
  Assessment as AssessmentIcon,
  Download as DownloadIcon,
  Refresh as RefreshIcon,
  Preview as PreviewIcon,
} from '@mui/icons-material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer } from 'recharts';
import { format, parseISO } from 'date-fns';
import {
  useGetAssetDepreciationParametersQuery,
  useUpdateAssetDepreciationParametersMutation,
  useCalculateAssetNBVQuery,
  useGetNBVHistoryQuery,
  useGenerateNBVProjectionQuery,
  useGetDepreciationParametersHistoryQuery,
  usePreviewDepreciationRecalculationMutation,
  useConfirmDepreciationRecalculationMutation,
  DepreciationParameters,
  useGetAssetEffectiveDepreciationParametersQuery,
  AssetDepreciationReportPreview,
} from '@/store/api/depreciationApi';
import { Asset } from '@/store/api/assetApi';
import styles from './AssetDetails.module.scss';
import toast from '@/utils/toast';
import { formatCurrency, formatDate as formatDateUtil } from '@/utils/formatters';
import { useGetCurrentUserQuery } from '@/store/api/userApi';
interface DepreciationEnhancedProps {
  asset: Asset;
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`depreciation-tabpanel-${index}`}
      aria-labelledby={`depreciation-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

const DepreciationEnhanced: React.FC<DepreciationEnhancedProps> = ({ asset }) => {
  const [tabValue, setTabValue] = useState(0);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [previewDialogOpen, setPreviewDialogOpen] = useState(false);
  const [projectionYears, setProjectionYears] = useState(5);
  const [asOfDate, setAsOfDate] = useState<Date | null>(new Date());
  const [editParameters, setEditParameters] = useState<Partial<DepreciationParameters>>({});
  const [previewData, setPreviewData] = useState<AssetDepreciationReport | null>(null);

  // API Hooks
  const {
    data: depreciationParams,
    isLoading: paramsLoading,
    error: paramsError,
    refetch: refetchParams,
  } = useGetAssetDepreciationParametersQuery(asset.id);

  const {
    data: currentNBV,
    isLoading: nbvLoading,
    refetch: refetchNBV,
  } = useCalculateAssetNBVQuery({
    assetId: asset.id,
    asOfDate: asOfDate ? format(asOfDate, 'yyyy-MM-dd') : undefined,
  });

  const {
    data: nbvHistory,
    isLoading: historyLoading,
  } = useGetNBVHistoryQuery({
    assetId: asset.id,
    pageSize: 50,
  });

  const {
    data: nbvProjection,
    isLoading: projectionLoading,
  } = useGenerateNBVProjectionQuery({
    assetId: asset.id,
    projectionYears,
  });

  const {
    data: parametersHistory,
    isLoading: paramHistoryLoading,
  } = useGetDepreciationParametersHistoryQuery({
    assetId: asset.id,
    pageSize: 20,
  });

  const {
    data: effectiveParams,
    isLoading: effectiveParamsLoading,
    refetch: refetchEffectiveParams,
  } = useGetAssetEffectiveDepreciationParametersQuery(asset.id);

  const [updateParameters] = useUpdateAssetDepreciationParametersMutation();
  const [previewRecalculation] = usePreviewDepreciationRecalculationMutation();
  const [confirmRecalculation] = useConfirmDepreciationRecalculationMutation();

  // Initialize edit parameters when dialog opens
  useEffect(() => {
    if (editDialogOpen && depreciationParams) {
      setEditParameters(depreciationParams);
    }
  }, [editDialogOpen, depreciationParams]);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const handleEditSave = async () => {
    try {
      await updateParameters({
        assetId: asset.id,
        parameters: editParameters,
      }).unwrap();
      setEditDialogOpen(false);
      refetchParams();
      refetchNBV();
      refetchEffectiveParams();
    } catch (error) {
      console.error('Failed to update depreciation parameters:', error);
    }
  };

  const handlePreviewRecalculation = async () => {
    try {
      const preview = await previewRecalculation({
        assetId: asset.id,
        parameters: editParameters,
      }).unwrap();
      setPreviewData(preview.data);
      setPreviewDialogOpen(true);
    } catch (error) {
      console.error('Failed to preview recalculation:', error);
    }
  };

  const handleConfirmRecalculation = async () => {
    try {
      await confirmRecalculation({
        assetId: asset.id,
        parameters: editParameters,
      }).unwrap();
      setPreviewDialogOpen(false);
      setEditDialogOpen(false);
      refetchParams();
      refetchNBV();
      refetchEffectiveParams();
    } catch (error) {
      console.error('Failed to confirm recalculation:', error);
    }
  };
const userdata = useGetCurrentUserQuery();
const currencyCode = userdata?.data?.company_details?.profile?.currency_code || 'USD';
const currencyLocale =  'en-' + currencyCode.slice(0, 2) || 'en-US';
  // Format currency
  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat(currencyLocale, {
      style: 'currency',
      currency: currencyCode,
    }).format(amount);
  };

  const formatDate = (dateString: string) => formatDateUtil(dateString, 'MMM dd, yyyy', dateString);

  if (paramsLoading) {
    return (
      <Box display="flex" justifyContent="center" p={3}>
        <CircularProgress />
      </Box>
    );
  }

  if (paramsError) {
    return (
      <Alert severity="error">
        Failed to load depreciation data. Please try again.
      </Alert>
    );
  }

  return (
    <Box>
      {/* Header with Key Metrics */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Current NBV
              </Typography>
              <Typography variant="h5" component="div">
                {nbvLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  formatCurrency(currentNBV?.net_book_value || 0)
                )}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Accumulated Depreciation
              </Typography>
              <Typography variant="h5" component="div">
                {nbvLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  formatCurrency(currentNBV?.accumulated_depreciation || 0)
                )}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Depreciation Rate
              </Typography>
              <Typography variant="h5" component="div">
                {depreciationParams?.depreciation_rate || 0}%
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Residual Value
              </Typography>
              <Typography variant="h5" component="div">
                {nbvLoading ? (
                  <CircularProgress size={20} />
                ) : (
                  formatCurrency(currentNBV?.residual_value ?? depreciationParams?.residual_value ?? 0)
                )}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Effective Parameters Info */}
      {effectiveParams && effectiveParams.parameter_sources && (
        <Alert severity="info" sx={{ mb: 3 }}>
          <Typography variant="body2">
            <strong>Parameter Sources:</strong>
            {' '}Depreciation Rate: {effectiveParams.parameter_sources?.depreciation_rate_source || 'N/A'}
            {' '}| Residual Value: {effectiveParams.parameter_sources?.residual_value_source || 'N/A'}
            {' '}| End Date: {effectiveParams.parameter_sources?.expected_end_date_source || 'N/A'}
            {effectiveParams.category_defaults && (
              <>
                <br />
                <strong>Category Defaults:</strong>
                {' '}Rate: {effectiveParams.category_defaults.default_depreciation_rate || '--'}%
                {' '}| Life: {effectiveParams.category_defaults.default_useful_life_years || '--'} years
                {' '}| Residual: {effectiveParams.category_defaults.default_residual_value_percentage || '--'}%
              </>
            )}
          </Typography>
        </Alert>
      )}

      {/* Action Buttons */}
      <Box sx={{ mb: 3, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
        <Button
          variant="contained"
          startIcon={<EditIcon />}
          onClick={() => setEditDialogOpen(true)}
        >
          Edit Parameters
        </Button>
        <Button
          variant="outlined"
          startIcon={<CalculateIcon />}
          onClick={() => refetchNBV()
            .unwrap()
            .then(() => {              
              toast.success("NBV recalculated successfully");
            })
            .catch((error) => {
              console.error(error);
              toast.error("Failed to recalculate NBV");
            })
          }
        >
          Recalculate NBV
        </Button>
        <Button
          variant="outlined"
          startIcon={<RefreshIcon />}
          onClick={() => refetchParams()
            .unwrap()
            .then(() => {              
              toast.success("Depreciation parameters retrieved successfully");
            })
            .catch((error) => {
              console.error(error);
              toast.error("Failed to refetch depreciation parameters");
            })
          }
        >
          Refresh Data
        </Button>
      </Box>

      {/* Tabs */}
      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={tabValue} onChange={handleTabChange}>
          <Tab label="Current Parameters" />
          <Tab label="NBV History" />
          <Tab label="Projections" />
          <Tab label="Change History" />
        </Tabs>
      </Box>

      {/* Tab Panels */}
      <TabPanel value={tabValue} index={0}>
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Card>
              <CardHeader title="Depreciation Parameters" />
              <CardContent>
                <Grid container spacing={2}>
                  <Grid item xs={12}>
                    <Typography variant="body2" color="textSecondary">
                      Depreciation Rate
                    </Typography>
                    <Typography variant="h6">
                      {depreciationParams?.depreciation_rate || 0}%
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <Typography variant="body2" color="textSecondary">
                      Start Date
                    </Typography>
                    <Typography variant="h6">
                      {depreciationParams?.depreciation_start_date
                        ? formatDate(depreciationParams.depreciation_start_date)
                        : '--'}
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <Typography variant="body2" color="textSecondary">
                      Expected End Date
                    </Typography>
                    <Typography variant="h6">
                      {depreciationParams?.expected_end_date
                        ? formatDate(depreciationParams.expected_end_date)
                        : '--'}
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <Typography variant="body2" color="textSecondary">
                      Residual Value
                    </Typography>
                    <Typography variant="h6">
                      {formatCurrency(depreciationParams?.residual_value || 0)}
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <Typography variant="body2" color="textSecondary">
                      Opening Balance
                    </Typography>
                    <Typography variant="h6">
                      {formatCurrency(depreciationParams?.accumulated_depreciation_opening_balance || 0)}
                    </Typography>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} md={6}>
            <Card>
              <CardHeader title="Asset Information" />
              <CardContent>
                <Grid container spacing={2}>
                  <Grid item xs={12}>
                    <Typography variant="body2" color="textSecondary">
                      Asset Tag
                    </Typography>
                    <Typography variant="h6">{asset.asset_tag}</Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <Typography variant="body2" color="textSecondary">
                      Asset Name
                    </Typography>
                    <Typography variant="h6">{asset.asset_name}</Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <Typography variant="body2" color="textSecondary">
                      Purchase Value
                    </Typography>
                    <Typography variant="h6">
                      {formatCurrency(parseFloat(asset.purchase_value) || 0)}
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <Typography variant="body2" color="textSecondary">
                      Purchase Date
                    </Typography>
                    <Typography variant="h6">
                      {formatDate(asset.purchase_date)}
                    </Typography>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </TabPanel>

      <TabPanel value={tabValue} index={1}>
        <Card>
          <CardHeader
            title="Net Book Value History"
            action={
              <Box>
                <DatePicker
                  label="As of Date"
                  value={asOfDate}
                  onChange={(newValue) => {
                    if (newValue && !isNaN(newValue.getTime())) {
                      setAsOfDate(newValue);
                    } else {
                      setAsOfDate(null);
                    }
                  }}
                  slotProps={{ 
                    textField: { size: 'small' },
                    actionBar: {
                      actions: ['clear'],
                    },
                   }}
                />
              </Box>
            }
          />
          <CardContent>
            {historyLoading ? (
              <Box display="flex" justifyContent="center" p={3}>
                <CircularProgress />
              </Box>
            ) : (
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Date</TableCell>
                      <TableCell align="right">Net Book Value</TableCell>
                      <TableCell align="right">Accumulated Depreciation</TableCell>
                      <TableCell align="right">Change</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {nbvHistory?.results?.map((record, index) => {
                      const previousRecord = nbvHistory.results[index + 1];
                      const change = previousRecord
                        ? record.net_book_value - previousRecord.net_book_value
                        : 0;
                      
                      return (
                        <TableRow key={record.id}>
                          <TableCell>{formatDate(record.calculation_date)}</TableCell>
                          <TableCell align="right">
                            {formatCurrency(record.net_book_value)}
                          </TableCell>
                          <TableCell align="right">
                            {formatCurrency(record.accumulated_depreciation)}
                          </TableCell>
                          <TableCell align="right">
                            <Chip
                              label={formatCurrency(Math.abs(change))}
                              color={change < 0 ? 'error' : change > 0 ? 'success' : 'default'}
                              size="small"
                            />
                          </TableCell>
                        </TableRow>
                      );
                    })}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
          </CardContent>
        </Card>
      </TabPanel>

      <TabPanel value={tabValue} index={2}>
        <Card>
          <CardHeader
            title="NBV Projections"
            action={
              <FormControl size="small" sx={{ minWidth: 120 }}>
                <InputLabel>Years</InputLabel>
                <Select
                  value={projectionYears}
                  label="Years"
                  onChange={(e) => setProjectionYears(Number(e.target.value))}
                >
                  <MenuItem value={1}>1 Year</MenuItem>
                  <MenuItem value={3}>3 Years</MenuItem>
                  <MenuItem value={5}>5 Years</MenuItem>
                  <MenuItem value={10}>10 Years</MenuItem>
                </Select>
              </FormControl>
            }
          />
          <CardContent>
            {projectionLoading ? (
              <Box display="flex" justifyContent="center" p={3}>
                <CircularProgress />
              </Box>
            ) : nbvProjection && Array.isArray(nbvProjection) && nbvProjection.length > 0 ? (
              <Box sx={{ width: '100%', height: 400 }}>
                <ResponsiveContainer>
                  <LineChart data={nbvProjection}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="year" />
                    <YAxis />
                    <RechartsTooltip formatter={(value) => formatCurrency(Number(value))} />
                    <Line
                      type="monotone"
                      dataKey="net_book_value"
                      stroke="#8884d8"
                      strokeWidth={2}
                      name="Net Book Value"
                    />
                    <Line
                      type="monotone"
                      dataKey="accumulated_depreciation"
                      stroke="#82ca9d"
                      strokeWidth={2}
                      name="Accumulated Depreciation"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </Box>
            ) : (
              <Box display="flex" justifyContent="center" p={3}>
                <Typography variant="body1" color="textSecondary">
                  No projection data available. Please ensure depreciation parameters are configured.
                </Typography>
              </Box>
            )}
          </CardContent>
        </Card>
      </TabPanel>

      <TabPanel value={tabValue} index={3}>
        <Card>
          <CardHeader title="Parameter Change History" />
          <CardContent>
            {paramHistoryLoading ? (
              <Box display="flex" justifyContent="center" p={3}>
                <CircularProgress />
              </Box>
            ) : (
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Date</TableCell>
                      <TableCell>Field</TableCell>
                      <TableCell>Old Value</TableCell>
                      <TableCell>New Value</TableCell>
                      <TableCell>Changed By</TableCell>
                      <TableCell>Reason</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {parametersHistory?.results?.map((record) => (
                      <TableRow key={record.id}>
                        <TableCell>{formatDate(record.changed_at)}</TableCell>
                        <TableCell>{record.field_name}</TableCell>
                        <TableCell>{record.old_value || '--'}</TableCell>
                        <TableCell>{record.new_value}</TableCell>
                        <TableCell>{record.changed_by_detail?.name}</TableCell>
                        <TableCell>{record.change_reason}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
          </CardContent>
        </Card>
      </TabPanel>

      {/* Edit Parameters Dialog */}
      <Dialog open={editDialogOpen} onClose={() => setEditDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>Edit Depreciation Parameters</DialogTitle>
        <DialogContent>
          <Grid container spacing={3} sx={{ mt: 2 }}>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Depreciation Rate (%)"
                type="number"
                value={editParameters.depreciation_rate || ''}
                onChange={(e) =>
                  setEditParameters({
                    ...editParameters,
                    depreciation_rate: parseFloat(e.target.value),
                  })
                }
                inputProps={{ min: 0, max: 100, step: 0.01 }}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Residual Value"
                type="number"
                value={editParameters.residual_value || ''}
                onChange={(e) =>
                  setEditParameters({
                    ...editParameters,
                    residual_value: parseFloat(e.target.value),
                  })
                }
                inputProps={{ min: 0, step: 0.01 }}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <DatePicker
                label="Depreciation Start Date"
                value={editParameters.depreciation_start_date ? parseISO(editParameters.depreciation_start_date) : null}
                onChange={(newValue) => {
                  if(newValue && !isNaN(newValue.getTime())) {
                    setEditParameters({
                      ...editParameters,
                      depreciation_start_date: format(newValue, 'yyyy-MM-dd'),
                    });
                  } else {
                    setEditParameters({
                      ...editParameters,
                      depreciation_start_date: '',
                    });
                  }}}
                slotProps={{ 
                  textField: { fullWidth: true },
                  actionBar: {
                    actions: ['clear'],
                  },
                 }}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <DatePicker
                label="Expected End Date"
                value={editParameters.expected_end_date ? parseISO(editParameters.expected_end_date) : null}
                onChange={(newValue) => {
                  if (newValue && !isNaN(newValue.getTime())) {
                    setEditParameters({
                      ...editParameters,
                      expected_end_date: format(newValue, 'yyyy-MM-dd'),
                    });
                  } else {
                    setEditParameters({
                      ...editParameters,
                      expected_end_date: '',
                    });
                  }
                }}
                slotProps={{ 
                  textField: { fullWidth: true },
                  actionBar: {
                    actions: ['clear'],
                  },
               }}
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Opening Balance"
                type="number"
                value={editParameters.accumulated_depreciation_opening_balance || ''}
                onChange={(e) =>
                  setEditParameters({
                    ...editParameters,
                    accumulated_depreciation_opening_balance: parseFloat(e.target.value),
                  })
                }
                inputProps={{ min: 0, step: 0.01 }}
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditDialogOpen(false)}>Cancel</Button>
          <Button onClick={handlePreviewRecalculation} variant="outlined" startIcon={<PreviewIcon />}>
            Preview Changes
          </Button>
          <Button onClick={handleEditSave} variant="contained">
            Save Changes
          </Button>
        </DialogActions>
      </Dialog>

      {/* Preview Recalculation Dialog */}
      <Dialog open={previewDialogOpen} onClose={() => setPreviewDialogOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>Preview Depreciation Recalculation</DialogTitle>
        <DialogContent>
          {previewData && (
            <Box>
              <Alert severity="info" sx={{ mb: 2 }}>
                The following changes will be applied to the asset's depreciation:
              </Alert>
              <div>
                <div className={`${styles.orgDetContainer} bordered r10`}>
                  <h4>{previewData?.assetName || '--'}</h4>

                  <section className={`border_bottom ${styles.orgBasic}`}>
                    <div className="d_flex">
                      <div className="col">
                        <label className="label">Asset Name</label>
                        <h5 className="body1">{previewData?.assetName || '--'}</h5>
                      </div>
                      <div className="col">
                        <label className="label">Report Date</label>
                        <h5 className="body1">
                          {previewData?.reportDate ? new Date(previewData.reportDate).toLocaleDateString('en-US') : '--'}
                        </h5>
                      </div>
                    </div>
                  </section>

                  <section className="border_bottom">
                    <h5 className="sectionTitle">Depreciation Parameters</h5>
                    <div className="d_flex wrap mt_10 mb_10">
                      <div className="col_50">
                        <label className="label">Depreciation Rate</label>
                        <h5 className="body1">
                          Old: {previewData?.oldParameters?.depreciationRate}% | New:{' '}
                          {previewData?.newParameters?.depreciationRate}%
                        </h5>
                      </div>
                      <div className="col_50">
                        <label className="label">Residual Value</label>
                        <h5 className="body1">
                          Old: {previewData?.oldParameters?.residualValue} | New:{' '}
                          {previewData?.newParameters?.residualValue}
                        </h5>
                      </div>
                      <div className="col_50">
                        <label className="label">Start Date</label>
                        <h5 className="body1">
                          Old: {previewData?.oldParameters?.depreciationStartDate} | New:{' '}
                          {previewData?.newParameters?.depreciationStartDate || '--'}
                        </h5>
                      </div>
                      <div className="col_50">
                        <label className="label">Expected End Date</label>
                        <h5 className="body1">
                          Old: {previewData?.oldParameters?.expectedEndDate} | New:{' '}
                          {previewData?.newParameters?.expectedEndDate || '--'}
                        </h5>
                      </div>
                      <div className="col_50">
                        <label className="label">
                          Accumulated Depreciation Opening Balance
                        </label>
                        <h5 className="body1">
                          Old: {previewData?.oldParameters?.accumulatedDepreciationOpeningBalance} | New:{' '}
                          {previewData?.newParameters?.accumulatedDepreciationOpeningBalance}
                        </h5>
                      </div>
                    </div>
                  </section>

                  <section className="border_bottom">
                    <h5 className="sectionTitle">Calculation Summary</h5>
                    <div className="d_flex wrap mt_10 mb_10">
                      <div className="col_33">
                        <label className="label">Asset Cost</label>
                        <h5 className="body1">{previewData?.newCalculation?.assetCost || '--'}</h5>
                      </div>
                      <div className="col_33">
                        <label className="label">Depreciable Amount</label>
                        <h5 className="body1">{previewData?.newCalculation?.depreciableAmount || '--'}</h5>
                      </div>
                      <div className="col_33">
                        <label className="label">Annual Depreciation</label>
                        <h5 className="body1">{previewData?.newCalculation?.annualDepreciation || '--'}</h5>
                      </div>
                      <div className="col_33">
                        <label className="label">Daily Depreciation</label>
                        <h5 className="body1">{previewData?.newCalculation?.dailyDepreciation || '--'}</h5>
                      </div>
                      <div className="col_33">
                        <label className="label">Elapsed Days</label>
                        <h5 className="body1">{previewData?.newCalculation?.elapsedDays || '--'}</h5>
                      </div>
                      <div className="col_33">
                        <label className="label">Period Depreciation</label>
                        <h5 className="body1">{previewData?.newCalculation?.periodDepreciation || '--'}</h5>
                      </div>
                      <div className="col_33">
                        <label className="label">Accumulated Depreciation</label>
                        <h5 className="body1">{previewData?.newCalculation?.accumulatedDepreciation || '--'}</h5>
                      </div>
                      <div className="col_33">
                        <label className="label">Net Book Value</label>
                        <h5 className="body1">{previewData?.newCalculation?.netBookValue || '--'}</h5>
                      </div>
                    </div>
                  </section>

                  <section>
                    <h5 className="sectionTitle">Differences</h5>
                    <div className="d_flex wrap mt_10 mb_10">
                      {Object.entries(previewData?.differences || {}).map(([key, value]) => (
                        <div key={key} className="col_33">
                          <label className="label">{key}</label>
                          <h5 className="body1">{value}</h5>
                        </div>
                      ))}
                    </div>
                  </section>
                </div>
              </div>
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPreviewDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleConfirmRecalculation} variant="contained" color="primary">
            Confirm Changes
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default DepreciationEnhanced;