import { Site } from './site';

/**
 * Interface for location input data (used for creation/update)
 */
export interface LocationInput {
  name: string;
  site: string;
  location_type: string;
  description?: string;
  parent_location?: string | null;
}

/**
 * Interface representing a location in the system
 */
export interface Location {
  id: string;
  name: string;
  site: string;
  site_detail?: Site;
  location_type: string;
  description?: string;
  parent_location?: string | null;
  parent_location_detail?: {
    id: string;
    name: string;
    location_type: string;
  } | null;
  location_hierarchy?: string;
  created_at?: string;
  updated_at?: string;
  child_count?: number;
  asset_count?: number;
  pending_workflow_approval?: boolean;
}

/**
 * Interface for location list response
 */
export interface LocationListResponse {
  results: Location[];
  count: number;
  next: string | null;
  previous: string | null;
}