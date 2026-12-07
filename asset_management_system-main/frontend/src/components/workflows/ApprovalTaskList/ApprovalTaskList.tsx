import {
  Block as BlockIcon,
  Cancel as CancelIcon,
  CheckCircle as CheckCircleIcon,
  FilterList as FilterListIcon,
  PersonAdd as PersonAddIcon,
  Visibility as VisibilityIcon,
  Warning as WarningIcon,
} from '@mui/icons-material';
import {
  Alert,
  Box,
  Checkbox,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import { format, parseISO } from 'date-fns';
import React, { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import {
  ApprovalTask,
  ApprovalTaskFilterParams,
  BulkActionResponse,
  useApproveTaskMutation,
  useBulkApproveTasksMutation,
  useBulkRejectTasksMutation,
  useCancelTaskMutation,
  useGetApprovalTasksQuery,
  useGetOverrideUsersQuery,
  useReassignTaskMutation,
  useRejectTaskMutation,
} from '../../../store/api/approvalTaskApi';
import { TanStackTableViewWithSchema } from '@/components/common/Table';
import type { TableHeader } from '@/components/common/Table/table.types';
import { BULK_ACTION_LIMIT_MESSAGE, BULK_ACTION_MAX_TASKS, PAGE_SIZE_OPTIONS } from '@/config/constants';
import Button from '@/components/common/Button';
import { hasActiveFilters } from '@/utils/helpers';
import { useGetRolesQuery } from '../../../store/api/workflowApprovalApi';
import { usePermissions } from '@/contexts/PermissionsContext';
import { parseApiError } from '@/utils/apiFieldErrors';
import toast from '@/utils/toast';

interface ApprovalTaskListProps {
  onViewTask?: (taskId: string) => void;
  initialFilters?: Partial<ApprovalTaskFilterParams>;
  showCheckboxSelect?: boolean;
  useUrlNavigation?: boolean;
  hideFilters?: boolean;
}

const APPROVAL_TASK_FILTER_ALIASES: Record<string, keyof ApprovalTaskFilterParams> = {
  id__exact: 'id',
  workflow_transaction__transaction_id__icontains: 'transaction_id',
  workflow_transaction__workflow_template__name__icontains: 'form_name',
  workflow_transaction__workflow_template__entity_type__icontains: 'category',
  workflow_transaction__workflow_template__event_type__icontains: 'event_type',
  workflow_transaction__submission_date__gte: 'date_from',
  workflow_transaction__submission_date__lte: 'date_to',
  completed_date__gte: 'completed_date_from',
  completed_date__lte: 'completed_date_to',
};

// Bulk actions on the selected tasks: only approve and reject (no bulk reassignment)
type BulkAction = 'approve' | 'reject';

const BULK_ACTION_DONE: Record<BulkAction, string> = {
  approve: 'approved',
  reject: 'rejected',
};

const normalizeApprovalTaskFilterKey = (key: string): string =>
  APPROVAL_TASK_FILTER_ALIASES[key] ?? key;

const ApprovalTaskList: React.FC<ApprovalTaskListProps> = ({
  onViewTask,
  initialFilters,
  showCheckboxSelect = false,
  useUrlNavigation = false,
  hideFilters = false,
}) => {
  const navigate = useNavigate();

  const { handleFilterChange, ...pagination } = useCompletePaginationNavigation(navigate, '/approval-tasks', {
    defaultPage: 0,
    defaultRowsPerPage: 10,
    defaultSortDirection: 'desc',
    defaultSortKey: 'assigned_date',
  });

  const [approveDialogOpen, setApproveDialogOpen] = useState(false);
  const [rejectDialogOpen, setRejectDialogOpen] = useState(false);
  const [reassignDialogOpen, setReassignDialogOpen] = useState(false);
  const [cancelDialogOpen, setCancelDialogOpen] = useState(false);
  const [bulkDialogOpen, setBulkDialogOpen] = useState(false);
  const [bulkAction, setBulkAction] = useState<BulkAction>('approve');
  const [bulkActionResult, setBulkActionResult] = useState<BulkActionResponse | null>(null);
  const [comments, setComments] = useState('');
  const [selectedTaskId, setSelectedTaskId] = useState<string>('');
  const [newApprover, setNewApprover] = useState<string>('');
  const [reassignReason, setReassignReason] = useState<string>('');
  const [reassignError, setReassignError] = useState<string>('');
  const [selectedRows, setSelectedRows] = useState<Set<string>>(new Set());

  // Apply initial filters (e.g. status from tab) when they change
  const initialFiltersKey = JSON.stringify(initialFilters);
  React.useEffect(() => {
    if (!initialFilters) return;
    Object.entries(initialFilters).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        handleFilterChange(key, value as string);
      } else if (key === 'status') {
        handleFilterChange(key, '');
      }
    });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialFiltersKey]);

  const queryParams = useMemo(() => {
    const params: Record<string, unknown> = {
      page: pagination.page + 1,
      limit: pagination.rowsPerPage,
      cf: true,
      ordering: pagination.sortKey
        ? pagination.sortDirection === 'desc'
          ? `-${pagination.sortKey}`
          : pagination.sortKey
        : '-assigned_date',
    };

    // Include initial filters (tab-level status)
    if (initialFilters) {
      Object.entries(initialFilters).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
          params[key] = value;
        }
      });
    }

    // Include URL filters (may override initialFilters for user-driven changes)
    Object.entries(pagination.filters).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== '') {
        params[normalizeApprovalTaskFilterKey(key)] = value;
      }
    });

    // Remove status if undefined (All Tasks tab)
    if (!params.status) {
      delete params.status;
    }

    return params;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    pagination.page,
    pagination.rowsPerPage,
    pagination.sortKey,
    pagination.sortDirection,
    // eslint-disable-next-line react-hooks/exhaustive-deps
    JSON.stringify(pagination.filters),
    initialFiltersKey,
  ]);

  const { data: tasksData, isLoading, error, refetch } = useGetApprovalTasksQuery(queryParams as any);
  const { data: rolesData } = useGetRolesQuery();
  // Only users with the "Override task" permission can be selected for reassignment
  const { data: userData } = useGetOverrideUsersQuery(undefined, { refetchOnMountOrArgChange: true });
  
  const [approveTask, { isLoading: isApproving }] = useApproveTaskMutation();
  const [rejectTask, { isLoading: isRejecting }] = useRejectTaskMutation();
  const [reassignTask, { isLoading: isReassigning }] = useReassignTaskMutation();
  const [cancelTask, { isLoading: isCancelling }] = useCancelTaskMutation();
  const [bulkApproveTasks, { isLoading: isBulkApproving }] = useBulkApproveTasksMutation();
  const [bulkRejectTasks, { isLoading: isBulkRejecting }] = useBulkRejectTasksMutation();
  const isBulkActionInProgress = isBulkApproving || isBulkRejecting;
  const roles = rolesData ?? [];
  const { hasActionPermission } = usePermissions();
  // "Override task" permission: allows cancelling the workflow of any open task
  const canOverrideTasks = hasActionPermission('workflow', 'override');
  const isActionInProgress = isApproving || isRejecting || isReassigning || isCancelling;

  const tasks = tasksData?.results || [];
  const totalCount = tasksData?.count || 0;

  // Selection is per page: start again when the page, page size, sort, filters or tab change
  React.useEffect(() => {
    setSelectedRows(new Set());
  }, [queryParams]);

  // Drop selected tasks that are no longer pending on this page (e.g. approved with the row action)
  React.useEffect(() => {
    setSelectedRows((prev) => {
      if (prev.size === 0) return prev;
      const pendingOnPage = new Set(
        (tasksData?.results ?? []).filter((t) => t.status === 'pending').map((t) => t.id)
      );
      const next = new Set(Array.from(prev).filter((id) => pendingOnPage.has(id)));
      return next.size === prev.size ? prev : next;
    });
  }, [tasksData]);

  // "Select all" ticks at most BULK_ACTION_MAX_TASKS pending tasks of this page
  const pendingIds = tasks.filter((t) => t.status === 'pending').map((t) => t.id);
  const selectAllCount = Math.min(pendingIds.length, BULK_ACTION_MAX_TASKS);
  const selectedPendingCount = pendingIds.filter((id) => selectedRows.has(id)).length;
  const allPendingSelected = selectAllCount > 0 && selectedPendingCount >= selectAllCount;
  const somePendingSelected = selectedPendingCount > 0;
  const isSelectionLimitReached = selectedRows.size >= BULK_ACTION_MAX_TASKS;

  const handleViewTask = (taskId: string | number) => {
    const id = String(taskId);
    if (onViewTask) {
      onViewTask(id);
    } else {
      pagination.toDetail(id);
    }
  };

  const handleApproveTask = async () => {
    try {
      await approveTask({ id: selectedTaskId, comments }).unwrap();
      setApproveDialogOpen(false);
      setComments('');
      setSelectedTaskId('');
      refetch();
    } catch (err) {
      console.error('Error approving task:', err);
    }
  };

  const handleRejectTask = async () => {
    try {
      await rejectTask({ id: selectedTaskId, comments }).unwrap();
      setRejectDialogOpen(false);
      setComments('');
      setSelectedTaskId('');
      refetch();
    } catch (err) {
      console.error('Error rejecting task:', err);
    }
  };

  // Role tasks are reassigned to a role, user tasks to a user with the Override task permission
  const selectedTask = tasks.find((t) => t.id === selectedTaskId);
  const isRoleTask = selectedTask?.approval_level?.approval_mode === 'user_role';

  const handleReassignTask = async () => {
    try {
      setReassignError('');
      await reassignTask({
        id: selectedTaskId,
        reason: reassignReason,
        ...(isRoleTask ? { assigned_to_role: newApprover } : { assigned_to_user: newApprover }),
      }).unwrap();
      setReassignDialogOpen(false);
      setNewApprover('');
      setReassignReason('');
      setSelectedTaskId('');
      refetch();
    } catch (err) {
      console.error('Error reassigning task:', err);
      const { fieldErrors, message } = parseApiError(err);
      setReassignError(message || Object.values(fieldErrors)[0] || 'Failed to reassign the task.');
    }
  };

  const handleCancelTask = async () => {
    try {
      await cancelTask({ id: selectedTaskId, comments }).unwrap();
      setCancelDialogOpen(false);
      setComments('');
      setSelectedTaskId('');
      refetch();
    } catch (err) {
      console.error('Error cancelling task:', err);
    }
  };

  const openBulkDialog = (action: BulkAction) => {
    setComments('');
    setBulkActionResult(null);
    setBulkAction(action);
    setBulkDialogOpen(true);
  };

  const closeBulkDialog = () => {
    setBulkDialogOpen(false);
    setComments('');
  };

  const handleBulkAction = async () => {
    const ids = Array.from(selectedRows);
    try {
      // Each task is processed on its own: failed tasks stay pending in the list
      const result = bulkAction === 'reject'
        ? await bulkRejectTasks({ ids, comments: comments.trim() }).unwrap()
        : await bulkApproveTasks({ ids, comments }).unwrap();
      setSelectedRows(new Set());
      refetch();
      if (result.failed_count === 0) {
        closeBulkDialog();
        toast.success(
          `${result.succeeded_count} ${result.succeeded_count === 1 ? 'task' : 'tasks'} ${BULK_ACTION_DONE[bulkAction]} successfully.`
        );
      } else {
        // Keep the dialog open to show which tasks could not be processed and why
        setBulkActionResult(result);
      }
    } catch (err) {
      console.error(`Error in bulk ${bulkAction}:`, err);
    }
  };

  const handleSelectTask = (taskId: string) => {
    if (!selectedRows.has(taskId) && isSelectionLimitReached) {
      toast.warning(BULK_ACTION_LIMIT_MESSAGE);
      return;
    }
    setSelectedRows((prev) => {
      const next = new Set(prev);
      if (next.has(taskId)) next.delete(taskId);
      else next.add(taskId);
      return next;
    });
  };

  const handleSelectAll = () => {
    if (allPendingSelected) {
      setSelectedRows(new Set());
      return;
    }
    // Keep the tasks already ticked, then add pending tasks in page order up to the limit
    const next = new Set(pendingIds.filter((id) => selectedRows.has(id)));
    for (const id of pendingIds) {
      if (next.size >= BULK_ACTION_MAX_TASKS) break;
      next.add(id);
    }
    setSelectedRows(next);
    if (pendingIds.length > BULK_ACTION_MAX_TASKS) {
      toast.info(
        `${next.size} of ${pendingIds.length} pending tasks on this page were selected. ${BULK_ACTION_LIMIT_MESSAGE}`
      );
    }
  };

  const renderTaskActions = (task: ApprovalTask) => (
    <Stack direction="row" spacing={1} justifyContent="center" onClick={(e) => e.stopPropagation()}>
      <Tooltip title="View Details">
        <IconButton size="small" onClick={() => handleViewTask(task.id)}>
          <VisibilityIcon fontSize="small" />
        </IconButton>
      </Tooltip>
      {task.status === 'pending' && (
        <>
          <Tooltip title="Approve">
            <IconButton
              size="small"
              color="success"
              onClick={() => { setSelectedTaskId(task.id); setApproveDialogOpen(true); }}
              disabled={isActionInProgress}
            >
              <CheckCircleIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Reject">
            <IconButton
              size="small"
              color="error"
              onClick={() => { setSelectedTaskId(task.id); setRejectDialogOpen(true); }}
              disabled={isActionInProgress}
            >
              <CancelIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Reassign">
            <IconButton
              size="small"
              onClick={() => {
                setSelectedTaskId(task.id);
                setNewApprover('');
                setReassignError('');
                setReassignDialogOpen(true);
              }}
              disabled={isActionInProgress}
            >
              <PersonAddIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          {canOverrideTasks && (
            <Tooltip title="Cancel Workflow">
              <IconButton
                size="small"
                color="warning"
                onClick={() => { setSelectedTaskId(task.id); setCancelDialogOpen(true); }}
                disabled={isActionInProgress}
              >
                <BlockIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
        </>
      )}
    </Stack>
  );

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ p: 3 }}>
        <Typography color="error" variant="h6">
          Error loading approval tasks
        </Typography>
      </Box>
    );
  }

  return (
    <Box>
        <Box sx={{ mb: 2 }}>
          <Button
            variant="outlined"
            color="primary"
            size="small"
            sx={{ height: 40 }}
            startIcon={<FilterListIcon />}
            onClick={() => {
              // Atomic reset: null out every current filter key and apply
              // tab-level initial filters (e.g. status) in a single update,
              // so it cannot race with a separate clearFilters() call.
              const updates: Record<string, unknown> = {};
              Object.keys(pagination.filters).forEach((key) => {
                updates[key] = null;
              });
              if (initialFilters) {
                Object.entries(initialFilters).forEach(([key, value]) => {
                  if (value !== undefined && value !== null && value !== '' && value !== 'all') {
                    updates[key] = value;
                  }
                });
              }
              handleFilterChange(updates);
            }}
            disabled={(() => {
              const tabFilterKeys = initialFilters
                ? Object.keys(initialFilters).filter((k) => {
                    const v = (initialFilters as Record<string, unknown>)[k];
                    return v !== undefined && v !== null && v !== '' && v !== 'all';
                  })
                : [];
              const userFilters = Object.fromEntries(
                Object.entries(pagination.filters).filter(([k]) => !tabFilterKeys.includes(k))
              );
              return !hasActiveFilters(userFilters);
            })()}
          >
            Clear Filters
          </Button>
        </Box>

      {/* Bulk action bar */}
      {showCheckboxSelect && (
        <Box sx={{ mb: 2, display: 'flex', alignItems: 'center', gap: 2, flexWrap: 'wrap' }}>
          <Checkbox
            size="small"
            checked={allPendingSelected}
            indeterminate={!allPendingSelected && somePendingSelected}
            onChange={handleSelectAll}
            disabled={pendingIds.length === 0}
          />
          <Typography variant="body2" color="text.secondary">
            {selectedRows.size > 0 ? `${selectedRows.size} selected` : 'Select all pending'}
          </Typography>
          {selectedRows.size > 0 && (
            <Paper
              sx={{
                px: 2,
                py: 1,
                display: 'flex',
                alignItems: 'center',
                gap: 1,
                border: '1px solid',
                borderColor: 'primary.main',
                backgroundColor: 'action.hover',
              }}
            >
              <Button
                variant="contained"
                color="success"
                size="small"
                startIcon={<CheckCircleIcon />}
                onClick={() => openBulkDialog('approve')}
                disabled={isBulkActionInProgress}
              >
                Approve Selected
              </Button>
              <Button
                variant="contained"
                color="error"
                size="small"
                startIcon={<CancelIcon />}
                onClick={() => openBulkDialog('reject')}
                disabled={isBulkActionInProgress}
              >
                Reject Selected
              </Button>
            </Paper>
          )}
          {isSelectionLimitReached && (
            <Typography variant="body2" color="warning.main" role="status">
              {BULK_ACTION_LIMIT_MESSAGE}
            </Typography>
          )}
        </Box>
      )}

      <TanStackTableViewWithSchema
        data={tasks}
        rowKey={(row: ApprovalTask) => row.id}
        sortKey={pagination.sortKey}
        sortDirection={pagination.sortDirection}
        onSortChange={pagination.handleSortChange}
        page={pagination.page}
        rowsPerPage={pagination.rowsPerPage}
        totalCount={totalCount}
        rowsPerPageOptions={PAGE_SIZE_OPTIONS}
        onPageChange={pagination.handlePageChange}
        handleApprovals={(id) => navigate(`/workflow-templates/${id}/approvals`)}
        onRowsPerPageChange={pagination.handleRowsPerPageChange}
        loading={isLoading}
        permissionModule="workflow"
        entity="approval_task"
        enableAPIConfig={true}
        onFilterChange={handleFilterChange}
        filterValues={pagination.filters}
        fallbackHeaders={[]}
        renderActions={renderTaskActions}
        selectColumn={
          showCheckboxSelect
            ? {
                headerCell: (
                  <Checkbox
                    size="small"
                    checked={allPendingSelected}
                    indeterminate={!allPendingSelected && somePendingSelected}
                    onChange={handleSelectAll}
                    disabled={pendingIds.length === 0}
                  />
                ),
                renderCell: (task: ApprovalTask) => (
                  <Checkbox
                    size="small"
                    checked={selectedRows.has(task.id)}
                    onChange={() => handleSelectTask(task.id)}
                    disabled={
                      task.status !== 'pending' ||
                      isApproving ||
                      isRejecting ||
                      isReassigning
                    }
                    onClick={(e) => e.stopPropagation()}
                  />
                ),
              }
            : undefined
        }
      />

      {/* Approve dialog */}
      <Dialog open={approveDialogOpen} onClose={() => setApproveDialogOpen(false)}>
        <DialogTitle>Approve Task</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Are you sure you want to approve this task? You can add optional comments below.
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            label="Comments (Optional)"
            fullWidth
            multiline
            rows={3}
            value={comments}
            onChange={(e) => setComments(e.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setApproveDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleApproveTask} color="success" variant="contained" disabled={isApproving}>
            {isApproving ? <CircularProgress size={24} /> : 'Approve'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Reject dialog */}
      <Dialog open={rejectDialogOpen} onClose={() => setRejectDialogOpen(false)}>
        <DialogTitle>Reject Task</DialogTitle>
        <DialogContent>
          <DialogContentText>Please provide a reason for rejecting this task.</DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            label="Rejection Reason"
            fullWidth
            multiline
            rows={3}
            value={comments}
            onChange={(e) => setComments(e.target.value)}
            error={comments.trim() === ''}
            helperText={comments.trim() === '' ? 'Rejection reason is required' : ''}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRejectDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleRejectTask} color="error" variant="contained" disabled={isRejecting || comments.trim() === ''}>
            {isRejecting ? <CircularProgress size={24} /> : 'Reject'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Reassign dialog */}
      <Dialog open={reassignDialogOpen} onClose={() => setReassignDialogOpen(false)}>
        <DialogTitle>Reassign Task</DialogTitle>
        <DialogContent>
          <DialogContentText>Please select a new approver and provide a reason for reassignment.</DialogContentText>
          <FormControl fullWidth margin="dense">
            <InputLabel>{isRoleTask ? 'New Approver Role' : 'New Approver User'}</InputLabel>
            <Select
              value={newApprover}
              onChange={(e) => { setNewApprover(e.target.value); setReassignError(''); }}
              label={isRoleTask ? 'New Approver Role' : 'New Approver User'}
            >
              <MenuItem value=""><em>{isRoleTask ? 'Select a role' : 'Select a user'}</em></MenuItem>
              {isRoleTask
                ? roles
                    .filter((role) => role.id !== selectedTask?.assigned_to_role)
                    .map((role) => (
                      <MenuItem key={role.id} value={role.id}>
                        {role.name}{role.user_count !== undefined && ` (${role.user_count} users)`}
                      </MenuItem>
                    ))
                : userData?.results
                    ?.filter((user) => user.id !== selectedTask?.assigned_to_user)
                    .map((user) => (
                      <MenuItem key={user.id} value={user.id}>
                        {user.first_name} {user.last_name}
                      </MenuItem>
                    ))}
            </Select>
          </FormControl>
          <TextField
            margin="dense"
            label="Reassignment Reason"
            fullWidth
            multiline
            rows={3}
            value={reassignReason}
            onChange={(e) => setReassignReason(e.target.value)}
            error={reassignReason.trim() === ''}
            helperText={reassignReason.trim() === '' ? 'Reassignment reason is required' : ''}
          />
          {reassignError && (
            <Typography color="error" variant="body2" sx={{ mt: 1 }}>
              {reassignError}
            </Typography>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setReassignDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={handleReassignTask}
            variant="contained"
            disabled={isReassigning || !newApprover || reassignReason.trim() === ''}
          >
            {isReassigning ? <CircularProgress size={24} /> : 'Reassign'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Cancel workflow dialog (Override task permission) */}
      <Dialog open={cancelDialogOpen} onClose={() => setCancelDialogOpen(false)}>
        <DialogTitle>Cancel Workflow</DialogTitle>
        <DialogContent>
          <DialogContentText>
            Cancelling this task will cancel the whole workflow transaction. This cannot be undone. You can add optional comments below.
          </DialogContentText>
          <TextField
            autoFocus
            margin="dense"
            label="Comments (Optional)"
            fullWidth
            multiline
            rows={3}
            value={comments}
            onChange={(e) => setComments(e.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCancelDialogOpen(false)}>Close</Button>
          <Button onClick={handleCancelTask} color="error" variant="contained" disabled={isCancelling}>
            {isCancelling ? <CircularProgress size={24} /> : 'Cancel Workflow'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Bulk approve / reject dialog */}
      <Dialog open={bulkDialogOpen} onClose={isBulkActionInProgress ? undefined : closeBulkDialog}>
        <DialogTitle>{bulkAction === 'reject' ? 'Reject Multiple Tasks' : 'Approve Multiple Tasks'}</DialogTitle>
        <DialogContent>
          {bulkActionResult ? (
            <>
              <Alert severity={bulkActionResult.succeeded_count > 0 ? 'warning' : 'error'} sx={{ mb: 2 }}>
                {bulkActionResult.succeeded_count} {BULK_ACTION_DONE[bulkAction]}, {bulkActionResult.failed_count} could
                not be {BULK_ACTION_DONE[bulkAction]}.
              </Alert>
              <DialogContentText>These tasks are still pending:</DialogContentText>
              <Box component="ul" sx={{ pl: 3, mb: 0 }}>
                {bulkActionResult.failed.map((task) => (
                  <li key={task.task_id}>
                    <Typography variant="body2">
                      <strong>{task.transaction_id ?? task.task_id}</strong>: {task.reason}
                    </Typography>
                  </li>
                ))}
              </Box>
            </>
          ) : bulkAction === 'reject' ? (
            <>
              <DialogContentText>
                Please provide a reason for rejecting {selectedRows.size} {selectedRows.size === 1 ? 'task' : 'tasks'}. The same reason is saved on every selected task.
              </DialogContentText>
              <TextField
                autoFocus
                margin="dense"
                label="Rejection Reason"
                fullWidth
                multiline
                rows={3}
                value={comments}
                onChange={(e) => setComments(e.target.value)}
                error={comments.trim() === ''}
                helperText={comments.trim() === '' ? 'Rejection reason is required' : ''}
              />
            </>
          ) : (
            <>
              <DialogContentText>
                Are you sure you want to approve {selectedRows.size} {selectedRows.size === 1 ? 'task' : 'tasks'}? You can add optional comments below.
              </DialogContentText>
              <TextField
                autoFocus
                margin="dense"
                label="Comments (Optional)"
                fullWidth
                multiline
                rows={3}
                value={comments}
                onChange={(e) => setComments(e.target.value)}
              />
            </>
          )}
        </DialogContent>
        <DialogActions>
          {bulkActionResult ? (
            <Button onClick={closeBulkDialog} variant="contained">Close</Button>
          ) : (
            <>
              <Button onClick={closeBulkDialog} disabled={isBulkActionInProgress}>Cancel</Button>
              {bulkAction === 'reject' ? (
                <Button
                  onClick={handleBulkAction}
                  color="error"
                  variant="contained"
                  disabled={isBulkActionInProgress || comments.trim() === ''}
                >
                  {isBulkRejecting ? <CircularProgress size={24} /> : 'Reject All'}
                </Button>
              ) : (
                <Button onClick={handleBulkAction} color="success" variant="contained" disabled={isBulkActionInProgress}>
                  {isBulkApproving ? <CircularProgress size={24} /> : 'Approve All'}
                </Button>
              )}
            </>
          )}
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default ApprovalTaskList;
