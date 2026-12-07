/**
 * Floor Plan Integration Types
 * Extended types for polygon management, asset positioning, and RFID integration
 */

// Polygon Management Types
export interface FloorPlanPolygon {
  id: string;
  floor_plan: string;
  name?: string; // Legacy field for backward compatibility
  label: string; // Backend uses 'label' field
  polygon_type: 'ROOM' | 'ZONE' | 'AREA' | 'RESTRICTED' | 'EMERGENCY_EXIT' | 'STORAGE';
  polygon_data: Array<{x: number, y: number}> | {
    coordinates: Array<[number, number]>;
    properties?: {
      color?: string;
      fillColor?: string;
      strokeWidth?: number;
      opacity?: number;
    };
  }; // Support both backend format and legacy frontend format
  sub_location?: string;
  parent_polygon?: string;
  description?: string;
  metadata?: Record<string, any>;
  is_deleted: boolean;
  created_at: string;
  updated_at: string;
}

export interface FloorPlanAssetPosition {
  id: string;
  floor_plan: string;
  asset: string;
  asset_details?: {
    id: string;
    name: string;
    asset_tag: string;
    category?: string;
  };
  position_x: number;
  position_y: number;
  polygon?: string;
  polygon_details?: {
    id: string;
    name: string;
    polygon_type: string;
  };
  is_auto_positioned: boolean;
  positioning_confidence?: number;
  last_updated_by_rfid?: string;
  // True when asset.location differs from asset.last_scanned_location (RFID warehouse scans)
  is_mislocated?: boolean;
  last_scanned_at?: string | null;
  last_scanned_location_name?: string | null;
  created_at: string;
  updated_at: string;
  asset_name?: string; // Legacy field for backward compatibility
  asset_tag?: string; // Legacy field for backward compatibility
  category?: string; // Legacy field for backward compatibility
}

// RFID Integration Types
export interface AssetMislocationEvent {
  id: string;
  asset: string;
  asset_details?: {
    id: string;
    name: string;
    asset_tag: string;
    epc_id?: string;
  };
  expected_location: string;
  expected_location_details?: {
    id: string;
    name: string;
    location_type: string;
  };
  detected_location: string;
  detected_location_details?: {
    id: string;
    name: string;
    location_type: string;
  };
  rfid_reader?: string;
  rfid_reader_details?: {
    id: string;
    name: string;
    location: string;
  };
  detection_timestamp: string;
  severity_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  is_resolved: boolean;
  resolved_at?: string;
  resolved_by?: string;
  resolution_notes?: string;
  created_at: string;
}

export interface MislocationHighlightingRule {
  id: string;
  name: string;
  description?: string;
  severity_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  highlighting_config: {
    color: string;
    animation?: 'blink' | 'pulse' | 'shake';
    duration?: number;
    intensity?: number;
  };
  conditions: {
    asset_categories?: string[];
    location_types?: string[];
    time_threshold?: number;
  };
  is_deleted: boolean;
  created_at: string;
  updated_at: string;
}

export interface RFIDDetectionRule {
  id: string;
  name: string;
  description?: string;
  rule_type: 'MISLOCATION' | 'UNAUTHORIZED_MOVEMENT' | 'ZONE_VIOLATION';
  conditions: {
    asset_categories?: string[];
    location_types?: string[];
    time_window?: number;
    distance_threshold?: number;
  };
  actions: {
    create_alert: boolean;
    send_notification: boolean;
    auto_update_location: boolean;
    severity_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  };
  is_deleted: boolean;
  created_at: string;
  updated_at: string;
}

// Drawing and Editing Types
export interface DrawingTool {
  type: 'polygon' | 'rectangle' | 'circle' | 'point';
  mode: 'draw' | 'edit' | 'delete' | 'select';
  isActive: boolean;
}

export interface PolygonDrawingState {
  isDrawing: boolean;
  currentPoints: Array<[number, number]>;
  selectedPolygon?: string;
  editingPolygon?: string;
  hoveredPolygon?: string;
}

export interface AssetPositioningState {
  isPositioning: boolean;
  selectedAsset?: string;
  draggedAsset?: string;
  hoveredPosition?: [number, number];
  snapToPolygon: boolean;
  showAssetLabels: boolean;
}

// Filter and Search Types
export interface PolygonFilters {
  search?: string;
  polygon_type?: string;
  floor_plan?: string;
  is_deleted?: boolean;
  parent_polygon?: string;
  page?: number;
  limit?: number;
  ordering?: string;
}

export interface AssetPositionFilters {
  search?: string;
  floor_plan?: string;
  asset?: string;
  polygon?: string;
  is_auto_positioned?: boolean;
  page?: number;
  limit?: number;
  ordering?: string;
}

export interface MislocationEventFilters {
  search?: string;
  asset?: string;
  severity_level?: string;
  is_resolved?: boolean;
  date_from?: string;
  date_to?: string;
  expected_location?: string;
  detected_location?: string;
  page?: number;
  limit?: number;
  ordering?: string;
}

// API Response Types
export interface PolygonListResponse {
  results: FloorPlanPolygon[];
  count: number;
  next: string | null;
  previous: string | null;
}

export interface AssetPositionListResponse {
  results: FloorPlanAssetPosition[];
  count: number;
  next: string | null;
  previous: string | null;
}

export interface MislocationEventListResponse {
  results: AssetMislocationEvent[];
  count: number;
  next: string | null;
  previous: string | null;
}

// Analytics Types
export interface MislocationAnalytics {
  total_events: number;
  resolved_events: number;
  pending_events: number;
  by_severity: {
    low: number;
    medium: number;
    high: number;
    critical: number;
  };
  by_location: Array<{
    location_id: string;
    location_name: string;
    event_count: number;
  }>;
  by_asset_category: Array<{
    category: string;
    event_count: number;
  }>;
  trends: Array<{
    date: string;
    event_count: number;
    resolved_count: number;
  }>;
}

// Input Types for API calls
export interface PolygonCreateInput {
  floor_plan: string;
  sub_location: string; // Required field for backend
  polygon_data: Array<{x: number, y: number}>; // Backend expects array of {x, y} objects
  label?: string; // Optional label field (corresponds to backend model)
  color?: string; // Hex color code for polygon border
  stroke_width?: number; // Border width in pixels
  fill_opacity?: number; // Fill transparency (0.0 - 1.0)
}

export interface PolygonUpdateInput {
  name?: string;
  polygon_type?: string;
  polygon_data?: Array<{x: number, y: number}>; // Backend expects array of {x, y} objects
  sub_location?: string; // Backend expects sub_location field
  parent_polygon?: string;
  description?: string;
  metadata?: Record<string, any>;
  is_deleted?: boolean;
}

export interface AssetPositionCreateInput {
  floor_plan: string;
  asset: string;
  position_x: number;
  position_y: number;
  polygon?: string;
  is_auto_positioned?: boolean;
  positioning_confidence?: number;
}

export interface AssetPositionUpdateInput {
  position_x?: number;
  position_y?: number;
  polygon?: string;
  is_auto_positioned?: boolean;
  positioning_confidence?: number;
}

export interface MislocationResolutionInput {
  resolution_notes?: string;
  update_asset_location?: boolean;
  new_location?: string;
}

// UI State Types
export interface FloorPlanEditorState {
  mode: 'view' | 'draw' | 'edit' | 'position';
  selectedTool?: DrawingTool;
  polygonState: PolygonDrawingState;
  assetState: AssetPositioningState;
  showPolygons: boolean;
  showAssets: boolean;
  showMislocations: boolean;
  showGrid: boolean;
  snapToGrid: boolean;
  gridSize: number;
}

export interface FloorPlanViewerSettings {
  showPolygonLabels: boolean;
  showAssetLabels: boolean;
  showMislocationAlerts: boolean;
  polygonOpacity: number;
  assetIconSize: number;
  enableRealTimeUpdates: boolean;
  autoRefreshInterval: number;
}