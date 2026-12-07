// GridColumnSchema.key must match the corresponding TableHeader.key in headerDetails.
// The schema drives visibility, order, and width only.
// Filter config, render functions, and sort config live in headerDetails.
export type GridColumnSchema = {
  key: string;
  label: string;
  visible: boolean;
  order: number;
  width: number;
  cell_type: string;
  sort_key?: string;
  filter_key?: string;
  filter_type?: string;
  relation_type?: string;
  filter_config?: {
    multiple?: boolean;
    async?: boolean;
    api_datasource?: string;
    label_key?: string;
    value_key?: string;
    [key: string]: unknown;
  };
};

export type GridSchema = {
  name: string;
  label: string;
  pagination: boolean;
  page_size: number;
  enable_multi_filter: boolean;
  content_type: number;
  updated_at: string | null;
  columns: GridColumnSchema[];
};

// Runtime column state derived from schema + user customizations
export type GridColumnState = {
  key: string;
  label: string;
  visible: boolean;
  order: number;
  width: number;
};
