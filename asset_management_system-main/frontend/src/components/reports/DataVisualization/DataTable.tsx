import React from 'react';
import {
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
  Box,
  useTheme,
  TablePagination,
  Tooltip,
  IconButton
} from '@mui/material';
import { GetApp as DownloadIcon } from '@mui/icons-material';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';

export interface Column {
  id: string;
  label: string;
  align?: 'left' | 'right' | 'center';
  format?: (value: any) => string | React.ReactNode;
  width?: string;
  tooltip?: string;
}

export interface DataTableProps {
  title?: string;
  columns: Column[];
  data: Record<string, any>[];
  height?: number | string;
  onExport?: () => void;
  showPagination?: boolean;
  emptyMessage?: string;

  // Server-side pagination props
  page?: number;
  rowsPerPage?: number;
  totalCount?: number;
  onPageChange?: (newPage: number) => void;
  onRowsPerPageChange?: (newPageSize: number) => void;
}

const DataTable: React.FC<DataTableProps> = ({
  title,
  columns,
  data,
  height = 400,
  onExport,
  showPagination = true,
  emptyMessage = 'No data available',
  page = 1,
  rowsPerPage = 10,
  totalCount,
  onPageChange,
  onRowsPerPageChange
}) => {
  const theme = useTheme();

  return (
    <Paper
      elevation={0}
      sx={{
        width: '100%',
        borderRadius: 2,
        border: `1px solid ${theme.palette.divider}`,
        overflow: 'hidden',
      }}
    >
      {title && (
        <Box
          sx={{
            p: 2,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            borderBottom: `1px solid ${theme.palette.divider}`,
          }}
        >
          <Typography variant="h6">{title}</Typography>
          {onExport && (
            <Tooltip title="Export data">
              <IconButton onClick={onExport} size="small">
                <DownloadIcon />
              </IconButton>
            </Tooltip>
          )}
        </Box>
      )}

      <TableContainer sx={{ maxHeight: height }}>
        <Table stickyHeader aria-label="data table">
          <TableHead>
            <TableRow>
              {columns.map((column) => (
                <TableCell
                  key={column.id}
                  align={column.align || 'left'}
                  style={{ width: column.width }}
                  sx={{
                    backgroundColor: theme.palette.background.paper,
                    fontWeight: 'bold',
                  }}
                >
                  {column.tooltip ? (
                    <Tooltip title={column.tooltip}>
                      <span>{column.label}</span>
                    </Tooltip>
                  ) : (
                    column.label
                  )}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>

          <TableBody>
            {data.length > 0 ? (
              data.map((row, index) => (
                <TableRow hover key={index}>
                  {columns.map((column) => {
                    const value = row[column.id];
                    return (
                      <TableCell key={column.id} align={column.align || 'left'}>
                        {column.format ? column.format(value) : value}
                      </TableCell>
                    );
                  })}
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell colSpan={columns.length} align="center">
                  <Typography variant="body2" color="text.secondary" sx={{ py: 2 }}>
                    {emptyMessage}
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>

      {showPagination && totalCount && totalCount > 0 && (
        <TablePagination
          rowsPerPageOptions={PAGE_SIZE_OPTIONS}
          component="div"
          count={totalCount}
          rowsPerPage={rowsPerPage}
          page={page - 1} // TablePagination is zero-indexed
          onPageChange={(event, newPage) => onPageChange?.(newPage + 1)}
          onRowsPerPageChange={(event) =>
            onRowsPerPageChange?.(parseInt(event.target.value, 10))
          }
        />
      )}
    </Paper>
  );
};

export default DataTable;