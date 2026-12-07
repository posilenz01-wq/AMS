import React from 'react';
import {
  Box,
  IconButton,
  Toolbar,
  Tooltip,
  Typography,
  Slider,
  ButtonGroup,
  CircularProgress,
} from '@mui/material';
import {
  ZoomIn,
  ZoomOut,
  ZoomOutMap,
  Fullscreen,
  FullscreenExit,
  RestartAlt,
} from '@mui/icons-material';

interface FloorPlanControlsProps {
  zoom: number;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onZoomChange: (event: Event, value: number | number[]) => void;
  onFitToScreen: () => void;
  onResetView: () => void;
  onFullscreen: () => void;
  isFullscreen: boolean;
  floorPlanName: string;
  isLoading?: boolean;
}

const FloorPlanControls: React.FC<FloorPlanControlsProps> = ({
  zoom,
  onZoomIn,
  onZoomOut,
  onZoomChange,
  onFitToScreen,
  onResetView,
  onFullscreen,
  isFullscreen,
  floorPlanName,
  isLoading = false
}) => {
  return (
    <Toolbar
      variant="dense"
      sx={{
        backgroundColor: 'background.paper',
        borderBottom: 1,
        borderColor: 'divider',
        minHeight: '48px !important',
        gap: 1
      }}
    >
      {/* Floor Plan Name */}
      <Typography variant="h6" sx={{ flexGrow: 1, fontSize: '1rem' }}>
        {floorPlanName}
        {isLoading && (
          <CircularProgress size={16} sx={{ ml: 1 }} />
        )}
      </Typography>

      {/* Zoom Level Display */}
      <Tooltip title="Use Ctrl+Scroll to zoom in/out" arrow>
        <Typography variant="body2" sx={{ minWidth: '60px', textAlign: 'center', cursor: 'help' }}>
          {Math.round(zoom * 100)}%
        </Typography>
      </Tooltip>

      {/* Zoom Slider */}
      <Box sx={{ width: 120, mx: 2 }}>
        <Slider
          value={zoom}
          min={0.1}
          max={5}
          step={0.1}
          onChange={onZoomChange}
          size="small"
          valueLabelDisplay="auto"
          valueLabelFormat={(value) => `${Math.round(value * 100)}%`}
          sx={{
            '& .MuiSlider-thumb': {
              width: 16,
              height: 16,
            },
            '& .MuiSlider-track': {
              height: 3,
            },
            '& .MuiSlider-rail': {
              height: 3,
            }
          }}
        />
      </Box>

      {/* Control Buttons */}
      <ButtonGroup size="small" variant="outlined" sx={{ mr: 1 }}>
        <Tooltip title="Zoom In (+)" arrow>
          <IconButton 
            onClick={onZoomIn}
            disabled={zoom >= 5}
            size="small"
          >
            <ZoomIn fontSize="small" />
          </IconButton>
        </Tooltip>
        
        <Tooltip title="Zoom Out (-)" arrow>
          <IconButton 
            onClick={onZoomOut}
            disabled={zoom <= 0.1}
            size="small"
          >
            <ZoomOut fontSize="small" />
          </IconButton>
        </Tooltip>
        
        <Tooltip title="Fit to Screen (0)" arrow>
          <IconButton onClick={onFitToScreen} size="small">
            <ZoomOutMap fontSize="small" />
          </IconButton>
        </Tooltip>
        
        <Tooltip title="Reset View (R)" arrow>
          <IconButton onClick={onResetView} size="small">
            <RestartAlt fontSize="small" />
          </IconButton>
        </Tooltip>
      </ButtonGroup>

      {/* Fullscreen Toggle */}
      <Tooltip title={isFullscreen ? "Exit Fullscreen (Esc)" : "Fullscreen (F11)"} arrow>
        <IconButton onClick={onFullscreen} size="small">
          {isFullscreen ? <FullscreenExit fontSize="small" /> : <Fullscreen fontSize="small" />}
        </IconButton>
      </Tooltip>
    </Toolbar>
  );
};

export default FloorPlanControls;