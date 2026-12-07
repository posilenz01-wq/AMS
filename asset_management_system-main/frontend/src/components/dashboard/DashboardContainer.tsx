import React, { useState, useMemo, useLayoutEffect } from 'react';
import {
  Box,
  Typography,
  CircularProgress,
  ToggleButtonGroup,
  ToggleButton,
  Button,
  Menu,
  MenuItem,
  IconButton,
  useTheme,
  Tabs,
  Tab,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Alert,
  Fab,
  Card,
  CardContent,
  CardHeader,
  Tooltip,
} from '@mui/material';
import {
  ViewModule as GridViewIcon,
  ViewList as ListViewIcon,
  Refresh as RefreshIcon,
  FileDownload as FileDownloadIcon,
  MoreVert as MoreVertIcon,
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
} from '@mui/icons-material';
import {
  useGetDashboardsQuery,
  useCreateDashboardMutation,
  useUpdateDashboardMutation,
  useDeleteDashboardMutation,
  useGetWidgetsQuery,
  useDeleteWidgetMutation,
} from '../../store/api/dashboardApi';
import { useNavigate } from 'react-router-dom';
import { CreateDashboardRequest, DashboardWidget } from '../../types/dashboard.types';
import { useToast } from '../common/Toast/ToastProvider';
import WidgetBuilderModal from './WidgetBuilder/WidgetBuilderModal';
import DynamicChart from './charts/DynamicChart';
import ConfirmDialog from '../common/ConfirmDialog';
import DashboardMetricsContainer from './metrics/DashboardMetricsContainer';
import html2canvas from "html2canvas";
import { imageExportToPng } from '../../utils/helpers';
import jsPDF from 'jspdf';
import './DashboardContainer.css';

const DashboardContainer: React.FC = () => {
  const theme = useTheme();
  const { showToast } = useToast();
  const navigate = useNavigate();

  // State
  const [selectedDashboardIndex, setSelectedDashboardIndex] = useState(0);
  const [layout, setLayout] = useState<string>('grid');
  const [widgetBuilderOpen, setWidgetBuilderOpen] = useState(false);
  const [editingWidget, setEditingWidget] = useState<DashboardWidget | null>(null);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [widgetToDelete, setWidgetToDelete] = useState<DashboardWidget | null>(null);
  const [dashboardDeleteConfirmOpen, setDashboardDeleteConfirmOpen] = useState(false);
  const [dashboardToDelete, setDashboardToDelete] = useState<string | null>(null);
  const [exportMenuAnchorEl, setExportMenuAnchorEl] = useState<null | HTMLElement>(null);
  const [widgetMenuAnchorEl, setWidgetMenuAnchorEl] = useState<null | HTMLElement>(null);
  const [selectedWidgetForMenu, setSelectedWidgetForMenu] = useState<DashboardWidget | null>(null);
  const [chartDownloadMenuAnchorEl, setChartDownloadMenuAnchorEl] = useState<null | HTMLElement>(null);
  const [selectedWidgetForDownload, setSelectedWidgetForDownload] = useState<DashboardWidget | null>(null);
  const [dashboardDialogOpen, setDashboardDialogOpen] = useState(false);
  const [dashboardDialogMode, setDashboardDialogMode] = useState<'create' | 'edit'>('create');
  
  const [deletionInProgress, setDeletionInProgress] = useState(false);

  const [formData, setFormData] = useState<CreateDashboardRequest>({
    name: '',
    description: '',
  });


  // API hooks
  const {
    data: dashboardsData,
    isLoading: dashboardsLoading,
    error: dashboardsError,
    refetch: refetchDashboards,
  } = useGetDashboardsQuery({ page: 1, limit: 50 });

  const [createDashboard, { isLoading: isCreating }] = useCreateDashboardMutation();
  const [updateDashboard, { isLoading: isUpdating }] = useUpdateDashboardMutation();
  const [deleteDashboard, { isLoading: isDeleting }] = useDeleteDashboardMutation();
  const [deleteWidget] = useDeleteWidgetMutation();

  const dashboards = dashboardsData?.results || [];
  const selectedDashboard = dashboards[selectedDashboardIndex];

  // Get widgets for selected dashboard
  const {
    data: widgets = [],
    isLoading: widgetsLoading,
    error: widgetsError,
    refetch: refetchWidgets,
  } = useGetWidgetsQuery(
    { dashboardId: deletionInProgress ? '' : selectedDashboard?.id || '' },
    { skip: !selectedDashboard?.id || deletionInProgress }
  );


  // Memoized filtered widgets to ensure only current dashboard widgets are rendered
  const currentDashboardWidgets = useMemo(() => {
    if (deletionInProgress) return [];
    if (!selectedDashboard?.id || !widgets.length) return [];
    return widgets.filter((widget) => widget.dashboard === selectedDashboard.id);
  }, [widgets, selectedDashboard?.id, deletionInProgress]);


  // Menu handlers
  const exportMenuOpen = Boolean(exportMenuAnchorEl);
  const widgetMenuOpen = Boolean(widgetMenuAnchorEl);
  const chartDownloadMenuOpen = Boolean(chartDownloadMenuAnchorEl);

  const handleExportMenuClick = (event: React.MouseEvent<HTMLElement>) => {
    setExportMenuAnchorEl(event.currentTarget);
  };

  const handleExportMenuClose = () => {
    setExportMenuAnchorEl(null);
  };

  const handleWidgetMenuClick = (event: React.MouseEvent<HTMLElement>, widget: DashboardWidget) => {
    event.stopPropagation();
    setSelectedWidgetForMenu(widget);
    setWidgetMenuAnchorEl(event.currentTarget);
  };

  const handleWidgetMenuClose = () => {
    setWidgetMenuAnchorEl(null);
    setSelectedWidgetForMenu(null);
  };

  const handleChartDownloadMenuClick = (event: React.MouseEvent<HTMLElement>, widget: DashboardWidget) => {
    event.stopPropagation();
    setSelectedWidgetForDownload(widget);
    setChartDownloadMenuAnchorEl(event.currentTarget);
  };

  const handleChartDownloadMenuClose = () => {
    setChartDownloadMenuAnchorEl(null);
    setSelectedWidgetForDownload(null);
  };

  // Layout change handler
  const handleLayoutChange = (
    _event: React.MouseEvent<HTMLElement>,
    newLayout: string | null
  ) => {
    if (newLayout !== null) {
      setLayout(newLayout);
    }
  };
  useLayoutEffect(() => {
    const returnTo = sessionStorage.getItem('workflow_approval_returnTo');
    if (returnTo) {
      navigate(returnTo);
    } 
  }, [layout]);

  // Tab change handler
  const handleTabChange = (_event: React.SyntheticEvent, newValue: number) => {
    setSelectedDashboardIndex(newValue);
    // Clear any open menus when switching tabs
    setWidgetMenuAnchorEl(null);
    setSelectedWidgetForMenu(null);
    setExportMenuAnchorEl(null);
  };

  // Dashboard handlers (create/edit)
  const handleSaveDashboard = async () => {
    if (!formData.name.trim()) {
      showToast('Dashboard name is required', 'error');
      return;
    }

    try {
      if (dashboardDialogMode === 'create') {
        await createDashboard(formData).unwrap();
        showToast('Dashboard created successfully', 'success');
      } else {
        if (!selectedDashboard) return;
        await updateDashboard({
          id: selectedDashboard.id,
          dashboard: formData,
        }).unwrap();
        showToast('Dashboard updated successfully', 'success');
      }
      
      setDashboardDialogOpen(false);
      setFormData({ name: '', description: '' });
      refetchDashboards();
    } catch (error) {
      console.error(`Failed to ${dashboardDialogMode} dashboard:`, error);
      showToast(`Failed to ${dashboardDialogMode} dashboard`, 'error');
    }
  };

  // Edit dashboard handlers
  const handleEditDashboard = () => {
    if (!selectedDashboard) return;
    setFormData({
      name: selectedDashboard.name,
      description: selectedDashboard.description || '',
    });
    setDashboardDialogMode('edit');
    setDashboardDialogOpen(true);
    handleExportMenuClose();
  };

  const handleOpenCreateDashboard = () => {
    setFormData({ name: '', description: '' });
    setDashboardDialogMode('create');
    setDashboardDialogOpen(true);
  };

  // Delete dashboard handlers
  const handleDeleteDashboardClick = () => {
    if (!selectedDashboard) return;
    setDashboardToDelete(selectedDashboard.id);
    setDashboardDeleteConfirmOpen(true);
    handleExportMenuClose();
  };

  const handleConfirmDeleteDashboard = async () => {
    if (!dashboardToDelete) return;

    // Stop any further widget-data/requests while deletion is in progress.
    setDeletionInProgress(true);

    try {
      await deleteDashboard(dashboardToDelete).unwrap();
      showToast('Dashboard deleted successfully', 'success');
      setDashboardDeleteConfirmOpen(false);
      setDashboardToDelete(null);
      await refetchDashboards();
      // Reset to first tab if current tab was deleted
      if (selectedDashboardIndex >= dashboards.length - 1) {
        setSelectedDashboardIndex(0);
      }
    } catch (error) {
      console.error('Failed to delete dashboard:', error);
      showToast('Failed to delete dashboard', 'error');
    } finally {
      setDeletionInProgress(false);
    }
  };


  // Widget handlers
  const handleWidgetSaved = () => {
    refetchWidgets();
    setWidgetBuilderOpen(false);
    setEditingWidget(null);
  };

  const handleEditWidget = (widget: DashboardWidget) => {
    setEditingWidget(widget);
    setWidgetBuilderOpen(true);
    handleWidgetMenuClose();
  };

  const handleDeleteWidgetClick = (widget: DashboardWidget) => {
    setWidgetToDelete(widget);
    setDeleteConfirmOpen(true);
    handleWidgetMenuClose();
  };

  const handleConfirmDeleteWidget = async () => {
    if (!selectedDashboard?.id || !widgetToDelete) return;

    try {
      await deleteWidget({
        dashboardId: selectedDashboard.id,
        widgetId: widgetToDelete.id,
      }).unwrap();
      showToast('Widget deleted successfully', 'success');
      refetchWidgets();
      setDeleteConfirmOpen(false);
      setWidgetToDelete(null);
    } catch (error) {
      console.error('Failed to delete widget:', error);
      showToast('Failed to delete widget', 'error');
    }
  };

  // Export handlers
  const exportDashboardPdf = async (exportWrapper: HTMLElement) => {
    const pdf = new jsPDF({
      orientation: 'landscape',
      unit: 'px',
      format: 'a4',
    });

    const pageWidth = pdf.internal.pageSize.getWidth();
    const pageHeight = pdf.internal.pageSize.getHeight();
    const pageMargin = 28;
    let currentY = pageMargin;

    // Add dashboard title at the top
    const dashboardTitle = selectedDashboard?.name || 'Dashboard';
    pdf.setFontSize(24);
    pdf.setFont('helvetica', 'bold');
    pdf.text(dashboardTitle, pageMargin, currentY + 20);
    
    // Add description if available
    if (selectedDashboard?.description) {
      pdf.setFontSize(14);
      pdf.setFont('helvetica', 'normal');
      pdf.text(selectedDashboard.description, pageMargin, currentY + 45);
      currentY += 70; // Space for title + description
    } else {
      currentY += 50; // Space for title only
    }

    // Add a separator line
    pdf.setLineWidth(1);
    pdf.line(pageMargin, currentY, pageWidth - pageMargin, currentY);
    currentY += 20;

    // First, capture and add the metrics section
    const metricsSection = exportWrapper.querySelector('[data-testid="dashboard-metrics"], .dashboard-metrics');
    if (metricsSection) {
      // Get actual metrics section dimensions to ensure full capture
      const metricsRect = (metricsSection as HTMLElement).getBoundingClientRect();
      const actualWidth = metricsRect.width || 1200;
      
      const metricsCanvas = await html2canvas(metricsSection as HTMLElement, {
        scale: 2,
        backgroundColor: '#ffffff',
        useCORS: true,
        width: Math.max(1200, actualWidth), // Use actual width or minimum 1200
        windowWidth: 1400, // Match export wrapper width
        windowHeight: 1000, // Match export wrapper height
        scrollX: 0,
        scrollY: 0,
        // Remove fixed height to capture full metrics section
      });

      const metricsImgData = metricsCanvas.toDataURL('image/png');
      const metricsWidth = pageWidth - pageMargin * 2;
      
      // Calculate height to maintain aspect ratio and show all metrics
      const originalAspectRatio = metricsCanvas.width / metricsCanvas.height;
      const calculatedHeight = metricsWidth / originalAspectRatio;
      
      // Allow more flexible height for metrics to accommodate multiple rows
      const metricsHeight = Math.max(120, Math.min(calculatedHeight, 300)); // Allow up to 300px height

      // Add metrics to PDF
      pdf.addImage(
        metricsImgData,
        'PNG',
        pageMargin,
        currentY,
        metricsWidth,
        metricsHeight
      );

      currentY += metricsHeight + 30; // Add gap after metrics
    }

    // Then, capture and add the charts
    const charts = exportWrapper.querySelectorAll('.dashboard-widget-card');

    if (charts.length) {
      const cols = layout === 'grid' ? 2 : 1;
      const gap = 20; // Increased gap for better spacing
      const usableWidth = pageWidth - pageMargin * 2 - gap * (cols - 1);
      const cardWidth = usableWidth / cols;
      
      // Calculate available height for charts on first page (after metrics)
      const availableHeightFirstPage = pageHeight - currentY - pageMargin - 20; // Extra buffer
      const availableHeightOtherPages = pageHeight - pageMargin * 2 - 20; // Extra buffer
      
      // Use fixed, reasonable height for better visibility
      const cardHeight = 320; // Fixed height for consistent appearance
      
      // Calculate how many charts can fit per page
      const chartsPerRowFirstPage = Math.floor(availableHeightFirstPage / (cardHeight + gap));
      const chartsPerRowOtherPages = Math.floor(availableHeightOtherPages / (cardHeight + gap));
      const maxChartsFirstPage = Math.max(1, chartsPerRowFirstPage) * cols;
      const maxChartsOtherPages = Math.max(1, chartsPerRowOtherPages) * cols;
      
      let index = 0;
      let currentPageY = currentY;
      let chartsOnCurrentPage = 0;
      let isFirstPage = true;

      for (const chart of Array.from(charts)) {
        // Get the actual dimensions of the widget for proper scaling
        const chartRect = (chart as HTMLElement).getBoundingClientRect();
        
        const canvas = await html2canvas(chart as HTMLElement, {
          scale: 2,
          backgroundColor: '#ffffff',
          useCORS: true,
          width: chartRect.width || 600, // Use actual width or fallback
          height: chartRect.height || 420, // Use actual height or fallback
          windowWidth: 1400, // Match the export wrapper width
          windowHeight: 1000, // Match the export wrapper height
        });

        const imgData = canvas.toDataURL('image/png');

        // Calculate position on current page
        const col = chartsOnCurrentPage % cols;
        const row = Math.floor(chartsOnCurrentPage / cols);
        
        const chartX = pageMargin + col * (cardWidth + gap);
        const chartY = currentPageY + row * (cardHeight + gap);

        // Check if we need a new page
        const maxChartsOnThisPage = isFirstPage ? maxChartsFirstPage : maxChartsOtherPages;
        const wouldExceedPage = chartY + cardHeight > pageHeight - pageMargin - 10; // Extra safety margin
        
        if (wouldExceedPage || chartsOnCurrentPage >= maxChartsOnThisPage) {
          pdf.addPage();
          currentPageY = pageMargin;
          chartsOnCurrentPage = 0;
          isFirstPage = false;
          
          // Recalculate position for new page
          const newCol = chartsOnCurrentPage % cols;
          const newRow = Math.floor(chartsOnCurrentPage / cols);
          const newChartX = pageMargin + newCol * (cardWidth + gap);
          const newChartY = currentPageY + newRow * (cardHeight + gap);
          
          pdf.addImage(
            imgData,
            'PNG',
            newChartX,
            newChartY,
            cardWidth,
            cardHeight
          );
        } else {
          pdf.addImage(
            imgData,
            'PNG',
            chartX,
            chartY,
            cardWidth,
            cardHeight
          );
        }

        chartsOnCurrentPage++;
        index++;
      }
    }

    const dashboardName = selectedDashboard?.name || 'dashboard';
    pdf.save(`${dashboardName}_${Date.now()}.pdf`);
  };

  const handleExportDashboard = async (format: 'png' | 'pdf') => {
    const source = document.getElementById('dashboard-export-wrapper');
    if (!source) return;

    const clone = source.cloneNode(true) as HTMLElement;

    const exportWrapper = document.createElement('div');
    exportWrapper.style.position = 'fixed';
    exportWrapper.style.left = '-99999px';
    exportWrapper.style.top = '0';
    exportWrapper.style.width = '1400px';
    exportWrapper.style.height = '1000px';
    exportWrapper.style.background = '#ffffff';
    exportWrapper.style.padding = '24px';

    exportWrapper.appendChild(clone);
    document.body.appendChild(exportWrapper);

    try {
      await new Promise(r => requestAnimationFrame(r));
      await new Promise(r => setTimeout(r, 300));

      if (format === 'png') {
        // Get the actual content height to ensure full capture
        const contentHeight = exportWrapper.scrollHeight;
        const contentWidth = exportWrapper.scrollWidth;
        
        const canvas = await html2canvas(exportWrapper, {
          scale: 2,
          backgroundColor: '#ffffff',
          useCORS: true,
          windowWidth: Math.max(1400, contentWidth),
          windowHeight: Math.max(1000, contentHeight),
          width: Math.max(1400, contentWidth),
          height: Math.max(1000, contentHeight),
          scrollX: 0,
          scrollY: 0,
        });

        const imgData = canvas.toDataURL('image/png');
        const dashboardName = selectedDashboard?.name || 'dashboard';
        imageExportToPng(imgData, dashboardName);
        return;
      }

      if (format === 'pdf') {
        await exportDashboardPdf(exportWrapper);
      }
    } catch (err) {
      console.error('Dashboard export failed', err);
      showToast('Failed to export dashboard', 'error');
    } finally {
      if (exportWrapper.parentNode) {
        document.body.removeChild(exportWrapper);
      }
      handleExportMenuClose();
    }
  };

  // Chart download handler
  const handleChartDownload = async (widget: DashboardWidget, format: 'png' | 'pdf') => {
    const widgetCard = document.getElementById(`widget-card-${widget.id}`);
    if (!widgetCard) return;

    const chartTitle = widget.title || `${widget.data_source}_${widget.metric}`;
    const totalItemsEl = widgetCard.querySelector('[data-widget-total]');
    const totalItems = totalItemsEl?.textContent || '';

    try {
      const canvas = await html2canvas(widgetCard, {
        scale: 2,
        backgroundColor: '#ffffff',
        useCORS: true,
      });

      const imgData = canvas.toDataURL('image/png');

      if (format === 'png') {
        imageExportToPng(imgData, chartTitle);
      } else if (format === 'pdf') {
        const pdf = new jsPDF({
          orientation: 'portrait',
          unit: 'px',
          format: 'a4',
        });

        const pageWidth = pdf.internal.pageSize.getWidth();
        const pageHeight = pdf.internal.pageSize.getHeight();
        const margin = 28;
        let currentY = margin;

        pdf.setFontSize(18);
        pdf.setFont('helvetica', 'bold');
        pdf.text(chartTitle, margin, currentY + 16);
        currentY += 40;

        if (totalItems) {
          pdf.setFontSize(11);
          pdf.setFont('helvetica', 'normal');
          pdf.text(totalItems, margin, currentY);
          currentY += 25;
        }

        const imgWidth = pageWidth - margin * 2;
        const imgHeight = (canvas.height / canvas.width) * imgWidth;
        const maxImgHeight = pageHeight - currentY - margin;
        const finalImgHeight = Math.min(imgHeight, maxImgHeight);
        const finalImgWidth = (finalImgHeight / imgHeight) * imgWidth;

        pdf.addImage(imgData, 'PNG', margin, currentY, finalImgWidth, finalImgHeight);
        pdf.save(`${chartTitle}_${Date.now()}.pdf`);
      }
    } catch (error) {
      console.error('Chart download failed:', error);
      showToast('Failed to download chart', 'error');
    } finally {
      handleChartDownloadMenuClose();
    }
  };

  // Render widget component
  const renderWidget = (widget: DashboardWidget) => (
    <Card
      key={widget.id}
      id={`widget-card-${widget.id}`}
      className="dashboard-widget-card"
      sx={{
        height: 420,
        display: 'flex',
        flexDirection: 'column',
        position: 'relative',
      }}
    >
      <CardHeader
        title={
          <Typography variant="h6" noWrap>
            {widget.title || `${widget.data_source} - ${widget.metric}`}
          </Typography>
        }
        action={
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Tooltip title="Download Chart">
              <IconButton
                size="small"
                onClick={(e) => handleChartDownloadMenuClick(e, widget)}
              >
                <FileDownloadIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <IconButton
              size="small"
              onClick={(e) => handleWidgetMenuClick(e, widget)}
            >
              <MoreVertIcon fontSize="small" />
            </IconButton>
          </Box>
        }
        sx={{ pb: 1 }}
      />
      <CardContent sx={{ flex: 1, pt: 0 }}>
        {selectedDashboard?.id && (
          <DynamicChart
            key={`${selectedDashboard.id}-${widget.id}`}
            widget={widget}
            dashboardId={selectedDashboard.id}
            height="90%"
          />
        )}
      </CardContent>
    </Card>
  );

  // Loading state
  if (dashboardsLoading) {
    return (
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100%',
          width: '100%',
          p: 4
        }}
      >
        <CircularProgress />
      </Box>
    );
  }

  // Error state
  if (dashboardsError) {
    return (
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100%',
          width: '100%',
          p: 4
        }}
      >
        <Typography color="error">Failed to load dashboards. Please try again later.</Typography>
      </Box>
    );
  }

  return (
    <div className='appWrapper' id="dashboard-export-wrapper">
      <h3 className='pageTitle'>Dashboard</h3>
       <div
        className="appGridContainer"
        style={{
          overflow: 'auto',
          height: 'calc(100vh - 116px)',
          marginBottom: '20px',
        }}
      >
        <div className='gridWrapper' style={{ padding: '20px' }}>
          {/* Dashboard Metrics */}
          {!deletionInProgress && (
            <Box sx={{ mb: 4 }} className="dashboard-metrics">
              <DashboardMetricsContainer />
            </Box>
          )}


          {/* Dashboard Tabs */}
          <Box sx={{ mb: 3 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <Tabs
                value={dashboards.length > 0 ? selectedDashboardIndex : false}
                onChange={handleTabChange}
                variant="scrollable"
                scrollButtons="auto"
                sx={{
                  borderBottom: 1,
                  borderColor: 'divider',
                  flex: 1,
                  '& .MuiTabs-flexContainer': {
                    flexWrap: 'wrap',
                    gap: 1
                  },
                  '& .MuiTab-root': {
                    minWidth: 'auto',
                    padding: '6px 12px',
                    fontSize: '0.875rem'
                  }
                }}
              >
                {dashboards.map((dashboard, index) => (
                  <Tab
                    key={dashboard.id}
                    label={dashboard.name}
                    sx={{ textTransform: 'none' }}
                  />
                ))}
              </Tabs>
              
              {/* Create Dashboard Button */}
              <Tooltip title="Create New Dashboard">
                <IconButton
                  onClick={handleOpenCreateDashboard}
                  sx={{
                    backgroundColor: theme.palette.primary.main,
                    color: 'white',
                    '&:hover': {
                      backgroundColor: theme.palette.primary.dark,
                    },
                    mb: 3
                  }}
                  size="large"
                >
                  <AddIcon fontSize="small" />
                </IconButton>
              </Tooltip>
            </Box>
          </Box>

          {/* Dashboard Content */}
          {dashboards.length === 0 ? (
            <Box
              sx={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                height: '400px',
                textAlign: 'center',
              }}
            >
              <Typography variant="h6" gutterBottom>
                No dashboards yet
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
                Create your first dashboard to get started
              </Typography>
              <Button
                variant="contained"
                startIcon={<AddIcon />}
                onClick={handleOpenCreateDashboard}
              >
                Create Dashboard
              </Button>
            </Box>
          ) : selectedDashboard ? (
            <>
              {/* Dashboard Controls */}
              <Box
                sx={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'flex-start',
                  mb: 3
                }}
              >
                <Box sx={{ display: 'flex', alignItems: 'flex-start', flexDirection: 'column', gap: 2 }}>
                  <Typography
                    variant="h6"
                    sx={{
                      fontWeight: 600,
                      fontSize: '1.25rem',
                      color: theme.palette.text.primary
                    }}
                  >
                    {selectedDashboard.name}
                  </Typography>
                  <Typography
                    variant="h6"
                    sx={{
                      fontWeight: 400,
                      color: theme.palette.text.primary
                    }}
                  >
                    {selectedDashboard.description}
                  </Typography>
                  <Typography
                    variant="h6"
                    sx={{
                      fontWeight: 400,
                      color: theme.palette.text.primary
                    }}
                  >
                    {selectedDashboard.updated_at ? `Last updated: ${new Date(selectedDashboard.updated_at).toLocaleString()}` : ''}
                  </Typography>
                </Box>
                
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  {/* Layout toggle */}
                  <ToggleButtonGroup
                    value={layout}
                    exclusive
                    onChange={handleLayoutChange}
                    aria-label="dashboard layout"
                    size="small"
                  >
                    <ToggleButton value="grid" aria-label="grid view">
                      <GridViewIcon fontSize="small" />
                    </ToggleButton>
                    <ToggleButton value="list" aria-label="list view">
                      <ListViewIcon fontSize="small" />
                    </ToggleButton>
                  </ToggleButtonGroup>
                  
                  {/* Refresh button */}
                  <Button
                    variant="outlined"
                    size="small"
                    onClick={() => refetchWidgets()}
                    startIcon={<RefreshIcon />}
                  >
                    Refresh
                  </Button>
                  
                  {/* Export menu */}
                  <IconButton
                    aria-label="export dashboard"
                    onClick={handleExportMenuClick}
                  >
                    <MoreVertIcon />
                  </IconButton>
                  <Menu
                    anchorEl={exportMenuAnchorEl}
                    open={exportMenuOpen}
                    onClose={handleExportMenuClose}
                  >
                    <MenuItem onClick={() => handleExportDashboard('png')}>
                      <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                      Export as PNG
                    </MenuItem>
                    <MenuItem onClick={() => handleExportDashboard('pdf')}>
                      <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
                      Export as PDF
                    </MenuItem>
                    <MenuItem onClick={handleEditDashboard}>
                      <EditIcon fontSize="small" sx={{ mr: 1 }} />
                      Edit Dashboard
                    </MenuItem>
                    <MenuItem onClick={handleDeleteDashboardClick}>
                      <DeleteIcon fontSize="small" sx={{ mr: 1 }} />
                      Delete Dashboard
                    </MenuItem>
                  </Menu>
                </Box>
              </Box>

              {/* Widgets */}
              {widgetsLoading ? (
                <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
                  <CircularProgress />
                </Box>
              ) : widgetsError ? (
                <Box sx={{ py: 4 }}>
                  <Alert
                    severity="error"
                    action={
                      <Button
                        color="inherit"
                        size="small"
                        onClick={() => refetchWidgets()}
                        startIcon={<RefreshIcon />}
                      >
                        Retry
                      </Button>
                    }
                  >
                    Failed to load widgets for this dashboard. Please try again.
                  </Alert>
                </Box>
              ) : currentDashboardWidgets.length === 0 ? (
                <Box
                  sx={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    height: '300px',
                    textAlign: 'center',
                  }}
                >
                  <Typography variant="h6" gutterBottom>
                    No widgets yet
                  </Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
                    Add your first widget to get started
                  </Typography>
                  <Button
                    variant="contained"
                    startIcon={<AddIcon />}
                    onClick={() => setWidgetBuilderOpen(true)}
                  >
                    Add Widget
                  </Button>
                </Box>
              ) : selectedDashboard?.id ? (
                <Box
                  sx={{
                    display: 'grid',
                    gridTemplateColumns: {
                      xs: '1fr',
                      md: layout === 'grid' ? 'repeat(2, 1fr)' : '1fr',
                      lg: layout === 'grid' ? 'repeat(2, 1fr)' : '1fr',
                    },
                    gap: 3,
                  }}
                >
                  {currentDashboardWidgets.map((widget) => (
                    <div key={`${selectedDashboard.id}-${widget.id}`}>
                      {renderWidget(widget)}
                    </div>
                  ))}
                </Box>
              ) : null}

              {/* Add Widget FAB */}
              {currentDashboardWidgets.length > 0 && (
                <Tooltip title="Add Widget">
                  <Fab
                    color="primary"
                    sx={{ position: 'fixed', bottom: 45, right: 40 }}
                    onClick={() => setWidgetBuilderOpen(true)}
                  >
                    <AddIcon />
                  </Fab>
                </Tooltip>
              )}
            </>
          ) : null}
        </div>
      </div>

      {/* Dashboard Dialog (Create/Edit) */}
      <Dialog open={dashboardDialogOpen} onClose={() => setDashboardDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>
          {dashboardDialogMode === 'create' ? 'Create New Dashboard' : 'Edit Dashboard'}
        </DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Dashboard Name"
            fullWidth
            variant="outlined"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            sx={{ my: 2 }}
          />
          <TextField
            margin="dense"
            label="Description (Optional)"
            fullWidth
            multiline
            rows={3}
            variant="outlined"
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDashboardDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={handleSaveDashboard}
            variant="contained"
            disabled={(dashboardDialogMode === 'create' ? isCreating : isUpdating) || !formData.name.trim()}
          >
            {dashboardDialogMode === 'create'
              ? (isCreating ? 'Creating...' : 'Create')
              : (isUpdating ? 'Updating...' : 'Update')
            }
          </Button>
        </DialogActions>
      </Dialog>

      {/* Widget Builder Modal */}
      {selectedDashboard && (
        <WidgetBuilderModal
          open={widgetBuilderOpen}
          onClose={() => {
            setWidgetBuilderOpen(false);
            setEditingWidget(null);
          }}
          dashboardId={selectedDashboard.id}
          widget={editingWidget}
          onSave={handleWidgetSaved}
        />
      )}

      {/* Widget Menu */}
      <Menu
        anchorEl={widgetMenuAnchorEl}
        open={widgetMenuOpen}
        onClose={handleWidgetMenuClose}
      >
        <MenuItem onClick={() => selectedWidgetForMenu && handleEditWidget(selectedWidgetForMenu)}>
          <EditIcon fontSize="small" sx={{ mr: 1 }} />
          Edit
        </MenuItem>
        <MenuItem onClick={() => selectedWidgetForMenu && handleDeleteWidgetClick(selectedWidgetForMenu)}>
          <DeleteIcon fontSize="small" sx={{ mr: 1 }} />
          Delete
        </MenuItem>
      </Menu>

      {/* Chart Download Menu */}
      <Menu
        anchorEl={chartDownloadMenuAnchorEl}
        open={chartDownloadMenuOpen}
        onClose={handleChartDownloadMenuClose}
        onClick={(e) => e.stopPropagation()}
      >
        <MenuItem onClick={() => selectedWidgetForDownload && handleChartDownload(selectedWidgetForDownload, 'png')}>
          <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
          Export as PNG
        </MenuItem>
        <MenuItem onClick={() => selectedWidgetForDownload && handleChartDownload(selectedWidgetForDownload, 'pdf')}>
          <FileDownloadIcon fontSize="small" sx={{ mr: 1 }} />
          Export as PDF
        </MenuItem>
      </Menu>

      {/* Delete Widget Confirmation */}
      <ConfirmDialog
        open={deleteConfirmOpen}
        title="Delete Widget"
        content={`Are you sure you want to delete the widget "${widgetToDelete?.title || `${widgetToDelete?.data_source} - ${widgetToDelete?.metric}`}"? This action cannot be undone.`}
        confirmText="Delete"
        cancelText="Cancel"
        onConfirm={handleConfirmDeleteWidget}
        onCancel={() => setDeleteConfirmOpen(false)}
      />

      {/* Delete Dashboard Confirmation */}
      <ConfirmDialog
        open={dashboardDeleteConfirmOpen}
        title="Delete Dashboard"
        content={`Are you sure you want to delete the dashboard "${dashboards.find(d => d.id === dashboardToDelete)?.name || 'Unknown'}"? This action cannot be undone. All widgets in this dashboard will also be deleted.`}
        confirmText="Delete"
        cancelText="Cancel"
        onConfirm={handleConfirmDeleteDashboard}
        onCancel={() => setDashboardDeleteConfirmOpen(false)}
        isLoading={isDeleting}
      />
    </div>
  );
};

export default DashboardContainer;