import React, { useState } from 'react';
import {
  Alert,
  Box,
  CircularProgress,
  Link,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  Typography,
} from '@mui/material';

import Images from '@/assets/Images';
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants';
import { formatDate as formatDateUtil } from '@/utils/formatters';

interface HistoryFieldChange {
  field_name: string;
  field_label?: string;
  old_value: string | null;
  new_value: string | null;
  changed_by: string;
  change_reason?: string;
  history_date: string;
}

interface CommonHistoryProps {
  title: string;
  loading: boolean;
  error: string | null;
  backToListing: () => void;
  fieldChanges: HistoryFieldChange[];
  emptyMessage: string;
}

const CommonHistory: React.FC<CommonHistoryProps> = ({
  title,
  loading,
  error,
  backToListing,
  fieldChanges,
  emptyMessage,
}) => {
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(DEFAULT_PAGE_SIZE);

  const formatDate = (dateString: string) => formatDateUtil(dateString, 'M/d/yyyy, h:mm:ss a', dateString);

  const paginatedFieldChanges = fieldChanges.slice(
    page * rowsPerPage,
    page * rowsPerPage + rowsPerPage
  );

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={backToListing} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        {title}
      </h3>

      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft" />
          <div className="gridHeadRight" />
        </div>

        <div className="gridWrapper">
          {loading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
              <CircularProgress />
            </Box>
          ) : error ? (
            <Alert severity="error">{error}</Alert>
          ) : fieldChanges.length === 0 ? (
            <Box sx={{ p: 3, textAlign: 'center' }}>
              <Typography variant="body1" color="text.secondary">
                {emptyMessage}
              </Typography>
            </Box>
          ) : (
            <>
              <TableContainer component={Paper}>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>
                        <strong>Field Name</strong>
                      </TableCell>
                      <TableCell>
                        <strong>Old Value</strong>
                      </TableCell>
                      <TableCell>
                        <strong>New Value</strong>
                      </TableCell>
                      <TableCell>
                        <strong>Changed By</strong>
                      </TableCell>
                      <TableCell>
                        <strong>Change Reason</strong>
                      </TableCell>
                      <TableCell>
                        <strong>Date</strong>
                      </TableCell>
                    </TableRow>
                  </TableHead>

                  <TableBody>
                    {paginatedFieldChanges.map((change, index) => (
                      <TableRow key={`${change.field_name}-${index}`}>
                        <TableCell>
                          {change.field_label ??
                            change.field_name
                              .split('_')
                              .map(
                                word =>
                                  word.charAt(0).toUpperCase() +
                                  word.slice(1).toLowerCase()
                              )
                              .join(' ')}
                        </TableCell>

                        <TableCell>{change.old_value || '-'}</TableCell>
                        <TableCell>{change.new_value || '-'}</TableCell>
                        <TableCell>{change.changed_by}</TableCell>
                        <TableCell>{change.change_reason || '-'}</TableCell>
                        <TableCell>
                          {formatDate(change.history_date)}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>

              <TablePagination
                rowsPerPageOptions={PAGE_SIZE_OPTIONS}
                component="div"
                count={fieldChanges.length}
                rowsPerPage={rowsPerPage}
                page={page}
                onPageChange={(_, newPage) => setPage(newPage)}
                onRowsPerPageChange={event => {
                  setRowsPerPage(parseInt(event.target.value, 10));
                  setPage(0);
                }}
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default CommonHistory;