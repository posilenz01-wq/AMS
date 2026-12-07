/**
 * Types for Bulk Upload functionality
 */

export type BulkAction = 'add' | 'edit' | 'multi_value';

// Represents a menu item in the bulk upload sidebar
export interface BulkUploadMenuItem {
  id: string;
  name: string;
  path: string;
  active?: boolean;
}

// Represents a column in the bulk upload table
export interface BulkUploadColumn {
  id: string;
  label: string;
  minWidth?: number;
  align?: 'right' | 'left' | 'center';
}

// Represents a file in the bulk upload table.
// Shape mirrors the raw BulkUploadListSerializer response so the
// grid-customisation schema for entity "bulk_upload" can read it directly.
export interface BulkUploadFile {
  id: string;
  file_name: string;
  // `name` kept optional — the error page still maps a `name` from the detail API.
  name?: string;
  uploadedBy?: string;
  uploadedAt?: string;
  status: 'success' | 'partial_success' | 'error' | 'processing' | 'pending' | 'failed';
  failure_count?: number;
  success_count?: number;
  total_records?: number;
  fileSize?: string;
  file_path?: string;
  file_sas_url?: string;
  errorData?: any;
  entity_type?: string;
  created_by?: string;
  created_by_detail?: {
    id: string;
    name: string;
    email: string;
  };
  created_at: string;
  updated_at: string;
  data?: {
    errors?: string[];
  };
}

// Props for the BulkUploadSidebar component
export interface BulkUploadSidebarProps {
  menuItems: BulkUploadMenuItem[];
  onMenuItemClick: (menuItem: BulkUploadMenuItem) => void;
  className?: string;
}

// Props for the BulkUploadTable component
export interface BulkUploadTableProps {
  columns?: BulkUploadColumn[];
  files: BulkUploadFile[];
  onUpload: () => void;
  onDownload: () => void;
  action?: BulkAction;
  onActionChange?: (action: BulkAction) => void;
  onViewFiles?: (fileId: string) => void;
  onViewErrorFiles: (file: BulkUploadFile) => void;
  isLoading?: boolean;
  className?: string;
  hideDownloadTemplate?: boolean;
  hideActionDropdown?: boolean;
  // Adds a third "Multi-Value Update" option to the Add/Edit dropdown —
  // only meaningful for Custom-Field-enabled entities (Asset & Location).
  showMultiValueOption?: boolean;
  page?: number;
  rowsPerPage?: number;
  totalCount?: number;
  onPageChange?: (page: number) => void;
  onRowsPerPageChange?: (rowsPerPage: number) => void;
  // Grid-customisation: sorting + filtering wired to the runtime table-config API.
  // onSortChange receives only the column key; the handler toggles direction.
  sortKey?: string;
  sortDirection?: 'asc' | 'desc';
  onSortChange?: (key: string) => void;
  onFilterChange?: {
    (key: string, value: any): void;
    (updates: Record<string, any>): void;
  };
  filterValues?: Record<string, any>;
}

// Props for the main BulkUpload container component
export interface BulkUploadProps {
  pageName: string;
  columns: BulkUploadColumn[];
  menuItems: BulkUploadMenuItem[];
  apiEndpoint: string;
  className?: string;
}