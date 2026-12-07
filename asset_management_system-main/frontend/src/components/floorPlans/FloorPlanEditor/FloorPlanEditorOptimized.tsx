/**
 * Example integration of performance optimizations into the existing FloorPlanEditor
 * This shows how to apply the optimizations while preserving all business logic
 */

import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import {
  Box,
  Paper,
  Typography,
  IconButton,
  Tooltip,
  CircularProgress,
  Alert,
  Slider,
  ButtonGroup,
  Button,
  ToggleButton,
  ToggleButtonGroup,
  Drawer,
  Card,
  CardContent,
  Badge,
  Avatar,
  Chip,
  useTheme
} from '@mui/material';
import {
  ZoomIn,
  ZoomOut,
  ZoomOutMap,
  PanTool,
  Edit,
  Save,
  Cancel,
  Visibility,
  Layers,
  Speed,
  CropFree,
  OpenWith,
} from '@mui/icons-material';

// Import existing types and services (preserve all business logic)
import { FloorPlan } from '../../../types/floorPlan.types';
import {
  FloorPlanPolygon,
  FloorPlanAssetPosition,
  FloorPlanEditorState,
} from '../../../types/floorPlanIntegration.types';
import floorPlanIntegrationService from '../../../services/floorPlanIntegrationService';
import toast from '../../../utils/toast';
import api from '../../../services/api';

// Import performance optimizations
import {
  usePerformanceMonitor,
  useOptimizedMouseHandlers,
  useVisiblePolygons,
  useRenderScheduler,
  useSimpleVirtualList,
  useCoordinateTransform,
  PerformanceMetricsPanel,
  PerformanceIndicator,
} from './FloorPlanEditorPerformancePatches';

interface FloorPlanEditorOptimizedProps {
  floorPlan: FloorPlan;
  onClose?: () => void;
  onSave?: () => void;
  readOnly?: boolean;
  enablePerformanceOptimizations?: boolean;
}

const FloorPlanEditorOptimized: React.FC<FloorPlanEditorOptimizedProps> = ({
  floorPlan,
  onClose,
  onSave,
  readOnly = false,
  enablePerformanceOptimizations = true,
}) => {
  // Preserve all existing state (business logic unchanged)
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [showPerformancePanel, setShowPerformancePanel] = useState(false);
  const theme = useTheme();

  // View state (preserve existing structure)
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

  // Editor state (preserve existing business logic)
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

  // Data state (preserve existing business logic)
  const [polygons, setPolygons] = useState<FloorPlanPolygon[]>([]);
  const [assetPositions, setAssetPositions] = useState<FloorPlanAssetPosition[]>([]);
  const [polygonListScrollTop, setPolygonListScrollTop] = useState(0);

  // Refs (preserve existing structure)
  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);

  // Calculate container size for optimizations
  const containerSize = useMemo(() => {
    if (!containerRef.current) return { width: 800, height: 600 };
    const rect = containerRef.current.getBoundingClientRect();
    return { width: rect.width, height: rect.height };
  }, [containerRef.current]);

  // PERFORMANCE OPTIMIZATIONS (only when enabled)
  const performanceMonitor = usePerformanceMonitor(
    enablePerformanceOptimizations && process.env.NODE_ENV === 'development'
  );

  const { scheduleRender } = useRenderScheduler();

  const visiblePolygons = useVisiblePolygons(
    enablePerformanceOptimizations ? polygons : polygons,
    viewState,
    containerSize
  );

  const virtualPolygonList = useSimpleVirtualList(
    polygons,
    400, // container height
    60,  // item height
    polygonListScrollTop
  );

  const { screenToWorld } = useCoordinateTransform(viewState);

  // Preserve existing utility functions (business logic unchanged)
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

  // ORIGINAL MOUSE HANDLERS (business logic preserved)
  const handleMouseDown = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!canvasRef.current) return;

    const canvas = canvasRef.current;
    const rect = canvas.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    const [imageX, imageY] = screenToWorld(x, y);

    if (editorState.mode === 'view' || editorState.mode === 'edit') {
      setViewState(prev => ({
        ...prev,
        mousePressed: true,
        imageDragStart: { x: event.clientX, y: event.clientY }
      }));
    } else if (editorState.mode === 'draw' && !readOnly) {
      setEditorState(prev => ({
        ...prev,
        polygonState: {
          ...prev.polygonState,
          isDrawing: true,
          currentPoints: [...prev.polygonState.currentPoints, [imageX, imageY]]
        }
      }));
    }
  }, [editorState.mode, readOnly, screenToWorld]);

  const handleMouseMove = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!canvasRef.current) return;

    const canvas = canvasRef.current;
    const rect = canvas.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;

    // Handle image panning (preserve existing logic)
    const isLeftButtonPressed = (event.buttons & 1) === 1;
    
    if (viewState.mousePressed === true &&
        (editorState.mode === 'view' || editorState.mode === 'edit') &&
        isLeftButtonPressed) {
      
      const deltaX = event.clientX - viewState.imageDragStart.x;
      const deltaY = event.clientY - viewState.imageDragStart.y;
      const distance = Math.sqrt(deltaX * deltaX + deltaY * deltaY);
      
      if (distance > 5 || viewState.isImageDragging) {
        event.preventDefault();
        setViewState(prev => ({
          ...prev,
          isImageDragging: true,
          panX: prev.panX + deltaX,
          panY: prev.panY + deltaY,
          imageDragStart: { x: event.clientX, y: event.clientY }
        }));
      }
    }
  }, [viewState.mousePressed, viewState.isImageDragging, viewState.imageDragStart, editorState.mode]);

  const handleMouseUp = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (viewState.mousePressed || viewState.isImageDragging) {
      setViewState(prev => ({
        ...prev,
        isImageDragging: false,
        mousePressed: false
      }));
    }
  }, [viewState.mousePressed, viewState.isImageDragging]);

  // OPTIMIZED MOUSE HANDLERS (performance enhancement)
  const originalMouseHandlers = {
    onMouseMove: handleMouseMove,
    onMouseDown: handleMouseDown,
    onMouseUp: handleMouseUp,
  };

  const optimizedMouseHandlers = useOptimizedMouseHandlers(
    originalMouseHandlers,
    enablePerformanceOptimizations ? performanceMonitor : undefined
  );

  // PRESERVE EXISTING DATA LOADING (business logic unchanged)
  useEffect(() => {
    loadFloorPlanData();
  }, [floorPlan.id]);

  const loadFloorPlanData = async () => {
    try {
      setLoading(true);
      setError(null);

      await loadAuthenticatedImage();

      const [polygonsResponse, assetPositionsResponse] = await Promise.all([
        floorPlanIntegrationService.getPolygons(floorPlan.id),
        floorPlanIntegrationService.getAssetPositions(floorPlan.id),
      ]);

      setPolygons(polygonsResponse.results);
      setAssetPositions(assetPositionsResponse.results);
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
      
      if (imageEndpoint?.startsWith('/')) {
        imageEndpoint = imageEndpoint.substring(1);
      }

      const response = await api.get(imageEndpoint || `floor-plans/${floorPlan.id}/preview/`, {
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

  // OPTIMIZED POLYGON RENDERING
  const renderPolygons = () => {
    if (!editorState.showPolygons) return null;

    // Use visible polygons for performance, fall back to all polygons
    const polygonsToRender = enablePerformanceOptimizations && polygons.length > 50 
      ? visiblePolygons 
      : polygons;

    return polygonsToRender.map(polygon => {
      const coordinates = getPolygonCoordinates(polygon.polygon_data);
      const isSelected = editorState.polygonState.selectedPolygon === polygon.id;
      
      if (coordinates.length < 3) return null;

      return (
        <g key={polygon.id}>
          <polygon
            points={coordinates.map(([x, y]) => `${x},${y}`).join(' ')}
            fill={polygon.color || theme.palette.primary.main}}
            fillOpacity={0.3}
            stroke={isSelected ? '#FF5722' : (polygon.color || theme.palette.primary.main)}
            strokeWidth={isSelected ? 3 : 2}
            className={`polygon ${isSelected ? 'selected' : ''}`}
            style={{
              cursor: editorState.mode === 'edit' ? 'move' :
                     editorState.mode === 'view' ? 'pointer' : 'default',
              strokeDasharray: isSelected ? '5,5' : 'none'
            }}
            onClick={(e: any) => {
              e.stopPropagation();
              if (editorState.mode === 'edit') {
                setEditorState(prev => ({
                  ...prev,
                  polygonState: {
                    ...prev.polygonState,
                    selectedPolygon: isSelected ? undefined : polygon.id,
                  },
                }));
              }
            }}
          />
          
          {/* Polygon label */}
          <text
            x={coordinates.reduce((sum, [x]) => sum + x, 0) / coordinates.length}
            y={coordinates.reduce((sum, [, y]) => sum + y, 0) / coordinates.length}
            textAnchor="middle"
            fontSize="12"
            fill="#333"
            fontWeight="500"
            className="polygon-label"
          >
            {polygon.label || polygon.name || 'Unnamed'}
          </text>
        </g>
      );
    });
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
              Loading optimized floor plan editor...
            </Typography>
          </Box>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Alert severity="error" sx={{ m: 2, borderRadius: 2 }}>
        <Typography variant="body1" fontWeight={500}>
          {error}
        </Typography>
      </Alert>
    );
  }

  return (
    <Box sx={{
      display: 'flex',
      height: '800px',
      borderRadius: 2,
      overflow: 'hidden',
      boxShadow: 3,
      bgcolor: 'background.paper',
      position: 'relative'
    }}>
      {/* OPTIMIZED SIDEBAR with Virtual List */}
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
              Floor Plan Editor
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9, mt: 0.5 }}>
              {floorPlan.name}
            </Typography>
          </Box>
          {enablePerformanceOptimizations && process.env.NODE_ENV === 'development' && (
            <IconButton
              size="small"
              onClick={() => setShowPerformancePanel(!showPerformancePanel)}
              sx={{ color: 'primary.contrastText' }}
            >
              <Speed />
            </IconButton>
          )}
        </Box>
        
        {/* Tools Section (preserve existing business logic) */}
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

        {/* OPTIMIZED POLYGON LIST with Virtual Scrolling */}
        <Box sx={{ p: 2 }}>
          <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 2 }}>
            Polygons ({polygons.length})
            {enablePerformanceOptimizations && (
              <PerformanceIndicator 
                optimizationsEnabled={[
                  'Throttled Events',
                  'Viewport Culling',
                  ...(virtualPolygonList.isVirtualized ? ['Virtual List'] : [])
                ]}
                polygonCount={polygons.length}
              />
            )}
          </Typography>
          
          {virtualPolygonList.isVirtualized ? (
            // Virtual list for large datasets
            <Box 
              sx={{ height: 400, overflow: 'auto' }}
              onScroll={(e) => setPolygonListScrollTop((e.target as HTMLElement).scrollTop)}
            >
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
                      '&:hover': { boxShadow: 2 },
                      ...(editorState.polygonState.selectedPolygon === polygon.id && {
                        borderColor: 'primary.main',
                        bgcolor: 'primary.50'
                      })
                    }}
                    onClick={() => {
                      setEditorState(prev => ({
                        ...prev,
                        polygonState: {
                          ...prev.polygonState,
                          selectedPolygon: polygon.id,
                        },
                      }));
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
                  onClick={() => {
                    setEditorState(prev => ({
                      ...prev,
                      polygonState: {
                        ...prev.polygonState,
                        selectedPolygon: polygon.id,
                      },
                    }));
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

      {/* MAIN EDITOR (preserve existing structure) */}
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
                {enablePerformanceOptimizations && (
                  <Chip
                    label="Optimized"
                    size="small"
                    color="success"
                    sx={{ ml: 1, height: 20, fontSize: '0.6rem' }}
                  />
                )}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {floorPlan.location_name} • {getFileFormat(floorPlan.document?.mime_type)} • {floorPlan.width}×{floorPlan.height}px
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

        {/* CANVAS CONTAINER with Optimized Rendering */}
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

          {/* SVG Overlay with Optimized Polygon Rendering */}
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
            {renderPolygons()}
          </svg>

          {/* Canvas for Mouse Interactions with Performance Optimization */}
          <canvas
            ref={canvasRef}
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: '100%',
              height: '100%',
              cursor: editorState.mode === 'draw' ? 'crosshair' :
                     editorState.mode === 'edit' ? 'pointer' :
                     viewState.isImageDragging ? 'grabbing' : 'grab',
              pointerEvents: 'auto',
            }}
            onMouseDown={enablePerformanceOptimizations ? optimizedMouseHandlers.onMouseDown : handleMouseDown}
            onMouseMove={enablePerformanceOptimizations ? optimizedMouseHandlers.onMouseMove : handleMouseMove}
            onMouseUp={enablePerformanceOptimizations ? optimizedMouseHandlers.onMouseUp : handleMouseUp}
          />
        </Box>
      </Paper>

      {/* PERFORMANCE METRICS PANEL (Development Only) */}
      {enablePerformanceOptimizations && process.env.NODE_ENV === 'development' && (
        <PerformanceMetricsPanel
          metrics={performanceMonitor.getMetrics()}
          visible={showPerformancePanel}
          onClose={() => setShowPerformancePanel(false)}
        />
      )}
    </Box>
  );
};

export default FloorPlanEditorOptimized;