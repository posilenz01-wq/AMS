import React, { useState, useEffect, useRef, useCallback } from 'react';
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
  ButtonGroup
} from '@mui/material';
import {
  ZoomIn,
  ZoomOut,
  ZoomOutMap,
  Fullscreen,
  FullscreenExit
} from '@mui/icons-material';
import { FloorPlan } from '../../../types/floorPlan.types';
import floorPlanService from '../../../services/floorPlanService';

interface FloorPlanViewerProps {
  floorPlan: FloorPlan;
  onClose?: () => void;
}

interface ViewState {
  zoom: number;
  panX: number;
  panY: number;
  isDragging: boolean;
  dragStart: { x: number; y: number };
}

const FloorPlanViewer: React.FC<FloorPlanViewerProps> = ({
  floorPlan,
  onClose
}) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [viewState, setViewState] = useState<ViewState>({
    zoom: 1,
    panX: 0,
    panY: 0,
    isDragging: false,
    dragStart: { x: 0, y: 0 }
  });

  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);

  // Load floor plan image
  useEffect(() => {
    const loadImage = async () => {
      try {
        setLoading(true);
        setError(null);
        
        // Use the preview API endpoint with medium size
        const imageUrl = floorPlanService.getFloorPlanPreviewUrl(floorPlan.id, { size: 'medium' });
        
        if (imageRef.current) {
          imageRef.current.src = imageUrl;
        }
      } catch (err) {
        setError('Failed to load floor plan image');
        console.error('Error loading floor plan:', err);
      } finally {
        setLoading(false);
      }
    };

    loadImage();
  }, [floorPlan]);

  // Handle image load
  const handleImageLoad = () => {
    setLoading(false);
    // Reset view to fit image
    handleFitToScreen();
  };

  const handleImageError = () => {
    setLoading(false);
    setError('Failed to load floor plan image');
  };

  // Zoom controls
  const handleZoomIn = useCallback(() => {
    setViewState(prev => ({
      ...prev,
      zoom: Math.min(prev.zoom * 1.2, 5)
    }));
  }, []);

  const handleZoomOut = useCallback(() => {
    setViewState(prev => ({
      ...prev,
      zoom: Math.max(prev.zoom / 1.2, 0.1)
    }));
  }, []);

  const handleZoomChange = useCallback((_: Event, value: number | number[]) => {
    setViewState(prev => ({
      ...prev,
      zoom: value as number
    }));
  }, []);

  const handleFitToScreen = useCallback(() => {
    if (!containerRef.current || !imageRef.current) return;

    const container = containerRef.current;
    const image = imageRef.current;
    
    const containerWidth = container.clientWidth;
    const containerHeight = container.clientHeight - 64; // Account for toolbar
    
    const imageWidth = image.naturalWidth;
    const imageHeight = image.naturalHeight;
    
    const scaleX = containerWidth / imageWidth;
    const scaleY = containerHeight / imageHeight;
    const scale = Math.min(scaleX, scaleY, 1);
    
    setViewState(prev => ({
      ...prev,
      zoom: scale,
      panX: 0,
      panY: 0
    }));
  }, []);

  // Pan controls
  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    if (e.button === 0) { // Left mouse button
      setViewState(prev => ({
        ...prev,
        isDragging: true,
        dragStart: { x: e.clientX - prev.panX, y: e.clientY - prev.panY }
      }));
    }
  }, []);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (viewState.isDragging) {
      setViewState(prev => ({
        ...prev,
        panX: e.clientX - prev.dragStart.x,
        panY: e.clientY - prev.dragStart.y
      }));
    }
  }, [viewState.isDragging]);

  const handleMouseUp = useCallback(() => {
    setViewState(prev => ({
      ...prev,
      isDragging: false
    }));
  }, []);

  // Fullscreen controls
  const handleFullscreen = useCallback(() => {
    if (!isFullscreen) {
      if (containerRef.current?.requestFullscreen) {
        containerRef.current.requestFullscreen();
      }
    } else {
      if (document.exitFullscreen) {
        document.exitFullscreen();
      }
    }
  }, [isFullscreen]);

  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(!!document.fullscreenElement);
    };

    document.addEventListener('fullscreenchange', handleFullscreenChange);
    return () => {
      document.removeEventListener('fullscreenchange', handleFullscreenChange);
    };
  }, []);

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      switch (e.key) {
        case '+':
        case '=':
          e.preventDefault();
          handleZoomIn();
          break;
        case '-':
          e.preventDefault();
          handleZoomOut();
          break;
        case '0':
          e.preventDefault();
          handleFitToScreen();
          break;
        case 'Escape':
          if (onClose) {
            onClose();
          }
          break;
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [handleZoomIn, handleZoomOut, handleFitToScreen, onClose]);

  if (loading) {
    return (
      <Box
        display="flex"
        justifyContent="center"
        alignItems="center"
        height="400px"
      >
        <CircularProgress />
        <Typography variant="body2" sx={{ ml: 2 }}>
          Loading floor plan...
        </Typography>
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" sx={{ m: 2 }}>
        {error}
      </Alert>
    );
  }

  return (
    <Paper
      ref={containerRef}
      sx={{
        height: isFullscreen ? '100vh' : '600px',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        position: 'relative'
      }}
    >
      {/* Toolbar */}
      <Toolbar
        variant="dense"
        sx={{
          backgroundColor: 'background.paper',
          borderBottom: 1,
          borderColor: 'divider',
          minHeight: '48px !important'
        }}
      >
        <Typography variant="h6" sx={{ flexGrow: 1 }}>
          {floorPlan.name}
        </Typography>

        {/* Zoom Slider */}
        <Box sx={{ width: 120, mx: 2 }}>
          <Slider
            value={viewState.zoom}
            min={0.1}
            max={5}
            step={0.1}
            onChange={handleZoomChange}
            size="small"
            valueLabelDisplay="auto"
            valueLabelFormat={(value) => `${Math.round(value * 100)}%`}
          />
        </Box>

        {/* Control Buttons */}
        <ButtonGroup size="small" sx={{ mr: 1 }}>
          <Tooltip title="Zoom In (+)">
            <IconButton onClick={handleZoomIn}>
              <ZoomIn />
            </IconButton>
          </Tooltip>
          <Tooltip title="Zoom Out (-)">
            <IconButton onClick={handleZoomOut}>
              <ZoomOut />
            </IconButton>
          </Tooltip>
          <Tooltip title="Fit to Screen (0)">
            <IconButton onClick={handleFitToScreen}>
              <ZoomOutMap />
            </IconButton>
          </Tooltip>
        </ButtonGroup>

        <Tooltip title={isFullscreen ? "Exit Fullscreen" : "Fullscreen"}>
          <IconButton onClick={handleFullscreen}>
            {isFullscreen ? <FullscreenExit /> : <Fullscreen />}
          </IconButton>
        </Tooltip>
      </Toolbar>

      {/* Image Container */}
      <Box
        sx={{
          flex: 1,
          overflow: 'hidden',
          cursor: viewState.isDragging ? 'grabbing' : 'grab',
          backgroundColor: 'grey.100'
        }}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        <Box
          sx={{
            transform: `translate(${viewState.panX}px, ${viewState.panY}px) scale(${viewState.zoom})`,
            transformOrigin: 'top left',
            transition: viewState.isDragging ? 'none' : 'transform 0.1s ease-out',
            display: 'inline-block'
          }}
        >
          <img
            ref={imageRef}
            alt={floorPlan.name}
            onLoad={handleImageLoad}
            onError={handleImageError}
            style={{
              display: 'block',
              maxWidth: 'none',
              userSelect: 'none',
              pointerEvents: 'none'
            }}
          />
        </Box>
      </Box>

      {/* Status Bar */}
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          px: 2,
          py: 0.5,
          backgroundColor: 'background.paper',
          borderTop: 1,
          borderColor: 'divider',
          fontSize: '0.75rem',
          color: 'text.secondary'
        }}
      >
        <Typography variant="caption">
          {floorPlan.location_detail?.name || floorPlan.location || 'Unknown Location'}
        </Typography>
        <Typography variant="caption">
          Zoom: {Math.round(viewState.zoom * 100)}%
        </Typography>
      </Box>
    </Paper>
  );
};

export default FloorPlanViewer;