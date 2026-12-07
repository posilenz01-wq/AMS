// src/types/schedule.types.ts

import { User } from './user.types';
import { ScheduleStatus } from '../enums/schedule.enums';

export interface ActivityType {
  id: string;
  company: string;
  name: string;
  description: string;
  payment_required: boolean;
  checklist_required: boolean;
  file_upload_required: boolean;
  created_at: string;
  updated_at: string;
  created_by: User;
  updated_by: User;
}

export interface UserGroup {
  id: string;
  company: string;
  name: string;
  description: string;
  is_external: boolean;
  created_at: string;
  updated_at: string;
  created_by: User;
  updated_by: User;
  members?: User[];
  locations?: any[];
  categories?: any[];
}

export interface CostTemplateItem {
  id?: string;
  label: string;
  is_mandatory: boolean;  // Changed to match API format
  display_order: number;  // Changed to match API format
}

export interface CostTemplate {
  id?: string;
  name: string;
  items?: CostTemplateItem[];
  item_count?: number;
  created_at?: string;
  updated_at?: string;
  created_by?: string;
  created_by_detail?: User;
  updated_by?: string;
  updated_by_detail?: User;
}

export interface ChecklistTemplateItem {
  id?: string;
  question: string;
  display_order: number;
}

export interface ChecklistTemplate {
  id?: string;
  company: string;
  name: string;
  items?: ChecklistTemplateItem[];
  item_count?: number;
  schedule_count?: number;
  activity_count?: number;
  created_at?: string;
  updated_at?: string;
  created_by?: string;
  created_by_detail?: User;
  updated_by?: string;
  updated_by_detail?: User;
}

export interface CanDeleteResponse {
  canDelete: boolean;
  reason: string;
  activityCount: {
    active: number;
    pending: number;
    completed: number;
    cancelled: number;
    total: number;
  };
}

export interface ScheduleAttachment {
  id: string;
  file_name: string;
  file_size: number;
  file_type: string;
  file_path: string;
  uploaded_at: string;
  uploaded_by: {
    id: string;
    name: string;
  };
}

export interface FrequencyData {
  type: string;
  interval: number;
  days_of_week?: string[];
  days_of_month?: number[];
  months?: string[];
}

export interface Schedule {
  id: string;
  name: string;
  description: string;
  activity_type: {
    id: string;
    name: string;
    payment_required?: boolean;
    checklist_required?: boolean;
    file_upload_required?: boolean;
  };
  asset: {
    id: string;
    asset_tag: string;
    asset_name: string;
  };
  location: {
    id: string;
    name: string;
  };
  start_date?: string;
  frequency?: number;
  frequency_type?: string;
  frequency_days?: string[];
  frequency_months?: string[];
  end_date?: string;
  user_group?: {
    id: string;
    name: string;
  };
  execution_before?: number;
  reminder_before?: number;
  cost_template?: {
    id: string;
    name: string;
  };
  checklist_template?: {
    id: string;
    name: string;
  };
  status: ScheduleStatus;
  movement_tracking_required?: boolean;
  tracking_type?: 'vehicle' | 'asset' | null;
  tracking_type_display?: string | null;
  created_at: string;
  updated_at?: string;
  created_by_name?: string;
  created_by: {
    id: string;
    name: string;
  };
  updated_by_name?: string;
  updated_by?: {
    id: string;
    name: string;
  };
  attachments?: ScheduleAttachment[];
  documents_detail?: any[];
}

export interface ScheduleCreateInput {
  name: string;
  description: string;
  activity_type_id?: string;
  asset_id?: string;
  start_date?: string;
  frequency?: number;
  frequency_type?: string;
  frequency_days?: string[];
  frequency_months?: string[];
  end_date?: string;
  user_group_id?: string;
  execution_before?: number;
  reminder_before?: number;
  cost_template_id?: string;
  checklist_template_id?: string;
  attachments?: File[];
  status: ScheduleStatus;
}

export interface ScheduleUpdateInput {
  name: string;
  description: string;
  activity_type_id?: string;
  user_group_id?: string;
  asset_id?: string;
  start_date?: string;
  end_date?: string;
  execution_before?: number;
  reminder_before?: number;
  cost_template_id?: string;
  checklist_template_id?: string;
  frequency_type?: string;
  frequency_interval?: number;
  frequency_days?: string[];
  frequency_months?: string[];
  execution_periods?: {
    id?: string;
    start_date: string;
    end_date: string;
    start_time?: string;
    end_time?: string;
  }[];
  templates?: {
    template_id: string;
    template_type: string;
  }[];
  status: ScheduleStatus;
  attachments?: File[];
  document_ids?: string[];
  movement_tracking_required?: boolean;
  tracking_type?: 'vehicle' | 'asset' | null;
}

export interface ScheduleListItem {
  id: string;
  name: string;
  description: string;
  activity_type_name: string;
  asset_name?: string;
  asset_tag?: string;
  location_name?: string;
  user_group_name?: string;
  start_date?: string;
  frequency?: number;
  end_date?: string;
  status: ScheduleStatus;
  movement_tracking_required?: boolean;
  tracking_type?: 'vehicle' | 'asset' | null;
  tracking_type_display?: string | null;
  created_at: string;
  attachment_count?: number;
}

export interface ScheduleListResponse {
  totalCount: number;
  page: number;
  pageSize: number;
  schedules: ScheduleListItem[];
}

export interface ScheduleFilterParams {
  search?: string;
  name?: string;
  description?: string;
  asset_name?: string;
  asset_tag?: string;
  user_group_name?: string;
  activity_type_id?: string;
  asset_id?: string;
  location_id?: string;
  user_group_id?: string;
  status?: ScheduleStatus;
  start_date_from?: string;
  start_date_to?: string;
  end_date_from?: string;
  end_date_to?: string;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
  page?: number;
  page_size?: number;
}

export interface AssetSearchResult {
  id: string;
  asset_tag: string;
  asset_name: string;
  location: {
    id: string;
    name: string;
  };
}

export interface AssetSearchResponse {
  total: number;
  page: number;
  limit: number;
  results: AssetSearchResult[];
}

export interface Activity {
  id: string;
  schedule: {
    id: string;
    name: string;
  };
  activity_type: {
    id: string;
    name: string;
    payment_required?: boolean;
    checklist_required?: boolean;
    file_upload_required?: boolean;
  };
  asset?: {
    id: string;
    asset_tag: string;
    asset_name: string;
  };
  location?: {
    id: string;
    name: string;
  };
  user_group?: {
    id: string;
    name: string;
  };
  assigned_user?: {
    id: string;
    name: string;
  };
  generation_date: string;
  due_date: string;
  start_date?: string;
  pause_date?: string;
  resume_date?: string;
  completion_date?: string;
  status: 'PENDING' | 'IN_PROGRESS' | 'PAUSED' | 'COMPLETED' | 'CANCELLED';
  comments?: string;
  time_taken?: number;
  created_at: string;
  updated_at: string;
  costs?: ActivityCost[];
  checklist_items?: ActivityChecklist[];
  attachments?: ActivityAttachment[];
}

export interface ActivityCost {
  id: string;
  activity_id: string;
  cost_template_item?: {
    id: string;
    label: string;
  };
  label: string;
  value?: number;
  created_at: string;
  updated_at: string;
  updated_by?: {
    id: string;
    name: string;
  };
}

export interface ActivityChecklist {
  id: string;
  activity_id: string;
  checklist_template_item?: {
    id: string;
    question: string;
  };
  label: string;
  is_completed: boolean;
  completed_at?: string;
  completed_by?: {
    id: string;
    name: string;
  };
  created_at: string;
  updated_at: string;
}

export interface ActivityAttachment {
  id: string;
  activity_id: string;
  file_name: string;
  file_size: number;
  file_type: string;
  file_path: string;
  uploaded_at: string;
  uploaded_by?: {
    id: string;
    name: string;
  };
}

export interface ActivityListItem {
  id: string;
  task_id: string;
  schedule: string | null;
  schedule_name: string | null;
  is_one_off: boolean;
  activity_type_name: string;
  asset_name?: string | null;
  asset_tag?: string | null;
  location_name?: string | null;
  user_group_name?: string | null;
  assigned_user_name?: string | null;
  generation_date: string;
  due_date: string;
  status: string;
  created_at: string;
  movement_tracking_required?: boolean;
  tracking_type?: string | null;
  last_movement_type?: string | null;
}

export interface ActivityListResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: ActivityListItem[];
}

export interface ActivityFilterParams {
  search?: string;
  status?: string;
  user_group?: string;
  assigned_user?: string;
  asset?: string;
  location?: string;
  start_date?: string;
  end_date?: string;
  page?: number;
  page_size?: number;
  /**
   * Backwards-compatible alias for page_size used by older call sites.
   * The API layer should map this to page_size when constructing requests.
   */
  limit?: number;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export interface Notification {
  id: string;
  user: {
    id: string;
    name: string;
  };
  activity?: {
    id: string;
    activity_type_name: string;
  };
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface NotificationResponse {
  total: number;
  page: number;
  limit: number;
  results: Notification[];
}

export interface PendingActivity {
  // Core fields guaranteed by activities list endpoint
  id: string;
  task_id: string;
  schedule_name: string;
  activity_type_name: string;
  due_date: string;
  user_group_name: string;
  assigned_user_name?: string;
  status: string;
  
  // Fields that may not be available from all endpoints
  activityId?: string; // Legacy field, use 'id' instead
  time_taken?: number; // Only available from detailed activity endpoints, not list endpoints
  slaStatus?: 'OnTrack' | 'AtRisk' | 'Breached'; // Computed client-side, not from API
}

export interface PendingActivitiesResponse {
  totalCount: number;
  page: number;
  pageSize: number;
  activities: PendingActivity[];
}