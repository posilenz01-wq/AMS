import React, { useState, useEffect, useRef, useCallback } from 'react';
import axios from 'axios';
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
  Divider,
  TextField,
  Chip,
  Dialog,
  DialogContent,
  DialogActions,
  Switch,
  Card,
  CardContent,
  Badge,
  Fade,
  Avatar,
  useTheme,
} from '@mui/material';
import {
  ZoomIn,
  ZoomOut,
  ZoomOutMap,
  PanTool,
  Add,
  Delete,
  Save,
  Cancel,
  Visibility,
  Layers,
  LocationOn,
  Warning,
  CropFree,
  Rectangle,
  OpenWith,
  Undo,
  Redo,
  CropSquare,
  RadioButtonChecked,
  Refresh,
  ExpandMore as ExpandMoreIcon,
} from '@mui/icons-material';
import { FloorPlan } from '@/types/floorPlan.types';
import {
  FloorPlanPolygon,
  FloorPlanAssetPosition,
  AssetMislocationEvent,
  FloorPlanEditorState,
  PolygonCreateInput,
  AssetPositionCreateInput,
} from '@/types/floorPlanIntegration.types';
import floorPlanIntegrationService from '@/services/floorPlanIntegrationService';
import TreeSelect from '@components/common/TreeSelect';
import assetService from '@/services/assetService';
import { useGetLocationHierarchyQuery } from '@/store/api/locationApi';
import { Asset } from '@/types/asset.types';
import toast from '@/utils/toast';
import { getDocumentUrl } from '@/services/documentService';

interface FloorPlanEditorProps {
  floorPlan: FloorPlan;
  onClose?: () => void;
  onSave?: () => void;
  readOnly?: boolean;
}

interface ViewState {
  zoom: number;
  panX: number;
  panY: number;
  isDragging: boolean;
  dragStart: { x: number; y: number };
  isImageDragging: boolean;
  imageDragStart: { x: number; y: number };
  mousePressed: boolean;
  imageLoaded: boolean;
  imageDimensions: { width: number; height: number };
  containerDimensions: { width: number; height: number };
}

interface ShapeDrawingState {
  isDrawing: boolean;
  startPoint: [number, number] | null;
  currentPoint: [number, number] | null;
  shapeType: 'square' | 'rectangle' | 'circle' | null;
}

// Keep POLYGON_TYPES for backward compatibility with existing polygons
// that might still have polygon_type values, but no longer used for new polygons
const POLYGON_TYPES = [
  { value: 'ROOM', label: 'Room', color: '#3FAE2A', icon: '🏠' },
  { value: 'ZONE', label: 'Zone', color: '#4CAF50', icon: '📍' },
  { value: 'AREA', label: 'Area', color: '#FF9800', icon: '📐' },
  { value: 'RESTRICTED', label: 'Restricted', color: '#F44336', icon: '🚫' },
  { value: 'EMERGENCY_EXIT', label: 'Emergency Exit', color: '#E91E63', icon: '🚪' },
  { value: 'STORAGE', label: 'Storage', color: '#9C27B0', icon: '📦' },
];

const DRAWING_TOOLS = [
  { value: 'square', label: 'Square', icon: <CropSquare />, description: 'Draw perfect squares' },
  { value: 'rectangle', label: 'Rectangle', icon: <Rectangle />, description: 'Draw rectangles' },
  { value: 'circle', label: 'Circle', icon: <RadioButtonChecked />, description: 'Draw circles' },
];

const EDITOR_TOOLS = [
  { value: 'select', label: 'Select', icon: <OpenWith />, description: 'Select and manipulate polygons' },
  { value: 'draw', label: 'Draw', icon: <CropFree />, description: 'Draw new polygons' },
  { value: 'pan', label: 'Pan', icon: <PanTool />, description: 'Pan and navigate the floor plan' },
];

// Minimum width/height (image px) of a polygon, in line with the circle tool's minimum radius
const MIN_SHAPE_SIZE = 5;
const SHAPE_TOO_SMALL_MESSAGE = 'Shape is too small or flat. Click and drag to draw a larger area.';

// Returns why the coordinates can't form a polygon (too few points, a line or a tiny area), or null
const getPolygonGeometryError = (coordinates?: Array<[number, number]>): string | null => {
  if (!coordinates || coordinates.length < 3) {
    return 'A polygon must have at least 3 points';
  }

  const xs = coordinates.map(([x]) => x);
  const ys = coordinates.map(([, y]) => y);
  const width = Math.max(...xs) - Math.min(...xs);
  const height = Math.max(...ys) - Math.min(...ys);
  const area = floorPlanIntegrationService.calculatePolygonArea(coordinates);

  if (width < MIN_SHAPE_SIZE || height < MIN_SHAPE_SIZE || area < MIN_SHAPE_SIZE * MIN_SHAPE_SIZE) {
    return SHAPE_TOO_SMALL_MESSAGE;
  }

  return null;
};

const FloorPlanEditor: React.FC<FloorPlanEditorProps> = ({
  floorPlan,
  onClose,
  onSave,
  readOnly = false,
}): React.ReactElement => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);

  // Location search state for TreeSelect
  const [locationSearchTerm, setLocationSearchTerm] = useState('');

  // Location data for TreeSelect using hierarchy query
  const siteId = floorPlan.location_detail?.site || '';
  const rootLocationId = floorPlan.location || '';
  
  const {
    data: hierarchyData,
    isLoading: isLocationsLoading,
    error: locationsError,
  } = useGetLocationHierarchyQuery({
    siteId,
    rootLocationId,
  }, {
    skip: !siteId || !rootLocationId, // Skip query if required parameters are missing
  });

  // Transform hierarchy data to tree structure for TreeSelect
  const locationTreeData = React.useMemo(() => {
    if (!hierarchyData) return [];
    
    // Convert hierarchy data to TreeSelect format
    const convertToTreeSelectFormat = (node: any): any => {
      return {
        id: node.id,
        name: node.name,
        parent_id: node.parent_id || null,
        children: node.children ? node.children.map(convertToTreeSelectFormat) : undefined,
      };
    };

    // Handle both cases: array of nodes or single object
    if (Array.isArray(hierarchyData)) {
      return hierarchyData.map(convertToTreeSelectFormat);
    } else {
      return [convertToTreeSelectFormat(hierarchyData)];
    }
  }, [hierarchyData]);

  // View state
  const [viewState, setViewState] = useState<ViewState>({
    zoom: 1,
    panX: 0,
    panY: 0,
    isDragging: false,
    dragStart: { x: 0, y: 0 },
    isImageDragging: false,
    imageDragStart: { x: 0, y: 0 },
    mousePressed: false,
    imageLoaded: false,
    imageDimensions: { width: 0, height: 0 },
    containerDimensions: { width: 0, height: 0 }
  });

  // Shape drawing state
  const [shapeDrawing, setShapeDrawing] = useState<ShapeDrawingState>({
    isDrawing: false,
    startPoint: null,
    currentPoint: null,
    shapeType: null,
  });

  // Drawing tool state
  const [selectedDrawingTool, setSelectedDrawingTool] = useState<string>('square');
  
  // Editor tool state
  const [selectedEditorTool, setSelectedEditorTool] = useState<string>('select');

  // Assets state
  const [locationAssets, setLocationAssets] = useState<Asset[]>([]);
  const [hoveredAsset, setHoveredAsset] = useState<FloorPlanAssetPosition | null>(null);
  const [assetTooltip, setAssetTooltip] = useState<{
    visible: boolean;
    x: number;
    y: number;
    asset: FloorPlanAssetPosition | null;
  }>({ visible: false, x: 0, y: 0, asset: null });

  // Editor state - Default to edit mode
  const [editorState, setEditorState] = useState<FloorPlanEditorState>({
    mode: 'edit',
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

  // Data state
  const [polygons, setPolygons] = useState<FloorPlanPolygon[]>([]);
  const [assetPositions, setAssetPositions] = useState<FloorPlanAssetPosition[]>([]);
  const [mislocationEvents, setMislocationEvents] = useState<AssetMislocationEvent[]>([]);

  // Dialog state
  const [polygonDialog, setPolygonDialog] = useState<{
    open: boolean;
    polygon?: FloorPlanPolygon;
    coordinates?: Array<[number, number]>;
    polygonName?: string;
    description?: string;
    selectedLocation?: string;
  }>({ open: false });
  const polygonGeometryError = getPolygonGeometryError(polygonDialog.coordinates);

  // Polygon assignment dialog (Edit mode)
  const [assignmentDialog, setAssignmentDialog] = useState<{
    open: boolean;
    polygon?: FloorPlanPolygon;
    currentLocation?: string;
    currentLocationName?: string;
    polygonName?: string;
  }>({ open: false });

  // Polygon view dialog (View mode)
  const [polygonViewDialog, setPolygonViewDialog] = useState<{
    open: boolean;
    polygon?: FloorPlanPolygon;
    currentLocation?: string;
    currentLocationName?: string;
  }>({ open: false });

  // Asset details dialog
  const [assetDetailsDialog, setAssetDetailsDialog] = useState<{
    open: boolean;
    polygon?: FloorPlanPolygon;
    assets?: any[];
  }>({ open: false });

  // Asset information dialog for individual asset clicks
  const [assetInfoDialog, setAssetInfoDialog] = useState<{
    open: boolean;
    asset?: FloorPlanAssetPosition;
  }>({ open: false });

  // Polygon editing state
  const [polygonEditState, setPolygonEditState] = useState<{
    editingPolygon?: string;
    draggedVertex?: { polygonId: string; vertexIndex: number };
    draggedPolygon?: string;
    dragOffset?: { x: number; y: number };
    originalCoordinates?: Array<[number, number]>;
  }>({});

  // Undo/Redo state
  const [undoRedoState, setUndoRedoState] = useState<{
    history: Array<{ polygonId: string; coordinates: Array<[number, number]> }>;
    currentIndex: number;
  }>({
    history: [],
    currentIndex: -1,
  });

  // Pending changes state for batch save
  const [pendingChanges, setPendingChanges] = useState<{
    [polygonId: string]: {
      coordinates: Array<[number, number]>;
      originalCoordinates: Array<[number, number]>;
    };
  }>({});

  // Delete confirmation dialog
  const [deleteConfirmDialog, setDeleteConfirmDialog] = useState<{
    open: boolean;
    polygon?: FloorPlanPolygon;
  }>({ open: false });

  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const theme = useTheme();

  // Performance optimization: Debounced resize observer
  const resizeObserverRef = useRef<ResizeObserver | null>(null);
  const coordinateTransformRef = useRef<{
    imageToContainer: (x: number, y: number) => [number, number];
    containerToImage: (x: number, y: number) => [number, number];
    isPointInBounds: (x: number, y: number) => boolean;
  } | null>(null);

  // Performance-optimized coordinate transformation functions
  const updateCoordinateTransforms = useCallback(() => {
    const container = containerRef.current;
    const image = imageRef.current;
    
    if (!container || !image || !viewState.imageLoaded) {
      coordinateTransformRef.current = null;
      return;
    }

    const containerRect = container.getBoundingClientRect();
    const imageRect = image.getBoundingClientRect();
    
    // Cache transform functions for performance
    coordinateTransformRef.current = {
      // Convert image coordinates to container coordinates
      imageToContainer: (x: number, y: number): [number, number] => {
        const containerX = (x * viewState.zoom) + viewState.panX;
        const containerY = (y * viewState.zoom) + viewState.panY;
        return [containerX, containerY];
      },
      
      // Convert container coordinates to image coordinates
      containerToImage: (x: number, y: number): [number, number] => {
        const imageX = (x - viewState.panX) / viewState.zoom;
        const imageY = (y - viewState.panY) / viewState.zoom;
        return [imageX, imageY];
      },
      
      // Check if point is within image bounds
      isPointInBounds: (x: number, y: number): boolean => {
        return x >= 0 && y >= 0 &&
               x <= viewState.imageDimensions.width &&
               y <= viewState.imageDimensions.height;
      }
    };
  }, [viewState.zoom, viewState.panX, viewState.panY, viewState.imageLoaded, viewState.imageDimensions]);

  // Update transforms when view state changes
  useEffect(() => {
    updateCoordinateTransforms();
  }, [updateCoordinateTransforms]);

  // Utility function to extract coordinates from polygon data
  const getPolygonCoordinates = (polygonData: any): Array<[number, number]> => {
    if (Array.isArray(polygonData)) {
      // Backend format: array of {x, y} objects
      return polygonData.map((point: {x: number, y: number}) => [point.x, point.y] as [number, number]);
    } else if (polygonData && polygonData.coordinates) {
      // Legacy frontend format: object with coordinates array
      return polygonData.coordinates;
    }
    return [];
  };

  // Performance-optimized coordinate conversion with precise alignment
  const getImageCoordinates = useCallback(
    (clientX: number, clientY: number): [number, number] | null => {
      const svg = svgRef.current;

      if (!svg || !viewState.imageLoaded) {
        return null;
      }

      const rect = svg.getBoundingClientRect();

      // Mouse position relative to SVG
      const svgX = clientX - rect.left;
      const svgY = clientY - rect.top;

      // Convert to image coordinates
      const imageX = (svgX - viewState.panX) / viewState.zoom;
      const imageY = (svgY - viewState.panY) / viewState.zoom;

      const roundedX = Math.round(imageX * 10) / 10;
      const roundedY = Math.round(imageY * 10) / 10;

      // Bounds validation
      if (
        roundedX < -10 ||
        roundedY < -10 ||
        roundedX > viewState.imageDimensions.width + 10 ||
        roundedY > viewState.imageDimensions.height + 10
      ) {
        return null;
      }

      return [roundedX, roundedY];
    },
    [
      viewState.panX,
      viewState.panY,
      viewState.zoom,
      viewState.imageLoaded,
      viewState.imageDimensions,
    ]
  );

  // Load data
  useEffect(() => {
    loadFloorPlanData();
  }, [floorPlan.id]);

  // Setup ResizeObserver for container dimension tracking
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    // Debounced resize handler for performance
    let resizeTimeout: number;
    const handleResize = (entries: ResizeObserverEntry[]) => {
      clearTimeout(resizeTimeout);
      resizeTimeout = setTimeout(() => {
        const entry = entries[0];
        if (entry) {
          const { width, height } = entry.contentRect;
          setViewState(prev => ({
            ...prev,
            containerDimensions: { width, height }
          }));
          // Update coordinate transforms when container resizes
          updateCoordinateTransforms();
        }
      }, 100); // 100ms debounce
    };

    resizeObserverRef.current = new ResizeObserver(handleResize);
    resizeObserverRef.current.observe(container);

    return () => {
      if (resizeObserverRef.current) {
        resizeObserverRef.current.disconnect();
        resizeObserverRef.current = null;
      }
      clearTimeout(resizeTimeout);
    };
  }, [updateCoordinateTransforms]);

  // Cleanup blob URL on unmount
  useEffect(() => {
    return () => {
      if (imageUrl) {
        URL.revokeObjectURL(imageUrl);
      }
    };
  }, [imageUrl]);

  // Global mouse event handlers for polygon editing with boundary constraints
  useEffect(() => {
    const handleGlobalMouseMove = (event: MouseEvent) => {
      if (polygonEditState.draggedVertex || polygonEditState.draggedPolygon) {
        const svg = svgRef.current;
        if (!svg) return;

        const rect = svg.getBoundingClientRect();
        const x = event.clientX - rect.left;
        const y = event.clientY - rect.top;

        // Convert to SVG coordinates (already transformed)
        const svgX = x / viewState.zoom;
        const svgY = y / viewState.zoom;

        // Constrain coordinates to image boundaries with performance optimization
        const constrainToImageBounds = (x: number, y: number): [number, number] => {
          const margin = 5; // Small margin to prevent edge issues
          return [
            Math.max(margin, Math.min(viewState.imageDimensions.width - margin, x)),
            Math.max(margin, Math.min(viewState.imageDimensions.height - margin, y))
          ];
        };

        // Handle polygon vertex dragging with boundary constraints
        if (polygonEditState.draggedVertex) {
          const { polygonId, vertexIndex } = polygonEditState.draggedVertex;
          const polygon = polygons.find((p: FloorPlanPolygon) => p.id === polygonId);
          
          if (polygon && polygonEditState.originalCoordinates) {
            const newCoordinates = [...polygonEditState.originalCoordinates];
            const [constrainedX, constrainedY] = constrainToImageBounds(svgX, svgY);
            newCoordinates[vertexIndex] = [constrainedX, constrainedY];
            
            // Update the polygon temporarily for visual feedback
            setPolygons((prev: FloorPlanPolygon[]) => prev.map((p: FloorPlanPolygon) => {
              if (p.id === polygonId) {
                return {
                  ...p,
                  polygon_data: newCoordinates.map(([x, y]) => ({ x, y }))
                };
              }
              return p;
            }));
          }
        }

        // Handle polygon dragging with boundary constraints
        if (polygonEditState.draggedPolygon && polygonEditState.dragOffset && polygonEditState.originalCoordinates) {
          const newCentroid: [number, number] = [svgX - polygonEditState.dragOffset.x, svgY - polygonEditState.dragOffset.y];
          const originalCentroid = floorPlanIntegrationService.calculatePolygonCentroid(polygonEditState.originalCoordinates);
          const deltaX = newCentroid[0] - originalCentroid[0];
          const deltaY = newCentroid[1] - originalCentroid[1];
          
          const proposedCoordinates = polygonEditState.originalCoordinates.map(([x, y]: [number, number]) => [x + deltaX, y + deltaY] as [number, number]);
          
          // Check if all points would be within bounds
          const allPointsInBounds = proposedCoordinates.every(([x, y]) =>
            x >= 5 && y >= 5 &&
            x <= viewState.imageDimensions.width - 5 &&
            y <= viewState.imageDimensions.height - 5
          );
          
          // Only update if all points remain within bounds
          if (allPointsInBounds) {
            // Update the polygon temporarily for visual feedback
            setPolygons((prev: FloorPlanPolygon[]) => prev.map((p: FloorPlanPolygon) => {
              if (p.id === polygonEditState.draggedPolygon) {
                return {
                  ...p,
                  polygon_data: proposedCoordinates.map(([x, y]: [number, number]) => ({ x, y }))
                };
              }
              return p;
            }));
          }
        }
      }
    };

    const handleGlobalMouseUp = () => {
      if (polygonEditState.draggedVertex || polygonEditState.draggedPolygon) {
        const polygonId = polygonEditState.draggedVertex?.polygonId || polygonEditState.draggedPolygon;
        
        if (polygonId) {
          const polygon = polygons.find((p: FloorPlanPolygon) => p.id === polygonId);
          if (polygon) {
            const coordinates = getPolygonCoordinates(polygon.polygon_data);
            const originalCoordinates = polygonEditState.originalCoordinates || coordinates;
            
            // Save to undo/redo history before storing as pending change
            if (originalCoordinates) {
              savePolygonToHistory(polygonId, originalCoordinates);
            }
            
            // Store changes as pending instead of immediately saving
            setPendingChanges((prev: any) => ({
              ...prev,
              [polygonId]: {
                coordinates,
                originalCoordinates
              }
            }));
            
            toast.info('Changes will be saved when you click "Save Changes"');
          }
        }
        
        // Clear editing state
        setPolygonEditState({});
      }
    };

    if (polygonEditState.draggedVertex || polygonEditState.draggedPolygon) {
      document.addEventListener('mousemove', handleGlobalMouseMove);
      document.addEventListener('mouseup', handleGlobalMouseUp);
      
      return () => {
        document.removeEventListener('mousemove', handleGlobalMouseMove);
        document.removeEventListener('mouseup', handleGlobalMouseUp);
      };
    }
    
    return () => {}; // Return empty cleanup function when not dragging
  }, [polygonEditState, viewState, polygons]);

  // Enhanced keyboard shortcuts for undo/redo and drawing controls
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      // Handle Escape key to cancel drawing
      if (event.key === 'Escape') {
        if (editorState.polygonState.isDrawing || shapeDrawing.isDrawing) {
          event.preventDefault();
          cancelDrawing();
          // Also reset shape drawing
          setShapeDrawing({
            isDrawing: false,
            startPoint: null,
            currentPoint: null,
            shapeType: null,
          });
          return;
        }
      }

      // Handle undo/redo in edit mode
      if (editorState.mode === 'edit' && !readOnly) {
        if ((event.ctrlKey || event.metaKey) && event.key === 'z' && !event.shiftKey) {
          event.preventDefault();
          handleUndo();
        } else if ((event.ctrlKey || event.metaKey) && (event.key === 'y' || (event.key === 'z' && event.shiftKey))) {
          event.preventDefault();
          handleRedo();
        }
      }

      // Handle Enter key to finish drawing
      if (event.key === 'Enter' && editorState.polygonState.isDrawing && editorState.polygonState.currentPoints.length >= 3) {
        event.preventDefault();
        finishDrawing();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [editorState.mode, editorState.polygonState.isDrawing, shapeDrawing.isDrawing, readOnly, undoRedoState]);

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
    
    // Auto-position assets for sub-locations that have polygons
    autoPositionAssetsInPolygons();
  };

  const getFileFormat = (mimeType?: string) => {
  if (!mimeType) return 'UNKNOWN';
  const format = mimeType.includes('/') ? mimeType.split('/')[1]: mimeType;
  return format ? format.toUpperCase() : 'UNKNOWN';
  };
  // F-FPI-04: Asset Auto-Association - automatically position assets within their assigned sub-location polygons
  const autoPositionAssetsInPolygons = async () => {
    try {
      // Get all assets for sub-locations that have polygons
      const subLocationIds = polygons.map((p: FloorPlanPolygon) => p.sub_location).filter(Boolean);
      
      for (const subLocationId of subLocationIds) {
        try {
          // Get assets for this sub-location
          const assets = await assetService.getLocationAssets(subLocationId!);
          
          // Find the polygon for this sub-location
          const polygon = polygons.find((p: FloorPlanPolygon) => p.sub_location === subLocationId);
          if (!polygon || assets.length === 0) continue;
          
          const coordinates = getPolygonCoordinates(polygon.polygon_data);
          if (coordinates.length < 3) continue;
          
          // Calculate polygon bounds and centroid
          const bounds = {
            minX: Math.min(...coordinates.map(([x]) => x)),
            maxX: Math.max(...coordinates.map(([x]) => x)),
            minY: Math.min(...coordinates.map(([, y]) => y)),
            maxY: Math.max(...coordinates.map(([, y]) => y))
          };
          
          const centroid = floorPlanIntegrationService.calculatePolygonCentroid(coordinates);
          
          // Position assets within the polygon
          const newPositions: FloorPlanAssetPosition[] = [];
          
          assets.forEach((asset, index) => {
            // Check if asset already has a position
            const existingPosition = assetPositions.find((pos: FloorPlanAssetPosition) => pos.asset === asset.id);
            if (existingPosition) return;
            
            // Calculate position within polygon bounds
            const angle = (index / assets.length) * 2 * Math.PI;
            const radius = Math.min(
              (bounds.maxX - bounds.minX) * 0.3,
              (bounds.maxY - bounds.minY) * 0.3
            );
            
            let posX = centroid[0] + Math.cos(angle) * radius;
            let posY = centroid[1] + Math.sin(angle) * radius;
            
            // Ensure position is within polygon bounds
            posX = Math.max(bounds.minX + 10, Math.min(bounds.maxX - 10, posX));
            posY = Math.max(bounds.minY + 10, Math.min(bounds.maxY - 10, posY));
            
            // Verify the position is actually inside the polygon
            if (!floorPlanIntegrationService.isPointInPolygon([posX, posY], coordinates)) {
              // Fallback to centroid if calculated position is outside
              posX = centroid[0];
              posY = centroid[1];
            }
            
            const newPosition: FloorPlanAssetPosition = {
              id: `temp-${asset.id}`,
              floor_plan: floorPlan.id,
              asset: asset.id,
              asset_details: {
                id: asset.id,
                name: asset.name,
                asset_tag: (asset as any).asset_tag || asset.id,
                category: asset.category
              },
              position_x: posX,
              position_y: posY,
              polygon: polygon.id,
              is_auto_positioned: true,
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString()
            };
            
            newPositions.push(newPosition);
          });
          
          // Add new positions to state
          if (newPositions.length > 0) {
            setAssetPositions((prev: FloorPlanAssetPosition[]) => [...prev, ...newPositions]);
          }
          
        } catch (error) {
          console.error(`Failed to load assets for sub-location ${subLocationId}:`, error);
        }
      }
    } catch (error) {
      console.error('Failed to auto-position assets:', error);
    }
  };

  const loadAuthenticatedImage = async () => {
    try {
      // Clean up previous image URL
      if (imageUrl) {
        URL.revokeObjectURL(imageUrl);
        setImageUrl(null);
      }

      // Determine which document to use for preview
      let documentId: string | null = null;
      
      // First try to use preview_document if available
      if (floorPlan.preview_document) {
        documentId = floorPlan.preview_document;
        console.log('Using preview_document for editor display:', documentId);
      }
      // Fallback to original_document if no preview available
      else if (floorPlan.original_document) {
        documentId = floorPlan.original_document;
        console.log('Using original_document as fallback for editor display:', documentId);
      }

      if (!documentId) {
        throw new Error('No document ID available for floor plan editor. Both preview_document and original_document are missing.');
      }

      // Use document service to get the document URL
      const blobUrl = await getDocumentUrl(documentId);
      setImageUrl(blobUrl);
      
      console.log('Successfully loaded document using document service for editor:', documentId);
    } catch (err) {
      console.error('Failed to load document for editor:', err);
      setError('Failed to load floor plan image. Please check if the floor plan exists and try again.');
    }
  };

  // Handle refresh functionality
  const handleRefresh = async () => {
    if (isRefreshing) return;
    
    try {
      setIsRefreshing(true);
      
      // Reload floor plan data
      await loadFloorPlanData();
      
      toast.success('Floor plan refreshed successfully');
    } catch (error) {
      console.error('Failed to refresh floor plan:', error);
      toast.error('Failed to refresh floor plan');
    } finally {
      setIsRefreshing(false);
    }
  };

  // Optimized image load handler
  const handleImageLoad = useCallback(() => {
    const image = imageRef.current;
    if (!image) return;

    const { naturalWidth, naturalHeight } = image;
    
    setViewState(prev => ({
      ...prev,
      imageLoaded: true,
      imageDimensions: { width: naturalWidth, height: naturalHeight }
    }));

    // Auto-fit large images for better initial view
    if (naturalWidth > 2000 || naturalHeight > 2000) {
      const container = containerRef.current;
      if (container) {
        const containerRect = container.getBoundingClientRect();
        const scaleX = containerRect.width / naturalWidth;
        const scaleY = containerRect.height / naturalHeight;
        const optimalScale = Math.min(scaleX, scaleY, 1) * 0.9; // 90% of container
        
        setViewState(prev => ({
          ...prev,
          zoom: optimalScale,
          panX: (containerRect.width - naturalWidth * optimalScale) / 2,
          panY: (containerRect.height - naturalHeight * optimalScale) / 2
        }));
      }
    }

    // Set loading to false after image loads
    setLoading(false);
  }, []);

  // Drawing tools
  const handleToolChange = (tool: string) => {
    if (readOnly) return;

    setEditorState((prev: FloorPlanEditorState) => ({
      ...prev,
      mode: tool as any,
      polygonState: {
        ...prev.polygonState,
        isDrawing: false,
        currentPoints: [],
        selectedPolygon: undefined,
        editingPolygon: undefined,
      },
      assetState: {
        ...prev.assetState,
        isPositioning: tool === 'position',
        selectedAsset: undefined,
        draggedAsset: undefined,
      },
    }));

    // Reset shape drawing state when changing tools
    setShapeDrawing({
      isDrawing: false,
      startPoint: null,
      currentPoint: null,
      shapeType: null,
    });
  };

  // Handle drawing tool change
  const handleDrawingToolChange = (tool: string) => {
    setSelectedDrawingTool(tool);
    // Reset any ongoing drawing
    setShapeDrawing({
      isDrawing: false,
      startPoint: null,
      currentPoint: null,
      shapeType: null,
    });
    setEditorState((prev: FloorPlanEditorState) => ({
      ...prev,
      polygonState: {
        ...prev.polygonState,
        isDrawing: false,
        currentPoints: [],
      },
    }));
  };

  // Enhanced mouse event handlers with optimized coordinate conversion and boundary constraints
  const handleMouseDown = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!canvasRef.current) return;

    // Use optimized coordinate conversion
    const imageCoords = getImageCoordinates(event.clientX, event.clientY);
    if (!imageCoords) return; // Out of bounds

    const [imageX, imageY] = imageCoords;

    // Boundary constraint helper function
    const constrainToImageBounds = (x: number, y: number): [number, number] => {
      const margin = 5; // Small margin to prevent edge issues
      return [
        Math.max(margin, Math.min(viewState.imageDimensions.width - margin, x)),
        Math.max(margin, Math.min(viewState.imageDimensions.height - margin, y))
      ];
    };

    if (editorState.mode === 'view' || (editorState.mode === 'edit' && selectedEditorTool === 'pan')) {
      // Start tracking mouse press for potential dragging
      setViewState((prev: ViewState) => ({
        ...prev,
        mousePressed: true,
        imageDragStart: { x: event.clientX, y: event.clientY }
      }));
    } else if ((editorState.mode === 'draw' || (editorState.mode === 'edit' && selectedEditorTool === 'draw')) && !readOnly) {
      // Start shape drawing for all tools (square, rectangle, circle) with boundary constraints
      const [constrainedX, constrainedY] = constrainToImageBounds(imageX, imageY);
      setShapeDrawing({
        isDrawing: true,
        startPoint: [constrainedX, constrainedY],
        currentPoint: [constrainedX, constrainedY],
        shapeType: selectedDrawingTool as 'square' | 'rectangle' | 'circle',
      });
    } else if (editorState.mode === 'position' && !readOnly) {
      const [constrainedX, constrainedY] = constrainToImageBounds(imageX, imageY);
      handleAssetPositioning([constrainedX, constrainedY]);
    } else if (editorState.mode === 'edit' && selectedEditorTool === 'select') {
      // Don't handle polygon selection here if we're already dragging
      if (!polygonEditState.draggedVertex && !polygonEditState.draggedPolygon) {
        handlePolygonSelection([imageX, imageY]);
      }
    }
  }, [editorState.mode, readOnly, selectedDrawingTool, selectedEditorTool, polygonEditState, getImageCoordinates, viewState.imageDimensions]);

  const handleMouseMove = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!canvasRef.current) return;

    // Use optimized coordinate conversion only when needed
    const imageCoords = polygonEditState.draggedVertex || polygonEditState.draggedPolygon || shapeDrawing.isDrawing
      ? getImageCoordinates(event.clientX, event.clientY)
      : null;

    // Boundary constraint helper function
    const constrainToImageBounds = (x: number, y: number): [number, number] => {
      const margin = 5; // Small margin to prevent edge issues
      return [
        Math.max(margin, Math.min(viewState.imageDimensions.width - margin, x)),
        Math.max(margin, Math.min(viewState.imageDimensions.height - margin, y))
      ];
    };

    // Handle polygon vertex dragging - highest priority with boundary constraints
    if (polygonEditState.draggedVertex && imageCoords) {
      event.preventDefault();
      const [imageX, imageY] = imageCoords;
      const [constrainedX, constrainedY] = constrainToImageBounds(imageX, imageY);
      const { polygonId, vertexIndex } = polygonEditState.draggedVertex;
      const polygon = polygons.find((p: FloorPlanPolygon) => p.id === polygonId);
      
      if (polygon && polygonEditState.originalCoordinates) {
        const newCoordinates = [...polygonEditState.originalCoordinates];
        newCoordinates[vertexIndex] = [constrainedX, constrainedY];
        
        // Update the polygon temporarily for visual feedback
        setPolygons((prev: FloorPlanPolygon[]) => prev.map((p: FloorPlanPolygon) => {
          if (p.id === polygonId) {
            return {
              ...p,
              polygon_data: newCoordinates.map(([x, y]) => ({ x, y }))
            };
          }
          return p;
        }));
      }
      return;
    }

    // Handle polygon dragging - second priority with boundary constraints
    if (polygonEditState.draggedPolygon && polygonEditState.dragOffset && polygonEditState.originalCoordinates && imageCoords) {
      event.preventDefault();
      const [imageX, imageY] = imageCoords;
      const newCentroid: [number, number] = [imageX - polygonEditState.dragOffset.x, imageY - polygonEditState.dragOffset.y];
      const originalCentroid = floorPlanIntegrationService.calculatePolygonCentroid(polygonEditState.originalCoordinates);
      const deltaX = newCentroid[0] - originalCentroid[0];
      const deltaY = newCentroid[1] - originalCentroid[1];
      
      const proposedCoordinates = polygonEditState.originalCoordinates.map(([x, y]: [number, number]) => [x + deltaX, y + deltaY] as [number, number]);
      
      // Check if all points would be within bounds
      const allPointsInBounds = proposedCoordinates.every(([x, y]) =>
        x >= 5 && y >= 5 &&
        x <= viewState.imageDimensions.width - 5 &&
        y <= viewState.imageDimensions.height - 5
      );
      
      // Only update if all points remain within bounds
      if (allPointsInBounds) {
        // Update the polygon temporarily for visual feedback
        setPolygons((prev: FloorPlanPolygon[]) => prev.map((p: FloorPlanPolygon) => {
          if (p.id === polygonEditState.draggedPolygon) {
            return {
              ...p,
              polygon_data: proposedCoordinates.map(([x, y]: [number, number]) => ({ x, y }))
            };
          }
          return p;
        }));
      }
      return;
    }

    // Handle shape drawing - only update current point if actively drawing with boundary constraints
    if (shapeDrawing.isDrawing && shapeDrawing.startPoint && imageCoords) {
      event.preventDefault();
      const [imageX, imageY] = imageCoords;
      const [constrainedX, constrainedY] = constrainToImageBounds(imageX, imageY);
      setShapeDrawing((prev: ShapeDrawingState) => ({
        ...prev,
        currentPoint: [constrainedX, constrainedY]
      }));
      return; // Exit early for shape drawing
    }

    // Handle image panning - ONLY in view mode with explicit mouse press
    const isLeftButtonPressed = (event.buttons & 1) === 1;
    
    if (viewState.mousePressed === true &&
        (editorState.mode === 'view' || (editorState.mode === 'edit' && selectedEditorTool === 'pan')) &&
        isLeftButtonPressed &&
        !polygonEditState.draggedVertex &&
        !polygonEditState.draggedPolygon &&
        !shapeDrawing.isDrawing) {
      
      // Only start dragging if mouse has moved a minimum distance (to distinguish from click)
      const deltaX = event.clientX - viewState.imageDragStart.x;
      const deltaY = event.clientY - viewState.imageDragStart.y;
      const distance = Math.sqrt(deltaX * deltaX + deltaY * deltaY);
      
      if (distance > 5 || viewState.isImageDragging) { // 5px threshold to start dragging
        event.preventDefault();
        
        // Apply pan constraints to prevent going too far off image
        const container = containerRef.current;
        if (container && viewState.imageLoaded) {
          const containerRect = container.getBoundingClientRect();
          const imageWidth = viewState.imageDimensions.width * viewState.zoom;
          const imageHeight = viewState.imageDimensions.height * viewState.zoom;
          
          // Calculate constrained pan values
          const newPanX = Math.min(
            containerRect.width * 0.5, // Allow 50% overpan
            Math.max(
              -imageWidth - containerRect.width * 0.5,
              viewState.panX + deltaX
            )
          );
          const newPanY = Math.min(
            containerRect.height * 0.5,
            Math.max(
              -imageHeight - containerRect.height * 0.5,
              viewState.panY + deltaY
            )
          );
          
          setViewState((prev: ViewState) => ({
            ...prev,
            isImageDragging: true,
            panX: newPanX,
            panY: newPanY,
            imageDragStart: { x: event.clientX, y: event.clientY }
          }));
        }
      }
    }
  }, [viewState.mousePressed, viewState.isImageDragging, viewState.imageDragStart, viewState.imageLoaded, viewState.imageDimensions, viewState.zoom, viewState.panX, viewState.panY, editorState.mode, selectedEditorTool, shapeDrawing.isDrawing, polygonEditState, polygons, getImageCoordinates]);

  const handleMouseUp = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    // Handle polygon editing completion
    if (polygonEditState.draggedVertex || polygonEditState.draggedPolygon) {
      const polygonId = polygonEditState.draggedVertex?.polygonId || polygonEditState.draggedPolygon;
      
      if (polygonId) {
        const polygon = polygons.find((p: FloorPlanPolygon) => p.id === polygonId);
        if (polygon) {
          const coordinates = getPolygonCoordinates(polygon.polygon_data);
          const originalCoordinates = polygonEditState.originalCoordinates || coordinates;
          
          // Save to undo/redo history before storing as pending change
          if (originalCoordinates) {
            savePolygonToHistory(polygonId, originalCoordinates);
          }
          
          // Store changes as pending instead of immediately saving
          setPendingChanges((prev: any) => ({
            ...prev,
            [polygonId]: {
              coordinates,
              originalCoordinates
            }
          }));
          
          toast.info('Changes will be saved when you click "Save Changes"');
        }
      }
      
      // Clear editing state
      setPolygonEditState({});
      return;
    }

    if (viewState.mousePressed || viewState.isImageDragging) {
      setViewState((prev: ViewState) => ({
        ...prev,
        isImageDragging: false,
        mousePressed: false
      }));
    } else if (shapeDrawing.isDrawing && shapeDrawing.startPoint && shapeDrawing.currentPoint) {
      // Finish shape drawing
      const coordinates = generateShapeCoordinates(
        shapeDrawing.startPoint,
        shapeDrawing.currentPoint,
        shapeDrawing.shapeType!
      );

      // A click without dragging or a straight-line drag gives a zero-area shape
      if (getPolygonGeometryError(coordinates)) {
        toast.warning(SHAPE_TOO_SMALL_MESSAGE);
      } else {
        setPolygonDialog({
          open: true,
          coordinates,
        });
      }

      setShapeDrawing({
        isDrawing: false,
        startPoint: null,
        currentPoint: null,
        shapeType: null,
      });
    }
  }, [viewState.isImageDragging, shapeDrawing, polygonEditState, polygons]);

  // Generate coordinates for shapes with proper ordering to prevent self-intersections
  const generateShapeCoordinates = (
    start: [number, number],
    end: [number, number],
    shapeType: 'square' | 'rectangle' | 'circle'
  ): Array<[number, number]> => {
    const [x1, y1] = start;
    const [x2, y2] = end;

    if (shapeType === 'square') {
      // For square, use the smaller dimension to make it a perfect square
      const width = Math.abs(x2 - x1);
      const height = Math.abs(y2 - y1);
      const size = Math.min(width, height);
      
      // Determine the direction based on drag
      const squareX2 = x1 + (x2 > x1 ? size : -size);
      const squareY2 = y1 + (y2 > y1 ? size : -size);
      
      // Ensure proper clockwise ordering to prevent self-intersections
      const minX = Math.min(x1, squareX2);
      const maxX = Math.max(x1, squareX2);
      const minY = Math.min(y1, squareY2);
      const maxY = Math.max(y1, squareY2);
      
      return [
        [minX, minY], // top-left
        [maxX, minY], // top-right
        [maxX, maxY], // bottom-right
        [minX, maxY], // bottom-left
      ];
    } else if (shapeType === 'rectangle') {
      // Ensure proper clockwise ordering to prevent self-intersections
      const minX = Math.min(x1, x2);
      const maxX = Math.max(x1, x2);
      const minY = Math.min(y1, y2);
      const maxY = Math.max(y1, y2);
      
      return [
        [minX, minY], // top-left
        [maxX, minY], // top-right
        [maxX, maxY], // bottom-right
        [minX, maxY], // bottom-left
      ];
    } else if (shapeType === 'circle') {
      // Generate circle points with consistent ordering
      const centerX = (x1 + x2) / 2;
      const centerY = (y1 + y2) / 2;
      const radius = Math.sqrt(Math.pow(x2 - x1, 2) + Math.pow(y2 - y1, 2)) / 2;
      
      // Minimum radius to prevent degenerate polygons
      if (radius < 5) {
        return [];
      }
      
      const points: Array<[number, number]> = [];
      const numPoints = Math.max(8, Math.min(32, Math.floor(radius / 2))); // Adaptive point count for performance
      
      for (let i = 0; i < numPoints; i++) {
        const angle = (i / numPoints) * 2 * Math.PI;
        const x = centerX + radius * Math.cos(angle);
        const y = centerY + radius * Math.sin(angle);
        points.push([Math.round(x * 100) / 100, Math.round(y * 100) / 100]); // Round to prevent floating point issues
      }
      
      return points;
    }
    
    return [];
  };

  // Load assets for selected location
  const loadLocationAssets = async (locationId: string) => {
    try {
      const assets = await assetService.getLocationAssets(locationId);
      setLocationAssets(assets);
    } catch (error) {
      console.error('Failed to load location assets:', error);
      toast.error('Failed to load location assets');
    }
  };

  // Handle polygon assignment to location and name update
  const handlePolygonAssignment = async (polygonId: string, locationId: string, polygonName?: string) => {
    try {
      // Prepare update data
      const updateData: any = {};
      
      // Add location if provided and not empty
      if (locationId && locationId.trim() !== '') {
        updateData.sub_location = locationId;
        updateData.metadata = {
          assigned_location: locationId,
        };
      }
      
      // Add polygon name if provided
      if (polygonName !== undefined && polygonName.trim() !== '') {
        updateData.label = polygonName.trim();
      }
      
      // Only proceed if there's something to update
      if (Object.keys(updateData).length === 0) {
        toast.info('No changes to save');
        return;
      }
      
      // Update polygon with location assignment and name using sub_location field
      const updatedPolygon = await floorPlanIntegrationService.updatePolygon(floorPlan.id, polygonId, updateData);
      
      // Update local state
      setPolygons((prev: FloorPlanPolygon[]) => prev.map((p: FloorPlanPolygon) => p.id === polygonId ? updatedPolygon : p));
      
      // Load assets for the assigned location if location was updated
      if (locationId && locationId.trim() !== '') {
        await loadLocationAssets(locationId);
      }
      
      toast.success('Polygon updated successfully');
      
      // Clear both dialog state and selected location to prevent reversion
      setAssignmentDialog({ open: false });
      setSelectedLocationForUpdate('');
    } catch (error: any) {
      console.error('Failed to update polygon:', error);
      
      // Extract specific error messages from API response
      let errorMessage = 'Failed to update polygon';
      
      if (error?.response?.data?.errors) {
        const errors = error.response.data.errors;
        const errorMessages: string[] = [];
        
        // Extract all error messages from the errors object
        Object.keys(errors).forEach(field => {
          const fieldErrors = Array.isArray(errors[field]) ? errors[field] : [errors[field]];
          fieldErrors.forEach((msg: string) => {
            errorMessages.push(msg);
          });
        });
        
        if (errorMessages.length > 0) {
          errorMessage = errorMessages.join('. ');
        }
      } else if (error?.response?.data?.message) {
        errorMessage = error.response.data.message;
      } else if (error?.message) {
        errorMessage = error.message;
      }
      
      toast.error(errorMessage);
    }
  };

  // State for tracking location selection in edit dialog
  const [selectedLocationForUpdate, setSelectedLocationForUpdate] = useState<string>('');

  // Get location name from ID
  const getLocationName = async (locationId: string): Promise<string> => {
    try {
      // This would need to be implemented in the service
      // For now, return the ID as fallback
      return locationId;
    } catch (error) {
      console.error('Failed to get location name:', error);
      return locationId;
    }
  };

  // Enhanced click handler that coordinates between canvas and SVG interactions
  const handleCanvasClick = useCallback((event: React.MouseEvent<HTMLCanvasElement | SVGSVGElement>) => {
    // In view mode, if we're not dragging, allow the click to proceed for polygon interaction
    if (editorState.mode === 'view' && !viewState.isImageDragging) {
      // Don't prevent the event, let it bubble to SVG polygons
      return;
    }
    
    // For other modes, use the standard mouse down handler
    handleMouseDown(event as React.MouseEvent<HTMLCanvasElement>);
  }, [handleMouseDown, editorState.mode, viewState.isImageDragging]);

  // Handle double-click to show polygon info
  const handleCanvasDoubleClick = useCallback((event: React.MouseEvent<HTMLCanvasElement | SVGSVGElement>) => {
    if (!canvasRef.current) return;

    const canvas = canvasRef.current;
    const rect = canvas.getBoundingClientRect();

    // Get mouse position relative to canvas
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;

    // Convert to image coordinates accounting for zoom and pan
    const imageX = (x - viewState.panX) / viewState.zoom;
    const imageY = (y - viewState.panY) / viewState.zoom;

    // Find polygon at this point
    const clickedPolygon = polygons.find((polygon: FloorPlanPolygon) => {
      const coordinates = getPolygonCoordinates(polygon.polygon_data);
      return floorPlanIntegrationService.isPointInPolygon([imageX, imageY], coordinates);
    });

    if (clickedPolygon) {
      // Get current location details
      const currentLocation = clickedPolygon.sub_location || clickedPolygon.metadata?.assigned_location;
      
      // Show different dialogs based on current mode
      if (editorState.mode === 'view') {
        // View mode: Show read-only dialog
        setPolygonViewDialog({
          open: true,
          polygon: clickedPolygon,
          currentLocation: currentLocation,
          currentLocationName: currentLocation, // This could be enhanced to fetch actual name
        });
      } else if (editorState.mode === 'edit' && selectedEditorTool === 'select') {
        // Edit mode with select tool: Show editable dialog
        setAssignmentDialog({
          open: true,
          polygon: clickedPolygon,
          currentLocation: currentLocation,
          currentLocationName: currentLocation, // This could be enhanced to fetch actual name
        });
      }
    }
  }, [viewState.panX, viewState.panY, viewState.zoom, polygons, editorState.mode, selectedEditorTool]);

  const handleDrawingClick = (point: [number, number]) => {
    setEditorState((prev: FloorPlanEditorState) => {
      const newPoints = [...prev.polygonState.currentPoints, point];
      
      return {
        ...prev,
        polygonState: {
          ...prev.polygonState,
          isDrawing: true,
          currentPoints: newPoints,
        },
      };
    });
  };

  const handleAssetPositioning = (point: [number, number]) => {
    if (!editorState.assetState.selectedAsset) return;

    // Find the polygon containing this point
    const containingPolygon = floorPlanIntegrationService.findNearestPolygon(point, polygons);

    // Create or update asset position
    const positionData: AssetPositionCreateInput = {
      floor_plan: floorPlan.id,
      asset: editorState.assetState.selectedAsset,
      position_x: point[0],
      position_y: point[1],
      polygon: containingPolygon?.id,
      is_auto_positioned: false,
    };

    createAssetPosition(positionData);
  };

  const handlePolygonSelection = (point: [number, number]) => {
    // Find all polygons containing the point, prioritizing child polygons
    const containingPolygons = polygons.filter((polygon: FloorPlanPolygon) => {
      const coordinates = getPolygonCoordinates(polygon.polygon_data);
      return floorPlanIntegrationService.isPointInPolygon(point, coordinates);
    });

    if (containingPolygons.length === 0) {
      // Clear selection if no polygon found
      cancelPolygonSelection();
      return;
    }

    // Sort polygons by hierarchy - child polygons (with parent_polygon) first, then by area (smaller first)
    const sortedPolygons = containingPolygons.sort((a: FloorPlanPolygon, b: FloorPlanPolygon) => {
      // Prioritize child polygons
      const aIsChild = !!a.parent_polygon;
      const bIsChild = !!b.parent_polygon;
      
      if (aIsChild && !bIsChild) return -1;
      if (!aIsChild && bIsChild) return 1;
      
      // If both are children or both are parents, sort by area (smaller first)
      const aCoords = getPolygonCoordinates(a.polygon_data);
      const bCoords = getPolygonCoordinates(b.polygon_data);
      const aArea = floorPlanIntegrationService.calculatePolygonArea(aCoords);
      const bArea = floorPlanIntegrationService.calculatePolygonArea(bCoords);
      
      return aArea - bArea;
    });

    // Select the most specific polygon (first in sorted list)
    const clickedPolygon = sortedPolygons[0];
    
    // Check if this polygon is already selected
    const isCurrentlySelected = editorState.polygonState.selectedPolygon === clickedPolygon.id;
    
    if (isCurrentlySelected) {
      // If already selected and there are multiple polygons, cycle to the next one
      if (sortedPolygons.length > 1) {
        const currentIndex = sortedPolygons.findIndex((p: FloorPlanPolygon) => p.id === clickedPolygon.id);
        const nextIndex = (currentIndex + 1) % sortedPolygons.length;
        const nextPolygon = sortedPolygons[nextIndex];
        
        setEditorState((prev: FloorPlanEditorState) => ({
          ...prev,
          polygonState: {
            ...prev.polygonState,
            selectedPolygon: nextPolygon.id,
          },
        }));
        
        setPolygonEditState({
          editingPolygon: nextPolygon.id,
        });
      } else {
        // Deselect if only one polygon and already selected
        cancelPolygonSelection();
      }
    } else {
      // Select the new polygon
      setEditorState((prev: FloorPlanEditorState) => ({
        ...prev,
        polygonState: {
          ...prev.polygonState,
          selectedPolygon: clickedPolygon.id,
        },
      }));
      
      // Set up for editing
      setPolygonEditState({
        editingPolygon: clickedPolygon.id,
      });
    }
  };

  // Handle polygon vertex dragging
  const handleVertexMouseDown = (polygonId: string, vertexIndex: number, event: React.MouseEvent) => {
    event.stopPropagation();
    event.preventDefault();
    
    if (readOnly || editorState.mode !== 'edit') return;
    
    const polygon = polygons.find((p: FloorPlanPolygon) => p.id === polygonId);
    if (!polygon) return;
    
    const coordinates = getPolygonCoordinates(polygon.polygon_data);
    
    setPolygonEditState({
      editingPolygon: polygonId,
      draggedVertex: { polygonId, vertexIndex },
      originalCoordinates: coordinates,
    });
  };

  // Handle polygon dragging
  const handlePolygonMouseDown = (polygonId: string, event: React.MouseEvent) => {
    event.stopPropagation();
    event.preventDefault();
    
    if (readOnly || editorState.mode !== 'edit') return;
    
    // Get SVG element for consistent coordinate system since handles are in SVG
    const svg = svgRef.current;
    if (!svg) return;
    
    const rect = svg.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    
    // Convert to SVG coordinates (already transformed)
    const svgX = x / viewState.zoom;
    const svgY = y / viewState.zoom;
    
    const polygon = polygons.find((p: FloorPlanPolygon) => p.id === polygonId);
    if (!polygon) return;
    
    const coordinates = getPolygonCoordinates(polygon.polygon_data);
    const centroid = floorPlanIntegrationService.calculatePolygonCentroid(coordinates);
    
    setPolygonEditState({
      editingPolygon: polygonId,
      draggedPolygon: polygonId,
      dragOffset: {
        x: svgX - centroid[0],
        y: svgY - centroid[1],
      },
      originalCoordinates: coordinates,
    });
  };

  // Save polygon state to history for undo/redo
  const savePolygonToHistory = (polygonId: string, coordinates: Array<[number, number]>) => {
    setUndoRedoState((prev: any) => {
      const newHistory = prev.history.slice(0, prev.currentIndex + 1);
      newHistory.push({ polygonId, coordinates });
      
      // Limit history to 50 entries
      if (newHistory.length > 50) {
        newHistory.shift();
      }
      
      return {
        history: newHistory,
        currentIndex: newHistory.length - 1,
      };
    });
  };

  // Undo function
  const handleUndo = () => {
    if (undoRedoState.currentIndex > 0) {
      const prevState = undoRedoState.history[undoRedoState.currentIndex - 1];
      
      // Update polygon coordinates
      setPolygons((prev: FloorPlanPolygon[]) => prev.map((p: FloorPlanPolygon) => {
        if (p.id === prevState.polygonId) {
          return {
            ...p,
            polygon_data: prevState.coordinates.map(([x, y]: [number, number]) => ({ x, y }))
          };
        }
        return p;
      }));
      
      // Remove from pending changes if it exists (since we're reverting)
      setPendingChanges((prev: any) => {
        const updated = { ...prev };
        delete updated[prevState.polygonId];
        return updated;
      });
      
      setUndoRedoState((prev: any) => ({
        ...prev,
        currentIndex: prev.currentIndex - 1,
      }));
      
      toast.success('Undo successful');
    }
  };

  // Redo function
  const handleRedo = () => {
    if (undoRedoState.currentIndex < undoRedoState.history.length - 1) {
      const nextState = undoRedoState.history[undoRedoState.currentIndex + 1];
      
      // Update polygon coordinates
      setPolygons((prev: FloorPlanPolygon[]) => prev.map((p: FloorPlanPolygon) => {
        if (p.id === nextState.polygonId) {
          return {
            ...p,
            polygon_data: nextState.coordinates.map(([x, y]: [number, number]) => ({ x, y }))
          };
        }
        return p;
      }));
      
      // Remove from pending changes if it exists (since we're applying redo)
      setPendingChanges((prev: any) => {
        const updated = { ...prev };
        delete updated[nextState.polygonId];
        return updated;
      });
      
      setUndoRedoState((prev: any) => ({
        ...prev,
        currentIndex: prev.currentIndex + 1,
      }));
      
      toast.success('Redo successful');
    }
  };

  // Update polygon coordinates
  const updatePolygonCoordinates = async (polygonId: string, newCoordinates: Array<[number, number]>) => {
    try {
      // Save current state to history before updating
      const currentPolygon = polygons.find((p: FloorPlanPolygon) => p.id === polygonId);
      if (currentPolygon) {
        const currentCoordinates = getPolygonCoordinates(currentPolygon.polygon_data);
        savePolygonToHistory(polygonId, currentCoordinates);
      }
      
      // Convert coordinates to backend format
      const formattedCoordinates = newCoordinates.map(([x, y]) => ({ x, y }));
      
      const updatedPolygon = await floorPlanIntegrationService.updatePolygon(floorPlan.id, polygonId, {
        polygon_data: formattedCoordinates,
      });
      
      // Update local state
      setPolygons((prev: FloorPlanPolygon[]) => prev.map((p: FloorPlanPolygon) => p.id === polygonId ? updatedPolygon : p));
      
      toast.success('Polygon updated successfully');
    } catch (error) {
      console.error('Failed to update polygon:', error);
      toast.error('Failed to update polygon');
    }
  };

  // Save all pending changes
  const savePendingChanges = async () => {
    if (Object.keys(pendingChanges).length === 0) {
      toast.info('No changes to save');
      return;
    }

    try {
      // Store the count before clearing the state
      const changeCount = Object.keys(pendingChanges).length;
      
      const updatePromises = Object.entries(pendingChanges).map(async ([polygonId, change]) => {
        const formattedCoordinates = (change as any).coordinates.map(([x, y]: [number, number]) => ({ x, y }));
        return floorPlanIntegrationService.updatePolygon(floorPlan.id, polygonId, {
          polygon_data: formattedCoordinates,
        });
      });

      const updatedPolygons = await Promise.all(updatePromises);
      
      // Update local state with all updated polygons
      setPolygons((prev: FloorPlanPolygon[]) => {
        const updated = [...prev];
        updatedPolygons.forEach(updatedPolygon => {
          const index = updated.findIndex(p => p.id === updatedPolygon.id);
          if (index !== -1) {
            updated[index] = updatedPolygon;
          }
        });
        return updated;
      });

      // Clear pending changes
      setPendingChanges({});
      
      toast.success(`${changeCount} polygon(s) updated successfully`);
    } catch (error) {
      console.error('Failed to save pending changes:', error);
      toast.error('Failed to save changes');
    }
  };

  // Cancel pending changes
  const cancelPendingChanges = () => {
    if (Object.keys(pendingChanges).length === 0) {
      return;
    }

    // Revert polygons to their original coordinates
    setPolygons((prev: FloorPlanPolygon[]) => prev.map((polygon: FloorPlanPolygon) => {
      const pendingChange = pendingChanges[polygon.id];
      if (pendingChange) {
        return {
          ...polygon,
          polygon_data: pendingChange.originalCoordinates.map(([x, y]: [number, number]) => ({ x, y }))
        };
      }
      return polygon;
    }));

    // Clear pending changes
    setPendingChanges({});
    
    toast.info('Pending changes cancelled');
  };

  // Delete polygon
  const deletePolygon = async (polygonId: string) => {
    try {
      // Save deletion to undo/redo history before deleting
      const polygonToDelete = polygons.find((p: FloorPlanPolygon) => p.id === polygonId);
      if (polygonToDelete) {
        const coordinates = getPolygonCoordinates(polygonToDelete.polygon_data);
        savePolygonToHistory(polygonId, coordinates);
      }
      
      await floorPlanIntegrationService.deletePolygon(floorPlan.id, polygonId);
      
      // Remove from local state
      setPolygons((prev: FloorPlanPolygon[]) => prev.filter((p: FloorPlanPolygon) => p.id !== polygonId));
      
      // Clear selection if this polygon was selected
      if (editorState.polygonState.selectedPolygon === polygonId) {
        setEditorState((prev: FloorPlanEditorState) => ({
          ...prev,
          polygonState: {
            ...prev.polygonState,
            selectedPolygon: undefined,
          },
        }));
        setPolygonEditState({});
      }

      // Remove from pending changes if it exists
      setPendingChanges((prev: any) => {
        const updated = { ...prev };
        delete updated[polygonId];
        return updated;
      });
      
      toast.success('Polygon deleted successfully');
      setDeleteConfirmDialog({ open: false });
    } catch (error: any) {
      console.error('Failed to delete polygon:', error);
      
      // Extract specific error messages from API response
      let errorMessage = 'Failed to delete polygon';
      
      if (error?.response?.data?.errors) {
        const errors = error.response.data.errors;
        const errorMessages: string[] = [];
        
        // Extract all error messages from the errors object
        Object.keys(errors).forEach(field => {
          const fieldErrors = Array.isArray(errors[field]) ? errors[field] : [errors[field]];
          fieldErrors.forEach((msg: string) => {
            errorMessages.push(msg);
          });
        });
        
        if (errorMessages.length > 0) {
          errorMessage = errorMessages.join('. ');
        }
      } else if (error?.response?.data?.message) {
        errorMessage = error.response.data.message;
      } else if (error?.message) {
        errorMessage = error.message;
      }
      
      toast.error(errorMessage);
    }
  };

  // Cancel polygon selection
  const cancelPolygonSelection = () => {
    setEditorState((prev: FloorPlanEditorState) => ({
      ...prev,
      polygonState: {
        ...prev.polygonState,
        selectedPolygon: undefined,
      },
    }));
    setPolygonEditState({});
  };

  // Polygon operations
  const finishDrawing = () => {
    if (editorState.polygonState.currentPoints.length < 3) {
      toast.error('A polygon must have at least 3 points');
      return;
    }

    setPolygonDialog({
      open: true,
      coordinates: editorState.polygonState.currentPoints,
    });
  };

  const cancelDrawing = () => {
    // Reset polygon drawing state
    setEditorState((prev: FloorPlanEditorState) => ({
      ...prev,
      polygonState: {
        ...prev.polygonState,
        isDrawing: false,
        currentPoints: [],
      },
    }));
    
    // Reset shape drawing state
    setShapeDrawing({
      isDrawing: false,
      startPoint: null,
      currentPoint: null,
      shapeType: null,
    });
    
    // Show feedback to user
    toast.info('Drawing cancelled');
  };

  const createPolygon = async (polygonData: PolygonCreateInput) => {
    try {
      const newPolygon = await floorPlanIntegrationService.createPolygon(floorPlan.id, polygonData);
      
      // Save creation to undo/redo history (empty coordinates as "before" state)
      savePolygonToHistory(newPolygon.id, []);
      
      setPolygons((prev: FloorPlanPolygon[]) => [...prev, newPolygon]);
      toast.success('Polygon created successfully');
      
      // Reset drawing state
      setEditorState((prev: FloorPlanEditorState) => ({
        ...prev,
        polygonState: {
          ...prev.polygonState,
          isDrawing: false,
          currentPoints: [],
        },
      }));
      
      setPolygonDialog({ open: false });
      
      // Auto-position assets for the new polygon's sub-location
      if (polygonData.sub_location) {
        try {
          // Small delay to ensure polygon is fully created
          setTimeout(async () => {
            await autoPositionAssetsInPolygons();
            toast.info('Assets have been automatically positioned in the new sub-location');
          }, 500);
        } catch (error) {
          console.error('Failed to auto-position assets after polygon creation:', error);
        }
      }
    } catch (error: any) {
      console.error('Failed to create polygon:', error);

      // The api interceptor already shows the backend's error message for request failures
      if (!axios.isAxiosError(error)) {
        toast.error('Failed to create polygon');
      }
    }
  };

  const createAssetPosition = async (positionData: AssetPositionCreateInput) => {
    try {
      const newPosition = await floorPlanIntegrationService.createAssetPosition(floorPlan.id, positionData);
      setAssetPositions((prev: FloorPlanAssetPosition[]) => [...prev, newPosition]);
      toast.success('Asset positioned successfully');
    } catch (error) {
      console.error('Failed to position asset:', error);
      toast.error('Failed to position asset');
    }
  };

  // Enhanced rendering functions
  const renderPolygons = () => {
    if (!editorState.showPolygons) return null;

    // Sort polygons to ensure proper rendering order:
    // 1. Parent polygons (no parent_polygon) first (bottom layer)
    // 2. Child polygons (with parent_polygon) last (top layer)
    // 3. Within each group, sort by area (larger first for parents, smaller first for children)
    const sortedPolygons = [...polygons].sort((a, b) => {
      const aIsChild = !!a.parent_polygon;
      const bIsChild = !!b.parent_polygon;
      
      // Parent polygons come first (rendered first, appear at bottom)
      if (!aIsChild && bIsChild) return -1;
      if (aIsChild && !bIsChild) return 1;
      
      // Within the same hierarchy level, sort by area
      const aCoords = getPolygonCoordinates(a.polygon_data);
      const bCoords = getPolygonCoordinates(b.polygon_data);
      const aArea = floorPlanIntegrationService.calculatePolygonArea(aCoords);
      const bArea = floorPlanIntegrationService.calculatePolygonArea(bCoords);
      
      if (!aIsChild && !bIsChild) {
        // For parent polygons, larger ones first (bottom layer)
        return bArea - aArea;
      } else {
        // For child polygons, smaller ones first (but still on top of parents)
        return aArea - bArea;
      }
    });

    return sortedPolygons.map(polygon => {
      const assignedLocation = polygon.sub_location || polygon.metadata?.assigned_location;
      // Use the new assets field from the API response, fallback to existing logic
      const polygonAssets = (polygon as any).assets ||
        (assignedLocation ? assetPositions.filter((pos: FloorPlanAssetPosition) => pos.polygon === polygon.id) : []);
      
      // Handle both old and new polygon data structures
      const coordinates = getPolygonCoordinates(polygon.polygon_data);
      const properties = Array.isArray(polygon.polygon_data)
        ? {}
        : polygon.polygon_data.properties || {};
      
      const isSelected = editorState.polygonState.selectedPolygon === polygon.id;
      const isEditing = polygonEditState.editingPolygon === polygon.id;
      
      return (
        <g key={polygon.id}>
          <polygon
            points={coordinates.map(([x, y]) => `${x},${y}`).join(' ')}
            fill={properties?.fillColor || polygon.color || theme.palette.primary.main}
            fillOpacity={properties?.opacity || 0.3}
            stroke={isSelected ? '#FF5722' : (properties?.color || polygon.color || theme.palette.primary.dark)}
            strokeWidth={isSelected ? 3 : (properties?.strokeWidth || 2)}
            className={`polygon ${isSelected ? 'selected' : ''}`}
            style={{
              cursor: editorState.mode === 'edit' ? 'move' :
                     editorState.mode === 'view' ? 'pointer' : 'default',
              strokeDasharray: isSelected ? '5,5' : 'none'
            }}
            onClick={(e: any) => {
              // Handle polygon clicks in both view and edit modes
              if (editorState.mode === 'view') {
                e.stopPropagation();
                // In view mode, just show visual feedback that polygon was clicked
                // The double-click handler will show the polygon details dialog
                console.log('Polygon clicked in view mode:', polygon.label || polygon.name);
              } else if (editorState.mode === 'edit' && selectedEditorTool === 'select') {
                e.stopPropagation();
                
                // Check if this polygon is already selected
                const isCurrentlySelected = editorState.polygonState.selectedPolygon === polygon.id;
                
                if (isCurrentlySelected) {
                  // Deselect if already selected
                  setEditorState((prev: FloorPlanEditorState) => ({
                    ...prev,
                    polygonState: {
                      ...prev.polygonState,
                      selectedPolygon: undefined,
                    },
                  }));
                  
                  setPolygonEditState({});
                } else {
                  // Select the new polygon
                  setEditorState((prev: FloorPlanEditorState) => ({
                    ...prev,
                    polygonState: {
                      ...prev.polygonState,
                      selectedPolygon: polygon.id,
                    },
                  }));
                  
                  setPolygonEditState({
                    editingPolygon: polygon.id,
                  });
                }
              }
            }}
            onMouseDown={(e: any) => {
              if (editorState.mode === 'edit' && !readOnly) {
                handlePolygonMouseDown(polygon.id, e as any);
              }
            }}
            onDoubleClick={(e: React.MouseEvent) => {
              e.stopPropagation();
              const currentLocation = polygon.sub_location || polygon.metadata?.assigned_location;
              
              // Show different dialogs based on current mode
              if (editorState.mode === 'view') {
                // View mode: Show read-only dialog
                setPolygonViewDialog({
                  open: true,
                  polygon: polygon,
                  currentLocation: currentLocation,
                  currentLocationName: currentLocation, // This could be enhanced to fetch actual name
                });
              } else if (editorState.mode === 'edit' && selectedEditorTool === 'select') {
                // Edit mode with select tool: Show editable dialog
                console.log('Opening assignment dialog for polygon:', polygon.id, polygon);
                setAssignmentDialog({
                  open: true,
                  polygon: polygon,
                  currentLocation: currentLocation,
                  currentLocationName: currentLocation, // This could be enhanced to fetch actual name
                  polygonName: polygon.label || polygon.name || '',
                });
              }
            }}
          />
          
          {/* Polygon editing handles */}
          {isSelected && editorState.mode === 'edit' && selectedEditorTool === 'select' && !readOnly && coordinates.length > 0 && (
            <>
              {/* Vertex handles */}
              {coordinates.map(([x, y], index) => (
                <circle
                  key={`vertex-${index}`}
                  cx={x}
                  cy={y}
                  r="6"
                  fill="#FF5722"
                  stroke="#FFF"
                  strokeWidth="2"
                  style={{
                    cursor: 'pointer',
                    pointerEvents: 'all'
                  }}
                  onMouseDown={(e: any) => {
                    e.stopPropagation();
                    e.preventDefault();
                    handleVertexMouseDown(polygon.id, index, e as any);
                  }}
                  onContextMenu={(e: any) => {
                    e.preventDefault();
                    e.stopPropagation();
                    handleVertexMouseDown(polygon.id, index, e as any);
                  }}
                />
              ))}
              
              {/* Center handle for moving */}
              {(() => {
                const centroid = floorPlanIntegrationService.calculatePolygonCentroid(coordinates);
                return (
                  <g>
                    <circle
                      cx={centroid[0]}
                      cy={centroid[1]}
                      r="8"
                      fill="#4CAF50"
                      stroke="#FFF"
                      strokeWidth="2"
                      style={{
                        cursor: 'move',
                        pointerEvents: 'all'
                      }}
                      onMouseDown={(e: any) => {
                        e.stopPropagation();
                        e.preventDefault();
                        handlePolygonMouseDown(polygon.id, e as any);
                      }}
                      onContextMenu={(e: any) => {
                        e.preventDefault();
                        e.stopPropagation();
                        handlePolygonMouseDown(polygon.id, e as any);
                      }}
                    />
                    <text
                      x={centroid[0]}
                      y={centroid[1] + 3}
                      textAnchor="middle"
                      fontSize="10"
                      fill="#FFF"
                      fontWeight="600"
                      style={{ pointerEvents: 'none' }}
                    >
                      📐
                    </text>
                  </g>
                );
              })()}
            </>
          )}
          
          {/* Polygon label */}
          {coordinates.length > 0 && (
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
          )}

          {/* Asset count indicator - only show when assets layer is enabled */}
          {assignedLocation && polygonAssets.length > 0 && editorState.showAssets && (
            <g>
              <circle
                cx={coordinates.reduce((sum, [x]) => sum + x, 0) / coordinates.length + 20}
                cy={coordinates.reduce((sum, [, y]) => sum + y, 0) / coordinates.length - 20}
                r="12"
                fill="#4CAF50"
                stroke="#FFF"
                strokeWidth="2"
                style={{ cursor: 'pointer' }}
                onClick={(e) => {
                  e.stopPropagation();
                  setAssetDetailsDialog({
                    open: true,
                    polygon: polygon,
                    assets: polygonAssets
                  });
                }}
              />
              <text
                x={coordinates.reduce((sum, [x]) => sum + x, 0) / coordinates.length + 20}
                y={coordinates.reduce((sum, [, y]) => sum + y, 0) / coordinates.length - 16}
                textAnchor="middle"
                fontSize="10"
                fill="#FFF"
                fontWeight="600"
                style={{ pointerEvents: 'none' }}
              >
                {polygonAssets.length}
              </text>
            </g>
          )}
        </g>
      );
    });
  };

  const renderAssets = () => {
    if (!editorState.showAssets) return null;

    return assetPositions.map(position => {
      // Find the polygon that contains this asset.
      const containingPolygon = polygons.find(polygon => {
        const coordinates = getPolygonCoordinates(polygon.polygon_data);
        return floorPlanIntegrationService.isPointInPolygon(
          [position.position_x, position.position_y],
          coordinates
        );
      });

      // Mislocation status: authoritative flag from the backend, based on
      // asset.location vs asset.last_scanned_location (RFID warehouse scans).
      const isMislocated = position.is_mislocated ?? false;

      const assetColor = isMislocated ? "#FF5722" : "#4CAF50"; // Red if mislocated, green if correct

      return (
        <g key={position.id}>
          {/* Blinking ring for mislocated assets */}
          {isMislocated && (
            <circle
              cx={position.position_x}
              cy={position.position_y}
              r={12}
              fill="none"
              stroke={assetColor}
              strokeWidth={2}
              className="mislocation-alert"
              style={{ animation: 'pulse 1.5s infinite' }}
            />
          )}

          {/* Asset marker */}
          <circle
            cx={position.position_x}
            cy={position.position_y}
            r={8}
            fill={assetColor}
            stroke="#FFF"
            strokeWidth={2}
            className="asset-position"
            style={{
              cursor: editorState.mode === 'position' ? 'pointer' : 'default',
              filter: isMislocated ? 'drop-shadow(0 0 4px rgba(255, 87, 34, 0.8))' : 'none'
            }}
            onMouseEnter={(e) => handleAssetHover(e, position)}
            onMouseLeave={handleAssetHoverEnd}
            onClick={() => handleAssetClick(position)}
          />

          {/* Asset icon overlay */}
          <text
            x={position.position_x}
            y={position.position_y + 3}
            textAnchor="middle"
            fontSize="10"
            fill="#FFF"
            fontWeight="600"
            style={{ pointerEvents: 'none' }}
          >
            📍
          </text>
          
          {/* Asset label */}
          {editorState.assetState.showAssetLabels && (
            <text
              x={position.position_x}
              y={position.position_y - 12}
              textAnchor="middle"
              fontSize="12"
              fill="#333"
              className="asset-label"
              fontWeight="500"
            >
              {position.asset_details?.name || position.asset_details?.asset_tag || position.asset}
            </text>
          )}
          
          {/* Warning indicator overlay for mislocated assets */}
          {isMislocated && (
            <Warning
              x={position.position_x + 2}
              y={position.position_y - 18}
              sx={{ fontSize: 14, color: '#F44336' }}
            />
          )}
        </g>
      );
    });
  };

  const renderMislocations = () => {
    if (!editorState.showMislocations) return null;

    return mislocationEvents.map(event => {
      // Find asset position for this event
      const assetPosition = assetPositions.find(pos => pos.asset === event.asset);
      if (!assetPosition) return null;

      const color = event.severity_level === 'CRITICAL' ? '#F44336' : 
                   event.severity_level === 'HIGH' ? '#FF9800' : 
                   event.severity_level === 'MEDIUM' ? '#FFC107' : '#4CAF50';

      return (
        <g key={event.id}>
          <circle
            cx={assetPosition.position_x}
            cy={assetPosition.position_y}
            r={12}
            fill="none"
            stroke={color}
            strokeWidth={3}
            className="mislocation-alert"
            style={{ animation: 'pulse 2s infinite' }}
          />
          <Warning
            x={assetPosition.position_x - 8}
            y={assetPosition.position_y - 8}
            sx={{ fontSize: 16, color }}
          />
        </g>
      );
    });
  };

  const renderCurrentDrawing = () => {
    // Render polygon drawing
    if (editorState.polygonState.isDrawing && editorState.polygonState.currentPoints.length > 0) {
      return (
        <g>
          {/* Current polygon being drawn */}
          {editorState.polygonState.currentPoints.length > 2 && (
            <polygon
              points={editorState.polygonState.currentPoints.map(([x, y]) => `${x},${y}`).join(' ')}
              fill="rgba(33, 150, 243, 0.2)"
              stroke="#2196F3"
              strokeWidth={2}
              strokeDasharray="5,5"
            />
          )}
          
          {/* Points */}
          {editorState.polygonState.currentPoints.map(([x, y], index) => (
            <circle
              key={index}
              cx={x}
              cy={y}
              r={4}
              fill="#2196F3"
              stroke="#FFF"
              strokeWidth={2}
            />
          ))}
          
          {/* Lines between points */}
          {editorState.polygonState.currentPoints.length > 1 && (
            <polyline
              points={editorState.polygonState.currentPoints.map(([x, y]) => `${x},${y}`).join(' ')}
              fill="none"
              stroke="#2196F3"
              strokeWidth={2}
              strokeDasharray="5,5"
            />
          )}
        </g>
      );
    }

    // Render shape drawing
    if (shapeDrawing.isDrawing && shapeDrawing.startPoint && shapeDrawing.currentPoint) {
      const [x1, y1] = shapeDrawing.startPoint;
      const [x2, y2] = shapeDrawing.currentPoint;

      if (shapeDrawing.shapeType === 'square') {
        // For square, use the smaller dimension to make it a perfect square
        const width = Math.abs(x2 - x1);
        const height = Math.abs(y2 - y1);
        const size = Math.min(width, height);
        
        return (
          <g>
            <rect
              x={Math.min(x1, x1 + (x2 > x1 ? size : -size))}
              y={Math.min(y1, y1 + (y2 > y1 ? size : -size))}
              width={size}
              height={size}
              fill="rgba(33, 150, 243, 0.2)"
              stroke="#2196F3"
              strokeWidth={2}
              strokeDasharray="5,5"
            />
          </g>
        );
      } else if (shapeDrawing.shapeType === 'rectangle') {
        return (
          <g>
            <rect
              x={Math.min(x1, x2)}
              y={Math.min(y1, y2)}
              width={Math.abs(x2 - x1)}
              height={Math.abs(y2 - y1)}
              fill="rgba(33, 150, 243, 0.2)"
              stroke="#2196F3"
              strokeWidth={2}
              strokeDasharray="5,5"
            />
          </g>
        );
      } else if (shapeDrawing.shapeType === 'circle') {
        const centerX = (x1 + x2) / 2;
        const centerY = (y1 + y2) / 2;
        const radius = Math.sqrt(Math.pow(x2 - x1, 2) + Math.pow(y2 - y1, 2)) / 2;
        
        return (
          <g>
            <circle
              cx={centerX}
              cy={centerY}
              r={radius}
              fill="rgba(33, 150, 243, 0.2)"
              stroke="#2196F3"
              strokeWidth={2}
              strokeDasharray="5,5"
            />
          </g>
        );
      }
    }

    return null;
  };

  // F-FPI-05: Asset Information Display - handle asset hover events
  const handleAssetHover = (event: React.MouseEvent<SVGCircleElement>, position: FloorPlanAssetPosition) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const containerRect = containerRef.current?.getBoundingClientRect();
    
    if (containerRect) {
      setAssetTooltip({
        visible: true,
        x: rect.left - containerRect.left + rect.width / 2,
        y: rect.top - containerRect.top - 10,
        asset: position
      });
    }
    setHoveredAsset(position);
  };

  const handleAssetHoverEnd = () => {
    setAssetTooltip({ visible: false, x: 0, y: 0, asset: null });
    setHoveredAsset(null);
  };

  const handleAssetClick = (position: FloorPlanAssetPosition) => {
    // Show asset information dialog in both view and edit modes
    setAssetInfoDialog({
      open: true,
      asset: position
    });
  };

  // Render asset information tooltip
  const renderAssetTooltip = () => {
    if (!assetTooltip.visible || !assetTooltip.asset) return null;

    const asset = assetTooltip.asset;
    const assetDetails = asset;
    
    return (
      <Box
        sx={{
          position: 'absolute',
          left: assetTooltip.x,
          top: assetTooltip.y,
          transform: 'translateX(-50%) translateY(-100%)',
          zIndex: 1000,
          bgcolor: 'background.paper',
          border: '1px solid',
          borderColor: 'divider',
          borderRadius: 2,
          boxShadow: 3,
          p: 2,
          minWidth: 250,
          maxWidth: 350,
          pointerEvents: 'none'
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
          <Avatar sx={{ width: 32, height: 32, bgcolor: 'primary.main', fontSize: '0.875rem' }}>
            📍
          </Avatar>
          <Box>
            <Typography variant="subtitle2" fontWeight={600} color="text.primary">
              {assetDetails?.asset_name || 'Unknown Asset'}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {assetDetails?.asset_tag || asset.asset}
            </Typography>
          </Box>
        </Box>
        
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
          {assetDetails?.category && (
            <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
              <Typography variant="caption" color="text.secondary">Category:</Typography>
              <Typography variant="caption" fontWeight={500}>{assetDetails.category}</Typography>
            </Box>
          )}
          
          <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
            <Typography variant="caption" color="text.secondary">Position:</Typography>
            <Typography variant="caption" fontWeight={500}>
              ({Math.round(asset.position_x)}, {Math.round(asset.position_y)})
            </Typography>
          </Box>
          
          <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
            <Typography variant="caption" color="text.secondary">Auto-positioned:</Typography>
            <Chip
              label={asset.is_auto_positioned ? 'Yes' : 'No'}
              size="small"
              color={asset.is_auto_positioned ? 'success' : 'default'}
              sx={{ height: 16, fontSize: '0.6rem' }}
            />
          </Box>
          
          <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
            <Typography variant="caption" color="text.secondary">Mislocated:</Typography>
            <Chip
              label={asset.is_mislocated ? 'Yes' : 'No'}
              size="small"
              color={asset.is_mislocated ? 'error' : 'success'}
              sx={{ height: 16, fontSize: '0.6rem' }}
            />
          </Box>

          {asset.is_mislocated && (
            <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
              <Typography variant="caption" color="text.secondary">Last scanned at:</Typography>
              <Typography variant="caption" fontWeight={500} color="error.main">
                {asset.last_scanned_location_name || 'Unknown'}
              </Typography>
            </Box>
          )}

          {asset.polygon && (
            <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
              <Typography variant="caption" color="text.secondary">Polygon:</Typography>
              <Typography variant="caption" fontWeight={500}>
                {polygons.find(p => p.id === asset.polygon)?.label || 'Unknown'}
              </Typography>
            </Box>
          )}
        </Box>
      </Box>
    );
  };

  if (loading) {
    return (
      <Card sx={{ m: 2, borderRadius: 2, boxShadow: 3 }}>
        <CardContent>
          <Box display="flex" justifyContent="center" alignItems="center" height="400px">
            <CircularProgress size={40} sx={{ color: 'primary.main' }} />
            <Typography variant="body1" sx={{ ml: 2, color: 'text.secondary' }}>
              Loading floor plan editor...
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
      bgcolor: 'background.paper'
    }}>
      {/* Enhanced Sidebar */}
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
            overflow: 'hidden', // Changed from 'auto' to 'hidden' to prevent double scrollbars
            display: 'flex',
            flexDirection: 'column',
          },
        }}
      >
        {/* Scrollable Container for all sidebar content */}
        <Box sx={{
          height: '100%',
          overflow: 'auto',
          display: 'flex',
          flexDirection: 'column',
          '&::-webkit-scrollbar': {
            width: '8px',
          },
          '&::-webkit-scrollbar-track': {
            background: 'rgba(0,0,0,0.05)',
          },
          '&::-webkit-scrollbar-thumb': {
            background: 'rgba(0,0,0,0.2)',
            borderRadius: '4px',
          },
          '&::-webkit-scrollbar-thumb:hover': {
            background: 'rgba(0,0,0,0.3)',
          },
        }}>
        {/* Editor Tools Section - Always show since we default to edit mode */}
        <Box sx={{ p: 2, flexShrink: 0 }}>
          <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 2 }}>
            Editor Tools
          </Typography>
          <ToggleButtonGroup
            value={selectedEditorTool}
            exclusive
            onChange={(_, value) => value && setSelectedEditorTool(value)}
            orientation="vertical"
            fullWidth
            sx={{
              '& .MuiToggleButton-root': {
                borderRadius: 1.5,
                textTransform: 'none',
                fontWeight: 500,
                justifyContent: 'flex-start',
                px: 2,
                py: 1.5,
                '&.Mui-selected': {
                  bgcolor: 'primary.main',
                  color: 'primary.contrastText',
                  '&:hover': {
                    bgcolor: 'primary.dark',
                  }
                }
              }
            }}
          >
            {EDITOR_TOOLS.map(tool => (
              <ToggleButton key={tool.value} value={tool.value}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, width: '100%' }}>
                  {tool.icon}
                  <Box sx={{ textAlign: 'left' }}>
                    <Typography variant="body2" fontWeight={500}>
                      {tool.label}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {tool.description}
                    </Typography>
                  </Box>
                </Box>
              </ToggleButton>
            ))}
          </ToggleButtonGroup>
        </Box>

        {/* Drawing Tool Selection - Only show when draw tool is selected */}
        {selectedEditorTool === 'draw' && (
          <>
            <Divider />
            <Box sx={{
              p: 2,
              flexShrink: 0,
              maxHeight: '200px', // Reduced from 300px to ensure sub-location section remains visible
              overflow: 'auto',
              '&::-webkit-scrollbar': {
                width: '6px',
              },
              '&::-webkit-scrollbar-track': {
                background: 'transparent',
              },
              '&::-webkit-scrollbar-thumb': {
                background: 'rgba(0,0,0,0.2)',
                borderRadius: '3px',
              },
              '&::-webkit-scrollbar-thumb:hover': {
                background: 'rgba(0,0,0,0.3)',
              },
            }}>
              <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 2 }}>
                Drawing Tools
              </Typography>
              <ToggleButtonGroup
                value={selectedDrawingTool}
                exclusive
                onChange={(_, value) => value && handleDrawingToolChange(value)}
                orientation="vertical"
                fullWidth
                sx={{
                  '& .MuiToggleButton-root': {
                    borderRadius: 1.5,
                    textTransform: 'none',
                    fontWeight: 500,
                    justifyContent: 'flex-start',
                    px: 2,
                    py: 1.5,
                    minHeight: '60px',
                    '&.Mui-selected': {
                      bgcolor: 'primary.main',
                      color: 'primary.contrastText',
                      '&:hover': {
                        bgcolor: 'primary.dark',
                      }
                    }
                  }
                }}
              >
                {DRAWING_TOOLS.map(tool => (
                  <ToggleButton key={tool.value} value={tool.value}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, width: '100%' }}>
                      {tool.icon}
                      <Box sx={{ textAlign: 'left', flex: 1 }}>
                        <Typography variant="body2" fontWeight={500}>
                          {tool.label}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {tool.description}
                        </Typography>
                      </Box>
                    </Box>
                  </ToggleButton>
                ))}
              </ToggleButtonGroup>
            </Box>
          </>
        )}

          <Divider />

          {/* Location Hierarchy Section */}
          <Box sx={{
            p: 2,
            flexShrink: 0,
            maxHeight: '250px', // Slightly increased for better usability
            overflow: 'hidden',
            display: 'flex',
            flexDirection: 'column'
          }}>
            <Box sx={{ mb: 1.5 }}>
              <Typography variant="subtitle2" fontWeight={600} color="text.primary">
                Location Hierarchy
              </Typography>
              <Typography variant="caption" color="text.secondary" sx={{ fontSize: '0.7rem' }}>
                ★ = Floor plan location
              </Typography>
            </Box>
            <LocationHierarchySection floorPlan={floorPlan} />
          </Box>

          <Divider />

          {/* Enhanced Layer Controls */}
          <Box sx={{ p: 2, flexShrink: 0 }}>
            <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 1.5 }}>
              Layer Visibility
            </Typography>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              <Card variant="outlined" sx={{ borderRadius: 1.5 }}>
                <CardContent sx={{ p: 1, '&:last-child': { pb: 1 } }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Avatar sx={{ width: 20, height: 20, bgcolor: 'primary.main', fontSize: '0.7rem' }}>
                        📐
                      </Avatar>
                      <Typography variant="caption" fontWeight={500}>
                        Sub-Locations
                      </Typography>
                      <Badge badgeContent={polygons.length} color="primary" sx={{ '& .MuiBadge-badge': { fontSize: '0.6rem', minWidth: 16, height: 16 } }} />
                    </Box>
                    <Switch
                      checked={editorState.showPolygons}
                      onChange={(e) => setEditorState((prev: FloorPlanEditorState) => ({ ...prev, showPolygons: e.target.checked }))}
                      size="small"
                    />
                  </Box>
                </CardContent>
              </Card>

              <Card variant="outlined" sx={{ borderRadius: 1.5 }}>
                <CardContent sx={{ p: 1, '&:last-child': { pb: 1 } }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Avatar sx={{ width: 20, height: 20, bgcolor: 'success.main', fontSize: '0.7rem' }}>
                        📍
                      </Avatar>
                      <Typography variant="caption" fontWeight={500}>
                        Assets
                      </Typography>
                      <Badge badgeContent={assetPositions.length} color="success" sx={{ '& .MuiBadge-badge': { fontSize: '0.6rem', minWidth: 16, height: 16 } }} />
                    </Box>
                    <Switch
                      checked={editorState.showAssets}
                      onChange={(e) => setEditorState((prev: FloorPlanEditorState) => ({ ...prev, showAssets: e.target.checked }))}
                      size="small"
                    />
                  </Box>
                </CardContent>
              </Card>
            </Box>
          </Box>

          <Divider />

          {/* Enhanced Sub-Location List */}
          <Box sx={{
            p: 2,
            flexShrink: 0,
            minHeight: '300px', // Guaranteed minimum height similar to drawing tools
            maxHeight: '400px', // Maximum height to prevent taking too much space
            overflow: 'hidden',
            display: 'flex',
            flexDirection: 'column'
          }}>
            <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 2 }}>
              Sub-Locations ({polygons.length})
            </Typography>
            <Box sx={{
              flex: 1,
              overflow: 'auto',
              minHeight: '250px', // Ensure scrollable area has minimum height
              '&::-webkit-scrollbar': {
                width: '6px', // Thinner scrollbar to avoid confusion with main scrollbar
              },
              '&::-webkit-scrollbar-track': {
                background: 'rgba(0,0,0,0.03)',
              },
              '&::-webkit-scrollbar-thumb': {
                background: 'rgba(0,0,0,0.15)',
                borderRadius: '3px',
              },
              '&::-webkit-scrollbar-thumb:hover': {
                background: 'rgba(0,0,0,0.25)',
              },
            }}>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              {/* Sort sub-locations in sidebar to show hierarchy: parents first, then children */}
              {[...polygons].sort((a, b) => {
                const aIsChild = !!a.parent_polygon;
                const bIsChild = !!b.parent_polygon;
                
                // Parents first, then children
                if (!aIsChild && bIsChild) return -1;
                if (aIsChild && !bIsChild) return 1;
                
                // Within same level, sort alphabetically by name
                const aName = a.label || a.name || 'Unnamed Sub-Location';
                const bName = b.label || b.name || 'Unnamed Sub-Location';
                return aName.localeCompare(bName);
              }).map(polygon => {
                const polygonType = POLYGON_TYPES.find(t => t.value === polygon.polygon_type);
                const isChild = !!polygon.parent_polygon;
                return (
                  <Card
                    key={polygon.id}
                    variant="outlined"
                    sx={{
                      borderRadius: 1.5,
                      cursor: 'pointer',
                      transition: 'all 0.2s ease-in-out',
                      '&:hover': {
                        boxShadow: 2,
                        transform: 'translateY(-1px)'
                      },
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
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                        {/* Indent child sub-locations to show hierarchy */}
                        {isChild && (
                          <Box sx={{ width: 16, display: 'flex', justifyContent: 'center' }}>
                            <Box sx={{ width: 2, height: 20, bgcolor: 'divider', borderRadius: 1 }} />
                          </Box>
                        )}
                        <Avatar
                          sx={{
                            width: isChild ? 28 : 32,
                            height: isChild ? 28 : 32,
                            bgcolor: polygonType?.color || theme.palette.primary.main,
                            fontSize: isChild ? '0.75rem' : '0.875rem'
                          }}
                        >
                          {polygonType?.icon || (isChild ? '📍' : '📐')}
                        </Avatar>
                        <Box sx={{ flex: 1, minWidth: 0 }}>
                          <Typography
                            variant="caption"
                            fontWeight={500}
                            noWrap
                            sx={{
                              color: 'text.primary',
                            }}
                          >
                            {isChild && '↳ '}{polygon.label || polygon.name || 'Unnamed Sub-Location'}
                          </Typography>
                        </Box>
                      </Box>
                    </CardContent>
                  </Card>
                );
              })}
              </Box>
            </Box>
          </Box>
        </Box> {/* End of scrollable container */}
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
          transition: 'all 0.3s ease-in-out',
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
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {floorPlan.location_name} • {getFileFormat(floorPlan.original_document_detail?.file_type || floorPlan.document?.file_type)} • {floorPlan.width}×{floorPlan.height}px
              </Typography>
            </Box>

            {/* Enhanced Zoom Controls */}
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

            <ButtonGroup
              size="small"
              variant="outlined"
              sx={{
                '& .MuiButton-root': {
                  borderRadius: 1.5,
                  minWidth: 40,
                }
              }}
            >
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

            {/* Undo/Redo Controls */}
            {editorState.mode === 'edit' && !readOnly && (
              <ButtonGroup
                size="small"
                variant="outlined"
                sx={{
                  '& .MuiButton-root': {
                    borderRadius: 1.5,
                    minWidth: 40,
                  }
                }}
              >
                <Tooltip title="Undo (Ctrl+Z)">
                  <IconButton
                    onClick={handleUndo}
                    disabled={undoRedoState.currentIndex <= 0}
                    size="small"
                  >
                    <Undo fontSize="small" />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Redo (Ctrl+Y)">
                  <IconButton
                    onClick={handleRedo}
                    disabled={undoRedoState.currentIndex >= undoRedoState.history.length - 1}
                    size="small"
                  >
                    <Redo fontSize="small" />
                  </IconButton>
                </Tooltip>
              </ButtonGroup>
            )}

            {/* Refresh Button */}
            <Tooltip title="Refresh Floor Plan">
              <IconButton
                onClick={handleRefresh}
                disabled={isRefreshing}
                sx={{
                  bgcolor: isRefreshing ? 'action.disabled' : 'primary.main',
                  color: isRefreshing ? 'action.disabled' : 'primary.contrastText',
                  '&:hover': {
                    bgcolor: isRefreshing ? 'action.disabled' : 'primary.dark'
                  },
                  '&.Mui-disabled': {
                    bgcolor: 'action.disabled',
                    color: 'action.disabled'
                  }
                }}
              >
                <Refresh
                  sx={{
                    animation: isRefreshing ? 'spin 1s linear infinite' : 'none',
                    '@keyframes spin': {
                      '0%': {
                        transform: 'rotate(0deg)',
                      },
                      '100%': {
                        transform: 'rotate(360deg)',
                      },
                    },
                  }}
                />
              </IconButton>
            </Tooltip>

            {!readOnly && editorState.mode === 'edit' && (
              <Box sx={{ display: 'flex', gap: 1 }}>
                {Object.keys(pendingChanges).length > 0 && (
                  <Button
                    variant="outlined"
                    onClick={cancelPendingChanges}
                    startIcon={<Cancel />}
                    sx={{
                      borderRadius: 2,
                      textTransform: 'none',
                      fontWeight: 600,
                      px: 3
                    }}
                  >
                    Cancel Changes
                  </Button>
                )}
                <Button
                  variant="contained"
                  onClick={Object.keys(pendingChanges).length > 0 ? savePendingChanges : onSave}
                  startIcon={<Save />}
                  sx={{
                    borderRadius: 2,
                    textTransform: 'none',
                    fontWeight: 600,
                    px: 3,
                    ...(Object.keys(pendingChanges).length > 0 && {
                      bgcolor: 'warning.main',
                      '&:hover': {
                        bgcolor: 'warning.dark',
                      }
                    })
                  }}
                >
                  {Object.keys(pendingChanges).length > 0 ? `Save Changes (${Object.keys(pendingChanges).length})` : 'Save Changes'}
                </Button>
              </Box>
            )}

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
          {/* Status Indicator */}
          <Fade in={editorState.mode !== 'view'}>
            <Card
              sx={{
                position: 'absolute',
                top: 16,
                right: 16,
                zIndex: 10,
                px: 2,
                py: 1,
                bgcolor: 'background.paper',
                boxShadow: 3,
                borderRadius: 2,
              }}
            >
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Box
                  sx={{
                    width: 8,
                    height: 8,
                    borderRadius: '50%',
                    bgcolor: editorState.mode === 'draw' ? 'primary.main' :
                             editorState.mode === 'edit' ? 'warning.main' :
                             editorState.mode === 'position' ? 'success.main' : 'grey.400',
                    animation: editorState.polygonState.isDrawing ? 'pulse 2s infinite' : 'none',
                  }}
                />
                <Typography variant="caption" fontWeight={500} color="text.primary">
                  {editorState.mode === 'draw' ? 'Drawing Mode' :
                   editorState.mode === 'edit' ? 'Edit Mode' :
                   editorState.mode === 'position' ? 'Positioning Mode' : 'View Mode'}
                </Typography>
                {Object.keys(pendingChanges).length > 0 && (
                  <Chip
                    label={`${Object.keys(pendingChanges).length} pending`}
                    size="small"
                    color="warning"
                    sx={{ height: 20, fontSize: '0.6rem' }}
                  />
                )}
              </Box>
            </Card>
          </Fade>

          {/* Polygon Selection Actions */}
          <Fade in={editorState.mode === 'edit' && !!editorState.polygonState.selectedPolygon}>
            <Card
              sx={{
                position: 'absolute',
                top: 16,
                left: '50%',
                transform: 'translateX(-50%)',
                zIndex: 15,
                bgcolor: 'background.paper',
                boxShadow: 4,
                borderRadius: 2,
                border: '2px solid',
                borderColor: 'primary.main',
              }}
            >
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2, py: 1 }}>
                <Typography variant="caption" fontWeight={600} color="primary.main">
                  Polygon Selected
                </Typography>
                <ButtonGroup size="small" variant="outlined">
                  <Tooltip title="Delete Polygon">
                    <IconButton
                      size="small"
                      onClick={() => {
                        const selectedPolygon = polygons.find(p => p.id === editorState.polygonState.selectedPolygon);
                        if (selectedPolygon) {
                          setDeleteConfirmDialog({
                            open: true,
                            polygon: selectedPolygon
                          });
                        }
                      }}
                      sx={{
                        color: 'error.main',
                        borderColor: 'error.main',
                        '&:hover': {
                          bgcolor: 'error.50',
                          borderColor: 'error.dark',
                        }
                      }}
                    >
                      <Delete fontSize="small" />
                    </IconButton>
                  </Tooltip>
                  <Tooltip title="Cancel Selection">
                    <IconButton
                      size="small"
                      onClick={cancelPolygonSelection}
                      sx={{
                        color: 'text.secondary',
                        '&:hover': {
                          bgcolor: 'action.hover',
                        }
                      }}
                    >
                      <Cancel fontSize="small" />
                    </IconButton>
                  </Tooltip>
                </ButtonGroup>
              </Box>
            </Card>
          </Fade>

          {/* Floating Cancel Button for Drawing */}
          <Fade in={editorState.polygonState.isDrawing || shapeDrawing.isDrawing}>
            <Card
              sx={{
                position: 'absolute',
                top: 16,
                left: 16,
                zIndex: 15,
                bgcolor: 'primary.main',
                color: 'primary.contrastText',
                boxShadow: 4,
                borderRadius: 2,
              }}
            >
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2, py: 1 }}>
                <Typography variant="caption" fontWeight={600}>
                  Drawing in progress
                </Typography>
                <IconButton
                  size="small"
                  onClick={cancelDrawing}
                  sx={{
                    color: 'primary.contrastText',
                    bgcolor: 'rgba(255, 255, 255, 0.2)',
                    '&:hover': {
                      bgcolor: 'rgba(255, 255, 255, 0.3)',
                    },
                    ml: 1
                  }}
                >
                  <Cancel fontSize="small" />
                </IconButton>
              </Box>
            </Card>
          </Fade>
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
                // Performance optimization for large images
                imageRendering: viewState.zoom < 0.5 ? 'pixelated' : 'auto',
                willChange: viewState.isImageDragging ? 'transform' : 'auto',
              }}
              onLoad={handleImageLoad}
              onError={() => setError('Failed to load floor plan image')}
            />
          )}

          {/* SVG Overlay for polygons and assets - properly aligned with image */}
          <svg
            ref={svgRef}
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: '100%',
              height: '100%',
              pointerEvents: 'auto',
              overflow: 'visible',
              // Performance optimization
              willChange: viewState.isImageDragging ? 'transform' : 'auto',
            }}
            onClick={handleCanvasClick}
            onMouseDown={editorState.mode === 'view' ? handleMouseDown : undefined}
            onMouseMove={(e) => {
              if (polygonEditState.draggedVertex || polygonEditState.draggedPolygon) {
                handleMouseMove(e as any);
              } else if (editorState.mode === 'view') {
                handleMouseMove(e as any);
              }
            }}
            onMouseUp={(e) => {
              if (polygonEditState.draggedVertex || polygonEditState.draggedPolygon) {
                handleMouseUp(e as any);
              } else if (editorState.mode === 'view') {
                handleMouseUp(e as any);
              }
            }}
            onDoubleClick={editorState.mode === 'view' ? handleCanvasDoubleClick : undefined}
          >
            {/* SVG group with transform to match image positioning */}
            <g transform={`translate(${viewState.panX}, ${viewState.panY}) scale(${viewState.zoom})`}>
              {/* Only render when image is loaded for proper coordinate alignment */}
              {viewState.imageLoaded && (
                <>
                  {/* Render polygons first (sorted with parents at bottom, children on top) */}
                  {renderPolygons()}
                  {/* Render assets on top of polygons */}
                  {renderAssets()}
                  {/* Render mislocations on top of assets */}
                  {renderMislocations()}
                  {/* Render current drawing on top of everything */}
                  {renderCurrentDrawing()}
                </>
              )}
            </g>
          </svg>

          {/* Canvas for drawing interactions */}
          <canvas
            ref={canvasRef}
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: '100%',
              height: '100%',
              cursor: editorState.mode === 'draw' ? 'crosshair' :
                     editorState.mode === 'position' ? 'crosshair' :
                     editorState.mode === 'edit' ? 'pointer' :
                     viewState.isImageDragging ? 'grabbing' :
                     editorState.mode === 'view' ? 'grab' : 'grab',
              pointerEvents: (editorState.mode === 'edit' && selectedEditorTool === 'select') ? 'none' :
                           (editorState.mode === 'view') ? 'none' : 'auto',
            }}
            onMouseDown={handleMouseDown}
            onMouseMove={handleMouseMove}
            onMouseUp={handleMouseUp}
            onClick={handleCanvasClick}
            onDoubleClick={handleCanvasDoubleClick}
          />
          
          {/* Asset Information Tooltip */}
          {renderAssetTooltip()}
        </Box>
      </Paper>

      {/* Enhanced Polygon Creation Dialog */}
      <Dialog
        open={polygonDialog.open}
        onClose={() => setPolygonDialog({ open: false })}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: {
            borderRadius: 3,
            boxShadow: 6,
          }
        }}
      >
        <Box sx={{
          bgcolor: 'primary.main',
          color: 'primary.contrastText',
          p: 3,
          display: 'flex',
          alignItems: 'center',
          gap: 2
        }}>
          <Avatar sx={{ bgcolor: 'primary.dark' }}>
            <CropFree />
          </Avatar>
          <Box>
            <Typography variant="h6" fontWeight={600}>
              Create New Polygon
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9 }}>
              Define a new area on your floor plan
            </Typography>
          </Box>
        </Box>
        
        <DialogContent sx={{ p: 3 }}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            <TextField
              label="Polygon Name"
              placeholder="Enter a descriptive name"
              fullWidth
              required
              variant="outlined"
              value={polygonDialog.polygonName || ''}
              onChange={(e) => setPolygonDialog(prev => ({ ...prev, polygonName: e.target.value }))}
              sx={{
                '& .MuiOutlinedInput-root': {
                  borderRadius: 2,
                }
              }}
            />

            {/* Location Assignment */}
            <Box>
              <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 2 }}>
                Assign to Sub-Location (Required)
              </Typography>
              <TreeSelect
                items={locationTreeData}
                value={polygonDialog.selectedLocation || ''}
                onChange={(value) => {
                  setPolygonDialog(prev => ({ ...prev, selectedLocation: value }));
                }}
                placeholder="Select a sub-location"
                searchable={true}
                searchValue={locationSearchTerm}
                onSearchChange={setLocationSearchTerm}
                isLoading={isLocationsLoading}
                helperText={locationsError ? 'Failed to load locations' : undefined}
                error={Boolean(locationsError)}
                height={300}
                menuWidth={320}
              />
            </Box>
            
            <TextField
              label="Description (Optional)"
              placeholder="Add additional details about this polygon"
              multiline
              rows={3}
              fullWidth
              variant="outlined"
              value={polygonDialog.description || ''}
              onChange={(e) => setPolygonDialog(prev => ({ ...prev, description: e.target.value }))}
              sx={{
                '& .MuiOutlinedInput-root': {
                  borderRadius: 2,
                }
              }}
            />

            {/* Polygon Preview Info */}
            <Card variant="outlined" sx={{ borderRadius: 2, bgcolor: 'grey.50' }}>
              <CardContent sx={{ p: 2 }}>
                <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 1 }}>
                  Polygon Information
                </Typography>
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                    <Typography variant="body2" color="text.secondary">
                      Points:
                    </Typography>
                    <Typography variant="body2" fontWeight={500}>
                      {polygonDialog.coordinates?.length || 0}
                    </Typography>
                  </Box>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                    <Typography variant="body2" color="text.secondary">
                      Status:
                    </Typography>
                    <Chip
                      label={polygonGeometryError ? "Invalid" : "Valid"}
                      size="small"
                      sx={{
                        bgcolor: polygonGeometryError ? 'error.main' : 'success.main',
                        color: polygonGeometryError ? 'error.contrastText' : 'success.contrastText',
                        fontWeight: 600
                      }}
                    />
                  </Box>
                  {polygonGeometryError && (
                    <Typography variant="caption" color="error">
                      {polygonGeometryError}
                    </Typography>
                  )}
                </Box>
              </CardContent>
            </Card>
          </Box>
        </DialogContent>
        
        <DialogActions sx={{ p: 3, gap: 1 }}>
          <Button
            onClick={() => setPolygonDialog({ open: false })}
            variant="outlined"
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 500,
              px: 3
            }}
          >
            Cancel
          </Button>
          <Button
            onClick={() => {
              // Create polygon with form data
              if (polygonDialog.coordinates && !polygonGeometryError && polygonDialog.polygonName && polygonDialog.selectedLocation) {
                // Convert coordinates from [x, y] arrays to {x, y} objects for backend
                const formattedCoordinates = polygonDialog.coordinates.map(([x, y]) => ({ x, y }));
                
                const polygonData: PolygonCreateInput = {
                  floor_plan: floorPlan.id,
                  sub_location: polygonDialog.selectedLocation, // Required field
                  polygon_data: formattedCoordinates, // Send coordinates as array of {x, y} objects
                  label: polygonDialog.polygonName, // Use 'label' instead of 'name'
                  color: '#3FAE2A', // Default color (ROOM type color)
                  stroke_width: 2,
                  fill_opacity: 0.3,
                };
                createPolygon(polygonData);
              }
            }}
            variant="contained"
            disabled={!!polygonGeometryError || !polygonDialog.polygonName || !polygonDialog.selectedLocation}
            startIcon={<Add />}
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 600,
              px: 3
            }}
          >
            Create Polygon
          </Button>
        </DialogActions>
      </Dialog>

      {/* Polygon Assignment Dialog */}
      <Dialog
        open={assignmentDialog.open}
        onClose={() => setAssignmentDialog({ open: false })}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: {
            borderRadius: 3,
            boxShadow: 6,
          }
        }}
      >
        <Box sx={{
          bgcolor: 'warning.main',
          color: 'warning.contrastText',
          p: 3,
          display: 'flex',
          alignItems: 'center',
          gap: 2
        }}>
          <Avatar sx={{ bgcolor: 'warning.dark' }}>
            <LocationOn />
          </Avatar>
          <Box>
            <Typography variant="h6" fontWeight={600}>
              Assign Polygon to Sub-Location
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9 }}>
              Select a sub-location to assign this polygon
            </Typography>
          </Box>
        </Box>
        
        <DialogContent sx={{ p: 3 }}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            {assignmentDialog.polygon && (
              <Card variant="outlined" sx={{ borderRadius: 2, bgcolor: 'grey.50' }}>
                <CardContent sx={{ p: 2 }}>
                  <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 1 }}>
                    Selected Polygon
                  </Typography>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <Avatar
                      sx={{
                        width: 32,
                        height: 32,
                        bgcolor: assignmentDialog.polygon?.color || theme.palette.primary.main,
                        fontSize: '0.875rem'
                      }}
                    >
                      📐
                    </Avatar>
                    <Box>
                      <Typography variant="body2" fontWeight={500}>
                        {assignmentDialog.polygon.label || assignmentDialog.polygon.name || 'Unnamed Polygon'}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        Polygon
                      </Typography>
                    </Box>
                  </Box>
                </CardContent>
              </Card>
            )}

            {/* Polygon Name Field */}
            <Box>
              <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 1 }}>
                Polygon Name
              </Typography>
              <TextField
                // label="Current Polygon Name"
                placeholder={assignmentDialog.polygon?.label || assignmentDialog.polygon?.name || "Enter polygon name"}
                fullWidth
                variant="outlined"
                value={assignmentDialog.polygonName || ''}
                onChange={(e) => setAssignmentDialog(prev => ({ ...prev, polygonName: e.target.value }))}
                // helperText="Update the polygon name if needed. Current name is shown above."
                sx={{
                  '& .MuiOutlinedInput-root': {
                    borderRadius: 2,
                  }
                }}
              />
            </Box>

            {/* Current Assignment Display */}
            {assignmentDialog.currentLocation && (
              <Card variant="outlined" sx={{ borderRadius: 2, bgcolor: 'primary.50' }}>
                <CardContent sx={{ p: 2 }}>
                  <Typography variant="subtitle2" fontWeight={600} color="primary.main" sx={{ mb: 1 }}>
                    Currently Assigned To
                  </Typography>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <Avatar sx={{ width: 24, height: 24, bgcolor: 'primary.main' }}>
                      <LocationOn fontSize="small" />
                    </Avatar>
                    <Box>
                      <Typography variant="body2" fontWeight={500} color="primary.main">
                        {assignmentDialog.currentLocationName || assignmentDialog.currentLocation}
                      </Typography>
                      <Typography variant="caption" color="primary.dark">
                        Sub-Location ID: {assignmentDialog.currentLocation}
                      </Typography>
                    </Box>
                  </Box>
                </CardContent>
              </Card>
            )}

            {!assignmentDialog.currentLocation && (
              <Alert severity="info" sx={{ borderRadius: 2 }}>
                <Typography variant="body2">
                  This polygon is not currently assigned to any sub-location. Select a location below to assign it.
                </Typography>
              </Alert>
            )}

            <TreeSelect
              items={locationTreeData}
              value={selectedLocationForUpdate || assignmentDialog.currentLocation || ""}
              onChange={(value) => {
                setSelectedLocationForUpdate(value);
              }}
              placeholder="Select a sub-location"
              searchable={true}
              searchValue={locationSearchTerm}
              onSearchChange={setLocationSearchTerm}
              isLoading={isLocationsLoading}
              helperText={locationsError ? 'Failed to load locations' : undefined}
              error={Boolean(locationsError)}
              height={300}
              menuWidth={320}
            />
          </Box>
        </DialogContent>
        
        <DialogActions sx={{ p: 3, gap: 1 }}>
          <Button
            onClick={() => {
              setAssignmentDialog({ open: false });
              setSelectedLocationForUpdate('');
            }}
            variant="outlined"
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 500,
              px: 3
            }}
          >
            Cancel
          </Button>
          <Button
            onClick={() => {
              if (assignmentDialog.polygon) {
                // Determine what values to pass based on changes
                const currentPolygonName = assignmentDialog.polygon.label || assignmentDialog.polygon.name || '';
                const currentLocation = assignmentDialog.currentLocation || '';
                
                // Use updated location if changed, otherwise use current location
                const locationToUpdate = selectedLocationForUpdate || currentLocation;
                
                // Use updated sub-location name if changed, otherwise use current name
                const nameToUpdate = assignmentDialog.polygonName !== undefined ? assignmentDialog.polygonName : currentPolygonName;
                
                handlePolygonAssignment(
                  assignmentDialog.polygon.id,
                  locationToUpdate,
                  nameToUpdate
                );
                setSelectedLocationForUpdate('');
              }
            }}
            variant="contained"
            disabled={(() => {
              if (!assignmentDialog.polygon) return true;
              
              const currentPolygonName = assignmentDialog.polygon.label || assignmentDialog.polygon.name || '';
              const currentLocation = assignmentDialog.currentLocation || '';
              
              // Enable if location has changed
              const locationChanged = selectedLocationForUpdate && selectedLocationForUpdate !== currentLocation;
              
              // Enable if sub-location name has changed
              const nameChanged = assignmentDialog.polygonName !== undefined &&
                                assignmentDialog.polygonName.trim() !== currentPolygonName;
              
              // Enable if either location or name has changed
              return !(locationChanged || nameChanged);
            })()}
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 600,
              px: 3
            }}
          >
            Update
          </Button>
        </DialogActions>
      </Dialog>

      {/* Sub-Location View Dialog (View Mode) */}
      <Dialog
        open={polygonViewDialog.open}
        onClose={() => setPolygonViewDialog({ open: false })}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: {
            borderRadius: 3,
            boxShadow: 6,
          }
        }}
      >
        <Box sx={{
          bgcolor: 'info.main',
          color: 'info.contrastText',
          p: 3,
          display: 'flex',
          alignItems: 'center',
          gap: 2
        }}>
          <Avatar sx={{ bgcolor: 'info.dark' }}>
            <Visibility />
          </Avatar>
          <Box>
            <Typography variant="h6" fontWeight={600}>
              Selected Sub-Location and Location Details
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9 }}>
              View sub-location information and assigned location
            </Typography>
          </Box>
        </Box>
        
        <DialogContent sx={{ p: 3 }}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            {polygonViewDialog.polygon && (
              <Card variant="outlined" sx={{ borderRadius: 2, bgcolor: 'grey.50' }}>
                <CardContent sx={{ p: 2 }}>
                  <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 1 }}>
                    Selected Sub-Location
                  </Typography>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <Avatar
                      sx={{
                        width: 32,
                        height: 32,
                        bgcolor: polygonViewDialog.polygon?.color || theme.palette.primary.main,
                        fontSize: '0.875rem'
                      }}
                    >
                      📐
                    </Avatar>
                    <Box>
                      <Typography variant="body2" fontWeight={500}>
                        {polygonViewDialog.polygon.label || polygonViewDialog.polygon.name || 'Unnamed Polygon'}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        Sub-Location
                      </Typography>
                    </Box>
                  </Box>
                </CardContent>
              </Card>
            )}

            {/* Current Assignment Display */}
            {polygonViewDialog.currentLocation ? (
              <Card variant="outlined" sx={{ borderRadius: 2, bgcolor: 'success.50' }}>
                <CardContent sx={{ p: 2 }}>
                  <Typography variant="subtitle2" fontWeight={600} color="success.main" sx={{ mb: 1 }}>
                    Currently Assigned To
                  </Typography>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <Avatar sx={{ width: 24, height: 24, bgcolor: 'success.main' }}>
                      <LocationOn fontSize="small" />
                    </Avatar>
                    <Box>
                      <Typography variant="body2" fontWeight={500} color="success.main">
                        {polygonViewDialog.currentLocationName || polygonViewDialog.currentLocation}
                      </Typography>
                      <Typography variant="caption" color="success.dark">
                        Sub-Location ID: {polygonViewDialog.currentLocation}
                      </Typography>
                    </Box>
                  </Box>
                </CardContent>
              </Card>
            ) : (
              <Alert severity="warning" sx={{ borderRadius: 2 }}>
                <Typography variant="body2">
                  This sub-location is not currently assigned to any location.
                </Typography>
              </Alert>
            )}

            {/* Read-only Location Display */}
            <Box>
              <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 2 }}>
                Location Assignment
              </Typography>
              <TreeSelect
                items={locationTreeData}
                value={polygonViewDialog.currentLocation || ""}
                onChange={() => {}} // No-op for view mode
                placeholder="No location assigned"
                searchable={false}
                searchValue=""
                onSearchChange={() => {}} // No-op for view mode
                isLoading={false}
                height={300}
                menuWidth={320}
                disabled={true} // Disabled for view mode
              />
            </Box>
          </Box>
        </DialogContent>
        
        <DialogActions sx={{ p: 3 }}>
          <Button
            onClick={() => setPolygonViewDialog({ open: false })}
            variant="contained"
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 600,
              px: 3
            }}
          >
            Close
          </Button>
        </DialogActions>
      </Dialog>

      {/* Asset Details Dialog */}
      <Dialog
        open={assetDetailsDialog.open}
        onClose={() => setAssetDetailsDialog({ open: false })}
        maxWidth="md"
        fullWidth
        PaperProps={{
          sx: {
            borderRadius: 3,
            boxShadow: 6,
          }
        }}
      >
        <Box sx={{
          bgcolor: 'success.main',
          color: 'success.contrastText',
          p: 3,
          display: 'flex',
          alignItems: 'center',
          gap: 2
        }}>
          <Avatar sx={{ bgcolor: 'success.dark' }}>
            📍
          </Avatar>
          <Box>
            <Typography variant="h6" fontWeight={600}>
              Assets in {assetDetailsDialog.polygon?.label || assetDetailsDialog.polygon?.name || 'Sub-Location'}
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9 }}>
              {assetDetailsDialog.assets?.length || 0} assets found in this sub-location
            </Typography>
          </Box>
        </Box>
        
        <DialogContent sx={{ p: 3 }}>
          {assetDetailsDialog.assets && assetDetailsDialog.assets.length > 0 ? (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
              {assetDetailsDialog.assets.map((asset, index) => (
                <Card key={asset.id || index} variant="outlined" sx={{ borderRadius: 2 }}>
                  <CardContent sx={{ p: 2 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                      <Avatar sx={{ bgcolor: 'primary.main', width: 40, height: 40 }}>
                        📍
                      </Avatar>
                      <Box sx={{ flex: 1 }}>
                        <Typography variant="subtitle1" fontWeight={600} color="text.primary">
                          {asset.asset_name || 'Unknown Asset'}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Tag: {asset.asset_tag || 'N/A'}
                        </Typography>
                        {asset.asset_status && (
                          <Chip
                            label={asset.asset_status}
                            size="small"
                            color="primary"
                            sx={{ mt: 1 }}
                          />
                        )}
                      </Box>
                      <Box sx={{ textAlign: 'right' }}>
                        {asset.rfid_epc_id && (
                          <Typography variant="caption" color="text.secondary">
                            RFID: {asset.rfid_epc_id}
                          </Typography>
                        )}
                        {asset.serial_number && (
                          <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                            S/N: {asset.serial_number}
                          </Typography>
                        )}
                      </Box>
                    </Box>
                    {asset.description && (
                      <Typography variant="body2" color="text.secondary" sx={{ mt: 1, fontStyle: 'italic' }}>
                        {asset.description}
                      </Typography>
                    )}
                  </CardContent>
                </Card>
              ))}
            </Box>
          ) : (
            <Alert severity="info" sx={{ borderRadius: 2 }}>
              <Typography variant="body2">
                No assets found in this sub-location.
              </Typography>
            </Alert>
          )}
        </DialogContent>
        
        <DialogActions sx={{ p: 3 }}>
          <Button
            onClick={() => setAssetDetailsDialog({ open: false })}
            variant="contained"
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 600,
              px: 3
            }}
          >
            Close
          </Button>
        </DialogActions>
      </Dialog>

      {/* Asset Information Dialog */}
      <Dialog
        open={assetInfoDialog.open}
        onClose={() => setAssetInfoDialog({ open: false })}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: {
            borderRadius: 3,
            boxShadow: 6,
          }
        }}
      >
        <Box sx={{
          bgcolor: 'info.main',
          color: 'info.contrastText',
          p: 3,
          display: 'flex',
          alignItems: 'center',
          gap: 2
        }}>
          <Avatar sx={{ bgcolor: 'info.dark' }}>
            📍
          </Avatar>
          <Box>
            <Typography variant="h6" fontWeight={600}>
              Asset Information
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9 }}>
              Detailed information about this asset
            </Typography>
          </Box>
        </Box>
        
        <DialogContent sx={{ p: 3 }}>
          {assetInfoDialog.asset && (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
              {/* Asset Header */}
              <Card variant="outlined" sx={{ borderRadius: 2, bgcolor: 'grey.50' }}>
                <CardContent sx={{ p: 2 }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <Avatar sx={{ bgcolor: 'primary.main', width: 48, height: 48, fontSize: '1.2rem' }}>
                      📍
                    </Avatar>
                    <Box sx={{ flex: 1 }}>
                      <Typography variant="h6" fontWeight={600} color="text.primary">
                        {assetInfoDialog.asset.asset_details?.name || 'Unknown Asset'}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        {assetInfoDialog.asset.asset_details?.asset_tag || assetInfoDialog.asset.asset}
                      </Typography>
                    </Box>
                  </Box>
                </CardContent>
              </Card>

              {/* Asset Details */}
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                <Typography variant="subtitle1" fontWeight={600} color="text.primary">
                  Asset Details
                </Typography>
                
                <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
                  {assetInfoDialog.asset.asset_details?.category && (
                    <Box>
                      <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.5 }}>
                        Category
                      </Typography>
                      <Typography variant="body2" fontWeight={500}>
                        {assetInfoDialog.asset.asset_details.category}
                      </Typography>
                    </Box>
                  )}
                  
                  <Box>
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.5 }}>
                      Asset ID
                    </Typography>
                    <Typography variant="body2" fontWeight={500}>
                      {assetInfoDialog.asset.asset}
                    </Typography>
                  </Box>
                </Box>

                {/* Position Information */}
                <Box>
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.5 }}>
                    Position on Floor Plan
                  </Typography>
                  <Typography variant="body2" fontWeight={500}>
                    X: {Math.round(assetInfoDialog.asset.position_x)}, Y: {Math.round(assetInfoDialog.asset.position_y)}
                  </Typography>
                </Box>

                {/* Status Information */}
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                  <Typography variant="caption" color="text.secondary">
                    Status Information
                  </Typography>
                  
                  <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                    <Chip
                      label={assetInfoDialog.asset.is_auto_positioned ? 'Auto-positioned' : 'Manually positioned'}
                      size="small"
                      color={assetInfoDialog.asset.is_auto_positioned ? 'success' : 'default'}
                      variant="outlined"
                    />
                    
                    {assetInfoDialog.asset.polygon && (
                      <Chip
                        label={`In ${polygons.find(p => p.id === assetInfoDialog.asset?.polygon)?.label || 'Unknown Sub-Location'}`}
                        size="small"
                        color="primary"
                        variant="outlined"
                      />
                    )}
                  </Box>
                </Box>

                {/* Timestamps */}
                <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 2 }}>
                  <Box>
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.5 }}>
                      Created
                    </Typography>
                    <Typography variant="body2" fontWeight={500}>
                      {new Date(assetInfoDialog.asset.created_at).toLocaleDateString()}
                    </Typography>
                  </Box>
                  
                  <Box>
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 0.5 }}>
                      Last Updated
                    </Typography>
                    <Typography variant="body2" fontWeight={500}>
                      {new Date(assetInfoDialog.asset.updated_at).toLocaleDateString()}
                    </Typography>
                  </Box>
                </Box>
              </Box>
            </Box>
          )}
        </DialogContent>
        
        <DialogActions sx={{ p: 3 }}>
          <Button
            onClick={() => setAssetInfoDialog({ open: false })}
            variant="contained"
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 600,
              px: 3
            }}
          >
            Close
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog
        open={deleteConfirmDialog.open}
        onClose={() => setDeleteConfirmDialog({ open: false })}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: {
            borderRadius: 3,
            boxShadow: 6,
          }
        }}
      >
        <Box sx={{
          bgcolor: 'error.main',
          color: 'error.contrastText',
          p: 3,
          display: 'flex',
          alignItems: 'center',
          gap: 2
        }}>
          <Avatar sx={{ bgcolor: 'error.dark' }}>
            <Delete />
          </Avatar>
          <Box>
            <Typography variant="h6" fontWeight={600}>
              Delete Sub-Location
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.9 }}>
              This action cannot be undone
            </Typography>
          </Box>
        </Box>
        
        <DialogContent sx={{ p: 3 }}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            {deleteConfirmDialog.polygon && (
              <Card variant="outlined" sx={{ borderRadius: 2, bgcolor: 'grey.50' }}>
                <CardContent sx={{ p: 2 }}>
                  <Typography variant="subtitle2" fontWeight={600} color="text.primary" sx={{ mb: 1 }}>
                    Sub-Location to Delete
                  </Typography>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <Avatar
                      sx={{
                        width: 32,
                        height: 32,
                        bgcolor: deleteConfirmDialog.polygon?.color || theme.palette.primary.main,
                        fontSize: '0.875rem'
                      }}
                    >
                      📐
                    </Avatar>
                    <Box>
                      <Typography variant="body2" fontWeight={500}>
                        {deleteConfirmDialog.polygon.label || deleteConfirmDialog.polygon.name || 'Unnamed Polygon'}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {deleteConfirmDialog.polygon.sub_location ? 'Assigned to location' : 'No location assigned'}
                      </Typography>
                    </Box>
                  </Box>
                </CardContent>
              </Card>
            )}

            <Alert severity="warning" sx={{ borderRadius: 2 }}>
              <Typography variant="body2">
                Are you sure you want to delete this sub-location? This action will permanently remove the sub-location and cannot be undone.
                {deleteConfirmDialog.polygon?.sub_location && ' Any assets positioned within this sub-location may become unassigned.'}
              </Typography>
            </Alert>
          </Box>
        </DialogContent>
        
        <DialogActions sx={{ p: 3, gap: 1 }}>
          <Button
            onClick={() => setDeleteConfirmDialog({ open: false })}
            variant="outlined"
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 500,
              px: 3
            }}
          >
            Cancel
          </Button>
          <Button
            onClick={() => {
              if (deleteConfirmDialog.polygon) {
                deletePolygon(deleteConfirmDialog.polygon.id);
              }
            }}
            variant="contained"
            color="error"
            startIcon={<Delete />}
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 600,
              px: 3
            }}
          >
            Delete Sub-Location
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

// Location Hierarchy Section Component
interface LocationHierarchySectionProps {
  floorPlan: FloorPlan;
}

const LocationHierarchySection: React.FC<LocationHierarchySectionProps> = ({ floorPlan }) => {
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set());
  console.log('Floor plan from floorplan ediror:',floorPlan)
  // Extract site_id and root_location_id from floorPlan object
  // Based on the requirement: site_id=<floorplanObject.location_detail.site>&root_location_id=<floorplanObject.location>
  // Since floorPlan.location_detail doesn't have 'site', we'll use the location_detail.id as siteId
  const siteId = floorPlan.location_detail?.site;
  const rootLocationId = floorPlan.location;
  
  // Use the specific location hierarchy API with floorplan parameters
  const {
    data: hierarchyData,
    isLoading: isHierarchyLoading,
    isError: isHierarchyError,
    refetch: refetchHierarchy,
  } = useGetLocationHierarchyQuery({
    siteId: siteId,
    rootLocationId: rootLocationId,
  }, {
    skip: !siteId || !rootLocationId, // Skip query if required parameters are missing
  });

  // Toggle node expansion
  const toggleNodeExpansion = (nodeId: string) => {
    const newExpanded = new Set(expandedNodes);
    if (newExpanded.has(nodeId)) {
      newExpanded.delete(nodeId);
    } else {
      newExpanded.add(nodeId);
    }
    setExpandedNodes(newExpanded);
  };

  const renderLocationNode = (node: any, level: number = 0): React.ReactNode => {
    const isFloorPlanLocation = node.id === floorPlan.location;
    const hasChildren = node.children && node.children.length > 0;
    const isExpanded = expandedNodes.has(node.id);
    
    return (
      <Box key={node.id} sx={{ mb: 0.25 }}>
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            gap: 0.5,
            pl: level * 1.5,
            py: 0.25,
            cursor: hasChildren ? 'pointer' : 'default',
          }}
          onClick={() => {
            if (hasChildren) {
              toggleNodeExpansion(node.id);
            }
          }}
        >
          {/* Expand/Collapse Icon for nodes with children - keep original */}
          {hasChildren ? (
            <IconButton
              size="small"
              sx={{ p: 0.25, width: 16, height: 16 }}
              onClick={(e) => {
                e.stopPropagation();
                toggleNodeExpansion(node.id);
              }}
            >
              <ExpandMoreIcon
                fontSize="small"
                sx={{
                  fontSize: '0.75rem',
                  transform: isExpanded ? 'rotate(0deg)' : 'rotate(-90deg)',
                  transition: 'transform 0.2s ease-in-out',
                }}
              />
            </IconButton>
          ) : (
            <Box sx={{ width: 16 }} />
          )}
          
          {/* Location Name with Star for current floorplan location - plain format */}
          <Typography
            variant="caption"
            sx={{
              fontSize: '0.75rem',
              color: 'text.primary',
              fontWeight: 400,
            }}
            noWrap
          >
            {isFloorPlanLocation && '★ '}{node.name}
          </Typography>
        </Box>
        
        {/* Render Children - Only show if expanded */}
        {hasChildren && isExpanded && (
          <Box>
            {node.children.map((child: any) => renderLocationNode(child, level + 1))}
          </Box>
        )}
      </Box>
    );
  };

  if (isHierarchyLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 1 }}>
        <CircularProgress size={16} />
      </Box>
    );
  }

  if (isHierarchyError) {
    return (
      <Alert severity="error" sx={{ mt: 1 }}>
        <Typography variant="caption">
          Failed to load location hierarchy.{' '}
          <span
            style={{ cursor: 'pointer', textDecoration: 'underline' }}
            onClick={refetchHierarchy}
          >
            Retry
          </span>
        </Typography>
      </Alert>
    );
  }

  if (isHierarchyLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 1 }}>
        <CircularProgress size={16} />
      </Box>
    );
  }

  if (isHierarchyError) {
    return (
      <Alert severity="error" sx={{ mt: 1 }}>
        <Typography variant="caption">
          Failed to load location hierarchy.{' '}
          <span
            style={{ cursor: 'pointer', textDecoration: 'underline' }}
            onClick={refetchHierarchy}
          >
            Retry
          </span>
        </Typography>
      </Alert>
    );
  }

  return (
    <Box sx={{ flex: 1, overflow: 'hidden' }}>
      {/* Direct Hierarchy Display - No collapsible header */}
      <Box sx={{
        maxHeight: '200px',
        overflow: 'auto',
        '&::-webkit-scrollbar': {
          width: '4px',
        },
        '&::-webkit-scrollbar-track': {
          background: 'rgba(0,0,0,0.03)',
        },
        '&::-webkit-scrollbar-thumb': {
          background: 'rgba(0,0,0,0.15)',
          borderRadius: '2px',
        },
        '&::-webkit-scrollbar-thumb:hover': {
          background: 'rgba(0,0,0,0.25)',
        },
      }}>
    
        {hierarchyData ? (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.25, py: 0.5 }}>
            {/* Handle both cases: array of nodes or single object */}
            {Array.isArray(hierarchyData)
              ? hierarchyData.map((node: any) => renderLocationNode(node))
              : renderLocationNode(hierarchyData)
            }
          </Box>
        ) : isHierarchyLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 2 }}>
            <CircularProgress size={16} />
            <Typography variant="caption" sx={{ ml: 1 }}>
              Loading hierarchy...
            </Typography>
          </Box>
        ) : isHierarchyError ? (
          <Alert severity="error" sx={{ mt: 1 }}>
            <Typography variant="caption">
              Failed to load location hierarchy.{' '}
              <span
                style={{ cursor: 'pointer', textDecoration: 'underline' }}
                onClick={refetchHierarchy}
              >
                Retry
              </span>
            </Typography>
          </Alert>
        ) : (
          <Alert severity="info" sx={{ mt: 1 }}>
            <Typography variant="caption">
              No location hierarchy available for this floor plan.
            </Typography>
          </Alert>
        )}
      </Box>
    </Box>
  );
};

export default FloorPlanEditor;