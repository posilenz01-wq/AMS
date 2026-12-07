// Audit request type
export type AuditType = 'self' | 'aided';

// Audit status type
export type AuditStatus =
  | 'pending'
  | 'in_progress'
  | 'pending_reverifier'
  | 'completed'
  | 'expired';

// Audit request interface
export interface AuditRequest {
  id: string;
  name: string;
  tag?: string;
  code?: string; // Optional as it might be generated from id
  audit_type: AuditType;
  type?: AuditType; // Alias for audit_type for backward compatibility
  audit_scope: 'specific' | 'detailed';
  start_date: string;
  end_date: string;
  status: AuditStatus;
  visible_fields: string[];
  created_at: string;
  updated_at?: string;
  created_by?: string;
  created_by_name?: string;
  assigned_auditor?: string | null;
  assigned_auditor_id?: string | null;
  assigned_auditor_name?: string | null;
  re_verifier?: string | null;
  re_verifier_name?: string | null;
  assets?: string[]; // Optional, required only for specific asset scope
  categories?: string[]; // Optional for detailed scope, can be used for filtering assets
  locations?: string[]; // Optional for detailed scope, can be used for filtering assets
  departments?: string[];
  statuses?: string[];
  conditions?: string[];
  custom_fields?: Record<string, any>;
  custom_fields_detail?: Record<string, any>;
  detailed_config?: {
    categories: string[];
    locations: string[];
    departments: string[];
    statuses: string[];
    conditions: string[];
  } | null;
  config?: {
    id: string;
    audit_request: string;
    categories: string[];
    locations: string[];
    departments: string[];
    statuses: string[];
    conditions: string[];
  } | null;
}

// Audit request form data interface
export interface AuditRequestFormData {
  name: string;
  type: AuditType;
  start_date: string;
  end_date: string;
  is_specific_asset: boolean;
  visible_fields: string[];
  assigned_to?: string; // Required only for 'aided' audit type
  assets?: string[]; // Required only for specific asset scope
  categories?: string[]; // Optional for detailed scope, can be used for filtering assets
  locations?: string[]; // Optional for detailed scope, can be used for filtering assets
  departments?: string[];
  statuses?: string[];
  conditions?: string[];
  re_verifier?: string;
  custom_fields?: Record<string, any>;
}

// Detailed audit configuration interface (matches backend DetailedAuditConfigSerializer)
export interface DetailedAuditConfig {
  id: string;
  audit_request: string;
  categories: string[];
  locations: string[];
  departments: string[];
  statuses: string[];
  conditions: string[];
}

export interface DetailedAuditConfigList {
  count: number;
  next: string | null;
  previous: string | null;
  results: DetailedAuditConfig[];
}

// Detailed audit configuration form data interface
// Note: assigned_auditor and re_verifier are set on the AuditRequest in step 1 (AuditRequestForm), not here.
export interface DetailedAuditConfigFormData {
  categories: string[];
  locations: string[];
  departments: string[];
  statuses: string[];
  conditions: string[];
}

// Specific asset configuration interface
export interface SpecificAssetConfig {
  id: string;
  audit_request: string;
  assets: string[];
  reverifier: string;
  assets_count: number;
}

export interface SpecificAssetConfigList {
  count: number;
  next: string | null;
  previous: string | null;
  results: SpecificAssetConfig[];
}

// Specific asset configuration form data interface
export interface SpecificAssetConfigFormData {
  assets: string[];
  reverifier: string;
}

// Audit asset interface
export interface AuditAsset {
  id: string;
  audit_request: string;
  asset:
    | string
    | {
        id?: string;
        asset_id?: string;
        asset_tag?: string;
        asset_code?: string;
        asset_name?: string;
      };
  asset_tag?: string;
  asset_code?: string;
  asset_name: string;
  status: string;
  status_display: string;
  verified_by: string | null;
  verified_by_name: string | null;
  verified_at: string | null;
  remarks: string;
  reverified_by: string | null;
  reverified_by_name: string | null;
  reverified_at: string | null;
  reverification_remarks: string;
  scanned_tag?: string | null;
  scan_type?: string | null;
  // Keep these for backward compatibility
  asset_id?: string;
  asset_detail?: {
    id?: string;
    asset_id?: string;
    asset_tag?: string;
    asset_code?: string;
    asset_name?: string;
  };
  asset_category?: string;
  asset_location?: string;
  asset_department?: string;
  asset_condition?: string | null;
  asset_status?: string | null;
  serial_number?: string | null;
  manufacturer?: string | null;
  model?: string | null;
  purchase_date: string;
  cost?: string | null;
  warranty_expiration: string;
  assigned_to?: string | null;
  verification_status?: 'pending' | 'present' | 'not_present' | 'invalid' | 'extra';
  verification_date?: string;
  // Whether the underlying asset is eligible to be transferred
  is_transferable?: boolean;
  location?: {
    id: string;
    name: string;
    location_hierarchy?: string | null;
  } | null;
  // The location where the asset was actually scanned during the audit. For
  // transferable (extra) assets this becomes the prepopulated destination.
  scanned_location?: string | null;
  scanned_location_detail?: {
    id: string;
    name: string;
    location_hierarchy?: string | null;
  } | null;
}

// Audit asset query parameters interface
export interface AuditAssetQueryParams {
  audit_request_id?: string;
  asset_name?: string;
  verification_status?: 'pending' | 'present' | 'not_present';
  page?: number;
  limit?: number;
}

// Note: When sending to the backend, 'pending' is mapped to 'no_action'
// The backend uses these status values: 'no_action', 'present', 'not_present', 'invalid', 'extra'

// RFID scan results interface
export interface RFIDScanResults {
  matched_assets: string[];
  unmatched_assets: string[];
  extra_assets: string[];
}

// Audit summary interface
export interface AuditSummary {
  id: string;
  name: string;
  status: string;
  start_date: string;
  end_date: string;
  assigned_auditor: string | null;
  re_verifier: string | null;
  total_assets: number;
  verified_assets: number;
  verification_percentage: number;
  status_counts: {
    no_action: number;
    present: number;
    not_present: number;
    invalid: number;
    extra: number;
  };
  extra_assets_count: number;
  latest_status_change?: {
    status: string;
    changed_at: string;
    changed_by: string;
    comments: string;
  };
}

// Latest status change for AuditSummaryData
export interface LatestStatusChange {
  status: string;
  changedAt: string;
  changedBy: string;
  comments: string;
}

// Issue for AuditSummaryData
export interface AuditIssue {
  title: string;
  description: string;
  severity: 'low' | 'medium' | 'high';
}

// Audit summary data for the AuditSummary component
export interface AuditSummaryData {
  auditRequestId: string;
  status: string;
  totalAssets: number;
  verifiedCount: number;
  missingCount: number;
  extraCount: number;
  discrepancyCount: number;
  completionDate: string | null;
  durationDays: number;
  auditorName: string;
  reverifierName: string;
  verificationPercentage: number;
  latestStatusChange: LatestStatusChange | null;
  issues: AuditIssue[];
}

// Notification preferences interface
export interface NotificationPreferences {
  id: string;
  user_id: string;
  audit_assignment: boolean;
  audit_status_change: boolean;
  audit_completion: boolean;
  audit_reverification: boolean;
  email_notifications: boolean;
  in_app_notifications: boolean;
  push_notifications: boolean;
  sms_notifications: boolean;
  notification_frequency: 'immediate' | 'daily' | 'weekly';
}

// Notification preferences form data interface
export interface NotificationPreferencesData {
  audit_assignment: boolean;
  audit_status_change: boolean;
  audit_completion: boolean;
  audit_reverification: boolean;
  email_notifications: boolean;
  in_app_notifications: boolean;
  push_notifications: boolean;
  sms_notifications: boolean;
  notification_frequency: 'immediate' | 'daily' | 'weekly';
}

// Audit request query parameters interface
export interface AuditRequestQueryParams {
  name?: string;
  audit_type?: AuditType;
  status?: AuditStatus;
  start_date_after?: string;
  start_date_before?: string;
  end_date_after?: string;
  end_date_before?: string;
  assigned_to?: string;
  assigned_auditor?: string;
  created_by?: string;
  page?: number;
  limit?: number;
  ordering?: string;
}

// Paginated response interface
export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

// Extended AuditRequest type with audit progress fields
interface AuditRequestWithProgress extends AuditRequest {
  total_assets?: number;
  verified_assets?: number;
  pending_assets?: number;
}
