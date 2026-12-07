import React, { useCallback, useMemo, useState } from 'react';
import {
  Box,
  CircularProgress,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  Typography,
  Alert,
  IconButton,
  Tooltip,
  TextField,
  InputAdornment,
  Button,
  Chip,
  FormControl,
  Select,
  MenuItem,
  Popover,
} from '@mui/material';
import {
  Add as AddIcon,
  Visibility as VisibilityIcon,
  Search as SearchIcon,
  Clear as ClearIcon,
  CalendarToday,
} from '@mui/icons-material';
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { useListOrganizationsQuery } from '../../store/api/organizationApi';
import Images from '@/assets/Images';
import { useDebounce } from '@/hooks/useDebounce';

interface OrganizationFilters {
  search?: string;
  id?: string;
  name?: string;
  slug?: string;
  description?: string;
  sso_enabled?: string;
  sso_provider?: string;
  is_active?: string;
  user_count?: string;
  created_at_after?: string;
  created_at_before?: string;
  provisioning_status?: string;
  organization_id?: string;
  created_at?: string;
}

type ColumnKey = keyof Omit<OrganizationFilters, 'search'>;

const ROWS_PER_PAGE_OPTIONS = [5, 10, 25];
const DEFAULT_ROWS_PER_PAGE = 10;

// Pagination is kept in the URL (1-based `page` plus `per_page`) so it survives
// navigating to the edit/detail screens and coming back to the list.
const parsePageParam = (value: string | null) => {
  const parsed = Number.parseInt(value ?? '', 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed - 1 : 0;
};

const parseRowsPerPageParam = (value: string | null) => {
  const parsed = Number.parseInt(value ?? '', 10);
  return ROWS_PER_PAGE_OPTIONS.includes(parsed) ? parsed : DEFAULT_ROWS_PER_PAGE;
};

const buildQueryParams = (filters: OrganizationFilters, page: number, rowsPerPage: number) => {
  const params: any = {
    page: page + 1,
    per_page: rowsPerPage,
  };

  Object.entries(filters).forEach(([key, value]) => {
    if (value && value.toString().trim() !== '') {
      params[key] = value;
    }
  });

  return params;
};

const OrganizationList: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();

  const page = parsePageParam(searchParams.get('page'));
  const rowsPerPage = parseRowsPerPageParam(searchParams.get('per_page'));

  const updatePagination = useCallback(
    (nextPage: number, nextRowsPerPage: number) => {
      setSearchParams(
        (prev) => {
          const next = new URLSearchParams(prev);
          next.set('page', String(nextPage + 1));
          next.set('per_page', String(nextRowsPerPage));
          return next;
        },
        { replace: true }
      );
    },
    [setSearchParams]
  );

  // Any filter change invalidates the current offset, so go back to page one.
  const resetToFirstPage = useCallback(() => {
    updatePagination(0, rowsPerPage);
  }, [updatePagination, rowsPerPage]);

  // State for actual filters (applied to API)
  const [appliedFilters, setAppliedFilters] = useState<OrganizationFilters>({});
  
  const [activeSearchColumn, setActiveSearchColumn] = useState<ColumnKey | null>(null);
  const [dateFilterAnchorEl, setDateFilterAnchorEl] = useState<null | HTMLElement>(null);
  
  const [pendingDateFilters, setPendingDateFilters] = useState<{
    created_at_after?: string;
    created_at_before?: string;
  }>({});
  
  // Use debounce for non-date fields only. The text filters are serialised
  // before debouncing so the debounced value keeps a stable identity across
  // renders instead of being a brand new object on every render.
  const { created_at_after, created_at_before, ...textFilters } = appliedFilters;
  const debouncedTextFilters = useDebounce(JSON.stringify(textFilters), 500);

  // Combine debounced text filters with date filters
  const queryFilters = useMemo<OrganizationFilters>(() => {
    const filters: OrganizationFilters = JSON.parse(debouncedTextFilters);
    if (created_at_after) {
      filters.created_at_after = created_at_after;
    }
    if (created_at_before) {
      filters.created_at_before = created_at_before;
    }
    return filters;
  }, [debouncedTextFilters, created_at_after, created_at_before]);

  const queryParams = useMemo(
    () => buildQueryParams(queryFilters, page, rowsPerPage),
    [queryFilters, page, rowsPerPage]
  );

  const { data, error, isLoading, isFetching, refetch } = useListOrganizationsQuery(queryParams);

  const toggleSearch = (col: ColumnKey) => {
    if (col === 'created_at') {
      return; // Handle via popover
    }
    setActiveSearchColumn((prev) => (prev === col ? null : col));
  };
  
  const openDateFilter = (event: React.MouseEvent<HTMLElement>) => {
    setPendingDateFilters({
      created_at_after: appliedFilters.created_at_after || '',
      created_at_before: appliedFilters.created_at_before || '',
    });
    setDateFilterAnchorEl(event.currentTarget);
  };
  
  const closeDateFilter = () => {
    setDateFilterAnchorEl(null);
    setPendingDateFilters({});
  };
  
  const clearSearch = (col: ColumnKey) => {
    if (col === 'created_at') {
      clearDateFilter();
      return;
    }
    setAppliedFilters((cs) => {
      const newSearch = { ...cs };
      delete newSearch[col];
      return newSearch;
    });
    resetToFirstPage();
  };
  
  const stopSearchEdit = () => setActiveSearchColumn(null);

  const handleSearchChange = (col: ColumnKey, value: string) => {
    setAppliedFilters((cs) => ({
      ...cs,
      [col]: value,
    }));
    resetToFirstPage();
  };
  
  const handlePendingDateFilterChange = (field: 'created_at_after' | 'created_at_before', value: string) => {
    setPendingDateFilters((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const applyDateFilter = () => {
    setAppliedFilters(prev => ({
      ...prev,
      created_at_after: pendingDateFilters.created_at_after || '',
      created_at_before: pendingDateFilters.created_at_before || '',
    }));
    resetToFirstPage();
    closeDateFilter();
  };

  const clearDateFilter = () => {
    setPendingDateFilters({});
    setAppliedFilters(prev => ({
      ...prev,
      created_at_after: '',
      created_at_before: '',
    }));
    resetToFirstPage();
    closeDateFilter();
  };

  const clearAllFilters = () => {
    setAppliedFilters({});
    setActiveSearchColumn(null);
    setDateFilterAnchorEl(null);
    setPendingDateFilters({});
    resetToFirstPage();
  };
  
  const hasDateFilter = () => {
    return !!(appliedFilters.created_at_after || appliedFilters.created_at_before);
  };
  
  const formatDateRangeDisplay = () => {
    const from = appliedFilters.created_at_after;
    const to = appliedFilters.created_at_before;
    
    if (!from && !to) return '';
    
    const formatDateStr = (dateStr: string) => {
      try {
        return new Date(dateStr).toLocaleDateString();
      } catch {
        return dateStr;
      }
    };
    
    if (from && to) {
      return `${formatDateStr(from)} - ${formatDateStr(to)}`;
    } else if (from) {
      return `From: ${formatDateStr(from)}`;
    } else {
      return `To: ${formatDateStr(to!)}`;
    }
  };

  function makeHeader(label: string, searchKey?: ColumnKey, sx: React.CSSProperties = {}) {
    const isDateColumn = searchKey === 'created_at';
    
    if (isDateColumn) {
      const dateRangeDisplay = formatDateRangeDisplay();
      const hasDateFilterValue = hasDateFilter();
      
      return (
        <TableCell sx={sx}>
          <Box display="flex" alignItems="center" justifyContent="space-between">
            <Box display="flex" flexDirection="column" gap={0.5}>
              <span>{label}</span>
              {dateRangeDisplay && (
                <Typography variant="caption" color="primary" sx={{ fontStyle: 'italic' }}>
                  {dateRangeDisplay}
                </Typography>
              )}
            </Box>
            <IconButton
              size="small"
              onClick={openDateFilter}
              color={hasDateFilterValue ? 'primary' : 'default'}
            >
              <CalendarToday fontSize="small" />
            </IconButton>
          </Box>
        </TableCell>
      );
    }
    
    const appliedSearchValue = appliedFilters[searchKey as keyof OrganizationFilters] || '';
    const hasAppliedSearchValue = appliedSearchValue.trim() !== '';
    
    const renderSearchField = () => {
      if (searchKey === 'sso_enabled' || searchKey === 'is_active') {
        const options =
          searchKey === 'sso_enabled'
            ? { true: 'Yes', false: 'No' }
            : { true: 'Active', false: 'Inactive' };
        return (
          <FormControl size="small" fullWidth>
            <Select
              value={appliedSearchValue}
              onChange={(e) =>
                handleSearchChange(searchKey, e.target.value as string)
              }
              onBlur={stopSearchEdit}
              autoFocus
              displayEmpty
            >
              <MenuItem value="">All</MenuItem>
              <MenuItem value="true">{options.true}</MenuItem>
              <MenuItem value="false">{options.false}</MenuItem>
            </Select>
          </FormControl>
        );
      } else if (searchKey === 'provisioning_status') {
        return (
          <FormControl size="small" fullWidth>
            <Select
              value={appliedSearchValue}
              onChange={(e) =>
                handleSearchChange(searchKey, e.target.value as string)
              }
              onBlur={stopSearchEdit}
              autoFocus
              displayEmpty
            >
              <MenuItem value="">All</MenuItem>
              <MenuItem value="in_progress">In Progress</MenuItem>
              <MenuItem value="pending">Pending</MenuItem>
              <MenuItem value="completed">Completed</MenuItem>
              <MenuItem value="failed">Failed</MenuItem>
            </Select>
          </FormControl>
        );
      } else {
        return (
          <TextField
            size="small"
            fullWidth
            placeholder={`Search ${label.toLowerCase()}...`}
            value={appliedSearchValue}
            onChange={(e) =>
              handleSearchChange(searchKey as ColumnKey, e.target.value)
            }
            onBlur={stopSearchEdit}
            autoFocus
            InputProps={{
              endAdornment: hasAppliedSearchValue && (
                <InputAdornment position="end">
                  <IconButton
                    size="small"
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => clearSearch(searchKey as ColumnKey)}
                  >
                    <ClearIcon fontSize="small" />
                  </IconButton>
                </InputAdornment>
              ),
            }}
          />
        );
      }
    };

    const shouldHighlightSearchIcon = hasAppliedSearchValue;
    
    return (
      <TableCell sx={sx}>
        {activeSearchColumn === searchKey && searchKey ? (
          renderSearchField()
        ) : (
          <Box display="flex" alignItems="center" justifyContent="space-between">
            <span>{label}</span>
            {searchKey && (
              <IconButton
                size="small"
                onClick={() => toggleSearch(searchKey)}
                color={shouldHighlightSearchIcon ? 'primary' : 'default'}
              >
                <SearchIcon fontSize="small" />
              </IconButton>
            )}
          </Box>
        )}
      </TableCell>
    );
  }

  // Pagination handlers
  const handleChangePage = (_event: unknown, newPage: number) => {
    updatePagination(newPage, rowsPerPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    updatePagination(0, parseInt(event.target.value, 10));
  };

  const handleCreateOrganization = () => {
    navigate('/admin/create-organization');
  };

  const renderStatusChip = (status: string) => {
    switch (status) {
      case 'in_progress':
        return <Chip label="In Progress" color="info" size="small" />;
      case 'pending':
        return <Chip label="Pending" color="warning" size="small" />;
      case 'completed':
        return <Chip label="Completed" color="success" size="small" />;
      case 'approved':
        return <Chip label="Approved" color="success" size="small" />;
      case 'rejected':
        return <Chip label="Rejected" color="error" size="small" />;
      case 'failed':
        return <Chip label="Failed" color="error" size="small" />;
      default:
        return <Chip label={status} size="small" />;
    }
  };

  const activeFilterCount = (Object.keys(appliedFilters) as (keyof OrganizationFilters)[]).filter(
    key => appliedFilters[key] && appliedFilters[key]!.toString().trim() !== ''
  ).length;

  // Loading
  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '50vh' }}>
        <CircularProgress />
      </Box>
    );
  }

  // Error
  if (error) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error">Failed to load organizations. Please try again later.</Alert>
        <Button variant="outlined" sx={{ mt: 2 }} onClick={() => refetch()}>
          Retry
        </Button>
      </Box>
    );
  }

  // Empty
  if (!data) {
    return null;
  }

  return (
    <div className="appWrapper">
      <Box
        className="pageHeader"
        sx={{
          display: 'flex',
          flexDirection: { xs: 'column', sm: 'row' },
          alignItems: { xs: 'flex-start', sm: 'center' },
          justifyContent: 'space-between',
          rowGap: 2,
          mb: 2,
        }}
      >
        <Typography variant="h6" className="pageTitle">
          Organizations
          {activeFilterCount > 0 && (
            <Typography component="span" variant="body2" sx={{ ml: 1, color: 'text.secondary' }}>
              ({activeFilterCount} filter{activeFilterCount !== 1 ? 's' : ''} active)
            </Typography>
          )}
        </Typography>
        <Box sx={{ display: 'flex', gap: 1, alignSelf: { xs: 'stretch', sm: 'auto' } }}>
          {activeFilterCount > 0 && (
            <Button
              variant="outlined"
              onClick={clearAllFilters}
              size="small"
              sx={{ whiteSpace: 'nowrap' }}
              startIcon={<ClearIcon />}
            >
              Clear Filters
            </Button>
          )}
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={handleCreateOrganization}
            className="button button__solid--primary"
            sx={{ whiteSpace: 'nowrap' }}
          >
            Create Organization
          </Button>
        </Box>
      </Box>

      {/* Date Filter Popover */}
      <Popover
        open={Boolean(dateFilterAnchorEl)}
        anchorEl={dateFilterAnchorEl}
        onClose={closeDateFilter}
        anchorOrigin={{
          vertical: 'bottom',
          horizontal: 'left',
        }}
        transformOrigin={{
          vertical: 'top',
          horizontal: 'left',
        }}
        sx={{
          '& .MuiPopover-paper': {
            p: 2,
            minWidth: 300,
          },
        }}
      >
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <Typography variant="subtitle2">Filter by Date Range</Typography>
          
          <TextField
            size="small"
            type="date"
            label="From Date"
            value={pendingDateFilters.created_at_after || ''}
            onChange={(e) => handlePendingDateFilterChange('created_at_after', e.target.value)}
            InputLabelProps={{ shrink: true }}
            fullWidth
            slotProps={{
              input: {
                endAdornment: pendingDateFilters.created_at_after && (
                  <InputAdornment position="end">
                    <IconButton
                      size="small"
                      onMouseDown={(e) => e.preventDefault()}
                      onClick={() => handlePendingDateFilterChange('created_at_after', '')}
                    >
                      <ClearIcon fontSize="small" />
                    </IconButton>
                  </InputAdornment>
                ),
              },
            }}
          />
          
          <TextField
            size="small"
            type="date"
            label="To Date"
            value={pendingDateFilters.created_at_before || ''}
            onChange={(e) => handlePendingDateFilterChange('created_at_before', e.target.value)}
            InputLabelProps={{ shrink: true }}
            fullWidth
            slotProps={{
              input: {
                endAdornment: pendingDateFilters.created_at_before && (
                  <InputAdornment position="end">
                    <IconButton
                      size="small"
                      onMouseDown={(e) => e.preventDefault()}
                      onClick={() => handlePendingDateFilterChange('created_at_before', '')}
                    >
                      <ClearIcon fontSize="small" />
                    </IconButton>
                  </InputAdornment>
                ),
              },
            }}
          />
          
          <Box sx={{ display: 'flex', justifyContent: 'space-between', gap: 1, mt: 1 }}>
            <Button
              size="small"
              variant="outlined"
              onClick={clearDateFilter}
              disabled={!pendingDateFilters.created_at_after && !pendingDateFilters.created_at_before}
            >
              Clear
            </Button>
            <Box sx={{ display: 'flex', gap: 1 }}>
              <Button
                size="small"
                variant="outlined"
                onClick={closeDateFilter}
              >
                Cancel
              </Button>
              <Button
                size="small"
                variant="contained"
                onClick={applyDateFilter}
              >
                Apply
              </Button>
            </Box>
          </Box>
        </Box>
      </Popover>

      <div className="appGridContainer">
        <div className="gridWrapper">
          <Paper sx={{ width: '100%', overflow: 'hidden' }}>
            {isFetching && (
              <Box sx={{ display: 'flex', justifyContent: 'center', p: 1 }}>
                <CircularProgress size={24} />
                <Typography variant="body2" sx={{ ml: 1, alignSelf: 'center' }}>
                  Loading...
                </Typography>
              </Box>
            )}

            <TableContainer component={Paper}>
              <Table stickyHeader aria-label="organizations table">
                <TableHead>
                  <TableRow>
                    {makeHeader('Name', 'name', { width: 200, minWidth: 200 })}
                    {makeHeader('Slug', 'slug', { width: 200, minWidth: 200 })}
                    {makeHeader('Description', 'description', { width: 350, minWidth: 350 })}
                    {makeHeader('SSO', 'sso_enabled', { width: 120, minWidth: 120 })}
                    {makeHeader('SSO Provider', 'sso_provider', { width: 180, minWidth: 180 })}
                    {makeHeader('Active', 'is_active', { width: 120, minWidth: 120 })}
                    {makeHeader('Provisioning Status', 'provisioning_status', { width: 180, minWidth: 180 })}
                    {makeHeader('Organization ID', 'organization_id', { width: 180, minWidth: 180 })}
                    <TableCell sx={{width: "150px"}}>Users</TableCell>
                    {makeHeader('Created At', 'created_at', { width: 250, minWidth: 250 })}
                    <TableCell align="right" sx={{width: "180px", position: 'sticky', right: 0, backgroundColor: 'background.paper', zIndex: 2}}>Actions</TableCell>
                  </TableRow>
                </TableHead>

                <TableBody>
                  {data.results.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={11} align="center">
                        No organizations found
                      </TableCell>
                    </TableRow>
                  ) : (
                    data.results.map((org) => (
                      <TableRow key={org.id} hover>
                        <TableCell sx={{ width: 200, minWidth: 200 }}>{org.name}</TableCell>
                        <TableCell sx={{ width: 200, minWidth: 200 }}>{org.slug}</TableCell>
                        <TableCell sx={{ width: 350, minWidth: 350 }}>{org.description || '--'}</TableCell>
                        <TableCell sx={{ width: 120, minWidth: 120 }}>
                          {org.sso_enabled ? (
                            <Chip label="Yes" color="success" size="small" />
                          ) : (
                            <Chip label="No" color="error" size="small" />
                          )}
                        </TableCell>
                        <TableCell sx={{ width: 180, minWidth: 180 }}>{org.sso_provider || '--'}</TableCell>
                        <TableCell sx={{ width: 120, minWidth: 120 }}>
                          <Chip
                            label={org.is_active ? 'Active' : 'Inactive'}
                            color={org.is_active ? 'success' : 'error'}
                            size="small"
                          />
                        </TableCell>
                        <TableCell sx={{ width: 180, minWidth: 180 }}>
                          {org.provisioning_status ? renderStatusChip(org.provisioning_status) : 'N/A'}
                        </TableCell>
                        <TableCell sx={{ width: 180, minWidth: 180 }}>{org.organization_id || 'N/A'}</TableCell>
                        <TableCell sx={{width: "150px"}}>{org.user_count || 0}</TableCell>
                        <TableCell sx={{width: "180px"}}>
                          {org.created_at ? new Date(org.created_at).toLocaleString() : 'N/A'}
                        </TableCell>
                        <TableCell sx={{
                            border: 'none',
                            py: 1,
                            position: 'sticky',
                            right: 0,
                            backgroundColor: 'background.paper',
                            zIndex: 1
                          }} align="right"
                        >
                          <Box 
                            sx={{
                              display: 'flex',
                              flexDirection: 'row',
                              alignItems: 'center',
                              justifyContent: 'flex-end',
                              gap: 1
                            }}
                          >
                            <Tooltip title="View Details">
                              <IconButton
                                size="small"
                                onClick={() => navigate(`/admin/organization/${org.id}`)}
                              >
                                <VisibilityIcon fontSize="small" />
                              </IconButton>
                            </Tooltip>

                            <Tooltip title="Edit">
                              <IconButton
                                onClick={() =>
                                  navigate(`/admin/organization/${org.id}/edit`, {
                                    state: { from: `${location.pathname}${location.search}` },
                                  })
                                }
                                size="small"
                              >
                                <img src={Images.EDIT} alt="Edit" width="22" />
                              </IconButton>
                            </Tooltip>
                          </Box>
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </TableContainer>

            <TablePagination
              rowsPerPageOptions={ROWS_PER_PAGE_OPTIONS}
              component="div"
              count={data.count || 0} // Use API count
              rowsPerPage={rowsPerPage}
              // Guards against a stale/hand-edited `page` param pointing past
              // the last page, which MUI warns about.
              page={Math.min(page, Math.max(0, Math.ceil((data.count || 0) / rowsPerPage) - 1))}
              onPageChange={handleChangePage}
              onRowsPerPageChange={handleChangeRowsPerPage}
            />
          </Paper>
        </div>
      </div>
    </div>
  );
};

export default OrganizationList;