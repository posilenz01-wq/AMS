/**
 * Type definitions for RFID reader configuration
 */

// Reader Type
export interface ReaderType {
  id: string;
  name: string;
  code: string;
  description?: string;
  company: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  created_by?: string;
  updated_by?: string;
}

export interface ReaderTypeCreateRequest {
  name: string;
  code: string;
  description?: string;
  company?: string;
  is_active?: boolean;
}

// RFID Reader
export interface RFIDReader {
  id: string;
  device_id: string;
  device_name: string;
  reader_type: string;
  reader_type_display?: string;
  company: string;
  company_name?: string;
  location?: string;
  location_name?: string;
  location_detail?: any;
  ip_address?: string;
  port?: number;
  mac_address?: string;
  firmware_version?: string;
  model_number?: string;
  manufacturer?: string;
  description?: string;
  is_active: boolean;
  last_seen?: string;
  status: string;
  scan_interval: number;
  debounce_time: number;
  threshold_time: number;
  auth_username?: string;
  created_at: string;
  updated_at: string;
  created_by?: string;
  created_by_detail?: any;
  updated_by?: string;
  updated_by_detail?: any;
}

export interface RFIDReaderCreateRequest {
  device_id: string;
  device_name: string;
  reader_type: string;
  location?: string;
  ip_address?: string;
  port?: number;
  mac_address?: string;
  firmware_version?: string;
  model_number?: string;
  manufacturer?: string;
  description?: string;
  is_active?: boolean;
  scan_interval?: number;
  debounce_time?: number;
  threshold_time?: number;
}

// Handheld Reader
export interface HandheldReader {
  reader: string | RFIDReader;
  reader_detail?: RFIDReader;
  imei?: string;
  assigned_user?: string;
  assigned_user_detail?: any;
  battery_level?: number;
  os_version?: string;
  app_version?: string;
  created_at: string;
  updated_at: string;
}

export interface HandheldReaderCreateRequest {
  reader: RFIDReaderCreateRequest;
  imei?: string;
  assigned_user?: string;
  battery_level?: number;
  os_version?: string;
  app_version?: string;
}

// Fixed Reader
export interface FixedReader {
  reader: string | RFIDReader;
  reader_detail?: RFIDReader;
  installation_date?: string;
  power_supply?: string;
  antenna_count: number;
  mounting_type?: string;
  enclosure_type?: string;
  created_at: string;
  updated_at: string;
}

// Paginated API Response
export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface FixedReaderCreateRequest {
  reader: RFIDReaderCreateRequest;
  installation_date?: string;
  power_supply?: string;
  antenna_count?: number;
  mounting_type?: string;
  enclosure_type?: string;
}

// Reader Location Assignment
export interface ReaderLocationAssignment {
  id: string;
  reader: string;
  reader_detail?: RFIDReader;
  location: string;
  location_detail?: any;
  assigned_at: string;
  assigned_by?: string;
  assigned_by_detail?: any;
  is_current: boolean;
  notes?: string;
}

export interface ReaderLocationAssignmentRequest {
  reader?: string;
  location: string;
  is_current?: boolean;
  notes?: string;
}

// Tag Reading
export interface TagReading {
  id: string;
  reader: string;
  reader_detail?: RFIDReader;
  tag_id: string;
  read_time: string;
  rssi?: number;
  antenna?: number;
  location?: string;
  location_detail?: any;
  asset?: string;
  processed: boolean;
}