import React, { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  FormControl,
  IconButton,
  InputAdornment,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  SelectChangeEvent,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TextField,
  Typography,
  Tooltip,
} from '@mui/material';
import {
  Search as SearchIcon,
  Refresh as RefreshIcon,
  Send as SendIcon,
  Clear as ClearIcon,
  Visibility as VisibilityIcon,
  Edit as EditIcon,
} from '@mui/icons-material';
import { format } from 'date-fns';
import {
  useListUsersQuery,
  useResendInvitationMutation,
  User,
  UserFilterParams,
} from '../../store/api/userApi';

// ---- Types ----
type ColumnSearch = {
  name: string;
  email: string;
  role: string;
  status: string;
  active: string;
};
type ColumnKey = keyof ColumnSearch;

const UserList: React.FC = () => {
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [filters, setFilters] = useState<UserFilterParams>({
    invitation_status: 'all',
    page: 1,
    page_size: 10,
  });
  const [searchTerm, setSearchTerm] = useState('');
  const [columnSearch, setColumnSearch] = useState<ColumnSearch>({
    name: '',
    email: '',
    role: '',
    status: '',
    active: '',
  });
  const [activeSearchColumn, setActiveSearchColumn] =
    useState<ColumnKey | null>(null);

  const {
    data: userData,
    isLoading,
    isFetching,
    error: queryError,
    refetch,
  } = useListUsersQuery(filters);

  const [resendInvitation, { isLoading: isResending }] =
    useResendInvitationMutation();
  const [resendingUserId, setResendingUserId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const users = userData?.results || [];
  const navigate = useNavigate();
  const totalCount = userData?.count || 0;
  const errorMessage =
    error || (queryError ? 'Failed to load users. Please try again.' : null);

  // --- VIEW/EDIT STUBS ---
  const handleViewUser = (userId: string) => {
    navigate(`/users/${userId}`);
  };
  const handleEditUser = (userId: string) => {
    navigate(`/users/${userId}/edit`);
  };

  const handleChangePage = (_event: unknown, newPage: number) => {
    setPage(newPage);
    setFilters({
      ...filters,
      page: newPage + 1,
    });
  };
  const handleChangeRowsPerPage = (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    const newRowsPerPage = parseInt(event.target.value, 10);
    setRowsPerPage(newRowsPerPage);
    setPage(0);
    setFilters({
      ...filters,
      page: 1,
      page_size: newRowsPerPage,
    });
  };
  const handleFilterChange = (
    event: SelectChangeEvent | React.ChangeEvent<HTMLInputElement>
  ) => {
    const name = event.target.name;
    const value = event.target.value;
    if (name) {
      setFilters({
        ...filters,
        [name]: value,
        page: 1,
      });
      setPage(0);
    }
  };
  const handleSearch = () => {
    setFilters({
      ...filters,
      search: searchTerm,
      page: 1,
    });
    setPage(0);
  };
  const handleSearchKeyPress = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter') handleSearch();
  };

  const handleResendInvitation = async (userId: string) => {
    setResendingUserId(userId);
    setError(null);
    try {
      await resendInvitation(userId).unwrap();
    } catch (err) {
      if (typeof err === 'object' && err !== null) {
        const errorObj = err as {
          status?: number;
          data?: { message?: string };
        };
        if (errorObj.status === 429)
          setError('Too many invitation requests. Please try again later.');
        else if (errorObj.data?.message) setError(errorObj.data.message);
        else setError('Failed to resend invitation. Please try again.');
      } else setError('Failed to resend invitation. Please try again.');
    } finally {
      setResendingUserId(null);
    }
  };

  const getInvitationStatusChip = (user: User) => {
    if (user.invitation_accepted_at) {
      return (
        <Chip
          label="Invite Accepted"
          color="success"
          size="small"
          sx={{ fontWeight: 'medium' }}
        />
      );
    } else if (user.invitation_sent_at) {
      return (
        <Chip
          label="Invite Sent"
          color="primary"
          size="small"
          sx={{ fontWeight: 'medium' }}
        />
      );
    } else {
      return (
        <Chip
          label="No Invitation"
          color="default"
          size="small"
          sx={{ fontWeight: 'medium' }}
        />
      );
    }
  };
  const formatDate = (dateString: string | null) => {
    if (!dateString) return '-';
    try {
      return format(new Date(dateString), 'MMM d, yyyy h:mm a');
    } catch (err) {
      return dateString;
    }
  };

  // -- Inline column header search handling --
  const toggleSearch = (col: ColumnKey) =>
    setActiveSearchColumn((prev) => (prev === col ? null : col));
  const clearSearch = (col: ColumnKey) =>
    setColumnSearch((cs) => ({ ...cs, [col]: '' }));
  const stopSearchEdit = () => setActiveSearchColumn(null);

  // -- Header helper
  function makeHeader(
    label: string,
    searchKey?: ColumnKey,
    isSelect?: boolean
  ) {
    return (
      <TableCell sx={{ minWidth: searchKey === 'email' ? 200 : 150 }}>
        {activeSearchColumn === searchKey && searchKey ? (
          isSelect ? (
            <Select
              size="small"
              value={columnSearch[searchKey]}
              onChange={(e) =>
                setColumnSearch((cs) => ({
                  ...cs,
                  [searchKey]: e.target.value,
                }))
              }
              onBlur={stopSearchEdit}
              autoFocus
              displayEmpty
              sx={{ minWidth: 105 }}
            >
              <MenuItem value="">All</MenuItem>
              {searchKey === 'role' ? (
                <>
                  <MenuItem value="user">User</MenuItem>
                  <MenuItem value="admin">Admin</MenuItem>
                  <MenuItem value="superadmin">Super Admin</MenuItem>
                </>
              ) : searchKey === 'active' ? (
                <>
                  <MenuItem value="active">Active</MenuItem>
                  <MenuItem value="inactive">Inactive</MenuItem>
                </>
              ) : (
                <>
                  <MenuItem value="accepted">Invite Accepted</MenuItem>
                  <MenuItem value="sent">Invite Sent</MenuItem>
                  <MenuItem value="notinvited">No Invitation</MenuItem>
                </>
              )}
            </Select>
          ) : (
            <TextField
              size="small"
              fullWidth
              placeholder={`Search ${label.toLowerCase()}...`}
              value={columnSearch[searchKey]}
              onChange={(e) =>
                setColumnSearch((cs) => ({
                  ...cs,
                  [searchKey]: e.target.value,
                }))
              }
              onBlur={stopSearchEdit}
              autoFocus
              InputProps={{
                endAdornment: columnSearch[searchKey] && (
                  <InputAdornment position="end">
                    <IconButton
                      size="small"
                      onClick={() => clearSearch(searchKey)}
                    >
                      <ClearIcon fontSize="small" />
                    </IconButton>
                  </InputAdornment>
                ),
              }}
            />
          )
        ) : (
          <Box
            display="flex"
            alignItems="center"
            justifyContent="space-between"
          >
            <span>{label}</span>
            {searchKey && (
              <IconButton
                size="small"
                onClick={() => toggleSearch(searchKey)}
                color={columnSearch[searchKey] ? 'primary' : 'default'}
              >
                <SearchIcon fontSize="small" />
              </IconButton>
            )}
          </Box>
        )}
      </TableCell>
    );
  }

  // -------- Header-column filtering (CLIENT-SIDE) --------
  const filteredUsers = useMemo(() => {
    let out = [...users];

    // Filter by role from filter select (filters.role)
    if (filters.role) {
      out = out.filter((u) =>
        u.roles?.some(
          (role: { name: string }) =>
            role.name.toLowerCase() === filters.role.toLowerCase()
        )
      );
    }

    // Invitation status
    if (filters.invitation_status && filters.invitation_status !== 'all') {
      if (filters.invitation_status === 'accepted') {
        out = out.filter((u) => !!u.invitation_accepted_at);
      } else if (filters.invitation_status === 'sent') {
        out = out.filter(
          (u) => !!u.invitation_sent_at && !u.invitation_accepted_at
        );
      }
    }

    // Inline column filtering logic
    if (columnSearch.name) {
      out = out.filter((u) =>
        `${u.first_name || ''} ${u.last_name || ''}`
          .toLowerCase()
          .includes(columnSearch.name.toLowerCase())
      );
    }
    if (columnSearch.email) {
      out = out.filter((u) =>
        (u.email || '').toLowerCase().includes(columnSearch.email.toLowerCase())
      );
    }
    // Roles
    if (columnSearch.role) {
      out = out.filter((u) =>
        u.roles?.some(
          (role: { name: string }) =>
            role.name.toLowerCase() === columnSearch.role.toLowerCase()
        )
      );
    }
    // Status
    if (columnSearch.status) {
      if (columnSearch.status === 'accepted') {
        out = out.filter((u) => !!u.invitation_accepted_at);
      } else if (columnSearch.status === 'sent') {
        out = out.filter(
          (u) => !u.invitation_accepted_at && !!u.invitation_sent_at
        );
      } else if (columnSearch.status === 'notinvited') {
        out = out.filter((u) => !u.invitation_sent_at);
      }
    }
    // ACTIVE filter
    if (columnSearch.active) {
      if (columnSearch.active === 'active') {
        out = out.filter((u) => u.is_active);
      } else if (columnSearch.active === 'inactive') {
        out = out.filter((u) => !u.is_active);
      }
    }
    return out;
  }, [users, filters, columnSearch]);

  // -- RENDER --
  return (
    <Box sx={{ mt: 3 }}>
      <Card>
        <CardContent>
          <Box
            sx={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              mb: 3,
            }}
          >
            <Typography variant="h5" component="h2">
              User List
            </Typography>
            <Button
              variant="contained"
              color="primary"
              onClick={() => refetch()}
              startIcon={<RefreshIcon />}
              disabled={isLoading || isFetching}
            >
              Refresh
            </Button>
          </Box>

          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, mb: 3 }}>
            <Box sx={{ flex: '1 1 300px', minWidth: '240px' }}>
              <TextField
                fullWidth
                label="Search Users"
                variant="outlined"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                onKeyPress={handleSearchKeyPress}
                InputProps={{
                  endAdornment: (
                    <IconButton onClick={handleSearch} edge="end">
                      <SearchIcon />
                    </IconButton>
                  ),
                }}
              />
            </Box>
            <Box sx={{ flex: '1 1 300px', minWidth: '240px' }}>
              <FormControl fullWidth variant="outlined">
                <InputLabel id="invitation-status-label">
                  Invitation Status
                </InputLabel>
                <Select
                  labelId="invitation-status-label"
                  id="invitation-status"
                  name="invitation_status"
                  value={filters.invitation_status || 'all'}
                  onChange={handleFilterChange}
                  label="Invitation Status"
                >
                  <MenuItem value="all">All</MenuItem>
                  <MenuItem value="sent">Invite Sent</MenuItem>
                  <MenuItem value="accepted">Invite Accepted</MenuItem>
                </Select>
              </FormControl>
            </Box>
            <Box sx={{ flex: '1 1 300px', minWidth: '240px' }}>
              <FormControl fullWidth variant="outlined">
                <InputLabel id="role-label">Role</InputLabel>
                <Select
                  labelId="role-label"
                  id="role"
                  name="role"
                  value={filters.role || ''}
                  onChange={handleFilterChange}
                  label="Role"
                >
                  <MenuItem value="">All Roles</MenuItem>
                  <MenuItem value="user">User</MenuItem>
                  <MenuItem value="admin">Admin</MenuItem>
                  <MenuItem value="superadmin">Super Admin</MenuItem>
                </Select>
              </FormControl>
            </Box>
          </Box>

          {errorMessage && (
            <Typography color="error" sx={{ mb: 2 }}>
              {errorMessage}
            </Typography>
          )}

          <Paper sx={{ width: '100%', overflow: 'hidden' }}>
            <TableContainer sx={{ maxHeight: 600, overflowX: 'auto' }}>
              <Table stickyHeader sx={{ minWidth: 1000 }}>
                <TableHead>
                  <TableRow>
                    {makeHeader('Name', 'name')}
                    {makeHeader('Email', 'email')}
                    {makeHeader('Role', 'role', true)}
                    {makeHeader('Active', 'active', true)}
                    {makeHeader('Status', 'status', true)}
                    <TableCell sx={{ minWidth: 150 }}>
                      Invitation Sent
                    </TableCell>
                    <TableCell sx={{ minWidth: 170 }}>
                      Invitation Accepted
                    </TableCell>
                    <TableCell align="right" sx={{ minWidth: 120 }}>
                      Actions
                    </TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {isLoading || isFetching ? (
                    <TableRow>
                      <TableCell colSpan={8} align="center" sx={{ py: 3 }}>
                        <CircularProgress />
                      </TableCell>
                    </TableRow>
                  ) : filteredUsers.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={8} align="center" sx={{ py: 3 }}>
                        <Typography variant="body1">No users found</Typography>
                      </TableCell>
                    </TableRow>
                  ) : (
                    filteredUsers.map((user) => (
                      <TableRow key={user.id} hover>
                        <TableCell sx={{ minWidth: 150 }}>
                          {user.first_name} {user.last_name}
                        </TableCell>
                        <TableCell sx={{ minWidth: 200 }}>
                          {user.email}
                        </TableCell>
                        <TableCell sx={{ minWidth: 150 }}>
                          <Box
                            sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}
                          >
                            {user.roles && user.roles.length > 0 ? (
                              user.roles.map(
                                (role: {
                                  id: React.Key | null | undefined;
                                  name: string;
                                }) => (
                                  <Chip
                                    key={role.id}
                                    label={role.name}
                                    color={
                                      role.name.toLowerCase() === 'superadmin'
                                        ? 'secondary'
                                        : role.name.toLowerCase() === 'admin'
                                          ? 'primary'
                                          : 'default'
                                    }
                                    size="small"
                                  />
                                )
                              )
                            ) : (
                              <Chip
                                label="No Role"
                                color="default"
                                size="small"
                              />
                            )}
                          </Box>
                        </TableCell>
                        <TableCell sx={{ minWidth: 100 }}>
                          {user.is_active ? (
                            <Chip
                              label="Active"
                              color="success"
                              size="small"
                              sx={{ fontWeight: 'bold' }}
                            />
                          ) : (
                            <Chip
                              label="Inactive"
                              color="default"
                              size="small"
                              sx={{ fontWeight: 'bold' }}
                            />
                          )}
                        </TableCell>
                        <TableCell sx={{ minWidth: 150 }}>
                          {getInvitationStatusChip(user)}
                        </TableCell>
                        <TableCell sx={{ minWidth: 150 }}>
                          {formatDate(user.invitation_sent_at)}
                        </TableCell>
                        <TableCell sx={{ minWidth: 170 }}>
                          {formatDate(user.invitation_accepted_at)}
                        </TableCell>
                        <TableCell align="right" sx={{ minWidth: 120 }}>
                          <Box
                            sx={{
                              display: 'flex',
                              justifyContent: 'flex-end',
                              gap: 0.5,
                            }}
                          >
                            <Tooltip title="View Details">
                              <IconButton
                                size="small"
                                onClick={() => handleViewUser(user.id)}
                                sx={{ '& .MuiSvgIcon-root': { fontSize: 18 } }}
                              >
                                <VisibilityIcon />
                              </IconButton>
                            </Tooltip>
                            <Tooltip title="Edit">
                              <IconButton
                                size="small"
                                onClick={() => handleEditUser(user.id)}
                                sx={{ '& .MuiSvgIcon-root': { fontSize: 18 } }}
                              >
                                <EditIcon />
                              </IconButton>
                            </Tooltip>
                            {/* Only show "Resend" for users with invite sent but not accepted */}
                            {/* {user.invitation_sent_at &&
                              !user.invitation_accepted_at && (
                                <Tooltip title="Resend Invitation">
                                  <span>
                                    <IconButton
                                      size="small"
                                      color="primary"
                                      onClick={() =>
                                        handleResendInvitation(user.id)
                                      }
                                      disabled={
                                        isResending &&
                                        resendingUserId === user.id
                                      }
                                    >
                                      {isResending &&
                                      resendingUserId === user.id ? (
                                        <CircularProgress size={20} />
                                      ) : (
                                        <SendIcon />
                                      )}
                                    </IconButton>
                                  </span>
                                </Tooltip>
                              )} */}
                          </Box>
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </TableContainer>

            <TablePagination
              rowsPerPageOptions={[5, 10, 25, 50]}
              component="div"
              count={filteredUsers.length}
              rowsPerPage={rowsPerPage}
              page={page}
              onPageChange={handleChangePage}
              onRowsPerPageChange={handleChangeRowsPerPage}
            />
          </Paper>
        </CardContent>
      </Card>
    </Box>
  );
};

export default UserList;
