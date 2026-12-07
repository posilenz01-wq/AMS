import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { Alert, Chip } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import {
  AuditRequest,
  AuditStatus,
  AuditType,
  AuditRequestQueryParams,
} from '../../../types/audit.types';
import auditService from '../../../services/auditService';
import { TableView } from '@/components/common/Table';
import { TableHeader } from '@/components/common/Table/table.types';
import { useGetUsersDropdownQuery } from '@/store/api/userApi';
import { useDebounce } from '@/hooks/useDebounce';
import { PAGE_SIZE_OPTIONS } from '@/config/constants';
import { useCompletePaginationNavigation } from '@/utils/autoPaginationNavigation';
import { formatDate as formatDateUtil } from '@/utils/formatters';

type ColumnKey =
  | 'name'
  | 'audit_type'
  | 'start_date'
  | 'end_date'
  | 'status'
  | 'created_by';

type ColumnSearchValue = string | number | boolean | null | [string, string];

type SortDirection = 'asc' | 'desc';

const STATUS_OPTIONS = [
  { value: 'pending', label: 'Pending' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'pending_reverifier', label: 'Pending with Re-verifier' },
  { value: 'completed', label: 'Completed' },
  { value: 'expired', label: 'Expired' },
];

const TYPE_OPTIONS = [
  { value: 'self', label: 'Self Audit' },
  { value: 'aided', label: 'Aided Audit' },
];

interface AuditRequestListProps {
  onDelete: (id: string) => void;
}

const AuditRequestList: React.FC<AuditRequestListProps> = ({
  onDelete,
}) => {
  const navigate = useNavigate();
  
  // Complete pagination navigation hook
  const {
    page,
    rowsPerPage,
    searchTerm,
    sortKey,
    sortDirection,
    filters,
    handlePageChange,
    handleRowsPerPageChange,
    handleSearchChange,
    handleSortChange,
    handleFilterChange,
    clearFilters,
    updateParams,
    getApiParams,
    toDetail,
    toEdit,
    toCreate,
  } = useCompletePaginationNavigation(navigate, '/audit/requests');

  const [auditRequests, setAuditRequests] = useState<AuditRequest[]>([]);
  const [totalCount, setTotalCount] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Local state for immediate UI updates (debounced to URL)
  const [localColumnSearch, setLocalColumnSearch] = useState<Record<ColumnKey, ColumnSearchValue>>({
    name: filters.name || '',
    audit_type: filters.audit_type || '',
    start_date: filters.start_date_after && filters.start_date_before
      ? [filters.start_date_after, filters.start_date_before]
      : ['', ''],
    end_date: filters.end_date_after && filters.end_date_before
      ? [filters.end_date_after, filters.end_date_before]
      : ['', ''],
    status: filters.status || '',
    created_by: filters.created_by || '',
  });

  // Debounced column search for URL updates
  const debouncedColumnSearch = useDebounce(localColumnSearch, 500);

  const [createdBySearch, setCreatedBySearch] = useState('');
  const debouncedCreatedBySearch = useDebounce(createdBySearch, 400);
  const [createdByPage, setCreatedByPage] = useState(1);
  const [allUsers, setAllUsers] = useState<any[]>([]);

  const { data: usersData, isFetching: isFetchingUsers } = useGetUsersDropdownQuery({
    name: debouncedCreatedBySearch,
    page: createdByPage,
    limit: 25,
    dropdown: true,
  });

  // Sync debounced column search with URL
  useEffect(() => {
    const updates: Record<string, any> = {};
    
    // Handle simple string filters
    if (debouncedColumnSearch.name !== (filters.name || '')) {
      updates.name = debouncedColumnSearch.name || null;
    }
    if (debouncedColumnSearch.audit_type !== (filters.audit_type || '')) {
      updates.audit_type = debouncedColumnSearch.audit_type || null;
    }
    if (debouncedColumnSearch.status !== (filters.status || '')) {
      updates.status = debouncedColumnSearch.status || null;
    }
    if (debouncedColumnSearch.created_by !== (filters.created_by || '')) {
      updates.created_by = debouncedColumnSearch.created_by || null;
    }
    
    // Handle date range filters
    const localStartDate = debouncedColumnSearch.start_date as [string, string];
    const urlStartAfter = filters.start_date_after || '';
    const urlStartBefore = filters.start_date_before || '';
    if (localStartDate[0] !== urlStartAfter || localStartDate[1] !== urlStartBefore) {
      updates.start_date_after = localStartDate[0] || null;
      updates.start_date_before = localStartDate[1] || null;
    }
    
    const localEndDate = debouncedColumnSearch.end_date as [string, string];
    const urlEndAfter = filters.end_date_after || '';
    const urlEndBefore = filters.end_date_before || '';
    if (localEndDate[0] !== urlEndAfter || localEndDate[1] !== urlEndBefore) {
      updates.end_date_after = localEndDate[0] || null;
      updates.end_date_before = localEndDate[1] || null;
    }
    
    if (Object.keys(updates).length > 0) {
      updateParams(updates);
    }
  }, [debouncedColumnSearch, filters, updateParams]);

  useEffect(() => {
    setCreatedByPage(1);
    setAllUsers([]);
  }, [debouncedCreatedBySearch]);

  useEffect(() => {
    if (!usersData?.results) return;
    setAllUsers((prev) => {
      const newItems = usersData.results;
      const selectedId = localColumnSearch.created_by
        ? String(localColumnSearch.created_by)
        : '';
      if (createdByPage === 1) {
        const newIds = new Set(newItems.map((item: any) => item.id));
        const selectedItems = prev.filter(
          (item) => item.id === selectedId && !newIds.has(item.id)
        );
        return [...newItems, ...selectedItems];
      }
      const existingIds = new Set(prev.map((item) => item.id));
      const uniqueNewItems = newItems.filter(
        (item: any) => !existingIds.has(item.id)
      );
      return [...prev, ...uniqueNewItems];
    });
  }, [usersData, createdByPage, localColumnSearch.created_by]);

  const createdByOptions = useMemo(
    () =>
      allUsers.map((user) => ({
        value: user.id,
        label:
          user.name ||
          `${user.first_name || ''} ${user.last_name || ''}`.trim() ||
          user.email ||
          user.id,
      })),
    [allUsers]
  );

  const getSortValue = useCallback((audit: AuditRequest, key: string) => {
    switch (key) {
      case 'name':
        return audit.name;
      case 'audit_type':
        return audit.audit_type;
      case 'start_date':
        return audit.start_date ? new Date(audit.start_date).getTime() : 0;
      case 'end_date':
        return audit.end_date ? new Date(audit.end_date).getTime() : 0;
      case 'status':
        return audit.status;
      case 'created_by':
        return audit.created_by_name || audit.created_by || '';
      default:
        return (audit as any)[key];
    }
  }, []);

  const sortedAuditRequests = useMemo(() => {
    if (!sortKey) return auditRequests;
    const sorted = [...auditRequests].sort((a, b) => {
      const aVal = getSortValue(a, sortKey);
      const bVal = getSortValue(b, sortKey);
      if (aVal === bVal) return 0;
      if (aVal === null || aVal === undefined) return 1;
      if (bVal === null || bVal === undefined) return -1;
      if (typeof aVal === 'number' && typeof bVal === 'number') {
        return aVal - bVal;
      }
      return String(aVal).localeCompare(String(bVal), undefined, {
        sensitivity: 'base',
        numeric: true,
      });
    });
    return sortDirection === 'desc' ? sorted.reverse() : sorted;
  }, [auditRequests, getSortValue, sortDirection, sortKey]);

  const buildQueryParams = () => {
    const apiParams = getApiParams();
    
    // Add sorting
    if (sortKey) {
      apiParams.sort_by = sortKey;
      apiParams.sort_order = sortDirection;
    }
    
    // Ensure proper parameter mapping for the API
    const finalParams: AuditRequestQueryParams = {
      page: apiParams.page || 1,
      limit: apiParams.limit || apiParams.page_size || 10,
    };
    
    // Map URL parameters to API parameters
    if (apiParams.name) finalParams.name = apiParams.name;
    if (apiParams.audit_type) finalParams.audit_type = apiParams.audit_type as AuditType;
    if (apiParams.status) finalParams.status = apiParams.status as AuditStatus;
    if (apiParams.created_by) finalParams.created_by = apiParams.created_by;
    if (apiParams.start_date_after) finalParams.start_date_after = apiParams.start_date_after;
    if (apiParams.start_date_before) finalParams.start_date_before = apiParams.start_date_before;
    if (apiParams.end_date_after) finalParams.end_date_after = apiParams.end_date_after;
    if (apiParams.end_date_before) finalParams.end_date_before = apiParams.end_date_before;
    if (apiParams.sort_by) finalParams.ordering = apiParams.sort_order === 'desc' ? `-${apiParams.sort_by}` : apiParams.sort_by;
    
    return finalParams;
  };

  // Fetch audit requests with filters
  const fetchAuditRequests = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const params = buildQueryParams();
      const response = await auditService.getAuditRequests(params);
      setAuditRequests(response.results);
      setTotalCount(response.count || 0);
      setError(null);
    } catch (error) {
      console.error('Error fetching audit requests:', error);
      setError('Failed to fetch audit requests. Please try again.');
    } finally {
      setLoading(false);
    }
  }, [getApiParams, sortKey, sortDirection]);

  useEffect(() => {
    fetchAuditRequests();
  }, [fetchAuditRequests]);

  const handleEditAudit = (id: string | number) => {
    const audit = auditRequests.find((item) => item.id === String(id));
    if (audit?.status !== 'pending') {
      return;
    }
    toEdit(String(id));
  };

  const handleViewAudit = (id: string | number) => {
    toDetail(String(id));
  };

  const handleDeleteAudit = async (id: string | number) => {
    const audit = auditRequests.find((item) => item.id === String(id));
    if (audit?.status !== 'pending') {
      return;
    }
    try {
      await onDelete(String(id));
      setAuditRequests((prev) =>
        prev.filter((audit) => audit.id !== String(id))
      );
    } catch (error) {
      console.error('Error deleting audit request:', error);
      setError('Failed to delete audit request. Please try again.');
    }
  };

  // Format date for display
  const formatDate = (dateString: string) => formatDateUtil(dateString, 'MMM dd, yyyy', dateString);

  const headerDetails: TableHeader<AuditRequest>[] = [
    {
      key: 'name',
      label: 'Name',
      type: 'text',
      sortable: true,
      filterValue: localColumnSearch.name,
      onFilterChange: (value) =>
        setLocalColumnSearch((cs) => ({ ...cs, name: value as string })),
      render: (audit) => audit.name,
    },
    {
      key: 'audit_type',
      label: 'Type',
      type: 'dropdown',
      sortable: true,
      filterValue: localColumnSearch.audit_type,
      filterMultiple: false,
      dropdownOptions: TYPE_OPTIONS,
      onFilterChange: (value) =>
        setLocalColumnSearch((cs) => ({ ...cs, audit_type: value as string })),
      render: (audit) =>
        audit.audit_type === 'self' ? 'Self Audit' : 'Aided Audit',
    },
    {
      key: 'start_date',
      label: 'Start Date',
      type: 'datePicker',
      sortable: true,
      filterValue: localColumnSearch.start_date,
      onFilterChange: (value) =>
        setLocalColumnSearch((cs) => ({
          ...cs,
          start_date: value as [string, string],
        })),
      render: (audit) => formatDate(audit.start_date),
    },
    {
      key: 'end_date',
      label: 'End Date',
      type: 'datePicker',
      sortable: true,
      filterValue: localColumnSearch.end_date,
      onFilterChange: (value) =>
        setLocalColumnSearch((cs) => ({
          ...cs,
          end_date: value as [string, string],
        })),
      render: (audit) => formatDate(audit.end_date),
    },
    {
      key: 'status',
      label: 'Status',
      type: 'dropdown',
      sortable: true,
      filterValue: localColumnSearch.status,
      filterMultiple: false,
      dropdownOptions: STATUS_OPTIONS,
      onFilterChange: (value) =>
        setLocalColumnSearch((cs) => ({ ...cs, status: value as string })),
      render: (audit) => (
        <Chip
          label={
            audit.status === 'pending'
              ? 'Pending'
              : audit.status === 'completed'
                ? 'Completed'
                : audit.status === 'pending_reverifier'
                  ? 'Pending with Re-verifier'
                  : audit.status.replace('_', ' ')
          }
          color={
            audit.status === 'pending'
              ? 'warning'
              : audit.status === 'completed'
                ? 'success'
                : audit.status === 'pending_reverifier'
                  ? 'secondary'
                  : 'default'
          }
          size="small"
          sx={{
            backgroundColor:
              audit.status === 'pending'
                ? '#F9D949'
                : audit.status === 'completed'
                  ? '#B4E4B4'
                  : audit.status === 'pending_reverifier'
                    ? '#E0E0E0'
                    : 'default',
            color: 'black',
            textTransform: 'capitalize',
          }}
        />
      ),
    },
    {
      key: 'created_by',
      label: 'Created By',
      type: 'dropdown',
      sortable: true,
      filterValue: localColumnSearch.created_by,
      filterMultiple: false,
      dropdownOptions: createdByOptions,
      filterInputValue: createdBySearch,
      onFilterInputChange: setCreatedBySearch,
      filterLoading: isFetchingUsers,
      onFilterChange: (value) =>
        setLocalColumnSearch((cs) => ({ ...cs, created_by: value as string })),
      onFilterScrollEnd: () => {
        if (usersData?.next && !isFetchingUsers) {
          setCreatedByPage((p) => p + 1);
        }
      },
      render: (audit) => audit.created_by_name || '-',
    },
    {
      key: 'created_at',
      label: 'Created At',
      sortable: true,
      render: (audit) => formatDate(audit.created_at),
    },
  ];

  return (
    <div>
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}
      <TableView
        data={sortedAuditRequests}
        headerDetails={headerDetails}
        loading={loading}
        rowKey={(row) => row.id}
        sortKey={sortKey}
        sortDirection={sortDirection}
        onSortChange={handleSortChange}
        page={page}
        rowsPerPage={rowsPerPage}
        rowsPerPageOptions={PAGE_SIZE_OPTIONS}
        totalCount={totalCount}
        onPageChange={handlePageChange}
        onRowsPerPageChange={handleRowsPerPageChange}
        handleView={handleViewAudit}
        handleEdit={handleEditAudit}
        handleDelete={handleDeleteAudit}
        confirmDelete={{
          title: 'Delete Audit Request',
          message:
            'Are you sure you want to delete this audit request? This action cannot be undone.',
          confirmLabel: 'Delete',
          cancelLabel: 'Cancel',
        }}
        permissionModule="audit"
      />
    </div>
  );
};

export default AuditRequestList;
