import {
  Assessment as AssessmentIcon,
  BarChart as BarChartIcon,
  BubbleChart as BubbleChartIcon,
  FilterList as FilterListIcon,
  PieChart as PieChartIcon,
  Timeline as TimelineIcon
} from '@mui/icons-material';
import {
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Container,
  Divider,
  FormControl,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Tab,
  Tabs,
  Typography
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { format } from 'date-fns';
import React, { useState } from 'react';
import { useGetWorkflowTemplatesQuery } from '../../store/api/workflowTemplateApi';
import {
  WorkflowAnalyticsFilterParams,
  useGenerateWorkflowAnalyticsReportMutation,
  useGetWorkflowAnalyticsQuery,
  useGetWorkflowBottlenecksQuery,
  useGetWorkflowRejectionAnalysisQuery,
  useGetWorkflowTrendsQuery
} from '../../store/api/workflowTransactionApi';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel = ({ children, value, index, ...other }: TabPanelProps): React.ReactElement => {
  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`analytics-tabpanel-${index}`}
      aria-labelledby={`analytics-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ py: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
};

const a11yProps = (index: number) => {
  return {
    id: `analytics-tab-${index}`,
    'aria-controls': `analytics-tabpanel-${index}`,
  };
};

const WorkflowAnalyticsDashboard = (): React.ReactElement => {
  // State
  const [tabValue, setTabValue] = useState(0);
  const [filters, setFilters] = useState<WorkflowAnalyticsFilterParams>({
    time_period: 'monthly'
  });
  const [showFilters, setShowFilters] = useState(false);
  const [reportFormat, setReportFormat] = useState<'pdf' | 'excel' | 'html'>('pdf');
  
  // API queries
  const { data: templates } = useGetWorkflowTemplatesQuery();
  const { data: analytics, isLoading: isLoadingAnalytics } = useGetWorkflowAnalyticsQuery(filters);
  const { data: bottlenecks, isLoading: isLoadingBottlenecks } = useGetWorkflowBottlenecksQuery();
  const { data: trends, isLoading: isLoadingTrends } = 
    useGetWorkflowTrendsQuery({ time_period: filters.time_period || 'monthly', limit: 12 });
  const { data: rejections, isLoading: isLoadingRejections } = useGetWorkflowRejectionAnalysisQuery(filters);
  
  // API mutations
  const [generateReport, { isLoading: isGeneratingReport }] = useGenerateWorkflowAnalyticsReportMutation();
  
  // Handle tab change
  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };
  
  // Handle filter changes
  const handleFilterChange = (name: keyof WorkflowAnalyticsFilterParams, value: string | null | undefined) => {
    setFilters(prev => ({
      ...prev,
      [name]: value
    }));
  };
  
  // Handle generate report
  const handleGenerateReport = async () => {
    try {
      await generateReport({
        workflow_template: filters.workflow_template,
        time_period: filters.time_period || 'monthly',
        date_from: filters.date_from,
        date_to: filters.date_to,
        format: reportFormat,
        include_charts: true,
        include_bottleneck_analysis: true,
        include_rejection_analysis: true
      }).unwrap();
      
      // In a real application, we would handle the report URL here
      // For example, open it in a new window or download it
      alert('Report generated successfully. In a real application, this would download or open the report.');
    } catch (err) {
      console.error('Error generating report:', err);
    }
  };
  
  return (
    <Container maxWidth="lg">
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" gutterBottom>
          Workflow Analytics
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Analyze workflow performance metrics and identify bottlenecks.
        </Typography>
      </Box>
      
      {/* Filter section */}
      <Card sx={{ mb: 3 }}>
        <Box sx={{ p: 2, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="h6">Analytics Dashboard</Typography>
          <Button
            variant="outlined"
            startIcon={<FilterListIcon />}
            onClick={() => setShowFilters(!showFilters)}
          >
            {showFilters ? 'Hide Filters' : 'Show Filters'}
          </Button>
        </Box>
        
        {showFilters && (
          <Box sx={{ p: 2, pt: 0 }}>
            <Divider sx={{ my: 2 }} />
            
            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', md: '1fr 1fr 1fr 1fr' }, gap: 2 }}>
              <Box>
                <FormControl fullWidth size="small">
                  <InputLabel>Workflow Template</InputLabel>
                  <Select
                    value={filters.workflow_template || ''}
                    onChange={(e) => handleFilterChange('workflow_template', e.target.value)}
                    label="Workflow Template"
                  >
                    <MenuItem value="">All Templates</MenuItem>
                    {templates?.results.map((template) => (
                      <MenuItem key={template.id} value={template.id}>
                        {template.name}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Box>
              
              <Box>
                <FormControl fullWidth size="small">
                  <InputLabel>Time Period</InputLabel>
                  <Select
                    value={filters.time_period || 'monthly'}
                    onChange={(e) => handleFilterChange('time_period', e.target.value)}
                    label="Time Period"
                  >
                    <MenuItem value="daily">Daily</MenuItem>
                    <MenuItem value="weekly">Weekly</MenuItem>
                    <MenuItem value="monthly">Monthly</MenuItem>
                  </Select>
                </FormControl>
              </Box>
              
              <Box>
                <LocalizationProvider dateAdapter={AdapterDateFns}>
                  <DatePicker
                    label="From Date"
                    value={filters.date_from ? new Date(filters.date_from) : null}
                    onChange={(date) => handleFilterChange('date_from', date ? format(date, 'yyyy-MM-dd') : '')}
                    slotProps={{ 
                      textField: { size: 'small', fullWidth: true },
                      actionBar: {
                        actions: ['clear'],
                      },
                     }}
                  />
                </LocalizationProvider>
              </Box>
              
              <Box>
                <LocalizationProvider dateAdapter={AdapterDateFns}>
                  <DatePicker
                    label="To Date"
                    value={filters.date_to ? new Date(filters.date_to) : null}
                    onChange={(date) => handleFilterChange('date_to', date ? format(date, 'yyyy-MM-dd') : '')}
                    slotProps={{ 
                      textField: { size: 'small', fullWidth: true },
                      actionBar: {
                        actions: ['clear'],
                      }, 
                    }}
                  />
                </LocalizationProvider>
              </Box>
              
              <Box>
                <Button
                  variant="contained"
                  onClick={() => {
                    // Refetch data with new filters
                    // This will happen automatically due to RTK Query's dependency tracking
                  }}
                  fullWidth
                >
                  Apply Filters
                </Button>
              </Box>
            </Box>
          </Box>
        )}
      </Card>
      
      {/* Tabs */}
      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={tabValue} onChange={handleTabChange} aria-label="analytics tabs">
          <Tab icon={<AssessmentIcon />} label="Overview" {...a11yProps(0)} />
          <Tab icon={<TimelineIcon />} label="Trends" {...a11yProps(1)} />
          <Tab icon={<BarChartIcon />} label="Bottlenecks" {...a11yProps(2)} />
          <Tab icon={<PieChartIcon />} label="Rejections" {...a11yProps(3)} />
          <Tab icon={<BubbleChartIcon />} label="Reports" {...a11yProps(4)} />
        </Tabs>
      </Box>
      
      {/* Overview Tab */}
      <TabPanel value={tabValue} index={0}>
        {isLoadingAnalytics ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
            <CircularProgress />
          </Box>
        ) : (
          <Box>
            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 3 }}>
              {analytics?.map((item) => (
                <Box key={item.workflow_template}>
                  <Card>
                    <CardContent>
                      <Typography variant="h6" gutterBottom>
                        {item.template_name}
                      </Typography>
                      
                      <Divider sx={{ mb: 2 }} />
                      
                      <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
                        <Box>
                          <Typography variant="subtitle2" color="text.secondary">
                            Execution Count
                          </Typography>
                          <Typography variant="h5">
                            {item.execution_count}
                          </Typography>
                        </Box>
                        
                        <Box>
                          <Typography variant="subtitle2" color="text.secondary">
                            Avg. Completion Time
                          </Typography>
                          <Typography variant="h5">
                            {item.average_completion_time}
                          </Typography>
                        </Box>
                        
                        <Box>
                          <Typography variant="subtitle2" color="text.secondary">
                            Approval Rate
                          </Typography>
                          <Typography variant="h5">
                            {(item.approval_rate * 100).toFixed(1)}%
                          </Typography>
                        </Box>
                        
                        <Box>
                          <Typography variant="subtitle2" color="text.secondary">
                            SLA Compliance
                          </Typography>
                          <Typography variant="h5">
                            {(item.sla_compliance_rate * 100).toFixed(1)}%
                          </Typography>
                        </Box>
                      </Box>
                      
                      {item.bottleneck_level && (
                        <Box sx={{ mt: 2 }}>
                          <Typography variant="subtitle2" color="text.secondary">
                            Bottleneck
                          </Typography>
                          <Typography variant="body1">
                            Level {item.bottleneck_level}: {item.bottleneck_level_name}
                          </Typography>
                        </Box>
                      )}
                    </CardContent>
                  </Card>
                </Box>
              ))}
              
              {(!analytics || analytics.length === 0) && (
                <Box sx={{ gridColumn: '1 / -1' }}>
                  <Paper sx={{ p: 3, textAlign: 'center' }}>
                    <Typography variant="body1">
                      No analytics data available for the selected filters.
                    </Typography>
                  </Paper>
                </Box>
              )}
            </Box>
          </Box>
        )}
      </TabPanel>
      
      {/* Trends Tab */}
      <TabPanel value={tabValue} index={1}>
        {isLoadingTrends ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
            <CircularProgress />
          </Box>
        ) : (
          <Box>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Trend Analysis
              </Typography>
              
              <Divider sx={{ mb: 2 }} />
              
              <Typography variant="body1" sx={{ textAlign: 'center', py: 3 }}>
                In a production environment, this would display interactive charts showing trends over time.
              </Typography>
              
              {trends?.map((trend) => (
                <Box key={trend.template_id} sx={{ mb: 3 }}>
                  <Typography variant="subtitle1" fontWeight="bold">
                    {trend.template_name}
                  </Typography>
                  
                  <Box sx={{ 
                    height: '200px', 
                    bgcolor: '#f5f5f5', 
                    borderRadius: '4px', 
                    p: 2,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center'
                  }}>
                    <Typography variant="body2" color="text.secondary">
                      Chart placeholder: Showing data for {trend.time_periods.length} time periods
                    </Typography>
                  </Box>
                </Box>
              ))}
            </Paper>
          </Box>
        )}
      </TabPanel>
      
      {/* Bottlenecks Tab */}
      <TabPanel value={tabValue} index={2}>
        {isLoadingBottlenecks ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
            <CircularProgress />
          </Box>
        ) : (
          <Box>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Bottleneck Analysis
              </Typography>
              
              <Divider sx={{ mb: 2 }} />
              
              <Typography variant="body1" sx={{ textAlign: 'center', py: 3 }}>
                In a production environment, this would display heat maps and charts showing bottlenecks in workflows.
              </Typography>
              
              {bottlenecks?.map((bottleneck) => (
                <Box key={bottleneck.template_id} sx={{ mb: 3 }}>
                  <Typography variant="subtitle1" fontWeight="bold">
                    {bottleneck.template_name}
                  </Typography>
                  
                  <Box sx={{ 
                    height: '200px', 
                    bgcolor: '#f5f5f5', 
                    borderRadius: '4px', 
                    p: 2,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center'
                  }}>
                    <Typography variant="body2" color="text.secondary">
                      Chart placeholder: Showing {bottleneck.bottlenecks.length} bottleneck levels
                    </Typography>
                  </Box>
                </Box>
              ))}
            </Paper>
          </Box>
        )}
      </TabPanel>
      
      {/* Rejections Tab */}
      <TabPanel value={tabValue} index={3}>
        {isLoadingRejections ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
            <CircularProgress />
          </Box>
        ) : (
          <Box>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Rejection Analysis
              </Typography>
              
              <Divider sx={{ mb: 2 }} />
              
              <Typography variant="body1" sx={{ textAlign: 'center', py: 3 }}>
                In a production environment, this would display word clouds and charts showing rejection reasons.
              </Typography>
              
              {rejections?.map((rejection) => (
                <Box key={rejection.workflow_template} sx={{ mb: 3 }}>
                  <Typography variant="subtitle1" fontWeight="bold">
                    {rejection.template_name}
                  </Typography>
                  
                  <Box sx={{ 
                    height: '200px', 
                    bgcolor: '#f5f5f5', 
                    borderRadius: '4px', 
                    p: 2,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center'
                  }}>
                    <Typography variant="body2" color="text.secondary">
                      Chart placeholder: Showing {rejection.rejection_categories.length} rejection categories
                    </Typography>
                  </Box>
                </Box>
              ))}
            </Paper>
          </Box>
        )}
      </TabPanel>
      
      {/* Reports Tab */}
      <TabPanel value={tabValue} index={4}>
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Generate Reports
          </Typography>
          
          <Divider sx={{ mb: 2 }} />
          
          <Box sx={{ maxWidth: '600px', mx: 'auto' }}>
            <Box sx={{ mb: 3 }}>
              <Typography variant="subtitle1" gutterBottom>
                Report Options
              </Typography>
              
              <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' }, gap: 2, mb: 2 }}>
                <FormControl fullWidth>
                  <InputLabel>Report Format</InputLabel>
                  <Select
                    value={reportFormat}
                    onChange={(e) => setReportFormat(e.target.value as 'pdf' | 'excel' | 'html')}
                    label="Report Format"
                  >
                    <MenuItem value="pdf">PDF</MenuItem>
                    <MenuItem value="excel">Excel</MenuItem>
                    <MenuItem value="html">HTML</MenuItem>
                  </Select>
                </FormControl>
              </Box>
            </Box>
            
            <Button
              variant="contained"
              fullWidth
              onClick={handleGenerateReport}
              disabled={isGeneratingReport}
            >
              {isGeneratingReport ? <CircularProgress size={24} /> : 'Generate Report'}
            </Button>
          </Box>
        </Paper>
      </TabPanel>
    </Container>
  );
};

export default WorkflowAnalyticsDashboard;