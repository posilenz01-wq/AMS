import React, { useState, useEffect, useMemo } from 'react';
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
  FormControl,
  IconButton,
  InputLabel,
  InputAdornment,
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
  Divider,
  Grid,
  TablePagination,
} from '@mui/material';
import {
  Download as DownloadIcon,
  Upload as UploadIcon,
  Calculate as CalculateIcon,
  Assessment as AssessmentIcon,
  TrendingUp as TrendingUpIcon,
  Warning as WarningIcon,
  CheckCircle as CheckCircleIcon,
  Visibility as VisibilityIcon,
  Refresh as RefreshIcon,
  Search as SearchIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { useDebounce } from '@/hooks/useDebounce';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, PieChart, Pie, Cell, LineChart, Line, Legend } from 'recharts';
import { format, parseISO, startOfMonth, endOfMonth } from 'date-fns';
import {
  useGenerateAnalyticsDashboardMutation,
  useRefreshAnalyticsDashboardMutation,
  useBulkUpdateDepreciationParametersMutation,
  usePreviewBulkDepreciationUpdateMutation,
  useImportDepreciationParametersMutation,
  BulkDepreciationUpdate,
} from '@/store/api/depreciationApi';
import { useGetAssetsQuery } from '@/store/api/assetApi';
import { formatCurrency } from '@/utils/formatters';
import { useGetCurrentUserQuery } from '@/store/api/userApi';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import MetricsCard from '@/components/dashboard/metrics/MetricsCard';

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

const DepreciationDashboard: React.FC = () => {
  const navigate = useNavigate();
  
  // Auto pagination navigation
  const pagination = useCompletePaginationNavigation(navigate, '/depreciation', {
    defaultPage: 0,
    defaultRowsPerPage: 10,
  });
  
  const [tabValue, setTabValue] = useState(0);
  const [bulkUpdateDialogOpen, setBulkUpdateDialogOpen] = useState(false);
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [selectedAssets, setSelectedAssets] = useState<string[]>([]);
  const [bulkParameters, setBulkParameters] = useState<Partial<any>>({});
  const [importFile, setImportFile] = useState<File | null>(null);
  const [dashboardData, setDashboardData] = useState<any>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  // Local search state for immediate UI updates
  const [localSearchTerm, setLocalSearchTerm] = useState(pagination.searchTerm || '');
  const debouncedLocalSearch = useDebounce(localSearchTerm, 500);

  // Update URL parameters when debounced search changes
  useEffect(() => {
    if (debouncedLocalSearch !== pagination.searchTerm) {
      pagination.handleFilterChange('search', debouncedLocalSearch);
    }
  }, [debouncedLocalSearch, pagination]);

  // Memoize query params using pagination state
  const queryParams = useMemo(() => {
    const params: any = {
      limit: pagination.rowsPerPage,
      offset: pagination.page * pagination.rowsPerPage,
      page: pagination.page + 1,
    };
    
    if (pagination.searchTerm) {
      params.search = pagination.searchTerm;
    }
    
    return params;
  }, [pagination.page, pagination.rowsPerPage, pagination.searchTerm]);

  // API Hooks
  const { data: assets, isLoading: assetsLoading } = useGetAssetsQuery(queryParams);

  const [generateAnalytics, { isLoading: analyticsLoading }] = useGenerateAnalyticsDashboardMutation();
  const [refreshAnalytics, { isLoading: refreshLoading }] = useRefreshAnalyticsDashboardMutation();
  const [bulkUpdate] = useBulkUpdateDepreciationParametersMutation();
  const [previewBulkUpdate] = usePreviewBulkDepreciationUpdateMutation();
  const [importParameters] = useImportDepreciationParametersMutation();

  const userdata = useGetCurrentUserQuery();
  const currencyCode = userdata?.data?.company_details?.profile?.currency_code || 'USD';
  const currencyLocale = 'en-' + currencyCode.slice(0, 2) || 'en-US';
  const currencySymbol = userdata?.data?.company_details?.profile?.currency?.symbol || '$';
  useEffect(() => {
    loadDashboardData();
  }, []);
  
  const handleRefresh = async () => {
    try {
      
      // Trigger the refresh job (returns task metadata, not dashboard data)
      await refreshAnalytics({
        target_date: new Date().toISOString().split('T')[0], // Today's date
      }).unwrap();
      
      // After triggering the refresh job, reload the updated dashboard data
      await loadDashboardData();
    } catch (error) {
      console.error('Failed to refresh dashboard data:', error);
    }
  };
  
  const loadDashboardData = async () => {
    try {
      const result = await generateAnalytics({}).unwrap();
      setDashboardData(result);
      setLastUpdated(new Date().toLocaleTimeString());  // Set last updated timestamp
    } catch (error) {
      console.error('Failed to load dashboard data:', error);
    }
  };

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const handleSearchChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setLocalSearchTerm(event.target.value);
  };

  // Handle view asset navigation
  const handleViewAsset = (assetId: string) => {
    pagination.toDetailCustom(assetId, `/depreciation/asset/${assetId}`);
  };

  // Wrapper functions for TablePagination compatibility
  const handlePageChange = (event: unknown, newPage: number) => {
    pagination.handlePageChange(newPage);
  };

  const handleRowsPerPageChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    pagination.handleRowsPerPageChange(parseInt(event.target.value, 10));
  };

  const handleBulkUpdate = async () => {
    try {
      await bulkUpdate({
        asset_ids: selectedAssets,
        parameters: bulkParameters,
      }).unwrap();
      setBulkUpdateDialogOpen(false);
      setSelectedAssets([]);
      setBulkParameters({});
    } catch (error) {
      console.error('Failed to perform bulk update:', error);
    }
  };

  const handleImport = async () => {
    if (!importFile) return;

    const formData = new FormData();
    formData.append('file', importFile);

    try {
      await importParameters(formData).unwrap();
      setImportDialogOpen(false);
      setImportFile(null);
    } catch (error) {
      console.error('Failed to import parameters:', error);
    }
  };
  
  // Format currency
  const formatCurrencyValue = (amount: number) => {
    return new Intl.NumberFormat(currencyLocale, {
      style: 'currency',
      currency: currencyCode,
    }).format(amount);
  };
  
  // Transform API data for charts with proper array checks
  const depreciationTrendData = Array.isArray(dashboardData?.monthlyExpenseTrend)
    ? dashboardData.monthlyExpenseTrend.map((item: any) => ({
        month: format(parseISO(item.period + '-01'), 'MMM yyyy'),
        depreciation: parseFloat(item.value),
        period: item.period,
      }))
    : [];

  const quarterlyTrendData = Array.isArray(dashboardData?.quarterlyExpenseTrend)
    ? dashboardData.quarterlyExpenseTrend.map((item: any) => ({
        quarter: item.period,
        depreciation: parseFloat(item.value),
      }))
    : [];

  const yearlyTrendData = Array.isArray(dashboardData?.yearlyExpenseTrend)
    ? dashboardData.yearlyExpenseTrend.map((item: any) => ({
        year: item.period,
        depreciation: parseFloat(item.value),
      }))
    : [];

  const assetCategoryData = Array.isArray(dashboardData?.byCategory)
    ? dashboardData.byCategory.map((item: any) => ({
        name: item.label,
        value: parseFloat(item.value),
        count: item.count,
        percentage: parseFloat(item.percentage),
      }))
    : [];

  const locationData = Array.isArray(dashboardData?.byLocation)
    ? dashboardData.byLocation.map((item: any) => ({
        name: item.label,
        value: parseFloat(item.value),
        count: item.count,
        percentage: parseFloat(item.percentage),
      }))
    : [];

  const nbvDistributionData = Array.isArray(dashboardData?.nbvPercentageDistribution)
    ? dashboardData.nbvPercentageDistribution.map((item: any) => ({
        range: item.range,
        count: item.count,
        totalValue: parseFloat(item.totalValue),
        percentage: parseFloat(item.percentage),
      }))
    : [];

  const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042'];

  return (
    <div className="appWrapper">
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
        <h3 className="pageTitle">Depreciation Management</h3>
      </Box>
      
      <div className="appGridContainer">
        {/* Header with Refresh Button and Last Updated */}
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mt: 2, mb: 3, pl: 3, pr: 3 }}>
          <Box>
            {/* Last updated timestamp */}
            {lastUpdated && (
              <Typography
                variant="caption"
                sx={{
                  display: 'block',
                  color: 'text.secondary',
                  mt: 0.5
                }}
              >
                Last updated: {lastUpdated}
              </Typography>
            )}
          </Box>
          
          {/* Refresh Button */}
          <Button
            variant="outlined"
            size="small"
            onClick={handleRefresh}
            startIcon={<RefreshIcon />}
            disabled={refreshLoading || analyticsLoading}
            sx={{ mt: 1 }}
          >
            {refreshLoading ? 'Refreshing...' : 'Refresh'}
          </Button>
        </Box>

        {/* No snapshot generated yet */}
        {dashboardData?.hasSnapshot === false && (
          <Box sx={{ px: 3, pb: 2 }}>
            <Alert severity="info">
              Depreciation analytics have not been generated yet. Click Refresh to generate them.
            </Alert>
          </Box>
        )}

        {/* Key Metrics Cards */}
        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', md: '1fr 1fr 1fr 1fr' }, gap: 3, px: 3, pb: 3 }}>
          {[
            {
              label: 'Total Assets',
              value: dashboardData?.summary?.totalAssets || 0,
              icon: <AssessmentIcon />,
              color: 'primary' as const,
              isCurrency: false,
            },
            {
              label: 'Total NBV',
              value: dashboardData?.summary?.totalNetBookValue || 0,
              icon: <TrendingUpIcon />,
              color: 'success' as const,
              isCurrency: true,
            },
            {
              label: 'Total Accumulated Depreciation',
              value: dashboardData?.summary?.totalAccumulatedDepreciation || 0,
              icon: <CalculateIcon />,
              color: 'warning' as const,
              isCurrency: true,
            },
            {
              label: 'Fully Depreciated Assets',
              value: dashboardData?.summary?.fullyDepreciatedAssets || 0,
              icon: <WarningIcon />,
              color: 'error' as const,
              isCurrency: false,
            },
          ].map((card, index) => (
            <Box key={index}>
              <MetricsCard
                title={card.label}
                value={
                  card.isCurrency
                    ? `${currencySymbol}${String(card.value ?? 0)}`
                    : card.value
                }
                icon={card.icon}
                color={card.color}
              />
            </Box>
          ))}
        </Box>

        {/* Tabs */}
        <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
          <Tabs value={tabValue} onChange={handleTabChange}>
            {/* <Tab label="Dashboard" /> */}
            <Tab label="Asset List" />
          </Tabs>
        </Box>

        {/* Tab Panels */}
        {/* Dashboard tab commented out - re-enable by restoring <Tab label="Dashboard" /> and changing false to true below */}
        {false && <TabPanel value={tabValue} index={0}>
          <Grid container spacing={3}>
            {/* Monthly Depreciation Trend Chart */}
            <Grid item xs={12} md={7}>
              <Card sx={{ height: '100%', boxShadow: 3, borderRadius: 2 }}>
                <CardHeader
                  title="Monthly Depreciation Trend"
                  sx={{
                    pb: 1,
                    '& .MuiCardHeader-title': {
                      fontSize: '1.25rem',
                      fontWeight: 600,
                      color: 'primary.main'
                    }
                  }}
                />
                <CardContent sx={{ pt: 0 }}>
                  <Box sx={{ width: '100%', height: 350 }}>
                    <ResponsiveContainer>
                      <LineChart data={depreciationTrendData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                        <XAxis
                          dataKey="month"
                          tick={{ fontSize: 12 }}
                          axisLine={{ stroke: '#e0e0e0' }}
                        />
                        <YAxis
                          tick={{ fontSize: 12 }}
                          axisLine={{ stroke: '#e0e0e0' }}
                        />
                        <RechartsTooltip
                          formatter={(value) => [formatCurrencyValue(Number(value)), 'Monthly Depreciation']}
                          contentStyle={{
                            backgroundColor: '#fff',
                            border: '1px solid #e0e0e0',
                            borderRadius: '8px',
                            boxShadow: '0 4px 6px rgba(0, 0, 0, 0.1)'
                          }}
                        />
                        <Line
                          type="monotone"
                          dataKey="depreciation"
                          stroke="#1976d2"
                          strokeWidth={3}
                          dot={{ fill: '#1976d2', strokeWidth: 2, r: 4 }}
                          activeDot={{ r: 6, stroke: '#1976d2', strokeWidth: 2 }}
                          name="Monthly Depreciation"
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            {/* Asset Category Distribution */}
            <Grid item xs={12} md={5}>
              <Card sx={{ boxShadow: 3, borderRadius: 2, minHeight: 450 }}>
                <CardHeader
                  title="Depreciation by Category"
                  sx={{
                    pb: 1,
                    '& .MuiCardHeader-title': {
                      fontSize: '1.25rem',
                      fontWeight: 600,
                      color: 'primary.main'
                    }
                  }}
                />
                <CardContent sx={{ pt: 0, pb: 2 }}>
                  <Box sx={{ width: '100%', height: 380 }}>
                    <ResponsiveContainer>
                      <PieChart margin={{ top: 20, right: 30, bottom: 80, left: 30 }}>
                        <Pie
                          data={assetCategoryData}
                          cx="50%"
                          cy="40%"
                          labelLine={false}
                          outerRadius={80}
                          fill="#8884d8"
                          dataKey="value"
                          stroke="#fff"
                          strokeWidth={2}
                        >
                          {assetCategoryData.map((entry: any, index: number) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <RechartsTooltip
                          formatter={(value) => [formatCurrencyValue(Number(value)), 'Depreciation Amount']}
                          contentStyle={{
                            backgroundColor: '#fff',
                            border: '1px solid #e0e0e0',
                            borderRadius: '8px',
                            boxShadow: '0 4px 6px rgba(0, 0, 0, 0.1)'
                          }}
                        />
                        <Legend
                          verticalAlign="bottom"
                          height={60}
                          formatter={(value, entry: any) => `${value} (${entry.payload.percentage}%)`}
                          wrapperStyle={{
                            paddingTop: '20px',
                            fontSize: '11px',
                            lineHeight: '1.2'
                          }}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12}>
              <Grid container spacing={3}>
                {/* Location Distribution */}
                <Grid item xs={12} md={6}>
                  <Card sx={{ boxShadow: 3, borderRadius: 2 }}>
                    <CardHeader
                      title="Depreciation by Location"
                      sx={{
                        pb: 1,
                        '& .MuiCardHeader-title': {
                          fontSize: '1.25rem',
                          fontWeight: 600,
                          color: 'primary.main'
                        }
                      }}
                    />
                    <CardContent sx={{ pt: 0 }}>
                      <Box sx={{ width: '100%', height: 300 }}>
                        <ResponsiveContainer>
                          <BarChart data={locationData} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                            <XAxis
                              dataKey="name"
                              tick={{ fontSize: 12 }}
                              axisLine={{ stroke: '#e0e0e0' }}
                            />
                            <YAxis
                              tick={{ fontSize: 12 }}
                              axisLine={{ stroke: '#e0e0e0' }}
                            />
                            <RechartsTooltip
                              formatter={(value) => [formatCurrencyValue(Number(value)), 'Depreciation']}
                              contentStyle={{
                                backgroundColor: '#fff',
                                border: '1px solid #e0e0e0',
                                borderRadius: '8px',
                                boxShadow: '0 4px 6px rgba(0, 0, 0, 0.1)'
                              }}
                            />
                            <Bar dataKey="value" fill="#FFBB28" radius={[8, 8, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>

                {/* NBV Distribution */}
                <Grid item xs={12} md={6}>
                  <Card sx={{ boxShadow: 3, borderRadius: 2 }}>
                    <CardHeader
                      title="Net Book Value Distribution"
                      sx={{
                        pb: 1,
                        '& .MuiCardHeader-title': {
                          fontSize: '1.25rem',
                          fontWeight: 600,
                          color: 'primary.main'
                        }
                      }}
                    />
                    <CardContent sx={{ pt: 0 }}>
                      <TableContainer sx={{ maxHeight: 300 }}>
                        <Table stickyHeader size="small">
                          <TableHead>
                            <TableRow>
                              <TableCell sx={{ fontWeight: 600, bgcolor: 'grey.50' }}>NBV Range</TableCell>
                              <TableCell align="right" sx={{ fontWeight: 600, bgcolor: 'grey.50' }}>Asset Count</TableCell>
                              <TableCell align="right" sx={{ fontWeight: 600, bgcolor: 'grey.50' }}>Total Value</TableCell>
                              <TableCell align="right" sx={{ fontWeight: 600, bgcolor: 'grey.50' }}>Percentage</TableCell>
                            </TableRow>
                          </TableHead>
                          <TableBody>
                            {nbvDistributionData.map((row: any) => (
                              <TableRow key={row.range} hover>
                                <TableCell sx={{ fontWeight: 500 }}>{row.range}</TableCell>
                                <TableCell align="right">{row.count}</TableCell>
                                <TableCell align="right">{formatCurrencyValue(row.totalValue)}</TableCell>
                                <TableCell align="right">{row.percentage}%</TableCell>
                              </TableRow>
                            ))}
                          </TableBody>
                        </Table>
                      </TableContainer>
                    </CardContent>
                  </Card>
                </Grid>
              </Grid>
            </Grid>
          </Grid>
        </TabPanel>}

        <TabPanel value={tabValue} index={0}>
          <Card>
            <CardHeader 
              title="Assets with Depreciation"
              action={
                <TextField
                  variant="outlined"
                  size="small"
                  placeholder="Search assets..."
                  value={localSearchTerm}
                  onChange={handleSearchChange}
                  sx={{ maxWidth: 350 }}
                  disabled={assetsLoading}
                  InputProps={{
                    startAdornment: (
                      <InputAdornment position="start">
                        <SearchIcon />
                      </InputAdornment>
                    ),
                  }}
                />
              }
            />
            <CardContent>
              {assetsLoading ? (
                <Box display="flex" justifyContent="center" p={3}>
                  <CircularProgress />
                </Box>
              ) : !assets?.results || assets.results.length === 0 ? (
                <Alert severity="info">
                  {pagination.searchTerm ? `No assets found matching "${pagination.searchTerm}".` : 'No assets found.'}
                </Alert>
              ) : (
                <>
                  <TableContainer>
                    <Table>
                      <TableHead>
                        <TableRow>
                          <TableCell>Asset Tag</TableCell>
                          <TableCell>Asset Name</TableCell>
                          <TableCell>Category</TableCell>
                          <TableCell align="right">Purchase Value</TableCell>
                          <TableCell align="right">Current NBV</TableCell>
                          <TableCell align="right">Depreciation Rate</TableCell>
                          <TableCell>Actions</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {assets.results.map((asset: any) => (
                          <TableRow key={asset.id}>
                            <TableCell>{asset.asset_tag}</TableCell>
                            <TableCell>{asset.asset_name}</TableCell>
                            <TableCell>{asset.asset_category_detail?.name || '-'}</TableCell>
                            <TableCell align="right">
                              {formatCurrencyValue(parseFloat(asset.purchase_value) || 0)}
                            </TableCell>
                            <TableCell align="right">
                              {formatCurrencyValue(parseFloat(asset.current_value) || 0)}
                            </TableCell>
                            <TableCell align="right">
                              {asset.financial_info_detail?.depreciation_rate || '--'}
                            </TableCell>
                            <TableCell>
                              <Tooltip title="View Depreciation Details">
                                <IconButton
                                  size="small"
                                  onClick={() => handleViewAsset(asset.id)}
                                  color="primary"
                                >
                                  <VisibilityIcon />
                                </IconButton>
                              </Tooltip>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                  
                  {/* TablePagination component */}
                  <TablePagination
                    rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                    component="div"
                    count={assets?.count || 0}
                    rowsPerPage={pagination.rowsPerPage}
                    page={pagination.page}
                    onPageChange={handlePageChange}
                    onRowsPerPageChange={handleRowsPerPageChange}
                  />
                </>
              )}
            </CardContent>
          </Card>
        </TabPanel>
      </div>

      {/* Import Dialog */}
      <Dialog open={importDialogOpen} onClose={() => setImportDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Import Depreciation Parameters</DialogTitle>
        <DialogContent>
          <Box sx={{ mt: 2 }}>
            <input
              type="file"
              accept=".xlsx,.xls,.csv"
              onChange={(e) => setImportFile(e.target.files?.[0] || null)}
              style={{ width: '100%' }}
            />
            {importFile && (
              <Alert severity="info" sx={{ mt: 2 }}>
                Selected file: {importFile.name}
              </Alert>
            )}
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setImportDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleImport} variant="contained" disabled={!importFile}>
            Import
          </Button>
        </DialogActions>
      </Dialog>
    </div>
  );
};

export default DepreciationDashboard;