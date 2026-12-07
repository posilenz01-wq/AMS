import React from 'react';
import { TransferRequest } from '@/services/assetTransferService';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';

/* ===================== Types ===================== */

interface Props {
  transfers: TransferRequest[];
  pagination: { totalCount: number };
  onViewDetails: (id: string) => void;
  loading?: boolean;
  page: number;
  rowsPerPage: number;
  onPageChange: (page: number) => void;
  onRowsPerPageChange: (rowsPerPage: number) => void;
  sortKey: string | null;
  sortDirection: 'asc' | 'desc';
  onSortChange: (column: string) => void;
  onFilterChange?: {
    (key: string, value: unknown): void;
    (updates: Record<string, unknown>): void;
  };
  filterValues?: Record<string, unknown>;
}

/* ===================== Component ===================== */

const SimpleTransferList: React.FC<Props> = ({
  transfers,
  pagination,
  onViewDetails,
  loading = false,
  page,
  rowsPerPage,
  onPageChange,
  onRowsPerPageChange,
  sortKey,
  sortDirection,
  onSortChange,
  onFilterChange,
  filterValues = {},
}) => (
  <TanStackTableViewWithSchema
    data={transfers}
    sortKey={sortKey}
    sortDirection={sortDirection}
    onSortChange={onSortChange}
    page={page}
    rowsPerPage={rowsPerPage}
    totalCount={pagination.totalCount}
    rowsPerPageOptions={PAGE_SIZE_OPTIONS}
    onPageChange={onPageChange}
    onRowsPerPageChange={onRowsPerPageChange}
    handleView={(id) => {
      const transfer = transfers.find((t) => t.id === id);
      if (transfer?.transfer_request) {
        onViewDetails(transfer.transfer_request);
      }
    }}
    loading={loading}
    emptyMessage="No transfer requests found"
    permissionModule="asset_transfer"
    entity="asset_transfer"
    enableAPIConfig={true}
    fallbackHeaders={[]}
    onFilterChange={onFilterChange}
    filterValues={filterValues}
  />
);

export default SimpleTransferList;