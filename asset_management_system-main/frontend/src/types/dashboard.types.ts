/**
 * Dashboard customization types and interfaces
 * Based on backend API models and responses
 */

// Enums matching backend choices
export enum WidgetDataSource {
  ASSET = 'asset',
  TRANSFER = 'transfer',
  DISPOSAL = 'disposal',
  AUDIT = 'audit',
  WORKFLOW = 'workflow',
  ACTIVITY = 'activity'
}

export enum WidgetChartType {
  BAR = 'bar',
  PIE = 'pie',
  LINE = 'line',
  AREA = 'area'
}

export enum DateGrouping {
  DAY = 'day',
  WEEK = 'week',
  MONTH = 'month',
  YEAR = 'year'
}

export enum SortBy {
  VALUE_DESC = 'value_desc',
  VALUE_ASC = 'value_asc',
  LABEL_ASC = 'label_asc',
  LABEL_DESC = 'label_desc'
}

// Dashboard interfaces
export interface UserDashboard {
  id: string;
  name: string;
  description?: string;
  widget_count: number;
  created_at: string;
  updated_at: string;
}

export interface DashboardWidget {
  id: string;
  dashboard: string;
  title?: string;
  data_source: WidgetDataSource;
  chart_type: WidgetChartType;
  metric: string;
  group_by: string;
  date_grouping?: DateGrouping;
  filters: Record<string, string[]>;
  sort_by: SortBy;
  top_n?: number;
  show_legend: boolean;
  color_scheme?: string;
  position: number;
  created_at: string;
  updated_at: string;
}

// Chart schema interfaces
export interface ChartMetric {
  id: string;
  label: string;
}

export interface ChartDimension {
  id: string;
  label: string;
  value_field?: string;
  label_field?: string;
}

export interface ChartDataSource {
  label: string;
  metrics: ChartMetric[];
  group_by: ChartDimension[];
  filterable_dimensions: ChartDimension[];
  date_grouping_supported: boolean;
}

export interface ChartSchema {
  [key: string]: ChartDataSource;
}

// Widget data response
export interface WidgetDataset {
  label: string;
  data: number[];
}

export interface WidgetDataResponse {
  labels: string[];
  datasets: WidgetDataset[];
  meta: {
    total: number;
    truncated: boolean;
  };
}

// API request/response types
export interface CreateDashboardRequest {
  name: string;
  description?: string;
}

export interface UpdateDashboardRequest {
  name?: string;
  description?: string;
}

export interface CreateWidgetRequest {
  dashboard: string;
  title?: string;
  data_source: WidgetDataSource;
  chart_type: WidgetChartType;
  metric: string;
  group_by: string;
  date_grouping?: DateGrouping;
  filters?: Record<string, string[]>;
  sort_by?: SortBy;
  top_n?: number;
  show_legend?: boolean;
  color_scheme?: string;
  position?: number;
}

export interface UpdateWidgetRequest extends Partial<CreateWidgetRequest> {}

// UI state types
export interface DashboardListFilters {
  search?: string;
  sortBy?: 'name' | 'created_at' | 'updated_at';
  sortDirection?: 'asc' | 'desc';
}

export interface WidgetBuilderState {
  step: number;
  data_source?: WidgetDataSource;
  chart_type?: WidgetChartType;
  metric?: string;
  group_by?: string;
  date_grouping?: DateGrouping;
  filters: Record<string, string[]>;
  sort_by: SortBy;
  top_n?: number;
  show_legend: boolean;
  color_scheme?: string;
  title?: string;
}

// Layout types for drag and drop
export interface WidgetLayout {
  i: string; // widget id
  x: number;
  y: number;
  w: number;
  h: number;
  minW?: number;
  minH?: number;
  maxW?: number;
  maxH?: number;
}

export interface DashboardLayout {
  layouts: {
    lg: WidgetLayout[];
    md: WidgetLayout[];
    sm: WidgetLayout[];
    xs: WidgetLayout[];
  };
}

// Error types
export interface DashboardError {
  message: string;
  field?: string;
  code?: string;
}

// Pagination types
export interface PaginatedResponse<T> {
  count: number;
  next?: string;
  previous?: string;
  results: T[];
}

// Export utility types
export type DashboardExportFormat = 'png' | 'pdf' | 'excel' | 'csv';

export interface ExportOptions {
  format: DashboardExportFormat;
  includeData?: boolean;
  dateRange?: {
    start: string;
    end: string;
  };
}