/**
 * Floor Plan Types
 * TypeScript interfaces for floor plan management
 */

export interface FloorPlan {
  id: string;
  name: string;
  description: string;
  width: number;
  height: number;
  metadata?: any;
  location: string;
  location_detail?: {
    id: string;
    name: string;
    location_type?: string;
    location_hierarchy?: string;
  };
  created_at: string;
  updated_at: string;
  created_by: string;
  created_by_detail?: {
    id: string;
    name: string;
    username?: string;
    email?: string;
  };
  updated_by: string;
  updated_by_detail?: {
    id: string;
    name: string;
    username?: string;
    email?: string;
  };
  original_document: string;
  original_document_detail?: Document;
  preview_document: string;
  preview_document_detail?: Document;
  // Legacy fields for backward compatibility
  document?: Document;
  file_name?: string;
  location_name?: string;
  preview_url?: string;
  is_deleted?: boolean;
  created_by_name?: string;
  updated_by_name?: string;
}

export interface Document {
  id: string;
  mime_type: string;
  filename?: string;
  file_size?: number;
}


export interface FloorPlanTile {
  id: string;
  floor_plan: string;
  zoom_level: number;
  tile_x: number;
  tile_y: number;
  tile_path: string;
  created_at: string;
}

export interface FloorPlanUploadInput {
  name: string;
  description?: string;
  location: string;
  file: File;
}

export interface FloorPlanUpdateInput {
  name?: string;
  description?: string;
  location?: string;
  is_deleted?: boolean;
}

export interface FloorPlanListResponse {
  results: FloorPlan[];
  count: number;
  next: string | null;
  previous: string | null;
}

export interface FloorPlanFilters {
  search?: string;
  location?: string;
  file_type?: string;
  date_from?: string;
  date_to?: string;
  page?: number;
  limit?: number;
  ordering?: string;
}

export interface LocationHierarchy {
  id: string;
  name: string;
  location_type: string;
  children?: LocationHierarchy[];
  floor_plan_count?: number;
}

export interface FloorPlanPreviewOptions {
  width?: number;
  height?: number;
  quality?: number;
}

export interface FloorPlanTileOptions {
  zoom: number;
  x: number;
  y: number;
}


export interface FloorPlanStats {
  total_count: number;
  by_status: {
    pending: number;
    processing: number;
    completed: number;
    failed: number;
  };
  by_file_type: {
    pdf: number;
    jpg: number;
    png: number;
  };
  total_size: number;
}