import React, { useState, useEffect } from 'react';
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
  Typography,
  Alert,
  IconButton,
  InputAdornment,
  TextField,
  Button,
  FormControl,
  Select,
  MenuItem,
  Chip,
  TablePagination,
  Popover,
} from '@mui/material';
import { Search as SearchIcon, Clear as ClearIcon, CalendarToday } from '@mui/icons-material';
import { fetchAdminUsers, AdminUser } from '../../services/adminService';
import { format } from 'date-fns';
import { useDebounce } from '@/hooks/useDebounce';

// Define search parameters interface
interface AdminUserFilters {
  search?: string;
  user_username?: string;
  user_email?: string;
  company?: string;
  user_first_name?: string;
  user_last_name?: string;
  phone?: string;
  phone_number?: string;
  organization_name?: string;
  is_active?: string;
  created_at_after?: string;
  created_at_before?: string;
  [key: string]: string | undefined;
}

type ColumnKey = keyof AdminUserFilters;

const cleanFilters = (filters: AdminUserFilters): Record<string, string> => {
  const cleaned: Record<string, string> = {};
  
  Object.entries(filters).forEach(([key, value]) => {
    if (value && value.toString().trim() !== '') {
      cleaned[key] = value;
    }
  });
  
  return cleaned;
};

const buildSearchParams = (
  filters: AdminUserFilters, 
  page: number, 
  rowsPerPage: number
): { page: number; page_size: number; search_params?: Record<string, string> } => {
  const cleanedFilters = cleanFilters(filters);
  
  const params: { page: number; page_size: number; search_params?: Record<string, string> } = {
    page: page + 1,
    page_size: rowsPerPage,
  };
  
  if (Object.keys(cleanedFilters).length > 0) {
    params.search_params = cleanedFilters;
  }
  
  return params;
};

const OrganizationAdminUsers: React.FC = () => {
  // Data, loading, error state
  const [adminUsers, setAdminUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Pagination
  const [page, setPage] = useState<number>(0);
  const [rowsPerPage, setRowsPerPage] = useState<number>(10);
  const [totalUsers, setTotalUsers] = useState<number>(0);

  // Column header search state
  const [columnSearch, setColumnSearch] = useState<AdminUserFilters>({
    user_username: '',
    user_email: '',
    company: '',
    user_first_name: '',
    user_last_name: '',
    phone: '',
    phone_number: '',
    organization_name: '',
    is_active: '',
    created_at_after: '',
    created_at_before: '',
  });
  
  // Separate state for pending date filter changes (before Apply)
  const [pendingDateFilters, setPendingDateFilters] = useState<{
    created_at_after?: string;
    created_at_before?: string;
  }>({});
  
  const [activeSearchColumn, setActiveSearchColumn] = useState<ColumnKey | null>(null);
  const [dateFilterAnchorEl, setDateFilterAnchorEl] = useState<null | HTMLElement>(null);
  
  const debouncedFilters = useDebounce(columnSearch, 1000);

  useEffect(() => {
    setPage(0);
  }, [debouncedFilters]);

  useEffect(() => {
    const loadAdminUsers = async () => {
      try {
        setLoading(true);
        setError(null);

        const searchParams = buildSearchParams(debouncedFilters, page, rowsPerPage);
        
        const response = await fetchAdminUsers(searchParams);
        setAdminUsers(response.users);
        setTotalUsers(response.total);
      } catch (err) {
        console.error('Failed to fetch admin users:', err);
        if (err && typeof err === 'object' && 'response' in err) {
          const apiError = err as {
            response?: { data?: { error?: string; details?: string } };
          };
          if (
            apiError.response?.data?.error?.includes('Admin role not found')
          ) {
            setError(
              apiError.response.data.details
                ? `${apiError.response.data.error} ${apiError.response.data.details}`
                : 'Admin role not found in Auth0. Please ensure the "Admin" role is created in Auth0 before using this feature.'
            );
          } else if (apiError.response?.data?.error) {
            setError(`Error: ${apiError.response.data.error}`);
          } else {
            setError('Failed to load admin users. Please try again later.');
          }
        } else {
          setError('Failed to load admin users. Please try again later.');
        }
        setAdminUsers([]);
      } finally {
        setLoading(false);
      }
    };
    loadAdminUsers();
  }, [page, rowsPerPage, debouncedFilters]);

  const toggleSearch = (col: ColumnKey) => {
    if (col === 'created_at') {
      return; // We handle date filter separately via popover
    }
    setActiveSearchColumn((prev) => (prev === col ? null : col));
  };

  const openDateFilter = (event: React.MouseEvent<HTMLElement>) => {
    // Initialize pending filters with current applied filters
    setPendingDateFilters({
      created_at_after: columnSearch.created_at_after || '',
      created_at_before: columnSearch.created_at_before || '',
    });
    setDateFilterAnchorEl(event.currentTarget);
  };

  const closeDateFilter = () => {
    setDateFilterAnchorEl(null);
    setPendingDateFilters({});
  };

  const applyDateFilter = () => {
    // Apply pending filters to the main columnSearch
    setColumnSearch((prev) => ({
      ...prev,
      created_at_after: pendingDateFilters.created_at_after || '',
      created_at_before: pendingDateFilters.created_at_before || '',
    }));
    closeDateFilter();
  };

  const clearDateFilter = () => {
    // Clear both pending and applied filters
    setPendingDateFilters({});
    setColumnSearch((prev) => ({
      ...prev,
      created_at_after: '',
      created_at_before: '',
    }));
    closeDateFilter();
  };

  const clearSearch = (col: ColumnKey) => {
    if (col === 'created_at') {
      clearDateFilter();
      return;
    }
    setColumnSearch((cs) => ({ ...cs, [col]: '' }));
  };

  const stopSearchEdit = () => setActiveSearchColumn(null);

  const handleSearchChange = (col: ColumnKey, value: string) => {
    if (col === 'created_at') {
      // This shouldn't be called for date column
      return;
    }
    setColumnSearch((cs) => ({ ...cs, [col]: value }));
  };

  const handlePendingDateFilterChange = (field: 'created_at_after' | 'created_at_before', value: string) => {
    setPendingDateFilters((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const clearAllFilters = () => {
    setColumnSearch({
      user_username: '',
      user_email: '',
      company: '',
      user_first_name: '',
      user_last_name: '',
      phone: '',
      phone_number: '',
      organization_name: '',
      is_active: '',
      created_at_after: '',
      created_at_before: '',
    });
    setActiveSearchColumn(null);
    setDateFilterAnchorEl(null);
    setPendingDateFilters({});
  };

  const activeFilterCount = Object.keys(cleanFilters(columnSearch)).length;

  const hasDateFilter = () => {
    return !!(columnSearch.created_at_after || columnSearch.created_at_before);
  };

  const formatDateRangeDisplay = () => {
    const from = columnSearch.created_at_after;
    const to = columnSearch.created_at_before;
    
    if (!from && !to) return '';
    
    const formatDateStr = (dateStr: string) => {
      try {
        return format(new Date(dateStr), 'MM/dd/yyyy');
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

  function makeHeader(label: string, searchKey?: ColumnKey, width?: string | number) {
    const isDateColumn = searchKey === 'created_at';
    
    if (isDateColumn) {
      const dateRangeDisplay = formatDateRangeDisplay();
      const hasDateFilterValue = hasDateFilter();
      
      return (
        <TableCell
          sx={{
            width: width,
            minWidth: width,
          }}
        >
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
    
    // For non-date columns (original logic)
    const searchValue = columnSearch[searchKey as string] || '';
    const hasSearchValue = searchValue.trim() !== '';
    
    const renderSearchField = () => {
      if (searchKey === 'is_superuser' || searchKey === 'is_staff' || searchKey === 'is_active') {
        const options = { true: 'Yes', false: 'No' };
        return (
          <FormControl size="small" variant='outlined'>
            <Select
              value={searchValue}
              onChange={(e) => handleSearchChange(searchKey as ColumnKey, e.target.value as string)}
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
      } else {
        return (
          <TextField
            size="small"
            fullWidth
            placeholder={`Search ${label.toLowerCase()}...`}
            value={searchValue}
            onChange={(e) => handleSearchChange(searchKey as ColumnKey, e.target.value)}
            onBlur={stopSearchEdit}
            autoFocus
            InputProps={{
              endAdornment: hasSearchValue && (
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
    
    return (
      <TableCell
        sx={{
          width: width,
          minWidth: width,
        }}
      >
        {activeSearchColumn === searchKey && searchKey ? (
          renderSearchField()
        ) : (
          <Box display="flex" alignItems="center" justifyContent="space-between">
            <span>{label}</span>
            {searchKey && (
              <IconButton
                size="small"
                onClick={() => toggleSearch(searchKey)}
                color={hasSearchValue ? 'primary' : 'default'}
              >
                <SearchIcon fontSize="small" />
              </IconButton>
            )}
          </Box>
        )}
      </TableCell>
    );
  }

  const formatDate = (dateString: string) => {
    try {
      return dateString ? format(new Date(dateString), 'MMM dd, yyyy') : 'N/A';
    } catch {
      return dateString;
    }
  };

  // Pagination event handlers
  const handleChangePage = (_: unknown, newPage: number) => setPage(newPage);
  const handleChangeRowsPerPage = (e: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(e.target.value, 10));
    setPage(0);
  };

  const handleRetry = () => {
    const searchParams = buildSearchParams(debouncedFilters, page, rowsPerPage);
    fetchAdminUsers(searchParams)
      .then((response) => {
        setAdminUsers(response.users);
        setTotalUsers(response.total);
        setError(null);
      })
      .catch((err) => {
        console.error('Retry failed:', err);
        setError('Failed to load admin users. Please try again later.');
      });
  };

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
          Organization Admin Users
          {activeFilterCount > 0 && (
            <Typography component="span" variant="body2" sx={{ ml: 1, color: 'text.secondary' }}>
              ({activeFilterCount} filter{activeFilterCount !== 1 ? 's' : ''} active)
            </Typography>
          )}
        </Typography>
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
        <div className="gridHeader">
          <div className="gridHeadLeft">
            {totalUsers > 0 && (
              <Typography variant="body2" color="text.secondary">
                Total: {totalUsers} admin users
              </Typography>
            )}
          </div>
        </div>
        <div className="gridWrapper">
          {loading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
              <CircularProgress />
            </Box>
          ) : error ? (
            <Box sx={{ p: 3 }}>
              <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>
              <Button variant="outlined" onClick={handleRetry}>
                Retry
              </Button>
            </Box>
          ) : (
            <>
              <TableContainer component={Paper}>
                <Table>
                  <TableHead>
                    <TableRow>
                      {makeHeader('Name', 'user_username', '200px')}
                      {makeHeader('First Name', 'user_first_name', '150px')}
                      {makeHeader('Last Name', 'user_last_name', '150px')}
                      {makeHeader('Email', 'user_email', '280px')}
                      <TableCell sx={{width: "200px", minWidth: "200px"}}>Phone</TableCell>
                      {makeHeader('Company', 'organization_name', '200px')}
                      {makeHeader('Active', 'is_active', '150px')}
                      <TableCell sx={{width: "150px", minWidth: "150px"}}>Staff</TableCell>
                      <TableCell sx={{width: "150px", minWidth: "150px"}}>Superuser</TableCell>
                      {makeHeader('Created At', 'created_at', '200px')}
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {adminUsers.length === 0 ? (
                      <TableRow>
                        <TableCell colSpan={10} align="center">
                          {activeFilterCount > 0 
                            ? 'No admin users match your filters' 
                            : 'No admin users found'
                          }
                        </TableCell>
                      </TableRow>
                    ) : (
                      adminUsers.map((user, index) => (
                        <TableRow key={index} hover>
                          <TableCell>{user.name || 'N/A'}</TableCell>
                          <TableCell>{user.first_name || 'N/A'}</TableCell>
                          <TableCell>{user.last_name || 'N/A'}</TableCell>
                          <TableCell>{user.email}</TableCell>
                          <TableCell>
                            {user.phone_number_detail?.dial_code && user.phone_number_detail?.national_number
                              ? `${user.phone_number_detail.dial_code}${user.phone_number_detail.national_number}`
                              : 'N/A'}
                          </TableCell>
                          <TableCell>{user.company_name || 'N/A'}</TableCell>
                          <TableCell>
                            {user.is_active ? (
                              <Chip label="Yes" color="success" size="small" />
                            ) : (
                              <Chip label="No" color="error" size="small" />
                            )}
                          </TableCell>
                          <TableCell>
                            {user.is_staff ? (
                              <Chip label="Yes" color="success" size="small" />
                            ) : (
                              <Chip label="No" color="error" size="small" />
                            )}
                          </TableCell>
                          <TableCell>
                            {user.is_superuser ? (
                              <Chip label="Yes" color="success" size="small" />
                            ) : (
                              <Chip label="No" color="error" size="small" />
                            )}
                          </TableCell>
                          <TableCell>{formatDate(user.created_at)}</TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
              </TableContainer>
              <TablePagination
                rowsPerPageOptions={[5, 10, 25, 50]}
                component="div"
                count={totalUsers}
                rowsPerPage={rowsPerPage}
                page={page}
                onPageChange={handleChangePage}
                onRowsPerPageChange={handleChangeRowsPerPage}
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default OrganizationAdminUsers;