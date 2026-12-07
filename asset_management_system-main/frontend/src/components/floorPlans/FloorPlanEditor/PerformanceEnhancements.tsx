/**
 * Performance enhancements that can be integrated into the existing FloorPlanEditor
 * This approach preserves all business logic while adding performance optimizations
 */

import React, { useCallback, useMemo, useRef, useEffect } from 'react';
import { throttle, debounce } from './PerformanceUtils';

// Enhanced mouse event handlers with throttling
export const useEnhancedMouseEvents = (
  originalHandlers: {
    onMouseMove?: (event: React.MouseEvent<HTMLCanvasElement>) => void;
    onMouseDown?: (event: React.MouseEvent<HTMLCanvasElement>) => void;
    onMouseUp?: (event: React.MouseEvent<HTMLCanvasElement>) => void;
  }
) => {
  // Throttle mouse move for better performance (60fps)
  const throttledMouseMove = useMemo(
    () => originalHandlers.onMouseMove ? throttle(originalHandlers.onMouseMove, 16) : undefined,
    [originalHandlers.onMouseMove]
  );

  // Debounce mouse up to prevent rapid firing
  const debouncedMouseUp = useMemo(
    () => originalHandlers.onMouseUp ? debounce(originalHandlers.onMouseUp, 10) : undefined,
    [originalHandlers.onMouseUp]
  );

  return {
    onMouseMove: throttledMouseMove,
    onMouseDown: originalHandlers.onMouseDown,
    onMouseUp: debouncedMouseUp,
  };
};

// Optimized polygon visibility check
export const useVisiblePolygons = (
  polygons: any[],
  viewState: { zoom: number; panX: number; panY: number },
  containerSize: { width: number; height: number }
) => {
  return useMemo(() => {
    if (!containerSize.width || !containerSize.height) return polygons;

    // Simple viewport culling - only render polygons that might be visible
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

// Optimized rendering with requestAnimationFrame
export const useOptimizedRendering = (shouldRender: boolean = true) => {
  const animationFrameRef = useRef<number | null>(null);

  const scheduleRender = useCallback((renderCallback: () => void) => {
    if (!shouldRender) return;

    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }

    animationFrameRef.current = requestAnimationFrame(() => {
      renderCallback();
      animationFrameRef.current = null;
    });
  }, [shouldRender]);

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

// Performance monitoring hook
export const usePerformanceMonitoring = (enabled: boolean = false) => {
  const metricsRef = useRef<Map<string, number[]>>(new Map());

  const measurePerformance = useCallback((operation: string, fn: () => void) => {
    if (!enabled) {
      fn();
      return;
    }

    const startTime = performance.now();
    fn();
    const endTime = performance.now();
    const duration = endTime - startTime;

    if (!metricsRef.current.has(operation)) {
      metricsRef.current.set(operation, []);
    }

    const operationMetrics = metricsRef.current.get(operation)!;
    operationMetrics.push(duration);

    // Keep only last 100 measurements
    if (operationMetrics.length > 100) {
      operationMetrics.shift();
    }
  }, [enabled]);

  const getAverageTime = useCallback((operation: string): number => {
    const operationMetrics = metricsRef.current.get(operation);
    if (!operationMetrics || operationMetrics.length === 0) return 0;

    const sum = operationMetrics.reduce((acc, time) => acc + time, 0);
    return sum / operationMetrics.length;
  }, []);

  const logMetrics = useCallback(() => {
    if (!enabled) return;

    console.group('FloorPlanEditor Performance Metrics');
    metricsRef.current.forEach((times, operation) => {
      if (times.length > 0) {
        const sum = times.reduce((acc, time) => acc + time, 0);
        const average = sum / times.length;
        const latest = times[times.length - 1];
        console.log(`${operation}: avg ${average.toFixed(2)}ms, latest ${latest.toFixed(2)}ms (${times.length} samples)`);
      }
    });
    console.groupEnd();
  }, [enabled]);

  return { measurePerformance, getAverageTime, logMetrics };
};

// Memory-efficient state updates
export const useOptimizedStateUpdates = <T>(
  initialState: T,
  updateDelay: number = 16
) => {
  const stateRef = useRef<T>(initialState);
  const pendingUpdatesRef = useRef<Partial<T>>({});
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [, forceUpdate] = React.useReducer(x => x + 1, 0);

  const scheduleUpdate = useCallback((updates: Partial<T>) => {
    // Merge with pending updates
    pendingUpdatesRef.current = { ...pendingUpdatesRef.current, ...updates };

    // Clear existing timeout
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    // Schedule batched update
    timeoutRef.current = setTimeout(() => {
      stateRef.current = { ...stateRef.current, ...pendingUpdatesRef.current };
      pendingUpdatesRef.current = {};
      timeoutRef.current = null;
      forceUpdate();
    }, updateDelay);
  }, [updateDelay]);

  const flushUpdates = useCallback(() => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }

    if (Object.keys(pendingUpdatesRef.current).length > 0) {
      stateRef.current = { ...stateRef.current, ...pendingUpdatesRef.current };
      pendingUpdatesRef.current = {};
      forceUpdate();
    }
  }, []);

  const getCurrentState = useCallback(() => stateRef.current, []);

  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  return {
    state: stateRef.current,
    scheduleUpdate,
    flushUpdates,
    getCurrentState
  };
};

// Simplified virtual list for large datasets
export const useSimpleVirtualList = <T>(
  items: T[],
  containerHeight: number,
  itemHeight: number,
  scrollTop: number = 0
) => {
  return useMemo(() => {
    const startIndex = Math.floor(scrollTop / itemHeight);
    const endIndex = Math.min(
      startIndex + Math.ceil(containerHeight / itemHeight) + 1,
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
      startIndex,
      endIndex
    };
  }, [items, containerHeight, itemHeight, scrollTop]);
};

// Enhanced coordinate transformation with caching
export const useCoordinateTransformation = (
  viewState: { zoom: number; panX: number; panY: number }
) => {
  const transformCache = useRef<Map<string, [number, number]>>(new Map());

  // Clear cache when view state changes significantly
  useEffect(() => {
    transformCache.current.clear();
  }, [Math.round(viewState.zoom * 10), Math.round(viewState.panX / 10), Math.round(viewState.panY / 10)]);

  const screenToWorld = useCallback((screenX: number, screenY: number): [number, number] => {
    const cacheKey = `${screenX},${screenY}`;
    
    if (transformCache.current.has(cacheKey)) {
      return transformCache.current.get(cacheKey)!;
    }

    const worldCoords: [number, number] = [
      (screenX - viewState.panX) / viewState.zoom,
      (screenY - viewState.panY) / viewState.zoom
    ];

    // Cache the result
    transformCache.current.set(cacheKey, worldCoords);

    // Limit cache size
    if (transformCache.current.size > 1000) {
      const firstKey = transformCache.current.keys().next().value;
      transformCache.current.delete(firstKey);
    }

    return worldCoords;
  }, [viewState]);

  const worldToScreen = useCallback((worldX: number, worldY: number): [number, number] => {
    return [
      worldX * viewState.zoom + viewState.panX,
      worldY * viewState.zoom + viewState.panY
    ];
  }, [viewState]);

  return { screenToWorld, worldToScreen };
};

// Performance-optimized polygon rendering
export const useOptimizedPolygonRendering = (
  polygons: any[],
  viewState: { zoom: number; panX: number; panY: number },
  containerSize: { width: number; height: number },
  selectedPolygonId?: string
) => {
  const visiblePolygons = useVisiblePolygons(polygons, viewState, containerSize);

  // Memoize polygon rendering data
  const renderData = useMemo(() => {
    return visiblePolygons.map(polygon => {
      const coordinates = Array.isArray(polygon.polygon_data)
        ? polygon.polygon_data.map((point: {x: number, y: number}) => [point.x, point.y] as [number, number])
        : polygon.polygon_data?.coordinates || [];

      // Simplify polygon when zoomed out
      const simplifiedCoordinates = viewState.zoom < 0.5 && coordinates.length > 10
        ? coordinates.filter((_, index) => index % 2 === 0) // Simple decimation
        : coordinates;

      return {
        ...polygon,
        coordinates: simplifiedCoordinates,
        isSelected: polygon.id === selectedPolygonId,
        isVisible: coordinates.length >= 3
      };
    });
  }, [visiblePolygons, viewState.zoom, selectedPolygonId]);

  return renderData;
};