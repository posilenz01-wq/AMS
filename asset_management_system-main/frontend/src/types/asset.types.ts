import { UserDropDown } from './user.types';

// Asset status type
export type AssetStatus =
  | 'new'
  | 'active'
  | 'inactive'
  | 'maintenance'
  | 'disposed';

// Financial type
export type FinancialType = 'OPEX' | 'CAPEX';

// Asset interface
export interface Asset {
  id: string;
  name: string;
  category: string;
  location: string;
  status: AssetStatus;
  purchase_date: string;
  cost: number;
  vendor?: string;
  assignedTo?: string;
  rfidTag?: string;
  description?: string;
  serialNumber?: string;
  manufacturer?: string;
  model?: string;
  warrantyExpiration?: string;
  notes?: string;
  documents?: AssetDocument[];
  createdAt?: string;
  updatedAt?: string;
}

// Asset document interface
export interface AssetDocument {
  id: string;
  fileName: string;
  fileType: string;
  fileUrl: string;
  uploadedAt: string;
}

// Asset create input interface
export interface AssetCreateInput {
  name: string;
  category: string;
  location: string;
  status: AssetStatus;
  purchase_date: string;
  cost: number;
  vendor?: string;
  assignedTo?: string;
  rfidTag?: string;
  description?: string;
  serialNumber?: string;
  manufacturer?: string;
  model?: string;
  warrantyExpiration?: string;
  notes?: string;
  documents?: File[];
}

// Asset update input interface (all fields optional)
export interface AssetUpdateInput extends Partial<AssetCreateInput> {
  // Additional fields specific to updates can be added here
  updatedNotes?: string;
}

// Asset filter interface
export interface AssetFilter {
  search?: string;
  category?: string;
  location?: string;
  status?: AssetStatus;
  assignedTo?: string;
  fromDate?: string;
  toDate?: string;
}

// Asset pagination interface
export interface AssetPagination {
  page: number;
  limit: number;
  total: number;
  totalPages: number;
  data: Asset[];
}

// Manufacturer interface
export interface Manufacturer {
  id: string;
  name: string;
  description?: string;
  website?: string | null;
  contact_email?: string;
  contact_phone?: string | null;
  contact_phone_detail?: {
    dial_code: string;
    national_number: string;
  } | null;
  created_at?: string;
  updated_at?: string;
}

export interface ManufacturerData {
  count: number;
  next: string;
  previous: string;
  results: Manufacturer[];
}

// Model interface
export interface Model {
  id: string;
  name: string;
  code?: string;
  manufacturer: string;
  manufacturer_name?: string;
  description?: string;
  specifications?: Record<string, unknown>;
  support_end_date?: string;
  notes?: string;
  created_at?: string;
  updated_at?: string;
  created_by?: string;
  updated_by?: string;
  created_by_detail?: { id?: string; name: string; email?: string };
  updated_by_detail?: { id?: string; name: string; email?: string };
}

export interface ModelData {
  count: number;
  next: string;
  previous: string;
  results: Model[];
}

// Company interface
export interface Company {
  id: string;
  is_active: boolean;
  name: string;
  description?: string;
  parentCompany?: string;
  parent_company_detail?: {
    id: string;
    name: string;
  };
  child_count?: number;
  created_at?: string;
  updated_at?: string;
}

// Company hierarchy node interface
export interface CompanyHierarchyNode {
  id: string;
  is_active: boolean;
  name: string;
  description?: string;
  children: CompanyHierarchyNode[];
}

// Department interface
export interface Department {
  id: string;
  company: string;
  company_name?: string;
  name: string;
  department_code: string;
  description?: string;
  contact_person?: string;
  contact_person_name?: string;
  contact_person_email?: string;
  child_count?: number;
  created_at?: string;
  updated_at?: string;
  change_reason?: string;
}

// Country interface
export interface Country {
  id: string;
  is_active: boolean;
  name: string;
  code: string;
  created_at?: string;
  updated_at?: string;
}

// Country change history interface
export interface CountryChangeHistory {
  id: string;
  fieldName: string;
  oldValue: string | null;
  newValue: string | null;
  changedAt: string;
  changedBy?: {
    id: string;
    username: string;
    name?: string;
  };
  changeReason?: string;
}

// Company change history interface
export interface CompanyChangeHistory {
  id: string;
  fieldName: string;
  oldValue: string | null;
  newValue: string | null;
  changedAt: string;
  changedBy?: {
    id: string;
    username: string;
    name?: string;
  };
  changeReason?: string;
}

// Company history data interface
export interface CompanyHistoryData {
  id: string;
  name: string;
  changes: CompanyChangeHistory[];
}

// State interface
export interface State {
  id: string;
  is_active: boolean;
  name: string;
  code: string;
  country: string;
  country_detail?: Country;
  created_at?: string;
  updated_at?: string;
}

// State change history interface
export interface StateChangeHistory {
  id: string;
  fieldName: string;
  oldValue: string | null;
  newValue: string | null;
  changedAt: string;
  changedBy?: {
    id: string;
    username: string;
    name?: string;
  };
  changeReason?: string;
}

// Site interface
export interface Site {
  id: string;
  name: string;
  company: string;
  company_detail?: {
    id: string;
    name: string;
    description?: string;
    parent_company?: string | null;
    is_active: boolean;
    created_at?: string;
    updated_at?: string;
    child_count?: number;
  };
  address_line1: string;
  address_line2?: string;
  city: string;
  zip_code: string;
  state: string;
  state_detail?: {
    id: string;
    name: string;
    code: string;
    country: string;
    country_detail?: {
      id: string;
      name: string;
      code: string;
      is_active: boolean;
      created_at?: string;
      updated_at?: string;
    };
    is_active: boolean;
    created_at?: string;
    updated_at?: string;
  };
  country: string;
  country_detail?: {
    id: string;
    name: string;
    code: string;
    is_active: boolean;
    created_at?: string;
    updated_at?: string;
  };
  created_at?: string;
  updated_at?: string;
  location_count?: number;
}

// Site create/update input interface
export interface SiteInput {
  name: string;
  company?: string;
  addressLine1?: string;
  addressLine2?: string;
  address_line1?: string;
  address_line2?: string;
  city: string;
  state: string;
  country: string;
  zip_code?: string;
}

// Location interface
export interface Location {
  id: string;
  name: string;
  site: string;
  site_detail?: Site;
  location_type: string;
  description?: string;
  parent_location?: string;
  parent_location_detail?: {
    id: string;
    name: string;
    location_type: string;
  };
  location_hierarchy?: string;
  child_count?: number;
  asset_count?: number;
  created_at?: string;
  updated_at?: string;
  createdBy?: {
    id: string;
    name: string;
  };
  address?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  contact_person?: string | null;
  contact_person_detail?: {
    id: string;
    name: string;
    email: string;
    phone_number: string;
  };
  created_by?: string;
  updated_by?: string;
  created_by_detail?: {
    id: string;
    name: string;
  };
  updated_by_detail?: {
    id: string;
    name: string;
  };
  custom_fields?: Record<string, any>;
  custom_fields_detail?: Record<string, any>;
}

export interface LocationPaginatedResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: Location[];
}

// Location create/update input interface
export interface LocationInput {
  name: string;
  site: string;
  location_type: string;
  description?: string;
  parent_location?: string | null;
  latitude?: number | null | string;
  longitude?: number | null | string;
  address?: string;
  contact_person?: string | null;
}

// Location hierarchy node interface
export interface LocationHierarchyNode extends Location {
  children: LocationHierarchyNode[];
}

// Asset Category interface
export interface AssetCategory {
  id: string;
  name: string;
  company: string;
  company_detail?: {
    id: string;
    name: string;
  };
  description?: string;
  parent_category?: string | null;
  parent_category_detail?: {
    id: string;
    name: string;
  } | null; // <-- Add this to map response properly
  default_depreciation_rate?: string | null;
  default_depreciation_start_date?: string | null;
  default_depreciation_end_date?: string | null;
  default_useful_life_years?: number | null;
  default_residual_value_percentage?: string | null;
  child_count?: number;
  asset_count?: number;
  created_at?: string;
  updated_at?: string;
  created_by_detail?: {
    id: string;
    name: string;
  };
  updated_by_detail?: {
    id: string;
    name: string;
  };
  custom_fields?: Record<string, any>;
  custom_fields_detail?: Record<string, any>;
}

// Asset Category hierarchy node interface
export interface AssetCategoryHierarchyNode {
  id: string;
  name: string;
  description?: string;
  children: AssetCategoryHierarchyNode[];
}

// Supplier interface
export interface Supplier {
  id: string;
  company?: {
    id: string;
    name: string;
  };
  name: string;
  comments?: string;
  assetCategories?: {
    id: string;
    name: string;
  }[];
  locations?: {
    id: string;
    name: string;
  }[];
  transactionTypes?: {
    id: string;
    name: string;
  }[];
  assetCategoryCount?: number;
  locationCount?: number;
  transactionTypeCount?: number;
  total_assets?: number;
  created_at?: string;
  updated_at?: string;
  created_by?: string;
  updated_by?: string;
  created_by_detail?: {
    id: string;
    name: string;
  };
  updated_by_detail?: {
    id: string;
    name: string;
  };
}

// Supplier create/update input interface
export interface SupplierInput {
  name: string;
  comments?: string;
  description?: string;
  assetCategoryIds?: string[];
  locationIds?: string[];
  transactionTypeIds?: string[];
}

// Supplier pagination response interface
export interface SupplierPaginationResponse {
  count: number;
  limit: number;
  next: string | null;
  previous: string | null;
  results: Supplier[];
}

// Supplier history interfaces
export interface SupplierHistoryChangedBy {
  id: string;
  username: string;
  name: string;
}

export interface SupplierHistoryFieldChange {
  field_name: string;
  field_label: string | null;
  old_value: string;
  new_value: string;
}

export interface SupplierHistoryItem {
  id: string;
  history_id: string;
  history_date: string;
  history_type: string;
  changed_by: SupplierHistoryChangedBy;
  change_reason: string;
  field_changes: SupplierHistoryFieldChange[];
}

export type SupplierHistoryResponse = SupplierHistoryItem[];

// Asset Status history interfaces
export interface AssetStatusHistoryChangedBy {
  id: string;
  username: string;
  name: string;
}

export interface AssetStatusHistoryFieldChange {
  field_name: string;
  field_label: string | null;
  old_value: string;
  new_value: string;
}

export interface AssetStatusHistoryItem {
  id: string;
  history_id: string;
  history_date: string;
  history_type: string;
  changed_by: AssetStatusHistoryChangedBy;
  change_reason: string;
  field_changes: AssetStatusHistoryFieldChange[];
}

export type AssetStatusHistoryResponse = AssetStatusHistoryItem[];

// Site history interfaces
export interface SiteHistoryChangedBy {
  id: string;
  username: string;
  name: string;
}

export interface SiteHistoryFieldChange {
  field_name: string;
  field_label: string | null;
  old_value: string;
  new_value: string;
}

export interface SiteHistoryItem {
  id: string;
  history_id: string;
  history_date: string;
  history_type: string;
  changed_by: SiteHistoryChangedBy;
  change_reason: string | null;
  field_changes: SiteHistoryFieldChange[];
}

export type SiteHistoryResponse = SiteHistoryItem[];

// Location history interfaces
export interface LocationHistoryChangedBy {
  id: string;
  username: string;
  name: string;
}

export interface LocationHistoryFieldChange {
  field_name: string;
  field_label: string | null;
  old_value: string;
  new_value: string;
}

export interface LocationHistoryItem {
  id: string;
  history_id: string;
  history_date: string;
  history_type: string;
  changed_by: LocationHistoryChangedBy;
  change_reason: string | null;
  field_changes: LocationHistoryFieldChange[];
}

export type LocationHistoryResponse = LocationHistoryItem[];

// Department history interfaces
export interface DepartmentHistoryChangedBy {
  id: string;
  username: string;
  name: string;
}

export interface DepartmentHistoryFieldChange {
  field_name: string;
  field_label: string | null;
  old_value: string;
  new_value: string;
}

export interface DepartmentHistoryItem {
  id: string;
  history_id: string;
  history_date: string;
  history_type: string;
  changed_by: DepartmentHistoryChangedBy;
  change_reason: string | null;
  field_changes: DepartmentHistoryFieldChange[];
}

export type DepartmentHistoryResponse = DepartmentHistoryItem[];

// Asset Category history interfaces
export interface AssetCategoryHistoryChangedBy {
  id: string;
  username: string;
  name: string;
}

export interface AssetCategoryHistoryFieldChange {
  field_name: string;
  field_label: string | null;
  old_value: string;
  new_value: string;
}

export interface AssetCategoryHistoryItem {
  id: string;
  history_id: string;
  history_date: string;
  history_type: string;
  changed_by: AssetCategoryHistoryChangedBy;
  change_reason: string | null;
  field_changes: AssetCategoryHistoryFieldChange[];
}

export type AssetCategoryHistoryResponse = AssetCategoryHistoryItem[];

// Asset Condition history interfaces
export interface AssetConditionHistoryChangedBy {
  id: string;
  username: string;
  name: string;
}

export interface AssetConditionHistoryFieldChange {
  field_name: string;
  field_label: string | null;
  old_value: string;
  new_value: string;
}

export interface AssetConditionHistoryItem {
  id: string;
  history_id: string;
  history_date: string;
  history_type: string;
  changed_by: AssetConditionHistoryChangedBy;
  change_reason: string | null;
  field_changes: AssetConditionHistoryFieldChange[];
}

export type AssetConditionHistoryResponse = AssetConditionHistoryItem[];


// Model history interfaces
export interface ModelHistoryChangedBy {
  id: string;
  username: string;
  name: string;
}

export interface ModelHistoryFieldChange {
  field_name: string;
  field_label: string | null;
  old_value: string;
  new_value: string;
}

export interface ModelHistoryItem {
  id: string;
  history_id: string;
  history_date: string;
  history_type: string;
  changed_by: ModelHistoryChangedBy;
  change_reason: string | null;
  field_changes: ModelHistoryFieldChange[];
}

export type ModelHistoryResponse = ModelHistoryItem[];

// Manufacturer history interfaces
export interface ManufacturerHistoryChangedBy {
  id: string;
  username: string;
  name: string;
}

export interface ManufacturerHistoryFieldChange {
  field_name: string;
  field_label: string | null;
  old_value: string;
  new_value: string;
}

export interface ManufacturerHistoryItem {
  id: string;
  history_id: string;
  history_date: string;
  history_type: string;
  changed_by: ManufacturerHistoryChangedBy;
  change_reason: string | null;
  field_changes: ManufacturerHistoryFieldChange[];
}

export type ManufacturerHistoryResponse = ManufacturerHistoryItem[];


export interface AssetStatuses {
  id: string;
  name: string;
  description: string;
  created_at?: string;
  updated_at?: string;
}

export interface AssetCondition {
  id: string;
  name: string;
  description: string;
  created_at?: string;
  updated_at?: string;
}

export interface Users {
  id: string;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  company: string;
  company_name: string;
  department: string | null;
  is_active: boolean;
  reporting_manager: string | null;
}

// Activity Type interface
export interface ActivityType {
  id: string;
  name: string;
  description?: string;
  company: string;
  company_detail?: {
    id: string;
    name: string;
  };
  payment_required: boolean;
  checklist_required: boolean;
  file_upload_required: boolean;
  created_at?: string;
  updated_at?: string;
  created_by?: string;
  updated_by?: string;
  created_by_detail?: UserDropDown;
  updated_by_detail?: UserDropDown;
}

export interface ActivityTypeList {
  count: number;
  next: string | null;
  previous: string | null;
  results: ActivityType[];
}

// User Group interface
export interface UserGroup {
  id: string;
  name: string;
  description?: string;
  company: string;
  users: string[];
  users_count: string;
  users_detail?: {
    id: string;
    name: string;
    email: string;
  }[];
  is_external?: boolean;
  user_count?: number;
  created_at?: string;
  updated_at?: string;
  created_by?: {
    id: string;
    name: string;
  };
  updated_by?: {
    id: string;
    name: string;
  };
}
