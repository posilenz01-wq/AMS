import React from 'react';

export type TreeOption = {
  id: string;
  name: string;
  children?: TreeOption[];
  parent_id?: string;
};

export type ConfirmDeleteDialogProps = {
  open: boolean;
  title?: string;
  message?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  disableBackdropClose?: boolean;
  disableEscapeKeyDown?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
};

export type ConfirmDeleteDialogConfig = Omit<
  ConfirmDeleteDialogProps,
  'open' | 'onCancel' | 'onConfirm'
>;

export type TableHeader<T> = {
  key: string;
  label: string;
  type?: 'select' | 'text' | 'dropdown' | 'tree' | 'autocomplete' | 'datePicker' | 'date' | 'number' | 'numberRange';
  align?: 'left' | 'center' | 'right';
  width?: number | string;
  minWidth?: number | string;
  render?: (row: T, rowIndex: number) => React.ReactNode;
  sortable?: boolean;
  sortKey?: string;
  filterValue?:
    | string
    | number
    | boolean
    | Array<string | number>
    | [string, string]
    | { operator: string; value: number | undefined }
    | null;
  onFilterChange?: (
    value:
      | string
      | number
      | boolean
      | Array<string | number>
      | [string, string]
      | { operator: string; value: number | undefined }
      | null
  ) => void;
  filterPlaceholder?: string;
  filterMultiple?: boolean;
  dropdownOptions?: { label: string; value: string | number }[];
  treeOptions?: TreeOption[];
  filterInputValue?: string;
  onFilterInputChange?: (value: string) => void;
  filterLoading?: boolean;
  onFilterScrollEnd?: () => void;
  filterSearchValue?: string;
  onFilterSearchChange?: (value: string) => void;
  menuWidth?: number | string;
  minMenuWidth?: number | string;
  maxMenuWidth?: number | string;
  filterAllLabel?: string;
};

export type TableViewProps<T> = {
  title?: string;
  data: T[];
  headerDetails: TableHeader<T>[];
  loading?: boolean;
  errorMessage?: string;
  emptyMessage?: React.ReactNode;
  rowKey?: (row: T, rowIndex: number) => React.Key;
  onRowClick?: (row: T) => void;
  maxHeight?: number | string;
  minWidth?: number | string;
  renderToolbar?: React.ReactNode;
  sortKey?: string | null;
  sortDirection?: 'asc' | 'desc';
  onSortChange?: (sortKey: string) => void;
  page?: number;
  rowsPerPage?: number;
  totalCount?: number;
  rowsPerPageOptions?: number[];
  onPageChange?: (page: number) => void;
  onRowsPerPageChange?: (rowsPerPage: number) => void;
  disablePagination?: boolean;
  handleView?: (id: string | number) => void;
  handleEdit?: (id: string | number) => void;
  handleDelete?: (id: string | number) => void;
  confirmDelete?: ConfirmDeleteDialogConfig;
  permissionModule?: string;
};
