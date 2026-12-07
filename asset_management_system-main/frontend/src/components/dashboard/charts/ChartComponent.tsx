import React, { useState, useEffect } from 'react';
import html2canvas from "html2canvas";

import {
  BarChart,
  Bar,
  PieChart,
  Pie,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Cell
} from 'recharts';
import {
  Card,
  CardHeader,
  CardContent,
  Typography,
  CircularProgress,
  Box,
  IconButton,
  Menu,
  MenuItem,
  Divider,
  useTheme,
  alpha,
  FormControl,
  Select,
  SelectChangeEvent,
  Button
} from '@mui/material';
import {
  MoreVert as MoreVertIcon,
  Refresh as RefreshIcon,
  FileDownload as FileDownloadIcon
} from '@mui/icons-material';
import dashboardService, {
  ChartData,
  ChartDataPoint,
  AllowedChart
} from '../../../services/dashboardService';
import { AssetFilters } from '../../../services/assetStatusService';
import { imageExportToPng } from '@/utils/helpers';
import { getErrorMessage } from '@/utils/errorUtils';
import jsPDF from 'jspdf';

// Props interface
interface ChartComponentProps {
  chartType: string;
  title: string;
  filters?: AssetFilters | Record<string, string | number | boolean>;
  onExport?: (format: string) => void;
  refreshInterval?: number;
  chart?: AllowedChart;
}

// Props interface for PieChartWithDataMsg
interface Props {
  validatedData: ChartDataPoint[];
  no_data_msg: string;
  handleRefresh: () => void;
  isExporting?: boolean;
}

// Asset chart types
type AssetChartType = 'asset_condition' | 'asset_location' | 'asset_category' | 'department' | 'asset_status_breakdown' | 'asset_asset_status';

// Chart colors
const CHART_COLORS = [
  '#8884d8',
  '#82ca9d',
  '#ffc658',
  '#ff8042',
  '#0088fe',
  '#00c49f',
  '#ffbb28',
  '#8dd1e1',
  '#d084d0',
  '#4CAF50',
  '#8BC34A',
  '#FFC107',
  '#F44336',
  '#9E9E9E',
  '#FF9800',
  '#2196F3',
  '#795548',
  '#607D8B'
];

// Reusable const for validating data length and showing message
const renderNoDataMessage = (message: string, handleRefresh: () => void) => (
  <Box
    sx={{
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
      alignItems: 'center',
      height: 300,
      width: '100%',
      gap: 2
    }}
  >
    <Typography variant="body1" color="text.secondary">
      {message}
    </Typography>
    <Button
      variant="outlined"
      size="small"
      onClick={handleRefresh}
      startIcon={<RefreshIcon />}
    >
      Refresh
    </Button>
  </Box>
);

// Format given value for display (convert snake_case to Title Case)
const formatText = (key: string | null) => {

  if (!key) return key; // handle null/undefined/empty
  return key
    .split('_')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
};

const PieChartWithDataMsg: React.FC<Props> = ({ validatedData, no_data_msg, handleRefresh, isExporting }) => {
  // Validate that we have array data for the pie chart
  if (!Array.isArray(validatedData) || validatedData.length === 0) {
    return renderNoDataMessage(no_data_msg, handleRefresh);
  }

  return (
    <Box height={340}>
    <ResponsiveContainer width="100%" height="100%">
      <PieChart margin={{ top: 20, right: 30, bottom: 20, left: 30 }}>
        <Pie
          isAnimationActive={!isExporting}
          data={validatedData}
          cx="50%"
          cy="50%"
          labelLine={false}
          outerRadius={90}
          fill="#8884d8"
          dataKey="value"
          nameKey="label"
          label={(props) => {
            const { percent } = props as { percent?: number };
            // Only show percentage to avoid overflow
            return percent ? `${(percent * 100).toFixed(0)}%` : '0%';
          }}
        >
          {validatedData.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
          ))}
        </Pie>
        <Tooltip formatter={(value, name) => [`${value}`, formatText(name as string) || 'Count']} />
        <Legend
          wrapperStyle={{
            paddingTop: '10px',
            fontSize: '14px'
          }}
          iconSize={8}
          formatter={(value) => formatText(value as string)}
        />
      </PieChart>
    </ResponsiveContainer>
    </Box>
  );
};

const StackBarChartWithDataMsg: React.FC<Props> = ({ validatedData, no_data_msg, handleRefresh, isExporting }) => {
  // Dynamic stacked bar chart that handles any keys from API
  if (!Array.isArray(validatedData) || validatedData.length === 0) {
    return renderNoDataMessage(no_data_msg, handleRefresh);
  }

  // Extract all possible data keys dynamically (excluding 'label')
  const allKeys = new Set<string>();
  validatedData.forEach(item => {
    Object.keys(item).forEach(key => {
      if (key !== 'label' && key !== 'value') {
        allKeys.add(key);
      }
    });
  });

  const dataKeys = Array.from(allKeys);

  // Transform data for dynamic stacked bar chart
  const dynamicStackedData = validatedData.map(item => {
    const transformedItem: any = { label: item.label };
    dataKeys.forEach(key => {
      transformedItem[key] = item[key] || 0;
    });
    return transformedItem;
  });

  // Generate colors for each data key
  const getBarColor = (index: number) => CHART_COLORS[index % CHART_COLORS.length];

  return (
    <Box height={340}>
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={dynamicStackedData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis
          dataKey="label"
          tick={{ fontSize: 12 }}
          tickFormatter={(value: string | number) => formatText(value as string) || 'Unknown'}
        />
        <YAxis />
        <Tooltip
          formatter={(value: string | number, name: string) => [`${value}`, formatText(name)]}
          labelFormatter={(label: string) => formatText(label) || 'Unknown'}
        />
        <Legend />
        {dataKeys.map((key, index) => (
          <Bar
            isAnimationActive={!isExporting}
            key={key}
            dataKey={key}
            stackId="a"
            name={formatText(key)}
            fill={getBarColor(index)}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
    </Box>
  );
 }

const ChartComponent: React.FC<ChartComponentProps> = ({
  chartType,
  title,
  filters,
  onExport,
  refreshInterval = 300, // Default 5 minutes
  chart
}) => {
  const theme = useTheme();
  const [chartData, setChartData] = useState<ChartData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [isExporting, setIsExporting] = useState(false);
  
  // Menu open state
  const open = Boolean(anchorEl);
  
  // Handle menu open
  const handleMenuClick = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };
  
  // Handle menu close
  const handleMenuClose = () => {
    setAnchorEl(null);
  };
  
  // Handle export
  const handleExport = async (format: string) => {
    if (onExport) {
      handleMenuClose();
      onExport(format);
    } else {
      try {
        setIsExporting(true);

        await new Promise(resolve => requestAnimationFrame(resolve));
        await new Promise(resolve => setTimeout(resolve, 50));

        const element = document.getElementById(`chart-export-${chartType}`);

        if (!element) {
          console.error("Chart container not found");
          return;
        }

        // Capture chart as PNG using html2canvas
        const canvas = await html2canvas(element, {
          scale: 2,
          backgroundColor: "#ffffff",
          useCORS: true,
        });

        const imgBase64 = canvas.toDataURL("image/png");

        if (format === 'png') {
          imageExportToPng(imgBase64, chartType);
        } else if (format === 'pdf') {
          const pdf = new jsPDF({
            orientation: 'landscape',
            unit: 'px',
            format: 'a4',
          });

          const pdfWidth = pdf.internal.pageSize.getWidth();
          const pdfHeight = pdf.internal.pageSize.getHeight();

          const imgRatio = canvas.width / canvas.height;
          let imgWidth = pdfWidth;
          let imgHeight = imgWidth / imgRatio;

          if (imgHeight > pdfHeight) {
            imgHeight = pdfHeight;
            imgWidth = imgHeight * imgRatio;
          }

          const x = (pdfWidth - imgWidth) / 2;
          const y = (pdfHeight - imgHeight) / 2;

          pdf.addImage(imgBase64, 'PNG', x, y, imgWidth, imgHeight);
          pdf.save(`${chartType}_${Date.now()}.pdf`);
        } else {
          // Fallback: download PNG
          imageExportToPng(imgBase64, chartType);
        }
      } catch (err) {
        console.error("Export error:", err);
        setError("Failed to export chart");
      } finally {
        setIsExporting(false);
        handleMenuClose();
      }
    }
  };

  // Load chart data
  const loadChartData = () => {
    setLoading(true);
    setError(null);
    
    // If this is the asset status chart and a different asset chart type is selected,
    // load data for the selected asset chart type instead
    const effectiveChartType = chartType;
    
    // Use filters as params
    const params = { ...filters };
    
    // Use chart category if available, otherwise fallback to 'asset'
    const chartCategory = chart?.chart || 'asset';
    
    dashboardService.getChartData(chartCategory, effectiveChartType, params)
      .then(response => {
        
        // Validate chart data
        if (!response.data) {
          console.error(`Empty data received for ${effectiveChartType}`);
          setError('No data available for this chart');
          setLoading(false);
          return;
        }
        
        setChartData(response.data);
        setLastUpdated(new Date().toLocaleTimeString());

        setLoading(false);
      })
      .catch(err => {
        console.error(`Error loading ${effectiveChartType} chart data:`, err);
        setError(getErrorMessage(err, 'Failed to load chart data'));
        setLoading(false);
      });
  };
  
  // Handle refresh
  const handleRefresh = () => {
    loadChartData();
  };
  
  // Load data on mount and when dependencies change
  useEffect(() => {
    loadChartData();
    
    // Set up auto-refresh
    const interval = setInterval(() => {
      loadChartData();
    }, refreshInterval * 1000);
    
    // Clean up interval on unmount
    return () => clearInterval(interval);
  }, [chartType, JSON.stringify(filters), refreshInterval, chart?.chart]);
  
  // Render appropriate chart based on chart type
  const renderChart = () => {
    if (!chartData || !chartData.data) {
      console.error('Chart data is missing or invalid:', chartData);
      return (
        <Box
          sx={{
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
            height: 300,
            width: '100%',
            gap: 2
          }}
        >
          <Typography variant="body1" color="text.secondary">
            Invalid chart data
          </Typography>
          <Button
            variant="outlined"
            size="small"
            onClick={handleRefresh}
            startIcon={<RefreshIcon />}
          >
            Retry
          </Button>
        </Box>
      );
    }
    
    // We'll handle data validation in a more robust way below
    
    // For disposalMetrics and transferMetrics, we expect an object with specific properties
    if ((chartType === 'disposalMetrics' || chartType === 'transferMetrics') &&
        (Array.isArray(chartData.data) || typeof chartData.data !== 'object')) {
      console.error(`Chart data for ${chartType} is not an object:`, chartData.data);
      return (
        <Box
          sx={{
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
            height: 300,
            width: '100%',
            gap: 2
          }}
        >
          <Typography variant="body1" color="text.secondary">
            Invalid chart data format for {chartType}
          </Typography>
          <Button
            variant="outlined"
            size="small"
            onClick={handleRefresh}
            startIcon={<RefreshIcon />}
          >
            Retry
          </Button>
        </Box>
      );
    }
    
    if (Array.isArray(chartData.data) && chartData.data.length === 0) {
      return (
        <Box
          sx={{
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
            height: 300,
            width: '100%',
            gap: 2
          }}
        >
          <Typography variant="body1" color="text.secondary">
            No data available for this chart
          </Typography>
          <Button
            variant="outlined"
            size="small"
            onClick={handleRefresh}
            startIcon={<RefreshIcon />}
          >
            Refresh
          </Button>
        </Box>
      );
    }
    
    // Ensure data is in the correct format for all chart types
    let validatedData: ChartDataPoint[] = [];
    
    if (Array.isArray(chartData.data)) {
      validatedData = chartData.data;
    } else if (typeof chartData.data === 'object' && chartData.data !== null) {
      // Try to convert object to array if possible
      
      // If it's an object with a data property that's an array, use that
      if ('data' in chartData.data && Array.isArray(chartData.data.data)) {
        validatedData = chartData.data.data;
      } else {
        // Otherwise, create an array with one item per key
        validatedData = Object.entries(chartData.data).map(([key, value]) => ({
          label: key,
          value: typeof value === 'number' ? value : 0
        }));
      }
    }
    
    // Use effectiveChartType to determine which chart to render
    const effectiveChartType = chartType;
        
    switch (effectiveChartType) {
      case 'asset_asset_status':
        // return (
        //   <ResponsiveContainer width="100%" height={300}>
        //     <PieChart>
        //       <Pie
        //         data={validatedData}
        //         cx="50%"
        //         cy="50%"
        //         labelLine={true}
        //         outerRadius={80}
        //         fill="#8884d8"
        //         dataKey="value"
        //         nameKey="label"
        //         label={(props) => {
        //           const { name, percent } = props as { name: string; percent?: number };
        //           // Format label with name and percentage
        //           return name ? `${name}: ${(percent ? (percent * 100).toFixed(0) : 0)}%` : 'Unknown';
        //         }}
        //       >
        //         {validatedData.map((entry, index) => (
        //           <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
        //         ))}
        //       </Pie>
        //       <Tooltip formatter={(value) => [`${value}`, 'Count']} />
        //       <Legend />
        //     </PieChart>
        //   </ResponsiveContainer>
        // );

        return (<PieChartWithDataMsg validatedData={validatedData}
                  no_data_msg="No asset data by status available"
                  handleRefresh={handleRefresh}
                  isExporting={isExporting}
                />);
        
      case 'asset_condition':
        return (<PieChartWithDataMsg validatedData={validatedData}
                  no_data_msg="No asset data by condition available"
                  handleRefresh={handleRefresh}
                  isExporting={isExporting}
                />);
        
      case 'asset_location':
        // return (
        //   <ResponsiveContainer width="100%" height={300}>
        //     <BarChart data={validatedData}>
        //       <CartesianGrid strokeDasharray="3 3" />
        //       <XAxis
        //         dataKey="label"
        //         tick={{ fontSize: 12 }}
        //         tickFormatter={(value) => value || 'Unknown'}
        //       />
        //       <YAxis />
        //       <Tooltip
        //         formatter={(value) => [`${value}`, 'Count']}
        //         labelFormatter={(label) => label || 'Unknown'}
        //       />
        //       <Legend />
        //       <Bar dataKey="value" name="Count" fill="#ffc658" />
        //     </BarChart>
        //   </ResponsiveContainer>
        // );
        return (<PieChartWithDataMsg validatedData={validatedData}
                  no_data_msg="No asset data by location available"
                  handleRefresh={handleRefresh}
                  isExporting={isExporting}
                />);
        
      case 'asset_category':
        // return (
        //   <ResponsiveContainer width="100%" height={300}>
        //     <BarChart data={validatedData}>
        //       <CartesianGrid strokeDasharray="3 3" />
        //       <XAxis
        //         dataKey="label"
        //         tick={{ fontSize: 12 }}
        //         tickFormatter={(value) => value || 'Unknown'}
        //       />
        //       <YAxis />
        //       <Tooltip
        //         formatter={(value) => [`${value}`, 'Count']}
        //         labelFormatter={(label) => label || 'Unknown'}
        //       />
        //       <Legend />
        //       <Bar
        //         dataKey="value"
        //         name="Count"
        //         fill="#ff8042"
        //       />
        //     </BarChart>
        //   </ResponsiveContainer>
        // );
        return (<PieChartWithDataMsg validatedData={validatedData}
                  no_data_msg="No asset data by category available"
                  handleRefresh={handleRefresh}
                  isExporting={isExporting}
                />);
      case 'department':
        return (<PieChartWithDataMsg validatedData={validatedData}
                  no_data_msg="No asset data by department available"
                  handleRefresh={handleRefresh}
                  isExporting={isExporting}
                />);
        
      case 'asset_status_breakdown':
        return (<PieChartWithDataMsg validatedData={validatedData}
                  no_data_msg="No asset data by location available"
                  handleRefresh={handleRefresh}
                  isExporting={isExporting}
                />);
        
      // Asset Status Trend chart case will be implemented later
      
      // case 'activitySLA':
      //   return (
      //     <ResponsiveContainer width="100%" height={300}>
      //       <BarChart data={validatedData}>
      //         <CartesianGrid strokeDasharray="3 3" />
      //         <XAxis
      //           dataKey="label"
      //           tick={{ fontSize: 12 }}
      //           tickFormatter={(value) => value || 'Unknown'}
      //         />
      //         <YAxis />
      //         <Tooltip
      //           formatter={(value) => [`${value}`, 'SLA Performance']}
      //           labelFormatter={(label) => label || 'Unknown'}
      //         />
      //         <Legend />
      //         <Bar dataKey="value" name="SLA Performance" fill="#8884d8" />
      //       </BarChart>
      //     </ResponsiveContainer>
      //   );
        
      case 'disposalMetrics': {
        
        // Create a simple array from the disposal metrics data
        const disposalData: ChartDataPoint[] = [];
        
        if (!Array.isArray(chartData.data) && typeof chartData.data === 'object' && chartData.data !== null) {
          // Add summary data
          if ('summary' in chartData.data && chartData.data.summary) {
            disposalData.push({
              label: 'Total Count',
              value: chartData.data.summary.totalCount || 0
            });
            
            if ('totalValue' in chartData.data.summary) {
              disposalData.push({
                label: 'Total Value',
                value: chartData.data.summary.totalValue || 0
              });
            }
          }
          
          // Add reason data if available
          if ('byReason' in chartData.data && Array.isArray(chartData.data.byReason)) {
            chartData.data.byReason.forEach(item => {
              if (item && typeof item === 'object' && 'reason' in item && 'count' in item) {
                disposalData.push({
                  label: item.reason || 'Unknown',
                  value: item.count || 0
                });
              }
            });
          }
        }
        
        if (disposalData.length === 0) {
          return (
            <Box
              sx={{
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center',
                alignItems: 'center',
                height: 300,
                width: '100%',
                gap: 2
              }}
            >
              <Typography variant="body1" color="text.secondary">
                No disposal metrics data available
              </Typography>
              <Button
                variant="outlined"
                size="small"
                onClick={handleRefresh}
                startIcon={<RefreshIcon />}
              >
                Refresh
              </Button>
            </Box>
          );
        }
        
        return (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={disposalData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="label"
                tick={{ fontSize: 12 }}
                tickFormatter={(value: string | number) => value || 'Unknown'}
              />
              <YAxis />
              <Tooltip
                formatter={(value: string | number) => [`${value}`, 'Count']}
                labelFormatter={(label: string) => label || 'Unknown'}
              />
              <Legend />
              <Bar dataKey="value" name="Count" fill="#82ca9d" />
            </BarChart>
          </ResponsiveContainer>
        );
      }
        
      case 'transferMetrics': {
        
        // Create a simple array from the transfer metrics data
        const transferData: ChartDataPoint[] = [];
        
        if (!Array.isArray(chartData.data) && typeof chartData.data === 'object' && chartData.data !== null) {
          // Add summary data
          if ('summary' in chartData.data && chartData.data.summary) {
            transferData.push({
              label: 'Total Count',
              value: chartData.data.summary.totalCount || 0
            });
          }
          
          // Add type data if available
          if ('byType' in chartData.data && Array.isArray(chartData.data.byType)) {
            chartData.data.byType.forEach(item => {
              if (item && typeof item === 'object' && 'type' in item && 'count' in item) {
                transferData.push({
                  label: item.type || 'Unknown',
                  value: item.count || 0
                });
              }
            });
          }
        }
        
        if (transferData.length === 0) {
          return (
            <Box
              sx={{
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center',
                alignItems: 'center',
                height: 300,
                width: '100%',
                gap: 2
              }}
            >
              <Typography variant="body1" color="text.secondary">
                No transfer metrics data available
              </Typography>
              <Button
                variant="outlined"
                size="small"
                onClick={handleRefresh}
                startIcon={<RefreshIcon />}
              >
                Refresh
              </Button>
            </Box>
          );
        }
        
        return (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={transferData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="label"
                tick={{ fontSize: 12 }}
                tickFormatter={(value: string | number) => value || 'Unknown'}
              />
              <YAxis />
              <Tooltip
                formatter={(value: string | number) => [`${value}`, 'Count']}
                labelFormatter={(label: string) => label || 'Unknown'}
              />
              <Legend />
              <Bar dataKey="value" name="Count" fill="#82ca9d" />
            </BarChart>
          </ResponsiveContainer>
        );
      }
      
      // Asset Transfer Charts
      case 'source_location': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer by source location data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }

      case 'source_category': {
        
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer by source Category data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'source_department': {
         return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer by source department data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'destination_location': {
         return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer by destination location data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'assetTransfer_destinationCategory': {
         return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer by destination Category data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'destination_department': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer by destination department data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'at_asset_status': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer by asset status data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'at_status': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer by asset transfer status data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'transfer_cost_source_category': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer cost by source category data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'transfer_cost_source_department': {
         return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No transfer cost by source department data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      // Workflow Charts
      case 'workflowDepartment': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No pending approvals by department workflow data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'user_role': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No pending approvals by userrole workflow data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'request_type': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No pending approvals by request type workflow data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'pending_and_approved': {
        return(<StackBarChartWithDataMsg validatedData={validatedData}
                             no_data_msg="No pending or approved workflow data available"
                             handleRefresh={handleRefresh}
                             isExporting={isExporting}
                            />);      
      }

      //Asset Disposal Charts
      case 'disposal_location': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No asset disposal by location data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'disposal_category': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No asset disposal by category data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'disposal_department': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No asset disposal by department data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'disposal_asset_status': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No asset disposal by asset status data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'consolidated_category': {
      return(<PieChartWithDataMsg validatedData={validatedData}
                             no_data_msg="No asset disposal price difference by category data available"
                             handleRefresh={handleRefresh}
                             isExporting={isExporting}
                            />);      
      }
      case 'consolidated_location': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No asset disposal price difference by location data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'consolidated_department': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No asset disposal price difference by department data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      // Audit Breakdown
      case 'breakdown_audit_status': {
        return (<StackBarChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No asset wise audit status breakdown data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'breakdown_audit_request': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No audit request status breakdown data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      // Activity
      case 'status_activity_type': {
        return (<StackBarChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No activity status by activity type data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'status_user_group': {
        return (<StackBarChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No activity status by user group data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'sla': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No activity by SLA compliance data available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      // Total Cost Breakdown
      case 'activity_type': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No cost data by activity type available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      case 'user_group': {
        return (<PieChartWithDataMsg validatedData={validatedData}
                              no_data_msg="No cost data by user group available"
                              handleRefresh={handleRefresh}
                              isExporting={isExporting}
                            />);
      }
      default:
        // Default to bar chart
        try {
          return (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={validatedData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="label"
                  tick={{ fontSize: 12 }}
                  tickFormatter={(value: string | number) => value || 'Unknown'}
                />
                <YAxis />
                <Tooltip
                  formatter={(value: number | string) => [`${value}`, 'Value']}
                  labelFormatter={(label: string) => label || 'Unknown'}
                />
                <Legend />
                <Bar dataKey="value" name="Value" fill="#8884d8" />
              </BarChart>
            </ResponsiveContainer>
          );
        } catch (error) {
          console.error('Error rendering default chart:', error, chartData);
          return (
            <Box
              sx={{
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'center',
                alignItems: 'center',
                height: 300,
                width: '100%',
                gap: 2
              }}
            >
              <Typography variant="body1" color="error">
                Error rendering chart
              </Typography>
              <Button
                variant="outlined"
                size="small"
                onClick={handleRefresh}
                startIcon={<RefreshIcon />}
              >
                Retry
              </Button>
            </Box>
          );
        }
    }
  };
  
  return (
    <Card
      elevation={0}
      sx={{
        borderRadius: 2,
        border: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
        overflow: 'hidden',
        height: '100%',
        transition: 'transform 0.2s ease-in-out, box-shadow 0.2s ease-in-out',
        '&:hover': {
          transform: 'translateY(-4px)',
          boxShadow: theme.shadows[2],
        },
      }}
    >
      <CardHeader
        title={
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%' }}>
            <Typography variant="h6" sx={{ fontWeight: 600 }}>
              {title}
            </Typography>      
          </Box>
        }
        action={
          <>
            <IconButton aria-label="refresh" onClick={handleRefresh}>
              <RefreshIcon />
            </IconButton>
            <IconButton
              aria-label="more"
              id={`${chartType}-menu-button`}
              aria-controls={open ? `${chartType}-menu` : undefined}
              aria-expanded={open ? 'true' : undefined}
              aria-haspopup="true"
              onClick={handleMenuClick}
            >
              <MoreVertIcon />
            </IconButton>
            <Menu
              id={`${chartType}-menu`}
              anchorEl={anchorEl}
              open={open}
              onClose={handleMenuClose}
              MenuListProps={{
                'aria-labelledby': `${chartType}-menu-button`,
              }}
            >
              <MenuItem onClick={() => handleExport('png')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as PNG
              </MenuItem>
              <MenuItem onClick={() => handleExport('pdf')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as PDF
              </MenuItem>
              {/* <Divider />
              <MenuItem onClick={() => handleExport('csv')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as CSV
              </MenuItem>
              <MenuItem onClick={() => handleExport('excel')}>
                <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                Export as Excel
              </MenuItem> */}
            </Menu>
          </>
        }
        sx={{
          backgroundColor: alpha(theme.palette.primary.main, 0.05),
          borderBottom: `1px solid ${alpha(theme.palette.divider, 0.1)}`
        }}
      />
      <CardContent sx={{ p: 3 }}>
        {loading ? (
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              height: 300,
              width: '100%'
            }}
          >
            <CircularProgress />
          </Box>
        ) : error ? (
          <Box
            sx={{
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              height: 300,
              width: '100%',
              gap: 2
            }}
          >
            <Typography color="error">{error}</Typography>
            <Button
              variant="outlined"
              size="small"
              onClick={handleRefresh}
              startIcon={<RefreshIcon />}
            >
              Retry
            </Button>
          </Box>
        ) : (
          <>
          {/* WRAPPER ADDED */}
            <Box id={`chart-export-${chartType}`} style={{ background: "#fff", padding: 20 }}>
              {renderChart()}
            </Box>
            {lastUpdated && (
              <Typography
                variant="caption"
                sx={{
                  display: 'block',
                  textAlign: 'right',
                  mt: 2,
                  color: theme.palette.text.secondary
                }}
              >
                Last updated: {lastUpdated}
              </Typography>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
};

export default ChartComponent;