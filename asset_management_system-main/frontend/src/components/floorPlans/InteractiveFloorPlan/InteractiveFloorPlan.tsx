import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box,
  Paper,
  Typography,
  CircularProgress,
  Alert,
} from '@mui/material';
import { FloorPlan } from '../../../types/floorPlan.types';
import floorPlanService from '../../../services/floorPlanService';
import FloorPlanControls from '../FloorPlanControls/FloorPlanControls';
import { getDocumentUrl } from '../../../services/documentService';

interface InteractiveFloorPlanProps {
  floorPlan: FloorPlan;
  onClose?: () => void;
  enableTileRendering?: boolean;
  showControls?: boolean;
  height?: string | number;
}

interface ViewState {
  zoom: number;
  panX: number;
  panY: number;
  isDragging: boolean;
  dragStart: { x: number; y: number };
  isLoading: boolean;
}

interface TileCache {
  [key: string]: HTMLImageElement;
}

const InteractiveFloorPlan: React.FC<InteractiveFloorPlanProps> = ({
  floorPlan,
  onClose,
  enableTileRendering = false,
  showControls = true,
  height = '600px'
}) => {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [imageUrl, setImageUrl] = useState<string | null>(null);
  const [viewState, setViewState] = useState<ViewState>({
    zoom: 1,
    panX: 0,
    panY: 0,
    isDragging: false,
    dragStart: { x: 0, y: 0 },
    isLoading: false
  });

  const containerRef = useRef<HTMLDivElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const tileCache = useRef<TileCache>({});

  useEffect(() => {
    const initialize = async () => {
      setLoading(true);
      setError(null);

      try {
        await loadAuthenticatedImage();

        if (enableTileRendering) {
          setLoading(false);
        }
      } catch {
        setLoading(false);
      }
    };

    initialize();
  }, [floorPlan.id, enableTileRendering]);

  // Cleanup blob URL on unmount
  useEffect(() => {
    return () => {
      if (imageUrl) {
        URL.revokeObjectURL(imageUrl);
      }
    };
  }, [imageUrl]);

  useEffect(() => {
    if (canvasRef.current && floorPlan.width && floorPlan.height) {
      canvasRef.current.width = floorPlan.width;
      canvasRef.current.height = floorPlan.height;
    }
  }, [floorPlan.width, floorPlan.height]);

  // Load authenticated image using document service only
  const loadAuthenticatedImage = async () => {
    try {
      setImageUrl(prev => {
        if (prev) {
          URL.revokeObjectURL(prev);
        }
        return null;
      });

      let documentId: string | null = null;

      if (floorPlan.preview_document) {
        documentId = floorPlan.preview_document;
      } else if (floorPlan.original_document) {
        documentId = floorPlan.original_document;
      }

      if (!documentId) {
        throw new Error('No document ID available');
      }

      const blobUrl = await getDocumentUrl(documentId);

      setImageUrl(blobUrl);
    } catch (err) {
      console.error('Failed to load document:', err);

      setError(
        'Failed to load floor plan document. Please check if the document exists and try again.'
      );

      setLoading(false);
    }
  };

  // Load tiles for current zoom level and viewport
  const loadTiles = useCallback(async () => {
    if (!enableTileRendering || !canvasRef.current) return;

    setViewState(prev => ({ ...prev, isLoading: true }));

    try {
      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;

      // Calculate which tiles are needed based on current view
      const zoomLevel = Math.floor(Math.log2(viewState.zoom)) + 1;
      const tileSize = 256;
      
      // Clear canvas
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Calculate visible tile range
      const startX = Math.max(0, Math.floor(-viewState.panX / (tileSize * viewState.zoom)));
      const endX = Math.min(
        Math.ceil(floorPlan.width / tileSize),
        Math.ceil((-viewState.panX + (containerRef.current?.clientWidth || 0)) / (tileSize * viewState.zoom))
      );
      
      const startY = Math.max(0, Math.floor(-viewState.panY / (tileSize * viewState.zoom)));
      const endY = Math.min(
        Math.ceil(floorPlan.height / tileSize),
        Math.ceil((-viewState.panY + (containerRef.current?.clientHeight || 0)) / (tileSize * viewState.zoom))
      );

      // Load and draw tiles
      const tilePromises: Promise<void>[] = [];
      
      for (let x = startX; x <= endX; x++) {
        for (let y = startY; y <= endY; y++) {
          const tileKey = `${zoomLevel}-${x}-${y}`;
          
          if (tileCache.current[tileKey]) {
            // Draw cached tile
            ctx.drawImage(
              tileCache.current[tileKey],
              x * tileSize,
              y * tileSize,
              tileSize,
              tileSize
            );
          } else {
            // Load new tile
            const tilePromise = new Promise<void>((resolve, reject) => {
              const img = new Image();
              img.onload = () => {
                tileCache.current[tileKey] = img;
                ctx.drawImage(img, x * tileSize, y * tileSize, tileSize, tileSize);
                resolve();
              };
              img.onerror = () => {
                console.warn(`Failed to load tile ${tileKey}`);
                resolve(); // Don't reject to avoid breaking other tiles
              };
              img.src = floorPlanService.getFloorPlanTileUrl(floorPlan.id, zoomLevel, x, y);
            });
            
            tilePromises.push(tilePromise);
          }
        }
      }

      await Promise.all(tilePromises);
    } catch (err) {
      console.error('Error loading tiles:', err);
    } finally {
      setViewState(prev => ({ ...prev, isLoading: false }));
    }
  }, [floorPlan, viewState.zoom, viewState.panX, viewState.panY, enableTileRendering]);

  // Reload tiles when view changes (debounced)
  useEffect(() => {
    if (!enableTileRendering) return;

    const timeoutId = setTimeout(() => {
      loadTiles();
    }, 100);

    return () => clearTimeout(timeoutId);
  }, [loadTiles, enableTileRendering]);

  useEffect(() => {
    return () => {
      tileCache.current = {};
    };
  }, []);

  // Handle image load for non-tile rendering
  const handleImageLoad = () => {
    setLoading(false);
    // Set to 100% zoom (1.0) instead of fit to screen for better initial view
    setViewState(prev => ({
      ...prev,
      zoom: 1,
      panX: 0,
      panY: 0
    }));
  };

  const handleImageError = () => {
    setLoading(false);
    setError('Failed to load floor plan image. Please check if the floor plan exists and try again.');
    console.error('Failed to load floor plan image for ID:', floorPlan.id);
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
    if (!containerRef.current) return;

    const container = containerRef.current;
    const containerWidth = container.clientWidth;
    const containerHeight = container.clientHeight - (showControls ? 64 : 0);
    
    let imageWidth = floorPlan.width;
    let imageHeight = floorPlan.height;

    // Fallback to image element dimensions if floor plan dimensions not available
    if (!imageWidth || !imageHeight) {
      if (imageRef.current) {
        imageWidth = imageRef.current.naturalWidth;
        imageHeight = imageRef.current.naturalHeight;
      } else {
        return;
      }
    }
    
    const scaleX = containerWidth / imageWidth;
    const scaleY = containerHeight / imageHeight;
    const scale = Math.min(scaleX, scaleY, 1);
    
    setViewState(prev => ({
      ...prev,
      zoom: scale,
      panX: (containerWidth - imageWidth * scale) / 2,
      panY: (containerHeight - imageHeight * scale) / 2
    }));
  }, [floorPlan.width, floorPlan.height, showControls]);

  const handleResetView = useCallback(() => {
    setViewState(prev => ({
      ...prev,
      zoom: 1,
      panX: 0,
      panY: 0
    }));
  }, []);

  // Pan controls
  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    if (e.button === 0) {
      e.preventDefault();
      setViewState(prev => ({
        ...prev,
        isDragging: true,
        dragStart: { x: e.clientX - prev.panX, y: e.clientY - prev.panY }
      }));
    }
  }, []);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (viewState.isDragging) {
      setViewState(prev => {
        if (!prev.isDragging) return prev;

        return {
          ...prev,
          panX: e.clientX - prev.dragStart.x,
          panY: e.clientY - prev.dragStart.y
        };
      });
    }
  }, [viewState.isDragging]);

  const handleMouseUp = useCallback(() => {
    setViewState(prev => ({
      ...prev,
      isDragging: false
    }));
  }, []);

  // Touch support for mobile
  const handleTouchStart = useCallback((e: React.TouchEvent) => {
    if (e.touches.length === 1) {
      const touch = e.touches[0];
      setViewState(prev => ({
        ...prev,
        isDragging: true,
        dragStart: { x: touch.clientX - prev.panX, y: touch.clientY - prev.panY }
      }));
    }
  }, []);

  const handleTouchMove = useCallback((e: React.TouchEvent) => {
    if (e.touches.length === 1 && viewState.isDragging) {
      e.preventDefault();
      const touch = e.touches[0];
      setViewState(prev => {
        if (!prev.isDragging) return prev;

        return {
          ...prev,
          panX: e.clientX - prev.dragStart.x,
          panY: e.clientY - prev.dragStart.y
        };
      });
    }
  }, [viewState.isDragging]);

  const handleTouchEnd = useCallback(() => {
    setViewState(prev => ({
      ...prev,
      isDragging: false
    }));
  }, []);

  // Wheel zoom - only respond when Ctrl key is held or when explicitly focused
  const handleWheel = useCallback((e: React.WheelEvent) => {
    // Only handle wheel events when Ctrl key is pressed (common zoom pattern)
    // This prevents interference with page scrolling
    if (!e.ctrlKey && !e.metaKey) {
      return;
    }
    
    e.preventDefault();
    e.stopPropagation();
    const delta = e.deltaY > 0 ? 0.9 : 1.1;
    setViewState(prev => ({
      ...prev,
      zoom: Math.max(0.1, Math.min(5, prev.zoom * delta))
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
        case 'r':
        case 'R':
          e.preventDefault();
          handleResetView();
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
  }, [handleZoomIn, handleZoomOut, handleFitToScreen, handleResetView, onClose]);

  if (loading) {
    return (
      <Box
        display="flex"
        justifyContent="center"
        alignItems="center"
        height={height}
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
        height: isFullscreen ? '100vh' : height,
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        position: 'relative'
      }}
    >
      {/* Controls */}
      {showControls && (
        <FloorPlanControls
          zoom={viewState.zoom}
          onZoomIn={handleZoomIn}
          onZoomOut={handleZoomOut}
          onZoomChange={handleZoomChange}
          onFitToScreen={handleFitToScreen}
          onResetView={handleResetView}
          onFullscreen={handleFullscreen}
          isFullscreen={isFullscreen}
          floorPlanName={floorPlan.name}
          isLoading={viewState.isLoading}
        />
      )}

      {/* Image Container */}
      <Box
        sx={{
          flex: 1,
          overflow: 'hidden',
          cursor: viewState.isDragging ? 'grabbing' : 'grab',
          backgroundColor: 'grey.100',
          position: 'relative'
        }}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
        onWheel={handleWheel}
      >
        <Box
          sx={{
            transform: `translate(${viewState.panX}px, ${viewState.panY}px) scale(${viewState.zoom})`,
            transformOrigin: 'top left',
            transition: viewState.isDragging ? 'none' : 'transform 0.1s ease-out',
            display: 'inline-block'
          }}
        >
          {enableTileRendering ? (
            <canvas
              ref={canvasRef}
              style={{
                display: 'block',
                maxWidth: 'none',
                userSelect: 'none',
                pointerEvents: 'none'
              }}
            />
          ) : (
            imageUrl && (
              <img
                ref={imageRef}
                src={imageUrl}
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
            )
          )}
        </Box>

        {/* Loading overlay for tiles */}
        {viewState.isLoading && (
          <Box
            sx={{
              position: 'absolute',
              top: 8,
              right: 8,
              display: 'flex',
              alignItems: 'center',
              backgroundColor: 'rgba(0, 0, 0, 0.7)',
              color: 'white',
              px: 2,
              py: 1,
              borderRadius: 1
            }}
          >
            <CircularProgress size={16} color="inherit" sx={{ mr: 1 }} />
            <Typography variant="caption">Loading tiles...</Typography>
          </Box>
        )}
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
          {floorPlan.location_detail?.name || '--'}
        </Typography>
        <Typography variant="caption">
          Zoom: {Math.round(viewState.zoom * 100)}% | {floorPlan.width && floorPlan.height ? `${floorPlan.width}×${floorPlan.height}px`: '--'}        </Typography>
      </Box>
    </Paper>
  );
};

export default InteractiveFloorPlan;