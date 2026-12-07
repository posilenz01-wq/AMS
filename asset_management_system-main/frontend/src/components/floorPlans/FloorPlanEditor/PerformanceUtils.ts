/**
 * Performance optimization utilities for FloorPlanEditor
 * These utilities enhance performance while preserving all existing business logic
 */

// Throttle function for high-frequency events like mouse move
export const throttle = <T extends (...args: any[]) => any>(
  func: T,
  delay: number
): T => {
  let timeoutId: ReturnType<typeof setTimeout> | null = null;
  let lastExecTime = 0;
  
  return ((...args: any[]) => {
    const currentTime = Date.now();
    
    if (currentTime - lastExecTime > delay) {
      func(...args);
      lastExecTime = currentTime;
    } else {
      if (timeoutId) clearTimeout(timeoutId);
      timeoutId = setTimeout(() => {
        func(...args);
        lastExecTime = Date.now();
      }, delay - (currentTime - lastExecTime));
    }
  }) as T;
};

// Debounce function for operations that should only happen after user stops interacting
export const debounce = <T extends (...args: any[]) => any>(
  func: T,
  delay: number
): T => {
  let timeoutId: ReturnType<typeof setTimeout> | null = null;
  
  return ((...args: any[]) => {
    if (timeoutId) clearTimeout(timeoutId);
    timeoutId = setTimeout(() => func(...args), delay);
  }) as T;
};

// Optimized coordinate transformation class
export class CoordinateTransformer {
  private zoom: number = 1;
  private panX: number = 0;
  private panY: number = 0;
  
  updateTransform(zoom: number, panX: number, panY: number) {
    this.zoom = zoom;
    this.panX = panX;
    this.panY = panY;
  }
  
  screenToWorld(screenX: number, screenY: number): [number, number] {
    return [
      (screenX - this.panX) / this.zoom,
      (screenY - this.panY) / this.zoom
    ];
  }
  
  worldToScreen(worldX: number, worldY: number): [number, number] {
    return [
      worldX * this.zoom + this.panX,
      worldY * this.zoom + this.panY
    ];
  }
}

// Performance monitoring utilities
export class PerformanceMonitor {
  private metrics: Map<string, number[]> = new Map();
  
  startTiming(operation: string): () => void {
    const startTime = performance.now();
    
    return () => {
      const endTime = performance.now();
      const duration = endTime - startTime;
      
      if (!this.metrics.has(operation)) {
        this.metrics.set(operation, []);
      }
      
      const operationMetrics = this.metrics.get(operation)!;
      operationMetrics.push(duration);
      
      // Keep only last 100 measurements
      if (operationMetrics.length > 100) {
        operationMetrics.shift();
      }
    };
  }
  
  getAverageTime(operation: string): number {
    const operationMetrics = this.metrics.get(operation);
    if (!operationMetrics || operationMetrics.length === 0) return 0;
    
    const sum = operationMetrics.reduce((acc, time) => acc + time, 0);
    return sum / operationMetrics.length;
  }
  
  getMetrics(): Record<string, { average: number; count: number; latest: number }> {
    const result: Record<string, { average: number; count: number; latest: number }> = {};
    
    this.metrics.forEach((times, operation) => {
      if (times.length > 0) {
        const sum = times.reduce((acc, time) => acc + time, 0);
        result[operation] = {
          average: sum / times.length,
          count: times.length,
          latest: times[times.length - 1]
        };
      }
    });
    
    return result;
  }
  
  logMetrics() {
    const metrics = this.getMetrics();
    console.group('FloorPlanEditor Performance Metrics');
    Object.entries(metrics).forEach(([operation, data]) => {
      console.log(`${operation}: avg ${data.average.toFixed(2)}ms, latest ${data.latest.toFixed(2)}ms (${data.count} samples)`);
    });
    console.groupEnd();
  }
}

// Optimized polygon rendering utilities
export class PolygonRenderOptimizer {
  private static readonly VIEWPORT_PADDING = 100; // pixels
  
  // Check if polygon is visible in current viewport
  static isPolygonVisible(
    coordinates: Array<[number, number]>,
    viewState: { zoom: number; panX: number; panY: number },
    canvasSize: { width: number; height: number }
  ): boolean {
    if (coordinates.length === 0) return false;
    
    // Calculate polygon bounds
    const minX = Math.min(...coordinates.map(([x]) => x));
    const maxX = Math.max(...coordinates.map(([x]) => x));
    const minY = Math.min(...coordinates.map(([, y]) => y));
    const maxY = Math.max(...coordinates.map(([, y]) => y));
    
    // Transform to screen coordinates
    const screenMinX = minX * viewState.zoom + viewState.panX;
    const screenMaxX = maxX * viewState.zoom + viewState.panX;
    const screenMinY = minY * viewState.zoom + viewState.panY;
    const screenMaxY = maxY * viewState.zoom + viewState.panY;
    
    // Check if polygon bounds intersect with viewport (with padding)
    return !(
      screenMaxX < -this.VIEWPORT_PADDING ||
      screenMinX > canvasSize.width + this.VIEWPORT_PADDING ||
      screenMaxY < -this.VIEWPORT_PADDING ||
      screenMinY > canvasSize.height + this.VIEWPORT_PADDING
    );
  }
  
  // Simplify polygon based on zoom level (fewer points when zoomed out)
  static simplifyPolygon(
    coordinates: Array<[number, number]>,
    zoom: number,
    tolerance: number = 2
  ): Array<[number, number]> {
    if (coordinates.length <= 3 || zoom > 1) {
      return coordinates; // Don't simplify when zoomed in or for simple polygons
    }
    
    // Use Douglas-Peucker algorithm for polygon simplification
    return this.douglasPeucker(coordinates, tolerance / zoom);
  }
  
  private static douglasPeucker(
    points: Array<[number, number]>,
    tolerance: number
  ): Array<[number, number]> {
    if (points.length <= 2) return points;
    
    let maxDistance = 0;
    let maxIndex = 0;
    const start = points[0];
    const end = points[points.length - 1];
    
    for (let i = 1; i < points.length - 1; i++) {
      const distance = this.perpendicularDistance(points[i], start, end);
      if (distance > maxDistance) {
        maxDistance = distance;
        maxIndex = i;
      }
    }
    
    if (maxDistance > tolerance) {
      const left = this.douglasPeucker(points.slice(0, maxIndex + 1), tolerance);
      const right = this.douglasPeucker(points.slice(maxIndex), tolerance);
      return [...left.slice(0, -1), ...right];
    } else {
      return [start, end];
    }
  }
  
  private static perpendicularDistance(
    point: [number, number],
    lineStart: [number, number],
    lineEnd: [number, number]
  ): number {
    const [x0, y0] = point;
    const [x1, y1] = lineStart;
    const [x2, y2] = lineEnd;
    
    const A = x2 - x1;
    const B = y2 - y1;
    const C = x1 - x0;
    const D = y1 - y0;
    
    const dot = A * C + B * D;
    const lenSq = A * A + B * B;
    
    if (lenSq === 0) return Math.sqrt(C * C + D * D);
    
    const param = dot / lenSq;
    
    let xx, yy;
    if (param < 0) {
      xx = x1;
      yy = y1;
    } else if (param > 1) {
      xx = x2;
      yy = y2;
    } else {
      xx = x1 + param * A;
      yy = y1 + param * B;
    }
    
    const dx = x0 - xx;
    const dy = y0 - yy;
    return Math.sqrt(dx * dx + dy * dy);
  }
}

// Batch update manager for state changes
export class BatchUpdateManager {
  private pendingUpdates: Map<string, any> = new Map();
  private updateCallback: (updates: Map<string, any>) => void;
  private timeoutId: NodeJS.Timeout | null = null;
  private batchDelay: number;
  
  constructor(updateCallback: (updates: Map<string, any>) => void, batchDelay: number = 16) {
    this.updateCallback = updateCallback;
    this.batchDelay = batchDelay;
  }
  
  scheduleUpdate(key: string, value: any) {
    this.pendingUpdates.set(key, value);
    
    if (this.timeoutId) {
      clearTimeout(this.timeoutId);
    }
    
    this.timeoutId = setTimeout(() => {
      if (this.pendingUpdates.size > 0) {
        this.updateCallback(new Map(this.pendingUpdates));
        this.pendingUpdates.clear();
      }
      this.timeoutId = null;
    }, this.batchDelay);
  }
  
  flush() {
    if (this.timeoutId) {
      clearTimeout(this.timeoutId);
      this.timeoutId = null;
    }
    
    if (this.pendingUpdates.size > 0) {
      this.updateCallback(new Map(this.pendingUpdates));
      this.pendingUpdates.clear();
    }
  }
  
  destroy() {
    if (this.timeoutId) {
      clearTimeout(this.timeoutId);
    }
    this.pendingUpdates.clear();
  }
}

// Memory-efficient event handler manager
export class EventHandlerManager {
  private handlers: Map<string, Set<(...args: any[]) => void>> = new Map();
  
  addEventListener(element: Element, event: string, handler: (...args: any[]) => void, options?: AddEventListenerOptions) {
    const key = `${event}-${element.tagName}-${element.id || 'anonymous'}`;
    
    if (!this.handlers.has(key)) {
      this.handlers.set(key, new Set());
    }
    
    this.handlers.get(key)!.add(handler);
    element.addEventListener(event, handler, options);
  }
  
  removeEventListener(element: Element, event: string, handler: (...args: any[]) => void) {
    const key = `${event}-${element.tagName}-${element.id || 'anonymous'}`;
    const handlerSet = this.handlers.get(key);
    
    if (handlerSet) {
      handlerSet.delete(handler);
      if (handlerSet.size === 0) {
        this.handlers.delete(key);
      }
    }
    
    element.removeEventListener(event, handler);
  }
  
  removeAllEventListeners() {
    this.handlers.clear();
  }
  
  getActiveHandlerCount(): number {
    let count = 0;
    this.handlers.forEach(handlerSet => {
      count += handlerSet.size;
    });
    return count;
  }
}

// Canvas-based drawing utilities for better performance
export class CanvasDrawingUtils {
  private canvas: HTMLCanvasElement;
  private ctx: CanvasRenderingContext2D;
  private devicePixelRatio: number;
  
  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d')!;
    this.devicePixelRatio = window.devicePixelRatio || 1;
    this.setupHighDPI();
  }
  
  private setupHighDPI() {
    const rect = this.canvas.getBoundingClientRect();
    this.canvas.width = rect.width * this.devicePixelRatio;
    this.canvas.height = rect.height * this.devicePixelRatio;
    this.ctx.scale(this.devicePixelRatio, this.devicePixelRatio);
    this.canvas.style.width = rect.width + 'px';
    this.canvas.style.height = rect.height + 'px';
  }
  
  clear() {
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
  }
  
  drawPolygon(
    coordinates: Array<[number, number]>,
    style: {
      fillColor: string;
      strokeColor: string;
      strokeWidth: number;
      fillOpacity: number;
      isSelected?: boolean;
    }
  ) {
    if (coordinates.length < 3) return;
    
    this.ctx.save();
    
    // Draw fill
    this.ctx.beginPath();
    this.ctx.moveTo(coordinates[0][0], coordinates[0][1]);
    for (let i = 1; i < coordinates.length; i++) {
      this.ctx.lineTo(coordinates[i][0], coordinates[i][1]);
    }
    this.ctx.closePath();
    
    // Set fill style with opacity
    const fillColor = this.hexToRgba(style.fillColor, style.fillOpacity);
    this.ctx.fillStyle = fillColor;
    this.ctx.fill();
    
    // Draw stroke
    this.ctx.strokeStyle = style.strokeColor;
    this.ctx.lineWidth = style.strokeWidth * (style.isSelected ? 1.5 : 1);
    if (style.isSelected) {
      this.ctx.setLineDash([5, 5]);
    } else {
      this.ctx.setLineDash([]);
    }
    this.ctx.stroke();
    
    this.ctx.restore();
  }
  
  drawCurrentDrawing(coordinates: Array<[number, number]>) {
    if (coordinates.length < 2) return;
    
    this.ctx.save();
    
    // Draw lines between points
    this.ctx.beginPath();
    this.ctx.moveTo(coordinates[0][0], coordinates[0][1]);
    for (let i = 1; i < coordinates.length; i++) {
      this.ctx.lineTo(coordinates[i][0], coordinates[i][1]);
    }
    
    this.ctx.strokeStyle = '#2196F3';
    this.ctx.lineWidth = 2;
    this.ctx.setLineDash([5, 5]);
    this.ctx.stroke();
    
    // Draw points
    coordinates.forEach(([x, y]) => {
      this.ctx.beginPath();
      this.ctx.arc(x, y, 4, 0, 2 * Math.PI);
      this.ctx.fillStyle = '#2196F3';
      this.ctx.fill();
      this.ctx.strokeStyle = '#FFF';
      this.ctx.lineWidth = 2;
      this.ctx.setLineDash([]);
      this.ctx.stroke();
    });
    
    this.ctx.restore();
  }
  
  private hexToRgba(hex: string, alpha: number): string {
    const r = parseInt(hex.slice(1, 3), 16);
    const g = parseInt(hex.slice(3, 5), 16);
    const b = parseInt(hex.slice(5, 7), 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }
}

// Virtual scrolling for large polygon lists
export class VirtualListManager {
  private containerHeight: number;
  private itemHeight: number;
  private scrollTop: number = 0;
  private totalItems: number = 0;
  
  constructor(containerHeight: number, itemHeight: number) {
    this.containerHeight = containerHeight;
    this.itemHeight = itemHeight;
  }
  
  updateScroll(scrollTop: number) {
    this.scrollTop = scrollTop;
  }
  
  updateTotalItems(count: number) {
    this.totalItems = count;
  }
  
  getVisibleRange(): { start: number; end: number; offsetY: number } {
    const start = Math.floor(this.scrollTop / this.itemHeight);
    const visibleCount = Math.ceil(this.containerHeight / this.itemHeight);
    const end = Math.min(start + visibleCount + 1, this.totalItems); // +1 for buffer
    const offsetY = start * this.itemHeight;
    
    return { start: Math.max(0, start), end, offsetY };
  }
  
  getTotalHeight(): number {
    return this.totalItems * this.itemHeight;
  }
}