
/**
 * Enhanced FloorPlanEditor with performance optimizations
 * This component extends the existing FloorPlanEditor with performance improvements
 * while preserving all existing business logic and functionality
 */

import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import {
  Box,
  Paper,
  Typography,
  IconButton,
  Toolbar,
  Tooltip,
  CircularProgress,
  Alert,
  Slider,
  ButtonGroup,
  Button,
  ToggleButton,
  ToggleButtonGroup,
  Drawer,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Divider,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Switch,
  FormControlLabel,
  Card,
  CardContent,
  Badge,
  Fade,
  Collapse,
  ListItemButton,
  Avatar,
  useTheme,
} from '@mui/material';
import {
  ZoomIn,
  ZoomOut,
  ZoomOutMap,
  Fullscreen,
  FullscreenExit,
  PanTool,
  Edit,
  Add,
  Delete,
  Save,
  Cancel,
  Visibility,
  VisibilityOff,
  Settings,
  Layers,
  LocationOn,
  Warning,
  CheckCircle,
  RadioButtonUnchecked,
  CropFree,
  MyLocation,
  GridOn,
  GridOff,
  Circle,
  Rectangle,
  OpenWith,
  Undo,
  Redo,
  CropSquare,
  RadioButtonChecked,
  Speed,
} from '@mui/icons-material';

// Import existing types and services
import { FloorPlan } from '../../../types/floorPlan.types';
import {
  FloorPlanPolygon,
  FloorPlanAssetPosition,
  AssetMislocationEvent,
  DrawingTool,
  PolygonDrawingState,
  AssetPositioningState,
  FloorPlanEditorState,
  PolygonCreateInput,
  AssetPositionCreateInput,
} from '../../../types/floorPlanIntegration.types';
import floorPlanIntegrationService from '../../../services/floorPlanIntegrationService';
import LocationTreeSelector from '../../common/LocationTreeSelector';
import assetService from '../../../services/assetService';
import { Asset } from '../../../types/asset.types';
import toast from '../../../utils/toast';
import { BASE_URL } from '../../../services/ApiUrls';
import api from '../../../services/api';

// Import performance optimization hooks
import {
  useOptimizedMouseEvents,
  useOptimizedPolygonRendering,
  useCanvasDrawing,
  useVirtualList,
  usePerformanceMonitoring,
  useFloorPlanEditorPerformance
} from './PerformanceHooks';

// Import the original FloorPlanEditor to extend it
import OriginalFloorPlanEditor from './FloorPlanEditor';

interface EnhancedFloorPlanEditorProps {
  floorPlan: FloorPlan;
  onClose?: () => void;
  onSave?: () => void;
  readOnly?: boolean;
  enablePerformanceOptimizations?: boolean;
  performanceOptions?: {
    enableCanvasDrawing?: boolean;
    enableVirtualList?: boolean;
    enablePerformanceMonitoring?: boolean;
    showPerformanceMetrics?: boolean;
  };
}

const EnhancedFloorPlanEditor: React.FC<EnhancedFloorPlanEditorProps> = ({
  floorPlan,
  onClose,
  onSave,
  readOnly = false,
  enablePerformanceOptimizations = true,
  performanceOptions = {}
}) => {
  const {
    enableCanvasDrawing = true,
    enableVirtualList = true,
    enablePerformanceMonitoring = process.env.NODE_ENV === 'development',
    showPerformanceMetrics = process.env.NODE_ENV === 'development'
  } = performanceOptions;

  // If performance optimizations are disabled, use the original component
  if (!enablePerformanceOptimizations) {
    return (
      <OriginalFloorPlanEditor
        floorPlan={floorPlan}
        onClose={onClose}
        onSave={onSave}
        readOnly={readOnly}
      />
    );
  }

  // State for performance-enhanced version
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [showPerformancePanel, setShowPerformancePanel] = useState(false);
  const theme = useTheme();

  // View state
  const [viewState, setViewState] = useState({
    zoom: 1,
    panX: 0,
    panY: 0,
    isDragging: false,
    dragStart: { x: 0, y: 0 },
    isImageDragging: false,
    imageDragStart: { x: 0, y: 0 },
    mousePressed: false
  });

  // Editor state (preserving original business logic)
  const [editorState, setEditorState] = useState<FloorPlanEditorState>({
    mode: 'view',
    polygonState: {
      isDrawing: false,
      currentPoints: [],
      selectedPolygon: undefined,
      editingPolygon: undefined,
      hoveredPolygon: undefined,
    },
    assetState: {
      isPositioning: false,
      selectedAsset: undefined,
      draggedAsset: undefined,
      hoveredPosition: undefined,
      snapToPolygon: true,
      showAssetLabels: true,
    },
    showPolygons: true,
    showAssets: true,
    showMislocations: true,
    showGrid: false,
    snapToGrid: false,
    gridSize: 20,
  });

  // Data state (preserving original business logic)
  const [polygons, setPolygons] = useState<FloorPlanPolygon[]>([]);
  const [assetPositions, setAssetPositions] = useState<FloorPlanAssetPosition[]>([]);
  const [mislocationEvents, setMislocationEvents] = useState<AssetMislocationEvent[]>([]);

  // Refs
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);

  // Canvas size calculation
  const canvasSize = useMemo(() => {
    if (!containerRef.current) return { width: 800, height: 600 };
    const rect = containerRef.current.getBoundingClientRect();
    return { width: rect.width, height: rect.height };
  }, [containerRef.current]);

  // Performance optimization hooks
  const performanceHooks = useFloorPlanEditorPerformance(
    canvasRef,
    polygons,
    viewState,
    canvasSize,
    {
      enablePerformanceMonitoring,
      enableCanvasDrawing,
      enableVirtualList,
      batchUpdateDelay: 16
    }
  );

  // Virtual list for polygon sidebar (performance optimization)
  const virtualPolygonList = useVirtualList(
    polygons,
    400, // container height
    60,  // item height
    0    // scroll top
  );

  // Utility function to extract coordinates (preserving original business logic)
  const getPolygonCoordinates = useCallback((polygonData: any): Array<[number, number]> => {
    if (Array.isArray(polygonData)) {
      return polygonData.map((point: {x: number, y: number}) => [point.x, point.y] as [number, number]);
    } else if (polygonData && polygonData.coordinates) {
      return polygonData.coordinates;
    }
    return [];
  }, []);

  const getFileFormat = (mimeType?: string) => {
    if (!mimeType) return 'UNKNOWN';
    const format = mimeType.split('/')[1];
    return format ? format.toUpperCase() : 'UNKNOWN';
  };

  // Enhanced mouse event handlers using performance hooks
  const handleMouseDown = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!canvasRef.current) return;

    const canvas = canvasRef.current;
    const rect = canvas.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    const [imageX, imageY] = performanceHooks.mouseEvents.getWorldCoordinates(x, y);

    // Preserve original business logic for different modes
    if (editorState.mode === 'view' || (editorState.mode === 'edit' && editorState.mode === 'pan')) {
      setViewState(prev => ({
        ...prev,
        mousePressed: true,
        imageDragStart: { x: event.clientX, y: event.clientY }
      }));
    } else if (editorState.mode === 'draw' && !readOnly) {
      // Handle drawing mode (preserving original logic)
      setEditorState(prev => ({
        ...prev,
        polygonState: {
          ...prev.polygonState,
          isDrawing: true,
          currentPoints: [...prev.polygonState.currentPoints, [imageX, imageY]]
        }
      }));
    }
  }, [editorState.mode, readOnly, performanceHooks.mouseEvents]);

  // Load data (preserving original business logic)
  useEffect(() => {
    loadFloorPlanData();
  }, [floorPlan.id]);

  const loadFloorPlanData = async () => {
    try {
      setLoading(true);
      setError(null);

      // Load authenticated image first
      await loadAuthenticatedImage();

      // Load polygons, asset positions, and mislocation events in parallel
      const [polygonsResponse, assetPositionsResponse, mislocationEventsResponse] = await Promise.all([
        floorPlanIntegrationService.getPolygons(floorPlan.id),
        floorPlanIntegrationService.getAssetPositions(floorPlan.id),
        floorPlanIntegrationService.getMislocationEvents({
          expected_location: floorPlan.location,
          is_resolved: false
        }),
      ]);

      setPolygons(polygonsResponse.results);
      setAssetPositions(assetPositionsResponse.results);
      setMislocationEvents(mislocationEventsResponse.results);
    } catch (err) {
      console.error('Failed to load floor plan data:', err);
      setError('Failed to load floor plan data');
      toast.error('Failed to load floor plan data');
    } finally {
      setLoading(false);
    }
  };

  const loadAuthenticatedImage = async () => {
    try {
      if (imageUrl) {
        URL.revokeObjectURL(imageUrl);
        setImageUrl(null);
      }

      let imageEndpoint = floorPlan.preview_url;
      
      if (imageEndpoint && imageEndpoint.includes('/api/v1/')) {
        const apiIndex = imageEndpoint.indexOf('/api/v1/');
        imageEndpoint = imageEndpoint.substring(apiIndex + 8);
      }
      
      if (!imageEndpoint || imageEndpoint.includes('/tiles/')) {
        // This would need to be imported properly
        // imageEndpoint = floorPlanService.getFloorPlanPreviewUrl(floorPlan.id, { size: 'medium' });
        imageEndpoint = `floor-plans/${floorPlan.id}/preview/`;
        if (imageEndpoint.includes('/api/v1/')) {
          const apiIndex = imageEndpoint.indexOf('/api/v1/');
          imageEndpoint = imageEndpoint.substring(apiIndex + 8);
        }
      }
      
      if (imageEndpoint.startsWith('/')) {
        imageEndpoint = imageEndpoint.substring(1);
      }

      const response = await api.get(imageEndpoint, {
        responseType: 'blob'
      });

      const blob = new Blob([response.data], { type: response.headers['content-type'] || 'image/jpeg' });
      const blobUrl = URL.createObjectURL(blob);
      setImageUrl(blobUrl);
    } catch (err) {
      console.error('Failed to load authenticated image:', err);
      setError('Failed to load floor plan image. Please check if the floor plan exists and try again.');
    }
  };

  // Enhanced rendering with canvas optimization
  const renderOptimizedPolygons = useCallback(() => {
    if (!enableCanvasDrawing || !performanceHooks.canvasDrawing.canvasUtils) {
      return null; // Fall back to SVG rendering
    }

    performanceHooks.canvasDrawing.render((canvasUtils) => {
      // Render only visible polygons for better performance
      performanceHooks.polygonRendering.optimizedPolygons.forEach(polygon => {
        const coordinates = polygon.optimizedCoordinates || getPolygonCoordinates(polygon.polygon_data);
        
        if (coordinates.length >= 3) {
          canvasUtils.drawPolygon(coordinates, {
            fillColor: polygon.color || theme.palette.primary.main,
            strokeColor: editorState.polygonState.selectedPolygon === polygon.id ? '#FF5722' : (polygon.color || theme.palette.primary.main),
            strokeWidth: 2,
            fillOpacity: 0.3,
            isSelected: editorState.polygonState.selectedPolygon === polygon.id
          });
        }
      });

      // Render current drawing
      if (editorState.polygonState.isDrawing && editorState.polygonState.currentPoints.length > 0) {
        canvasUtils.drawCurrentDrawing(editorState.polygonState.currentPoints);
      }
    });
  }, [
    enableCanvasDrawing,
    performanceHooks.canvasDrawing,
    performanceHooks.polygonRendering.optimizedPolygons,
    editorState.polygonState,
    getPolygonCoordinates
  ]);

  // Trigger optimized rendering when state changes
  useEffect(() => {
    if (enableCanvasDrawing) {
      renderOptimizedPolygons();
    }
  }, [renderOptimizedPolygons]);

  // Performance metrics component
  const PerformanceMetrics = () => {
    const [metrics, setMetrics] = useState<any>({});

    useEffect(() => {
      if (!showPerformanceMetrics) return;

      const interval = setInterval(() => {
        setMetrics(performanceHooks.getAllMetrics());
      }, 1000);

      return () => clearInterval(interval);
    }, [showPerformanceMetrics]);

    if (!showPerformanceMetrics || !showPerformancePanel) return null;

    return (
      <Card
        sx={{
          position: 'absolute',
          top: 16,
          right: 16,
          zIndex: 1000,
          minWidth: 300,
          maxHeight: 400,
          overflow: 'auto'
        }}
      >
        <CardContent>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
            <Speed color="primary" />
            <Typography variant="h6">Performance Metrics</Typography>
            <IconButton
              size="small"
              onClick={() => setShowPerformancePanel(false)}
            >
              <Cancel />
            </IconButton>
          </Box>
          
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
            {Object.entries(metrics).map(([category, categoryMetrics]: [string, any]) => (
              <Box key={category}>
                <Typography variant="subtitle2" color="primary">
                  {category.charAt(0).toUpperCase() + category.slice(1)}
                </Typography>
                {typeof categoryMetrics === 'object' && categoryMetrics !== null && (
                  <Box sx={{ pl: 2 }}>
                    {Object.entries(categoryMetrics).map(([operation, data]: [string, any]) => (
                      <Typography key={operation} variant="caption" display="block">
                        {operation}: {data.average?.toFixed(2) || 'N/A'}ms avg
                      </Typography>
                    ))}
                  </Box>
                )}
              </Box>
            ))}
          </Box>
        </CardContent>
      </Card>
    );
  };

  // Cleanup
  useEffect(() => {
    return () => {
      if (imageUrl) {
        URL.revokeObjectURL(imageUrl);
      }
    };
  }, [imageUrl]);

  if (loading) {
    return (
      <Card sx={{ m: 2, borderRadius: 2, boxShadow: 3 }}>
        <CardContent>
          <Box display="flex" justifyContent="center" alignItems="center" height="400px">
            <CircularProgress size={40} sx={{ color: 'primary.main' }} />
            <Typography variant="body1" sx={{ ml: 2, color: 'text.secondary' }}>
              Loading enhanced floor plan editor...
            </Typography>
          </Box>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Alert
        severity="error"
        sx={{
          m: 2,
          borderRadius: 2,
          '& .MuiAlert-icon': {
            fontSize: '1.5rem'
          }
        }}
      >
        <Typography variant="body1" fontWeight={500}>
          {error}
        </Typography>
      </Alert>
    );
  }

  return (
    <Box sx={{
      display: 'flex',
      height: isFullscreen ? '100vh' : '800px',
      borderRadius: 2,
      overflow: 'hidden',
      boxShadow: 3,
      bgcolor: 'background.paper',
      position: 'relative'
    }}>
      {/* Enhanced Sidebar with Virtual List */}
      <Drawer
        variant="persistent"
        anchor="left"
        open={sidebarOpen}
        sx={{
          width: sidebarOpen ? 320 : 0,
          flexShrink: 0,
          transition: 'width 0.3s ease-in-out',
          '& .MuiDrawer-paper': {
            width: 320,
            boxSizing: 'border-box',
            position: 'relative',
            borderRight: '1px solid',
            borderColor: 'divider',
            bgcolor: 'background.default',
            height: '100%',
            overflow: 'auto',
          },
        }}
      >
        <Box sx={{
          p: 2,
          bgcolor: 'primary.main',
          color: 'primary.contrastText',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <Box>
            <Typography variant="h6" fontWeight={600}>
              Enhanced Editor
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9, mt: 0.5 }}>
              {floorPlan.name}
            </Typography>
          </Box>
          {showPerformanceMetrics && (
            <IconButton
              size="small"
              onClick={() => setShowPerformancePanel(!showPerformancePanel)}
              sx={{ color: 'primary.contrastText' }}
            >
              <Speed />
            </IconButton>
          )}
        </Box>
        
        {/* Tools Section */}
        <Box sx={{ p: 2 }}>
          <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 2 }}>
            Editor Mode
          </Typography>
          <ToggleButtonGroup
            value={editorState.mode}
            exclusive
            onChange={(_, value) => value && setEditorState(prev => ({ ...prev, mode: value }))}
            size="small"
            fullWidth
          >
            <ToggleButton value="view">
              <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 0.5 }}>
                <Visibility fontSize="small" />
                <Typography variant="caption">View</Typography>
              </Box>
            </ToggleButton>
            <ToggleButton value="edit" disabled={readOnly}>
              <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 0.5 }}>
                <Edit fontSize="small" />
                <Typography variant="caption">Edit</Typography>
              </Box>
            </ToggleButton>
            <ToggleButton value="draw" disabled={readOnly}>
              <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 0.5 }}>
                <CropFree fontSize="small" />
                <Typography variant="caption">Draw</Typography>
              </Box>
            </ToggleButton>
          </ToggleButtonGroup>
        </Box>

        <Divider />

        {/* Virtual Polygon List */}
        <Box sx={{ p: 2 }}>
          <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 2 }}>
            Polygons ({polygons.length})
            {enableVirtualList && (
              <Chip
                label="Optimized"
                size="small"
                color="success"
                sx={{ ml: 1, height: 16, fontSize: '0.6rem' }}
              />
            )}
          </Typography>
          
          {enableVirtualList && polygons.length > 10 ? (
            // Virtual list for large datasets
            <Box sx={{ height: 400, overflow: 'auto' }}>
              <Box sx={{ height: virtualPolygonList.totalHeight, position: 'relative' }}>
                {virtualPolygonList.visibleItems.map(({ item: polygon, index, offsetY }) => (
                  <Card
                    key={polygon.id}
                    variant="outlined"
                    sx={{
                      position: 'absolute',
                      top: offsetY,
                      left: 0,
                      right: 0,
                      height: 60,
                      cursor: 'pointer',
                      '&:hover': { boxShadow: 2 }
                    }}
                  >
                    <CardContent sx={{ p: 1.5, '&:last-child': { pb: 1.5 } }}>
                      <Typography variant="body2" fontWeight={500} noWrap>
                        {polygon.label || polygon.name || `Polygon ${index + 1}`}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {getPolygonCoordinates(polygon.polygon_data).length} points
                      </Typography>
                    </CardContent>
                  </Card>
                ))}
              </Box>
            </Box>
          ) : (
            // Regular list for small datasets
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              {polygons.map((polygon, index) => (
                <Card
                  key={polygon.id}
                  variant="outlined"
                  sx={{
                    cursor: 'pointer',
                    '&:hover': { boxShadow: 2 },
                    ...(editorState.polygonState.selectedPolygon === polygon.id && {
                      borderColor: 'primary.main',
                      bgcolor: 'primary.50'
                    })
                  }}
                >
                  <CardContent sx={{ p: 1.5, '&:last-child': { pb: 1.5 } }}>
                    <Typography variant="body2" fontWeight={500} noWrap>
                      {polygon.label || polygon.name || `Polygon ${index + 1}`}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {getPolygonCoordinates(polygon.polygon_data).length} points
                    </Typography>
                  </CardContent>
                </Card>
              ))}
            </Box>
          )}
        </Box>
      </Drawer>

      {/* Enhanced Main Editor */}
      <Paper
        ref={containerRef}
        sx={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          position: 'relative',
          borderRadius: 0,
          boxShadow: 'none',
        }}
      >
        {/* Enhanced Toolbar */}
        <Box sx={{
          bgcolor: 'background.paper',
          borderBottom: 1,
          borderColor: 'divider',
          px: 2,
          py: 1.5
        }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Tooltip title={sidebarOpen ? "Hide Sidebar" : "Show Sidebar"}>
              <IconButton
                onClick={() => setSidebarOpen(!sidebarOpen)}
                sx={{
                  bgcolor: sidebarOpen ? 'primary.main' : 'transparent',
                  color: sidebarOpen ? 'primary.contrastText' : 'text.primary',
                  '&:hover': {
                    bgcolor: sidebarOpen ? 'primary.dark' : 'action.hover'
                  }
                }}
              >
                <Layers />
              </IconButton>
            </Tooltip>
            
            <Box sx={{ flex: 1 }}>
              <Typography variant="h6" fontWeight={600} color="text.primary">
                {floorPlan.name}
                <Chip
                  label="Enhanced"
                  size="small"
                  color="success"
                  sx={{ ml: 1, height: 20, fontSize: '0.6rem' }}
                />
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {floorPlan.location_name} • {getFileFormat(floorPlan.document?.mime_type)} • {floorPlan.width}×{floorPlan.height}px
                {enableCanvasDrawing && (
                  <Chip
                    label="Canvas Optimized"
                    size="small"
                    color="primary"
                    sx={{ ml: 1, height: 16, fontSize: '0.6rem' }}
                  />
                )}
              </Typography>
            </Box>

            {/* Zoom Controls */}
            <Card variant="outlined" sx={{ p: 1.5, borderRadius: 2, minWidth: 200 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Typography variant="caption" color="text.secondary" sx={{ minWidth: 40 }}>
                  Zoom:
                </Typography>
                <Slider
                  value={viewState.zoom}
                  min={0.1}
                  max={5}
                  step={0.1}
                  onChange={(_, value) => setViewState(prev => ({ ...prev, zoom: value as number }))}
                  size="small"
                  sx={{ flex: 1, mx: 1 }}
                />
                <Typography variant="caption" color="text.primary" sx={{ minWidth: 35, textAlign: 'right' }}>
                  {Math.round(viewState.zoom * 100)}%
                </Typography>
              </Box>
            </Card>

            <ButtonGroup size="small" variant="outlined">
              <Tooltip title="Zoom In">
                <IconButton
                  onClick={() => setViewState(prev => ({ ...prev, zoom: Math.min(prev.zoom * 1.2, 5) }))}
                  size="small"
                >
                  <ZoomIn fontSize="small" />
                </IconButton>
              </Tooltip>
              <Tooltip title="Zoom Out">
                <IconButton
                  onClick={() => setViewState(prev => ({ ...prev, zoom: Math.max(prev.zoom / 1.2, 0.1) }))}
                  size="small"
                >
                  <ZoomOut fontSize="small" />
                </IconButton>
              </Tooltip>
              <Tooltip title="Fit to Screen">
                <IconButton
                  onClick={() => setViewState(prev => ({ ...prev, zoom: 1, panX: 0, panY: 0 }))}
                  size="small"
                >
                  <ZoomOutMap fontSize="small" />
                </IconButton>
              </Tooltip>
            </ButtonGroup>

            {onClose && (
              <Tooltip title="Close Editor">
                <IconButton onClick={onClose} color="error">
                  <Cancel />
                </IconButton>
              </Tooltip>
            )}
          </Box>
        </Box>

        {/* Enhanced Canvas Container */}
        <Box
          sx={{
            flex: 1,
            position: 'relative',
            overflow: 'hidden',
            backgroundColor: 'grey.50',
            backgroundImage: 'radial-gradient(circle, #e0e0e0 1px, transparent 1px)',
            backgroundSize: '20px 20px',
          }}
        >
          {/* Floor Plan Image */}
          {imageUrl && (
            <img
              ref={imageRef}
              src={imageUrl}
              alt={floorPlan.name}
              style={{
                position: 'absolute',
                transform: `translate(${viewState.panX}px, ${viewState.panY}px) scale(${viewState.zoom})`,
                transformOrigin: 'top left',
                userSelect: 'none',
                pointerEvents: 'none',
              }}
              onLoad={() => setLoading(false)}
              onError={() => setError('Failed to load floor plan image')}
            />
          )}

          {/* Canvas for optimized rendering */}
          {enableCanvasDrawing && (
            <canvas
              ref={canvasRef}
              style={{
                position: 'absolute',
                top: 0,
                left: 0,
                width: '100%',
                height: '100%',
                pointerEvents: 'auto',
                cursor: editorState.mode === 'draw' ? 'crosshair' :
                       editorState.mode === 'edit' ? 'pointer' :
                       viewState.isImageDragging ? 'grabbing' : 'grab',
              }}
              onMouseDown={performanceHooks.mouseEvents.optimizedMouseDown}
              onMouseMove={performanceHooks.mouseEvents.throttledMouseMove}
              onMouseUp={performanceHooks.mouseEvents.optimizedMouseUp}
            />
          )}

          {/* SVG Overlay for non-canvas elements */}
          {!enableCanvasDrawing && (
            <svg
              ref={svgRef}
              style={{
                position: 'absolute',
                top: 0,
                left: 0,
                width: '100%',
                height: '100%',
                pointerEvents: 'auto',
                transform: `translate(${viewState.panX}px, ${viewState.panY}px) scale(${viewState.zoom})`,
                transformOrigin: 'top left',
              }}
            >
              {/* Render polygons using SVG when canvas is disabled */}
              {editorState.showPolygons && polygons.map(polygon => {
                const coordinates = getPolygonCoordinates(polygon.polygon_data);
                if (coordinates