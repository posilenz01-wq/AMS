/**
 * Performance optimization hooks for FloorPlanEditor
 * These hooks can be integrated into the existing component to improve performance
 * while preserving all business logic
 */

import { useCallback, useEffect, useRef, useMemo } from 'react';
import {
  throttle,
  debounce,
  CoordinateTransformer,
  PerformanceMonitor,
  PolygonRenderOptimizer,
  BatchUpdateManager,
  CanvasDrawingUtils,
  VirtualListManager
} from './PerformanceUtils';

// Hook for optimized mouse event handling
export const useOptimizedMouseEvents = (
  canvasRef: React.RefObject<HTMLCanvasElement>,
  viewState: { zoom: number; panX: number; panY: number },
  onMouseMove?: (event: React.MouseEvent<HTMLCanvasElement>) => void,
  onMouseDown?: (event: React.MouseEvent<HTMLCanvasElement>) => void,
  onMouseUp?: (event: React.MouseEvent<HTMLCanvasElement>) => void
) => {
  const transformerRef = useRef(new CoordinateTransformer());
  const performanceMonitorRef = useRef(new PerformanceMonitor());

  // Update transformer when view state changes
  useEffect(() => {
    transformerRef.current.updateTransform(viewState.zoom, viewState.panX, viewState.panY);
  }, [viewState.zoom, viewState.panX, viewState.panY]);

  // Throttled mouse move handler for better performance
  const throttledMouseMove = useMemo(
    () => throttle((event: React.MouseEvent<HTMLCanvasElement>) => {
      const endTiming = performanceMonitorRef.current.startTiming('mousemove');
      try {
        if (onMouseMove) {
          onMouseMove(event);
        }
      } finally {
        endTiming();
      }
    }, 16), // ~60fps
    [onMouseMove]
  );

  // Optimized mouse down handler
  const optimizedMouseDown = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    const endTiming = performanceMonitorRef.current.startTiming('mousedown');
    try {
      if (onMouseDown) {
        onMouseDown(event);
      }
    } finally {
      endTiming();
    }
  }, [onMouseDown]);

  // Optimized mouse up handler
  const optimizedMouseUp = useCallback((event: React.MouseEvent<HTMLCanvasElement>) => {
    const endTiming = performanceMonitorRef.current.startTiming('mouseup');
    try {
      if (onMouseUp) {
        onMouseUp(event);
      }
    } finally {
      endTiming();
    }
  }, [onMouseUp]);

  // Utility function to get world coordinates from screen coordinates
  const getWorldCoordinates = useCallback((screenX: number, screenY: number): [number, number] => {
    return transformerRef.current.screenToWorld(screenX, screenY);
  }, []);

  // Performance metrics getter
  const getPerformanceMetrics = useCallback(() => {
    return performanceMonitorRef.current.getMetrics();
  }, []);

  return {
    throttledMouseMove,
    optimizedMouseDown,
    optimizedMouseUp,
    getWorldCoordinates,
    getPerformanceMetrics,
    transformer: transformerRef.current
  };
};

// Hook for optimized polygon rendering
export const useOptimizedPolygonRendering = (
  polygons: any[],
  viewState: { zoom: number; panX: number; panY: number },
  canvasSize: { width: number; height: number }
) => {
  const performanceMonitorRef = useRef(new PerformanceMonitor());

  // Memoized visible polygons calculation
  const visiblePolygons = useMemo(() => {
    const endTiming = performanceMonitorRef.current.startTiming('polygon-visibility-check');
    
    try {
      return polygons.filter(polygon => {
        const coordinates = Array.isArray(polygon.polygon_data)
          ? polygon.polygon_data.map((point: {x: number, y: number}) => [point.x, point.y] as [number, number])
          : polygon.polygon_data?.coordinates || [];
        
        return PolygonRenderOptimizer.isPolygonVisible(coordinates, viewState, canvasSize);
      });
    } finally {
      endTiming();
    }
  }, [polygons, viewState, canvasSize]);

  // Memoized simplified polygons for better performance when zoomed out
  const optimizedPolygons = useMemo(() => {
    const endTiming = performanceMonitorRef.current.startTiming('polygon-simplification');
    
    try {
      return visiblePolygons.map(polygon => {
        const coordinates = Array.isArray(polygon.polygon_data)
          ? polygon.polygon_data.map((point: {x: number, y: number}) => [point.x, point.y] as [number, number])
          : polygon.polygon_data?.coordinates || [];
        
        const simplifiedCoordinates = PolygonRenderOptimizer.simplifyPolygon(
          coordinates,
          viewState.zoom,
          2 // tolerance
        );
        
        return {
          ...polygon,
          optimizedCoordinates: simplifiedCoordinates
        };
      });
    } finally {
      endTiming();
    }
  }, [visiblePolygons, viewState.zoom]);

  const getPerformanceMetrics = useCallback(() => {
    return performanceMonitorRef.current.getMetrics();
  }, []);

  return {
    visiblePolygons,
    optimizedPolygons,
    getPerformanceMetrics
  };
};

// Hook for canvas-based drawing optimization
export const useCanvasDrawing = (
  canvasRef: React.RefObject<HTMLCanvasElement>,
  shouldRender: boolean = true
) => {
  const canvasUtilsRef = useRef<CanvasDrawingUtils | null>(null);
  const animationFrameRef = useRef<number | null>(null);
  const performanceMonitorRef = useRef(new PerformanceMonitor());

  // Initialize canvas utils when canvas is available
  useEffect(() => {
    if (canvasRef.current && !canvasUtilsRef.current) {
      canvasUtilsRef.current = new CanvasDrawingUtils(canvasRef.current);
    }
  }, [canvasRef]);

  // Optimized render function with requestAnimationFrame
  const render = useCallback((renderCallback: (canvasUtils: CanvasDrawingUtils) => void) => {
    if (!canvasUtilsRef.current || !shouldRender) return;

    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }

    animationFrameRef.current = requestAnimationFrame(() => {
      const endTiming = performanceMonitorRef.current.startTiming('canvas-render');
      
      try {
        if (canvasUtilsRef.current) {
          canvasUtilsRef.current.clear();
          renderCallback(canvasUtilsRef.current);
        }
      } finally {
        endTiming();
      }
    });
  }, [shouldRender]);

  // Debounced render for frequent updates
  const debouncedRender = useMemo(
    () => debounce((renderCallback: (canvasUtils: CanvasDrawingUtils) => void) => {
      render(renderCallback);
    }, 16),
    [render]
  );

  // Cleanup
  useEffect(() => {
    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, []);

  const getPerformanceMetrics = useCallback(() => {
    return performanceMonitorRef.current.getMetrics();
  }, []);

  return {
    render,
    debouncedRender,
    canvasUtils: canvasUtilsRef.current,
    getPerformanceMetrics
  };
};

// Hook for batch state updates
export const useBatchUpdates = <T extends Record<string, any>>(
  initialState: T,
  batchDelay: number = 16
) => {
  const stateRef = useRef<T>(initialState);
  const batchManagerRef = useRef<BatchUpdateManager | null>(null);
  const performanceMonitorRef = useRef(new PerformanceMonitor());

  // Initialize batch manager
  useEffect(() => {
    batchManagerRef.current = new BatchUpdateManager(
      (updates: Map<string, any>) => {
        const endTiming = performanceMonitorRef.current.startTiming('batch-update');
        
        try {
          const newState = { ...stateRef.current };
          updates.forEach((value, key) => {
            (newState as any)[key] = value;
          });
          stateRef.current = newState;
        } finally {
          endTiming();
        }
      },
      batchDelay
    );

    return () => {
      batchManagerRef.current?.destroy();
    };
  }, [batchDelay]);

  const scheduleUpdate = useCallback((key: keyof T, value: T[keyof T]) => {
    batchManagerRef.current?.scheduleUpdate(key as string, value);
  }, []);

  const flushUpdates = useCallback(() => {
    batchManagerRef.current?.flush();
  }, []);

  const getCurrentState = useCallback(() => {
    return stateRef.current;
  }, []);

  const getPerformanceMetrics = useCallback(() => {
    return performanceMonitorRef.current.getMetrics();
  }, []);

  return {
    scheduleUpdate,
    flushUpdates,
    getCurrentState,
    getPerformanceMetrics
  };
};

// Hook for virtual list rendering (for large polygon lists in sidebar)
export const useVirtualList = <T>(
  items: T[],
  containerHeight: number,
  itemHeight: number,
  scrollTop: number = 0
) => {
  const virtualListManagerRef = useRef(new VirtualListManager(containerHeight, itemHeight));
  const performanceMonitorRef = useRef(new PerformanceMonitor());

  // Update manager when parameters change
  useEffect(() => {
    virtualListManagerRef.current.updateTotalItems(items.length);
    virtualListManagerRef.current.updateScroll(scrollTop);
  }, [items.length, scrollTop]);

  // Get visible items with performance monitoring
  const visibleItems = useMemo(() => {
    const endTiming = performanceMonitorRef.current.startTiming('virtual-list-calculation');
    
    try {
      const { start, end, offsetY } = virtualListManagerRef.current.getVisibleRange();
      const visibleItems = items.slice(start, end).map((item, index) => ({
        item,
        index: start + index,
        offsetY: offsetY + (index * itemHeight)
      }));
      
      return {
        items: visibleItems,
        totalHeight: virtualListManagerRef.current.getTotalHeight(),
        offsetY
      };
    } finally {
      endTiming();
    }
  }, [items, scrollTop, containerHeight, itemHeight]);

  const getPerformanceMetrics = useCallback(() => {
    return performanceMonitorRef.current.getMetrics();
  }, []);

  return {
    visibleItems: visibleItems.items,
    totalHeight: visibleItems.totalHeight,
    offsetY: visibleItems.offsetY,
    getPerformanceMetrics
  };
};

// Hook for performance monitoring and debugging
export const usePerformanceMonitoring = (enabled: boolean = false) => {
  const performanceMonitorRef = useRef(new PerformanceMonitor());
  const logIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (enabled) {
      // Log performance metrics every 5 seconds in development
      logIntervalRef.current = setInterval(() => {
        performanceMonitorRef.current.logMetrics();
      }, 5000);
    } else {
      if (logIntervalRef.current) {
        clearInterval(logIntervalRef.current);
        logIntervalRef.current = null;
      }
    }

    return () => {
      if (logIntervalRef.current) {
        clearInterval(logIntervalRef.current);
      }
    };
  }, [enabled]);

  const startTiming = useCallback((operation: string) => {
    return performanceMonitorRef.current.startTiming(operation);
  }, []);

  const getMetrics = useCallback(() => {
    return performanceMonitorRef.current.getMetrics();
  }, []);

  const logMetrics = useCallback(() => {
    performanceMonitorRef.current.logMetrics();
  }, []);

  return {
    startTiming,
    getMetrics,
    logMetrics
  };
};

// Combined hook that provides all performance optimizations
export const useFloorPlanEditorPerformance = (
  canvasRef: React.RefObject<HTMLCanvasElement>,
  polygons: any[],
  viewState: { zoom: number; panX: number; panY: number },
  canvasSize: { width: number; height: number },
  options: {
    enablePerformanceMonitoring?: boolean;
    enableCanvasDrawing?: boolean;
    enableVirtualList?: boolean;
    batchUpdateDelay?: number;
  } = {}
) => {
  const {
    enablePerformanceMonitoring = false,
    enableCanvasDrawing = true,
    enableVirtualList = true,
    batchUpdateDelay = 16
  } = options;

  const mouseEvents = useOptimizedMouseEvents(canvasRef, viewState);
  const polygonRendering = useOptimizedPolygonRendering(polygons, viewState, canvasSize);
  const canvasDrawing = useCanvasDrawing(canvasRef, enableCanvasDrawing);
  const performanceMonitoring = usePerformanceMonitoring(enablePerformanceMonitoring);

  // Combined performance metrics
  const getAllMetrics = useCallback(() => {
    return {
      mouseEvents: mouseEvents.getPerformanceMetrics(),
      polygonRendering: polygonRendering.getPerformanceMetrics(),
      canvasDrawing: canvasDrawing.getPerformanceMetrics(),
      overall: performanceMonitoring.getMetrics()
    };
  }, [mouseEvents, polygonRendering, canvasDrawing, performanceMonitoring]);

  return {
    mouseEvents,
    polygonRendering,
    canvasDrawing,
    performanceMonitoring,
    getAllMetrics
  };
};