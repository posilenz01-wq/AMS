/**
 * Floor Plan Integration Service
 * API service for polygon management, asset positioning, and RFID integration
 */

import api from './api';
import { ApiEndpoints } from './ApiUrls';
import {
  FloorPlanPolygon,
  FloorPlanAssetPosition,
  AssetMislocationEvent,
  MislocationHighlightingRule,
  RFIDDetectionRule,
  PolygonListResponse,
  AssetPositionListResponse,
  MislocationEventListResponse,
  PolygonFilters,
  AssetPositionFilters,
  MislocationEventFilters,
  PolygonCreateInput,
  PolygonUpdateInput,
  AssetPositionCreateInput,
  AssetPositionUpdateInput,
  MislocationResolutionInput,
  MislocationAnalytics,
} from '../types/floorPlanIntegration.types';

const floorPlanIntegrationService = {
  // Polygon Management
  /**
   * Get polygons for a floor plan
   */
  getPolygons: async (floorPlanId: string, filters?: PolygonFilters): Promise<PolygonListResponse> => {
    const queryParams = new URLSearchParams();
    
    if (filters?.search) queryParams.append('search', filters.search);
    if (filters?.polygon_type) queryParams.append('polygon_type', filters.polygon_type);
    if (filters?.is_active !== undefined) queryParams.append('is_active', filters.is_active.toString());
    if (filters?.parent_polygon) queryParams.append('parent_polygon', filters.parent_polygon);
    if (filters?.page) queryParams.append('page', filters.page.toString());
    if (filters?.limit) queryParams.append('limit', filters.limit.toString());
    if (filters?.ordering) queryParams.append('ordering', filters.ordering);
    
    const url = `${ApiEndpoints.floorPlans.base}/${floorPlanId}/polygons/${queryParams.toString() ? `?${queryParams.toString()}` : ''}`;
    const response = await api.get(url);
    return response.data;
  },

  /**
   * Get a specific polygon
   */
  getPolygon: async (floorPlanId: string, polygonId: string): Promise<FloorPlanPolygon> => {
    const response = await api.get(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/polygons/${polygonId}/`);
    return response.data;
  },

  /**
   * Create a new polygon
   */
  createPolygon: async (floorPlanId: string, polygon: PolygonCreateInput): Promise<FloorPlanPolygon> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/polygons/`, polygon);
    return response.data;
  },

  /**
   * Update an existing polygon
   */
  updatePolygon: async (floorPlanId: string, polygonId: string, polygon: PolygonUpdateInput): Promise<FloorPlanPolygon> => {
    const response = await api.patch(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/polygons/${polygonId}/`, polygon);
    return response.data;
  },

  /**
   * Delete a polygon
   */
  deletePolygon: async (floorPlanId: string, polygonId: string): Promise<void> => {
    await api.delete(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/polygons/${polygonId}/`);
  },

  /**
   * Validate polygon coordinates
   */
  validatePolygon: async (floorPlanId: string, coordinates: Array<[number, number]>): Promise<{ valid: boolean; errors?: string[] }> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/polygons/validate/`, {
      coordinates
    });
    return response.data;
  },

  // Asset Positioning
  /**
   * Get asset positions for a floor plan
   */
  getAssetPositions: async (floorPlanId: string, filters?: AssetPositionFilters): Promise<AssetPositionListResponse> => {
    const queryParams = new URLSearchParams();
    
    if (filters?.search) queryParams.append('search', filters.search);
    if (filters?.asset) queryParams.append('asset', filters.asset);
    if (filters?.polygon) queryParams.append('polygon', filters.polygon);
    if (filters?.is_auto_positioned !== undefined) queryParams.append('is_auto_positioned', filters.is_auto_positioned.toString());
    if (filters?.page) queryParams.append('page', filters.page.toString());
    if (filters?.limit) queryParams.append('limit', filters.limit.toString());
    if (filters?.ordering) queryParams.append('ordering', filters.ordering);
    
    const url = `${ApiEndpoints.floorPlans.base}/${floorPlanId}/asset-positions/${queryParams.toString() ? `?${queryParams.toString()}` : ''}`;
    const response = await api.get(url);
    return response.data;
  },

  /**
   * Get a specific asset position
   */
  getAssetPosition: async (floorPlanId: string, positionId: string): Promise<FloorPlanAssetPosition> => {
    const response = await api.get(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/asset-positions/${positionId}/`);
    return response.data;
  },

  /**
   * Create a new asset position
   */
  createAssetPosition: async (floorPlanId: string, position: AssetPositionCreateInput): Promise<FloorPlanAssetPosition> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/asset-positions/`, position);
    return response.data;
  },

  /**
   * Update an existing asset position
   */
  updateAssetPosition: async (floorPlanId: string, positionId: string, position: AssetPositionUpdateInput): Promise<FloorPlanAssetPosition> => {
    const response = await api.patch(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/asset-positions/${positionId}/`, position);
    return response.data;
  },

  /**
   * Delete an asset position
   */
  deleteAssetPosition: async (floorPlanId: string, positionId: string): Promise<void> => {
    await api.delete(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/asset-positions/${positionId}/`);
  },

  /**
   * Auto-position assets within polygons
   */
  autoPositionAssets: async (floorPlanId: string, assetIds?: string[]): Promise<{ positioned: number; failed: number; results: FloorPlanAssetPosition[] }> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/asset-positions/auto-position/`, {
      asset_ids: assetIds
    });
    return response.data;
  },

  /**
   * Bulk update asset positions
   */
  bulkUpdateAssetPositions: async (floorPlanId: string, positions: Array<{ id: string; position_x: number; position_y: number; polygon?: string }>): Promise<{ updated: number; failed: number }> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.base}/${floorPlanId}/asset-positions/bulk-update/`, {
      positions
    });
    return response.data;
  },

  // RFID Integration & Mislocation Detection
  /**
   * Get mislocation events
   */
  getMislocationEvents: async (filters?: MislocationEventFilters): Promise<MislocationEventListResponse> => {
    const queryParams = new URLSearchParams();
    
    if (filters?.search) queryParams.append('search', filters.search);
    if (filters?.asset) queryParams.append('asset', filters.asset);
    if (filters?.severity_level) queryParams.append('severity_level', filters.severity_level);
    if (filters?.is_resolved !== undefined) queryParams.append('is_resolved', filters.is_resolved.toString());
    if (filters?.date_from) queryParams.append('date_from', filters.date_from);
    if (filters?.date_to) queryParams.append('date_to', filters.date_to);
    if (filters?.expected_location) queryParams.append('expected_location', filters.expected_location);
    if (filters?.detected_location) queryParams.append('detected_location', filters.detected_location);
    if (filters?.page) queryParams.append('page', filters.page.toString());
    if (filters?.limit) queryParams.append('limit', filters.limit.toString());
    if (filters?.ordering) queryParams.append('ordering', filters.ordering);
    
    const url = `${ApiEndpoints.floorPlans.base}/rfid/mislocation-events/${queryParams.toString() ? `?${queryParams.toString()}` : ''}`;
    const response = await api.get(url);
    return response.data;
  },

  /**
   * Get a specific mislocation event
   */
  getMislocationEvent: async (eventId: string): Promise<AssetMislocationEvent> => {
    const response = await api.get(`${ApiEndpoints.floorPlans.base}/rfid/mislocation-events/${eventId}/`);
    return response.data;
  },

  /**
   * Resolve a mislocation event
   */
  resolveMislocationEvent: async (eventId: string, resolution: MislocationResolutionInput): Promise<AssetMislocationEvent> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.base}/rfid/mislocation-events/${eventId}/resolve/`, resolution);
    return response.data;
  },

  /**
   * Bulk resolve mislocation events
   */
  bulkResolveMislocationEvents: async (eventIds: string[], resolution: MislocationResolutionInput): Promise<{ resolved: number; failed: number }> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.base}/rfid/mislocation-events/bulk-resolve/`, {
      event_ids: eventIds,
      ...resolution
    });
    return response.data;
  },

  /**
   * Get mislocation analytics
   */
  getMislocationAnalytics: async (dateFrom?: string, dateTo?: string): Promise<MislocationAnalytics> => {
    const queryParams = new URLSearchParams();
    if (dateFrom) queryParams.append('date_from', dateFrom);
    if (dateTo) queryParams.append('date_to', dateTo);
    
    const url = `${ApiEndpoints.floorPlans.base}/rfid/mislocation-events/analytics/${queryParams.toString() ? `?${queryParams.toString()}` : ''}`;
    const response = await api.get(url);
    return response.data;
  },

  // Highlighting Rules
  /**
   * Get highlighting rules
   */
  getHighlightingRules: async (): Promise<MislocationHighlightingRule[]> => {
    const response = await api.get(`${ApiEndpoints.floorPlans.base}/rfid/highlighting-rules/`);
    return response.data.results || response.data;
  },

  /**
   * Create a highlighting rule
   */
  createHighlightingRule: async (rule: Omit<MislocationHighlightingRule, 'id' | 'created_at' | 'updated_at'>): Promise<MislocationHighlightingRule> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.base}/rfid/highlighting-rules/`, rule);
    return response.data;
  },

  /**
   * Update a highlighting rule
   */
  updateHighlightingRule: async (ruleId: string, rule: Partial<MislocationHighlightingRule>): Promise<MislocationHighlightingRule> => {
    const response = await api.patch(`${ApiEndpoints.floorPlans.base}/rfid/highlighting-rules/${ruleId}/`, rule);
    return response.data;
  },

  /**
   * Delete a highlighting rule
   */
  deleteHighlightingRule: async (ruleId: string): Promise<void> => {
    await api.delete(`${ApiEndpoints.floorPlans.base}/rfid/highlighting-rules/${ruleId}/`);
  },

  // RFID Detection Rules
  /**
   * Get RFID detection rules
   */
  getRFIDDetectionRules: async (): Promise<RFIDDetectionRule[]> => {
    const response = await api.get(`${ApiEndpoints.floorPlans.base}/rfid/rfid-detection-rules/`);
    return response.data.results || response.data;
  },

  /**
   * Create an RFID detection rule
   */
  createRFIDDetectionRule: async (rule: Omit<RFIDDetectionRule, 'id' | 'created_at' | 'updated_at'>): Promise<RFIDDetectionRule> => {
    const response = await api.post(`${ApiEndpoints.floorPlans.base}/rfid/rfid-detection-rules/`, rule);
    return response.data;
  },

  /**
   * Update an RFID detection rule
   */
  updateRFIDDetectionRule: async (ruleId: string, rule: Partial<RFIDDetectionRule>): Promise<RFIDDetectionRule> => {
    const response = await api.patch(`${ApiEndpoints.floorPlans.base}/rfid/rfid-detection-rules/${ruleId}/`, rule);
    return response.data;
  },

  /**
   * Delete an RFID detection rule
   */
  deleteRFIDDetectionRule: async (ruleId: string): Promise<void> => {
    await api.delete(`${ApiEndpoints.floorPlans.base}/rfid/rfid-detection-rules/${ruleId}/`);
  },

  // Utility Functions
  /**
   * Check if a point is inside a polygon
   */
  isPointInPolygon: (point: [number, number], polygon: Array<[number, number]>): boolean => {
    const [x, y] = point;
    let inside = false;
    
    for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
      const [xi, yi] = polygon[i];
      const [xj, yj] = polygon[j];
      
      if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) {
        inside = !inside;
      }
    }
    
    return inside;
  },

  /**
   * Calculate polygon area
   */
  calculatePolygonArea: (coordinates: Array<[number, number]>): number => {
    let area = 0;
    const n = coordinates.length;
    
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n;
      area += coordinates[i][0] * coordinates[j][1];
      area -= coordinates[j][0] * coordinates[i][1];
    }
    
    return Math.abs(area) / 2;
  },

  /**
   * Calculate distance between two points
   */
  calculateDistance: (point1: [number, number], point2: [number, number]): number => {
    const [x1, y1] = point1;
    const [x2, y2] = point2;
    return Math.sqrt(Math.pow(x2 - x1, 2) + Math.pow(y2 - y1, 2));
  },

  /**
   * Find nearest polygon to a point
   */
  findNearestPolygon: (point: [number, number], polygons: FloorPlanPolygon[]): FloorPlanPolygon | null => {
    let nearestPolygon: FloorPlanPolygon | null = null;
    let minDistance = Infinity;
    
    for (const polygon of polygons) {
      // Handle both old and new polygon data structures
      const coordinates = Array.isArray(polygon.polygon_data)
        ? polygon.polygon_data.map((point: {x: number, y: number}) => [point.x, point.y] as [number, number])
        : polygon.polygon_data.coordinates;
      
      // Check if point is inside polygon first
      if (floorPlanIntegrationService.isPointInPolygon(point, coordinates)) {
        return polygon;
      }
      
      // Calculate distance to polygon centroid
      const centroid = floorPlanIntegrationService.calculatePolygonCentroid(coordinates);
      const distance = floorPlanIntegrationService.calculateDistance(point, centroid);
      
      if (distance < minDistance) {
        minDistance = distance;
        nearestPolygon = polygon;
      }
    }
    
    return nearestPolygon;
  },

  /**
   * Calculate polygon centroid
   */
  calculatePolygonCentroid: (coordinates: Array<[number, number]>): [number, number] => {
    let cx = 0;
    let cy = 0;
    let area = 0;
    const n = coordinates.length;
    
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n;
      const cross = coordinates[i][0] * coordinates[j][1] - coordinates[j][0] * coordinates[i][1];
      area += cross;
      cx += (coordinates[i][0] + coordinates[j][0]) * cross;
      cy += (coordinates[i][1] + coordinates[j][1]) * cross;
    }
    
    area *= 0.5;
    cx /= (6 * area);
    cy /= (6 * area);
    
    return [cx, cy];
  },
};

export default floorPlanIntegrationService;