import React, { useMemo } from 'react';
import { Chip, IconButton, Box, Tooltip } from '@mui/material';
import {
  Visibility as VisibilityIcon,
  PlayArrow as ExecuteIcon,
  PlayCircleOutline as StartIcon,
} from '@mui/icons-material';
import { PendingActivity } from '../../types/schedule.types';
import { useNavigate } from 'react-router-dom';
import { TableView } from '@/components/common/Table';
import { TableHeader } from '@/components/common/Table/table.types';
import { PermissionIconButton } from '../common/PermissionButton';
import { ActivityStatus } from '../../enums/schedule.enums';

interface PendingActivitiesListProps {
  activities: PendingActivity[];
  totalCount: number;
  page: number;
  pageSize: number;
  sortBy: string;
  sortOrder: 'asc' | 'desc';
  onPageChange: (page: number) => void;
  onPageSizeChange: (pageSize: number) => void;
  onSort: (column: string) => void;
  onActionClick: (action: string, activity: PendingActivity) => void;
  columnFilters: {
    task_id: string;
    schedule_name: string;
    activity_type_name: string;
    user_group_name: string;
    assigned_user: string;
    status: string;
    sla_status: string;
    due_date_range: [string, string];
  };
  onColumnFilterChange: (
    key:
      | 'task_id'
      | 'schedule_name'
      | 'activity_type_name'
      | 'user_group_name'
      | 'assigned_user'
      | 'status'
      | 'sla_status'
      | 'due_date_range',
    value: string | [string, string]
  ) => void;
  assignedToOptions: { label: string; value: string }[];
  assignedToSearch: string;
  onAssignedToSearchChange: (value: string) => void;
  assignedToLoading: boolean;
  onAssignedToScrollEnd: () => void;
  onViewActivity?: (id: string | number) => void;
  onStartActivity?: (id: string) => void;
}

const PendingActivitiesList: React.FC<PendingActivitiesListProps> = ({
  activities,
  totalCount,
  page,
  pageSize,
  sortBy,
  sortOrder,
  onPageChange,
  onPageSizeChange,
  onSort,
  onActionClick: _onActionClick,
  columnFilters,
  onColumnFilterChange,
  assignedToOptions,
  assignedToSearch,
  onAssignedToSearchChange,
  assignedToLoading,
  onAssignedToScrollEnd,
  onViewActivity,
  onStartActivity,
}) => {
  const getSlaStatusColor = (slaStatus: string) => {
    switch (slaStatus) {
      case 'Breached':
        return 'error';
      case 'AtRisk':
        return 'warning';
      case 'OnTrack':
        return 'success';
      default:
        return 'default';
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'PENDING':
        return 'info';
      case 'IN_PROGRESS':
        return 'primary';
      case 'PAUSED':
        return 'warning';
      default:
        return 'default';
    }
  };

  const navigate = useNavigate();

  const handleViewDetails = (activity: PendingActivity) => {
    if (onViewActivity) {
      onViewActivity(activity.id);
    } else {
      navigate(`/schedule-management/activities/${activity.id}`);
    }
  };

  const handleExecuteActivity = (activity: PendingActivity) => {
    navigate(`/schedule-management/activities/${activity.id}/execute`);
  };

  const getSlaStatus = (dueDateString: string) => {
    const todayDateString = new Date().toISOString().split('T')[0];
    if (dueDateString === todayDateString) {
      return 'AtRisk';
    }
    if (dueDateString < todayDateString) {
      return 'Breached';
    }
    return 'OnTrack';
  };

  const headerDetails: TableHeader<PendingActivity>[] = useMemo(
    () => [
      {
        key: 'task_id',
        label: 'Task ID',
        type: 'text',
        sortable: true,
        sortKey: 'task_id',
        filterValue: columnFilters.task_id,
        onFilterChange: (value) =>
          onColumnFilterChange('task_id', String(value ?? '')),
        filterPlaceholder: 'Search Task ID...',
        render: (row) => row.task_id,
      },
      {
        key: 'schedule_name',
        label: 'Schedule Name',
        type: 'text',
        sortable: true,
        sortKey: 'schedule_name',
        filterValue: columnFilters.schedule_name,
        onFilterChange: (value) =>
          onColumnFilterChange('schedule_name', String(value ?? '')),
        filterPlaceholder: 'Search Schedule Name...',
        render: (row) => row.schedule_name || '-',
      },
      {
        key: 'activity_type_name',
        label: 'Activity Type',
        type: 'text',
        sortable: true,
        sortKey: 'activity_type_name',
        filterValue: columnFilters.activity_type_name,
        onFilterChange: (value) =>
          onColumnFilterChange('activity_type_name', String(value ?? '')),
        filterPlaceholder: 'Search Activity Type...',
        render: (row) => row.activity_type_name || '-',
      },
      {
        key: 'due_date',
        label: 'Due Date',
        type: 'datePicker',
        sortable: true,
        sortKey: 'due_date',
        filterValue: columnFilters.due_date_range,
        onFilterChange: (value) =>
          onColumnFilterChange(
            'due_date_range',
            (value as [string, string]) || ['', '']
          ),
        render: (row) => new Date(row.due_date).toLocaleDateString('en-US'),
      },
      {
        key: 'user_group_name',
        label: 'User Group',
        type: 'text',
        sortable: false,
        sortKey: 'user_group_name',
        filterValue: columnFilters.user_group_name,
        onFilterChange: (value) =>
          onColumnFilterChange('user_group_name', String(value ?? '')),
        filterPlaceholder: 'Search User Group...',
        render: (row) => row.user_group_name || '-',
      },
      {
        key: 'assigned_user_name',
        label: 'Assigned To',
        type: 'dropdown',
        sortable: false,
        filterValue: columnFilters.assigned_user,
        onFilterChange: (value) =>
          onColumnFilterChange('assigned_user', String(value ?? '')),
        filterPlaceholder: 'All Users',
        dropdownOptions: assignedToOptions,
        filterMultiple: false,
        filterInputValue: assignedToSearch,
        onFilterInputChange: onAssignedToSearchChange,
        filterLoading: assignedToLoading,
        onFilterScrollEnd: onAssignedToScrollEnd,
        menuWidth: 320,
        minMenuWidth: 260,
        maxMenuWidth: 360,
        render: (row) => row.assigned_user_name || '-',
      },
      {
        key: 'status',
        label: 'Status',
        type: 'select',
        sortable: true,
        sortKey: 'status',
        filterValue: columnFilters.status,
        onFilterChange: (value) =>
          onColumnFilterChange('status', String(value ?? '')),
        filterAllLabel: 'All Statuses',
        dropdownOptions: [
          { label: 'All Statuses', value: '' },
          { label: 'Pending', value: 'PENDING' },
          { label: 'In Progress', value: 'IN_PROGRESS' },
          { label: 'Paused', value: 'PAUSED' },
          { label: 'Completed', value: 'COMPLETED' },
          { label: 'Cancelled', value: 'CANCELLED' },
          { label: 'Breached', value: 'BREACHED' },
        ],
        render: (row) => (
          <Chip
            label={row.status}
            color={getStatusColor(row.status) as any}
            size="small"
          />
        ),
      },
      {
        key: 'sla_status',
        label: 'SLA Status',
        type: 'select',
        sortable: true,
        sortKey: 'due_date',
        filterValue: columnFilters.sla_status,
        onFilterChange: (value) =>
          onColumnFilterChange('sla_status', String(value ?? '')),
        filterAllLabel: 'All SLA Statuses',
        dropdownOptions: [
          { label: 'All SLA Statuses', value: '' },
          { label: 'On Track', value: 'OnTrack' },
          { label: 'At Risk', value: 'AtRisk' },
          { label: 'Breached', value: 'Breached' },
        ],
        render: (row) => {
          const slaStatus = getSlaStatus(row.due_date);
          return (
            <Chip
              label={slaStatus}
              color={getSlaStatusColor(slaStatus) as any}
              size="small"
            />
          );
        },
      },
      {
        key: 'actions',
        label: 'Actions',
        align: 'center',
        sortable: false,
        width: 80,
        render: (row) => (
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'flex-end',
              alignItems: 'center',
              gap: 1,
            }}
          >
            <Tooltip title="View Details">
              <IconButton
                color="info"
                size="small"
                onClick={(event) => {
                  event.stopPropagation();
                  handleViewDetails(row);
                }}
              >
                <VisibilityIcon />
              </IconButton>
            </Tooltip>
            {row.status === ActivityStatus.PENDING && (
              <Tooltip title="Start Activity">
                <PermissionIconButton
                  permissionAction="execute"
                  module="activity"
                  size="small"
                  onClick={(event) => {
                    event.stopPropagation();
                    onStartActivity?.(row.id);
                  }}
                  sx={{ color: '#1976d2' }}
                >
                  <StartIcon />
                </PermissionIconButton>
              </Tooltip>
            )}
            {(row.status === ActivityStatus.IN_PROGRESS || row.status === ActivityStatus.PAUSED) && (
              <Tooltip title="Execute Activity">
                <PermissionIconButton
                  permissionAction="execute"
                  module="activity"
                  color="success"
                  size="small"
                  onClick={(event) => {
                    event.stopPropagation();
                    handleExecuteActivity(row);
                  }}
                >
                  <ExecuteIcon />
                </PermissionIconButton>
              </Tooltip>
            )}
          </Box>
        ),
      },
    ],
    [
      sortBy,
      sortOrder,
      columnFilters,
      onColumnFilterChange,
      assignedToOptions,
      assignedToSearch,
      onAssignedToSearchChange,
      assignedToLoading,
      onAssignedToScrollEnd,
    ]
  );

  return (
    <TableView<PendingActivity>
      data={activities}
      headerDetails={headerDetails}
      rowKey={(row) => row.id}
      sortKey={sortBy}
      sortDirection={sortOrder}
      onSortChange={onSort}
      page={page}
      rowsPerPage={pageSize}
      totalCount={totalCount}
      onPageChange={onPageChange}
      onRowsPerPageChange={onPageSizeChange}
      emptyMessage="No pending activities found"
      permissionModule="activity"
    />
  );
};

export default PendingActivitiesList;
