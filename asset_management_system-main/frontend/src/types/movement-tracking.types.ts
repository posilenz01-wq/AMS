// src/types/movement-tracking.types.ts

import { ScheduleStatus } from "@/enums/schedule.enums";

export type TrackingType = 'vehicle' | 'asset' | null;

export interface MovementTrackingFields {
  movement_tracking_required: boolean;
  tracking_type?: TrackingType | null;
  vehicle_id?: string | null;
}

// Update to OneOffActivityCreateInput
export interface OneOffActivityCreateInputWithMovementTracking {
  name: string;
  asset_ids: string[];
  activity_type_id: string;
  user_group_id: string;
  start_date: string;
  execution_before: number;
  cost_template_id?: string;
  checklist_template_id?: string;
  description?: string;
  // Movement tracking fields
  movement_tracking_required: boolean;
  tracking_type?: TrackingType | null;
  vehicle_id?: string | null;
}

// Update to ScheduleCreateInput
export interface ScheduleCreateInputWithMovementTracking extends MovementTrackingFields {
  name: string;
  description: string;
  activity_type_id: string;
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
  status: string;
}

// Update to ScheduleUpdateInput
export interface ScheduleUpdateInputWithMovementTracking extends MovementTrackingFields {
  name: string;
  description: string;
  activity_type_id: string;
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
}

// Update to Activity interface
export interface ActivityWithMovementTracking {
  id: string;
  movement_tracking_required: boolean;
  tracking_type?: TrackingType | null;
  vehicle?: {
    id: string;
    name: string;
    registration_number: string;
  } | null;
  last_movement_type?: 'ENTRY' | 'EXIT' | 'PRESENCE' | null;
  all_assets_checked_in?: boolean;
}