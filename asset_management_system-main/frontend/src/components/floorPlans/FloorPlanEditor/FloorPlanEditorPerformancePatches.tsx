/**
 * Performance patches for the existing FloorPlanEditor
 * These can be applied to improve performance without breaking business logic
 */

import React, { useCallback, useMemo, useRef, useEffect } from 'react';
import { Box, Chip, Card, CardContent, Typography } from '@mui/material';
import { Speed } from '@mui/icons-material';

// Simple throttle function
const throttle = (func: Function, delay: number) => {
  let timeoutId: number | null = null;
  let lastExecTime = 0;
  
  return (...args: any[]) => {
    const currentTime = Date.now();
    
    if (currentTime - lastExecTime > delay) {
      func(...args);
      lastExecTime = currentTime;
    } else {
      if (timeoutId) clearTimeout(timeoutId);
      timeoutId = window.setTimeout(() => {
        func(...args);
        lastExecTime = Date.now();
      }, delay - (currentTime - lastExecTime));
    }
  };
};

// Simple debounce function
const debounce = (func: Function, delay: number) => {
  let timeoutId: number | null = null;
  
  return (...args: any[]) => {
    if (timeoutId) clearTimeout(timeoutId);
    timeoutId = window.setTimeout(() => func(...args), delay);
  };
};

// Performance monitoring hook
export const usePerformanceMonitor = (enabled: boolean = false) => {
  const metricsRef = useRef<Record<string, number[]>>({});

  const measurePerformance = useCallback((operation: string, fn: () => void) => {
    if (!enabled) {
      fn();
      return;
    }

    const startTime = performance.now();
    fn();
    const endTime = performance.now();
    const duration = endTime - startTime;

    if (!metricsRef.current[operation]) {
      metricsRef.current[operation] = [];
    }

    metricsRef.current[operation].push(duration);

    // Keep only last 50 measurements
    if (metricsRef.current[operation].length > 50) {
      metricsRef.current[operation].shift();
    }
  }, [enabled]);

  const getMetrics = useCallback(() => {
    const result: Record<string, { average: number; latest: number; count: number }> = {};
    
    Object.entries(metricsRef.current).forEach(([operation, times]) => {
      if (times.length > 0) {
        const sum = times.reduce((acc, time) => acc + time, 0);
        result[operation] = {
          average: sum / times.length,
          latest: times[times.length - 1],
          count: times.length
        };
      }
    });
    
    return result;
  }, []);

  return { measurePerformance, getMetrics };
};

// Enhanced mouse event handlers
export const useOptimizedMouseHandlers = (
  originalHandlers: {
    onMouseMove?: (event: React.MouseEvent<HTMLCanvasElement>) => void;
    onMouseDown?: (event: React.MouseEvent<HTMLCanvasElement>) => void;
    onMouseUp?: (event: React.MouseEvent<HTMLCanvasElement>) => void;
  },
  performanceMonitor?: { measurePerformance: (operation: string, fn: () => void) => void }
) => {
  // Throttle mouse move to 60fps
  const optimizedMouseMove = useMemo(() => {
    if (!originalHandlers.onMouseMove) return undefined;
    
    return throttle((event: React.MouseEvent<HTMLCanvasElement>) => {
      if (performanceMonitor) {
        performanceMonitor.measurePerformance('mousemove', () => {
          originalHandlers.onMouseMove!(event);
        });
      } else {
        originalHandlers.onMouseMove!(event);
      }
    }, 16);
  }, [originalHandlers.onMouseMove, performanceMonitor]);

  const optimizedMouseDown = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!originalHandlers.onMouseDown) return;
    
    if (performanceMonitor) {
      performanceMonitor.measurePerformance('mousedown', () => {
        originalHandlers.onMouseDown!(event);
      });
    } else {
      originalHandlers.onMouseDown!(event);
    }
  }, [originalHandlers.onMouseDown, performanceMonitor]);

  const optimizedMouseUp = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    if (!originalHandlers.onMouseUp) return;
    
    if (performanceMonitor) {
      performanceMonitor.measurePerformance('mouseup', () => {
        originalHandlers.onMouseUp!(event);
      });
    } else {
      originalHandlers.onMouseUp!(event);
    }
  }, [originalHandlers.onMouseUp, performanceMonitor]);

  return {
    onMouseMove: optimizedMouseMove,
    onMouseDown: optimizedMouseDown,
    onMouseUp: optimizedMouseUp,
  };
};

// Optimized polygon visibility filtering
export const useVisiblePolygons = (
  polygons: any[],
  viewState: { zoom: number; panX: number; panY: number },
  containerSize: { width: number; height: number }
) => {
  return useMemo(() => {
    if (!containerSize.width || !containerSize.height || polygons.length === 0) {
      return polygons;
    }

    // For small datasets, don't bother with culling
    if (polygons.length < 50) {
      return polygons;
    }

    // Simple viewport culling for large datasets
    return polygons.filter(polygon => {
      const coordinates = Array.isArray(polygon.polygon_data)
        ? polygon.polygon_data.map((point: {x: number, y: number}) => [point.x, point.y])
        : polygon.polygon_data?.coordinates || [];

      if (coordinates.length === 0) return false;

      // Calculate polygon bounds
      const minX = Math.min(...coordinates.map(([x]: [number, number]) => x));
      const maxX = Math.max(...coordinates.map(([x]: [number, number]) => x));
      const minY = Math.min(...coordinates.map(([, y]: [number, number]) => y));
      const maxY = Math.max(...coordinates.map(([, y]: [number, number]) => y));

      // Transform to screen coordinates
      const screenMinX = minX * viewState.zoom + viewState.panX;
      const screenMaxX = maxX * viewState.zoom + viewState.panX;
      const screenMinY = minY * viewState.zoom + viewState.panY;
      const screenMaxY = maxY * viewState.zoom + viewState.panY;

      // Check if polygon bounds intersect with viewport (with padding)
      const padding = 100;
      return !(
        screenMaxX < -padding ||
        screenMinX > containerSize.width + padding ||
        screenMaxY < -padding ||
        screenMinY > containerSize.height + padding
      );
    });
  }, [polygons, viewState, containerSize]);
};

// Optimized rendering scheduler
export const useRenderScheduler = () => {
  const animationFrameRef = useRef<number | null>(null);

  const scheduleRender = useCallback((renderCallback: () => void) => {
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }

    animationFrameRef.current = requestAnimationFrame(() => {
      renderCallback();
      animationFrameRef.current = null;
    });
  }, []);

  const debouncedRender = useMemo(
    () => debounce(scheduleRender, 16),
    [scheduleRender]
  );

  useEffect(() => {
    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, []);

  return { scheduleRender, debouncedRender };
};

// Simple virtual list for large polygon lists
export const useSimpleVirtualList = (
  items: any[],
  containerHeight: number,
  itemHeight: number,
  scrollTop: number = 0
) => {
  return useMemo(() => {
    if (items.length < 20) {
      // For small lists, don't virtualize
      return {
        visibleItems: items.map((item, index) => ({ item, index, offsetY: index * itemHeight })),
        totalHeight: items.length * itemHeight,
        isVirtualized: false
      };
    }

    const startIndex = Math.floor(scrollTop / itemHeight);
    const endIndex = Math.min(
      startIndex + Math.ceil(containerHeight / itemHeight) + 2, // +2 for buffer
      items.length
    );

    const visibleItems = items.slice(startIndex, endIndex).map((item, index) => ({
      item,
      index: startIndex + index,
      offsetY: (startIndex + index) * itemHeight
    }));

    return {
      visibleItems,
      totalHeight: items.length * itemHeight,
      isVirtualized: true,
      startIndex,
      endIndex
    };
  }, [items, containerHeight, itemHeight, scrollTop]);
};

// Performance metrics display component
export const PerformanceMetricsPanel: React.FC<{
  metrics: Record<string, { average: number; latest: number; count: number }>;
  visible: boolean;
  onClose: () => void;
}> = ({ metrics, visible, onClose }) => {
  if (!visible) return null;

  return (
    <Card
      sx={{
        position: 'absolute',
        top: 16,
        right: 16,
        zIndex: 1000,
        minWidth: 280,
        maxHeight: 300,
        overflow: 'auto',
        boxShadow: 3
      }}
    >
      <CardContent sx={{ p: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Speed color="primary" fontSize="small" />
            <Typography variant="subtitle2" fontWeight={600}>
              Performance Metrics
            </Typography>
          </Box>
          <Chip
            label="Close"
            size="small"
            onClick={onClose}
            sx={{ cursor: 'pointer' }}
          />
        </Box>
        
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
          {Object.entries(metrics).map(([operation, data]) => (
            <Box key={operation} sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <Typography variant="caption" sx={{ textTransform: 'capitalize' }}>
                {operation}:
              </Typography>
              <Box sx={{ textAlign: 'right' }}>
                <Typography variant="caption" fontWeight={500}>
                  {data.average.toFixed(1)}ms avg
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', fontSize: '0.65rem' }}>
                  {data.latest.toFixed(1)}ms latest ({data.count} samples)
                </Typography>
              </Box>
            </Box>
          ))}
          
          {Object.keys(metrics).length === 0 && (
            <Typography variant="caption" color="text.secondary" sx={{ textAlign: 'center', py: 2 }}>
              No performance data available
            </Typography>
          )}
        </Box>
      </CardContent>
    </Card>
  );
};

// Coordinate transformation with simple caching
export const useCoordinateTransform = (
  viewState: { zoom: number; panX: number; panY: number }
) => {
  const cacheRef = useRef<Map<string, [number, number]>>(new Map());

  // Clear cache when view changes significantly
  useEffect(() => {
    cacheRef.current.clear();
  }, [
    Math.round(viewState.zoom * 10),
    Math.round(viewState.panX / 10),
    Math.round(viewState.panY / 10)
  ]);

  const screenToWorld = useCallback((screenX: number, screenY: number): [number, number] => {
    const key = `${Math.round(screenX)},${Math.round(screenY)}`;
    
    if (cacheRef.current.has(key)) {
      return cacheRef.current.get(key)!;
    }

    const result: [number, number] = [
      (screenX - viewState.panX) / viewState.zoom,
      (screenY - viewState.panY) / viewState.zoom
    ];

    // Limit cache size
    if (cacheRef.current.size > 500) {
      const firstKey = cacheRef.current.keys().next().value;
      if (firstKey) {
        cacheRef.current.delete(firstKey);
      }
    }

    cacheRef.current.set(key, result);
    return result;
  }, [viewState]);

  return { screenToWorld };
};

// Performance optimization indicator
export const PerformanceIndicator: React.FC<{
  optimizationsEnabled: string[];
  polygonCount: number;
}> = ({ optimizationsEnabled, polygonCount }) => {
  if (optimizationsEnabled.length === 0) return null;

  return (
    <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
      {optimizationsEnabled.map(optimization => (
        <Chip
          key={optimization}
          label={optimization}
          size="small"
          color="success"
          sx={{ height: 16, fontSize: '0.6rem' }}
        />
      ))}
      {polygonCount > 50 && (
        <Chip
          label={`${polygonCount} polygons`}
          size="small"
          color="info"
          sx={{ height: 16, fontSize: '0.6rem' }}
        />
      )}
    </Box>
  );
};

// Export all performance utilities
export const FloorPlanPerformanceUtils = {
  throttle,
  debounce,
  usePerformanceMonitor,
  useOptimizedMouseHandlers,
  useVisiblePolygons,
  useRenderScheduler,
  useSimpleVirtualList,
  useCoordinateTransform,
  PerformanceMetricsPanel,
  PerformanceIndicator
};

export default FloorPlanPerformanceUtils;