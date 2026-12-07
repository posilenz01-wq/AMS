import { FilterList as FilterListIcon } from '@mui/icons-material';
import { Box } from '@mui/material';
import React, { useMemo, useState } from 'react';
import { useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { RootState } from '../../store';
import {
  useGetWorkflowTransactionsQuery,
  useDeleteWorkflowTransactionMutation,
  WorkflowTransactionFilterParams,
} from '../../store/api/workflowTransactionApi';
import { isErrorWithMessage } from '../../utils/errorUtils';
import ConfirmationDialog from '../common/ConfirmationDialog';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { useToast } from '../common/Toast/ToastProvider';
import { useCompletePaginationNavigation } from '../../utils/autoPaginationNavigation';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import Button from '@/components/common/Button';
import { hasActiveFilters } from '@/utils/helpers';

interface AuthUser {
  id: string;
  username: string;
  email: string;
  role: string;
  is_admin?: boolean;
  is_superuser?: boolean;
}

interface WorkflowTransactionListProps {
  filterByUser?: boolean;
}

const WorkflowTransactionList: React.FC<WorkflowTransactionListProps> = ({
  filterByUser = false,
}) => {
  const navigate = useNavigate();
  const { showToast } = useToast();

  const pagination = useCompletePaginationNavigation(
    navigate,
    '/approval-tasks/workflow-transactions',
    {
      defaultPage: 0,
      defaultRowsPerPage: 10,
      defaultSortDirection: 'desc',
      defaultSortKey: 'submission_date',
    }
  );

  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [transactionToDelete, setTransactionToDelete] = useState<string | null>(null);

  const [deleteTransaction, { isLoading: isDeleting }] = useDeleteWorkflowTransactionMutation();
  const currentUser = useSelector((state: RootState) => state.auth.user) as AuthUser | null;

  const queryParams = useMemo((): Record<string, unknown> => {
    const params: Record<string, unknown> = {
      page: pagination.page + 1,
      limit: pagination.rowsPerPage,
      cf: true,
    };

    if (filterByUser && currentUser?.id) {
      params.initiated_by = currentUser.id;
    }

    Object.entries(pagination.filters).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== '') {
        params[key] = value;
      }
    });

    if (pagination.sortKey) {
      params.ordering =
        pagination.sortDirection === 'desc'
          ? `-${pagination.sortKey}`
          : pagination.sortKey;
    }

    return params;
  }, [
    pagination.page,
    pagination.rowsPerPage,
    pagination.sortKey,
    pagination.sortDirection,
    pagination.filters,
    filterByUser,
    currentUser?.id,
  ]);

  const { data: transactionsData, isLoading, error } = useGetWorkflowTransactionsQuery(
    queryParams as WorkflowTransactionFilterParams
  );

  const transactions = transactionsData?.results || [];
  const totalCount = transactionsData?.count || 0;

  const handleDeleteClick = (id: string | number) => {
    setTransactionToDelete(String(id));
    setDeleteDialogOpen(true);
  };

  const handleDeleteConfirm = async () => {
    if (!transactionToDelete) return;
    try {
      await deleteTransaction(transactionToDelete).unwrap();
      showToast('Workflow transaction deleted successfully', 'success');
    } catch (error) {
      console.error('Error deleting transaction:', error);
      showToast(
        isErrorWithMessage(error)
          ? error.data?.error || 'Failed to delete transaction'
          : 'Failed to delete transaction',
        'error'
      );
    } finally {
      setDeleteDialogOpen(false);
      setTransactionToDelete(null);
    }
  };

  const handleDeleteCancel = () => {
    setDeleteDialogOpen(false);
    setTransactionToDelete(null);
  };

  return (
    <Box>
      <Box sx={{ mb: 2 }}>
        <Button
          variant="outlined"
          color="primary"
          size="small"
          sx={{ height: 40 }}
          startIcon={<FilterListIcon />}
          onClick={pagination.clearFilters}
          disabled={!hasActiveFilters(pagination.filters)}
        >
          Clear Filters
        </Button>
      </Box>

      <TanStackTableViewWithSchema
        data={transactions}
        rowKey={(row: any) => row.id}
        sortKey={pagination.sortKey}
        sortDirection={pagination.sortDirection}
        onSortChange={pagination.handleSortChange}
        page={pagination.page}
        rowsPerPage={pagination.rowsPerPage}
        totalCount={totalCount}
        rowsPerPageOptions={PAGE_SIZE_OPTIONS}
        onPageChange={pagination.handlePageChange}
        onRowsPerPageChange={pagination.handleRowsPerPageChange}
        handleView={(id) => pagination.toDetail(String(id))}
        handleApprovals={(id) => navigate(`/workflow-templates/${id}/approvals`)}
        handleDelete={handleDeleteClick}
        loading={isLoading}
        permissionModule="workflow"
        entity="workflow_transaction"
        enableAPIConfig={true}
        onFilterChange={
          ((keyOrUpdates: string | Record<string, unknown>, value?: unknown) => {
            if (typeof keyOrUpdates === 'string') {
              pagination.handleFilterChange(keyOrUpdates, value);
            } else {
              pagination.handleFilterChange(keyOrUpdates);
            }
          }) as {
            (key: string, value: unknown): void;
            (updates: Record<string, unknown>): void;
          }
        }
        filterValues={pagination.filters}
        fallbackHeaders={[]}
      />

      <ConfirmationDialog
        open={deleteDialogOpen}
        title="Delete Workflow Transaction"
        message="Are you sure you want to delete this workflow transaction? This action cannot be undone."
        confirmText="Delete"
        cancelText="Cancel"
        onConfirm={handleDeleteConfirm}
        onCancel={handleDeleteCancel}
      />
    </Box>
  );
};

export default WorkflowTransactionList;
