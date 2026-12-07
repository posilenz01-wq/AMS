import React from 'react';
import {
  Box,
  IconButton,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  Typography,
  Tooltip,
  Chip,
  TableSortLabel,
  TextField,
  InputAdornment,
  CircularProgress,
} from '@mui/material';
import {
  Visibility as VisibilityIcon,
  Search as SearchIcon,
  Close as CloseIcon,
} from '@mui/icons-material';

import { DISPOSAL_STATUS, PAGE_SIZE_OPTIONS } from '../../config/constants';
import {
  DisposalAssetDetails,
  DisposalRequestsResult,
} from '@/store/slices/assetDisposalSlice';

/* -------------------------------- types -------------------------------- */

export type ColumnKey =
  | 'assetId'
  | 'assetName'
  | 'disposalMethod'
  | 'requestedBy'
  | 'date'
  | 'status';

export type SortDirection = 'asc' | 'desc';
export type ColumnFilters = Record<ColumnKey, string>;

interface SimpleDisposalListProps {
  disposalRequests: DisposalRequestsResult[] | null;
  pagination: {
    count: number;
    next: string | null;
    previous: string | null;
  };
  loading?: boolean;

  page: number; // 0-based (MUI)
  rowsPerPage: number;

  onPageChange: (event: unknown, newPage: number) => void;
  onRowsPerPageChange: (rowsPerPage: number) => void;

  searchTerm: string;
  onSearchTermChange: (value: string) => void;

  columnFilters: ColumnFilters;
  onColumnFilterChange: (column: ColumnKey, value: string) => void;

  sortKey: ColumnKey;
  sortDirection: SortDirection;
  onSortChange: (column: ColumnKey) => void;

  onViewDetails: (id: string) => void;
}

/* ------------------------------ component ------------------------------ */

const SimpleDisposalList: React.FC<SimpleDisposalListProps> = ({
  disposalRequests,
  pagination,
  loading = false,

  page,
  rowsPerPage,
  onPageChange,
  onRowsPerPageChange,

  searchTerm,
  onSearchTermChange,

  columnFilters,
  onColumnFilterChange,

  sortKey,
  sortDirection,
  onSortChange,

  onViewDetails,
}) => {
  const [activeFilterColumns, setActiveFilterColumns] =
    React.useState<Partial<Record<ColumnKey, boolean>>>({});

  /* ----------------------------- helpers ----------------------------- */

  const getStatusChipProps = (status: string) => {
    switch (status) {
      case DISPOSAL_STATUS.DRAFT:
        return { label: 'Draft', color: 'info' as const };
      case DISPOSAL_STATUS.PENDING:
        return { label: 'Pending', color: 'warning' as const };
      case DISPOSAL_STATUS.APPROVED:
        return { label: 'Approved', color: 'success' as const };
      case DISPOSAL_STATUS.REJECTED:
        return { label: 'Rejected', color: 'error' as const };
      case DISPOSAL_STATUS.COMPLETED:
        return { label: 'Completed', color: 'primary' as const };
      case DISPOSAL_STATUS.CANCELLED:
        return { label: 'Cancelled', color: 'default' as const };
      default:
        return { label: status, color: 'default' as const };
    }
  };

  const handleShowFilter = (column: ColumnKey) => {
    setActiveFilterColumns((prev) => ({ ...prev, [column]: true }));
  };

  const handleHideFilter = (column: ColumnKey) => {
    setActiveFilterColumns((prev) => ({ ...prev, [column]: false }));
    onColumnFilterChange(column, '');
  };

  const handleRowsChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    onRowsPerPageChange(Number(event.target.value));
  };

  /* --------------------------- header cell --------------------------- */

  const renderHeaderCell = (
    column: ColumnKey,
    label: string,
    sx?: Record<string, unknown>
  ) => {
    const isActive = Boolean(activeFilterColumns[column]);

    return (
      <TableCell sx={sx} key={column}>
        {isActive ? (
          <TextField
            fullWidth
            size="small"
            autoFocus
            value={columnFilters[column]}
            placeholder={`Search ${label.toLowerCase()}...`}
            onChange={(e) =>
              onColumnFilterChange(column, e.target.value)
            }
            InputProps={{
              endAdornment: columnFilters[column] ? (
                <InputAdornment position="end">
                  <IconButton
                    size="small"
                    onClick={() => handleHideFilter(column)}
                  >
                    <CloseIcon fontSize="small" />
                  </IconButton>
                </InputAdornment>
              ) : undefined,
            }}
          />
        ) : (
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}
          >
            <TableSortLabel
              active={sortKey === column}
              direction={sortKey === column ? sortDirection : 'asc'}
              onClick={() => onSortChange(column)}
            >
              {label}
            </TableSortLabel>

            <IconButton
              size="small"
              onClick={() => handleShowFilter(column)}
              color={columnFilters[column] ? 'primary' : 'default'}
            >
              <SearchIcon fontSize="small" />
            </IconButton>
          </Box>
        )}
      </TableCell>
    );
  };

  /* ------------------------------ columns ------------------------------ */

  const columns = [
    {
      key: 'assetId',
      label: 'Asset Tag',
      sx: { minWidth: 120 },
      render: (_: DisposalRequestsResult, details: DisposalAssetDetails[]) =>
        details[0]?.asset_detail?.asset_tag ?? '-',
    },
    {
      key: 'assetName',
      label: 'Asset Name',
      sx: { minWidth: 180 },
      render: (_: DisposalRequestsResult, details: DisposalAssetDetails[]) =>
        details.length <= 1
          ? details[0]?.asset_detail?.asset_name ?? 'No Assets'
          : details.map((d, i) => (
              <Typography key={d.id || i} variant="body2">
                {d.asset_detail?.asset_name ?? '-'}
              </Typography>
            )),
    },
    {
      key: 'disposalMethod',
      label: 'Disposal Method',
      sx: { minWidth: 180, display: { xs: 'none', md: 'table-cell' } },
      render: (_: DisposalRequestsResult, details: DisposalAssetDetails[]) =>
        details.length <= 1
          ? details[0]?.reason ?? '-'
          : details.map((d, i) => (
              <Typography key={d.id || i} variant="body2">
                {d.reason}
              </Typography>
            )),
    },
    {
      key: 'requestedBy',
      label: 'Requested By',
      sx: { display: { xs: 'none', sm: 'table-cell' }, minWidth: 160 },
      render: (request) => (
        <>
          {request?.created_by_detail?.name || 'Unknown'}
        </>
      )
    },
    {
      key: 'date',
      label: 'Date',
      sx: { minWidth: 140, display: { xs: 'none', sm: 'table-cell' } },
      render: (_: DisposalRequestsResult, details: DisposalAssetDetails[]) =>
        details.length <= 1
          ? details[0]?.disposal_date
            ? new Date(details[0].disposal_date).toLocaleDateString()
            : '-'
          : details.map((d, i) => (
              <Typography key={d.id || i} variant="body2">
                {new Date(d.disposal_date).toLocaleDateString()}
              </Typography>
            )),
    },
    {
      key: 'status',
      label: 'Status',
      sx: { minWidth: 140 },
      render: (request: DisposalRequestsResult) =>
        request.status ? (
          <Chip size="small" {...getStatusChipProps(request.status)} />
        ) : null,
    },
  ] as const;

  /* ------------------------------ render ------------------------------ */

  return (
    <Box>
      {/* Global search above table */}
      <Box mb={2} display="flex" justifyContent="flex-end">
        <TextField
          size="small"
          label="Search"
          value={searchTerm}
          onChange={(e) => onSearchTermChange(e.target.value)}
          InputProps={{
            endAdornment: searchTerm ? (
              <InputAdornment position="end">
                <IconButton size="small" onClick={() => onSearchTermChange('')}>
                  <CloseIcon fontSize="small" />
                </IconButton>
              </InputAdornment>
            ) : undefined,
          }}
        />
      </Box>

      <TableContainer component={Paper} sx={{ maxHeight: 600 }}>
        <Table stickyHeader sx={{ minWidth: 900 }}>
          <TableHead>
            <TableRow>
              {columns.map((col) =>
                renderHeaderCell(col.key, col.label, col.sx)
              )}
              <TableCell align="right" sx={{ minWidth: 120 }}>
                Actions
              </TableCell>
            </TableRow>
          </TableHead>

          <TableBody>
            {loading ? (
              <TableRow>
                <TableCell colSpan={columns.length + 1} align="center">
                  <CircularProgress size={28} />
                </TableCell>
              </TableRow>
            ) : !disposalRequests?.length ? (
              <TableRow>
                <TableCell colSpan={columns.length + 1} align="center">
                  <Typography>No disposal requests found</Typography>
                </TableCell>
              </TableRow>
            ) : (
              disposalRequests.map((request) => {
                const details =
                  (request.details as DisposalAssetDetails[]) ?? [];

                return (
                  <TableRow key={request.id} hover>
                    {columns.map((col) => (
                      <TableCell key={col.key} sx={col.sx}>
                        {col.render(request, details)}
                      </TableCell>
                    ))}

                    <TableCell align="right">
                      <Tooltip title="View">
                        <IconButton
                          size="small"
                          color="primary"
                          onClick={() =>
                            request.id && onViewDetails(request.id)
                          }
                        >
                          <VisibilityIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </TableContainer>

      <TablePagination
        component="div"
        rowsPerPageOptions={PAGE_SIZE_OPTIONS}
        count={pagination?.count ?? 0}
        page={page} // 0-based
        rowsPerPage={rowsPerPage}
        onPageChange={onPageChange}
        onRowsPerPageChange={handleRowsChange}
      />
    </Box>
  );
};

export default SimpleDisposalList;