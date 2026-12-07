import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  IconButton,
  Menu,
  MenuItem,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  Grid,
  Alert,
  CircularProgress,
  Tooltip,
} from '@mui/material';
import {
  Add as AddIcon,
  MoreVert as MoreVertIcon,
  Refresh as RefreshIcon,
  Search as SearchIcon,
  FilterList as FilterIcon,
  CloudQueue as CloudIcon,
  Stop as StopIcon,
  PlayArrow as PlayIcon,
  Delete as DeleteIcon,
  Visibility as ViewIcon,
  Edit as EditIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { tenantApi } from '../../../services/api/tenantApi';
import { Tenant, TenantStatus, TenantTier } from '../../../types/tenant';
import { useNotification } from '../../../hooks/useNotification';
import { getErrorMessage } from '../../../utils/errorUtils';

interface TenantListProps {
  onTenantSelect?: (tenant: Tenant) => void;
}

const TenantList: React.FC<TenantListProps> = ({ onTenantSelect }) => {
  const navigate = useNavigate();
  const { showNotification } = useNotification();
  
  // State
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<TenantStatus | ''>('');
  const [tierFilter, setTierFilter] = useState<TenantTier | ''>('');
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [selectedTenant, setSelectedTenant] = useState<Tenant | null>(null);
  const [autoRefreshing, setAutoRefreshing] = useState(false);
  const [previousTenants, setPreviousTenants] = useState<Tenant[]>([]);
  const [confirmDialog, setConfirmDialog] = useState<{
    open: boolean;
    title: string;
    message: string;
    action: () => void;
  }>({
    open: false,
    title: '',
    message: '',
    action: () => {},
  });

  // Load tenants
  const loadTenants = async (isAutoRefresh = false) => {
    try {
      if (!isAutoRefresh) {
        setLoading(true);
      }
      setError(null);
      const response = await tenantApi.getTenants({
        search: searchTerm,
        status: statusFilter || undefined,
        tier: tierFilter || undefined,
      });
      const newTenants = Array.isArray(response) ? response : response.results || [];
      
      // Check for status changes from provisioning to active
      if (isAutoRefresh && previousTenants.length > 0) {
        newTenants.forEach(newTenant => {
          const oldTenant = previousTenants.find(t => t.id === newTenant.id);
          if (oldTenant && oldTenant.status === 'provisioning' && newTenant.status === 'active') {
            showNotification(`🎉 Tenant "${newTenant.name}" is now active and ready to use!`, 'success');
          }
        });
      }
      
      setPreviousTenants(tenants);
      setTenants(newTenants);
    } catch (err) {
      setError('Failed to load tenants');
      if (!isAutoRefresh) {
        showNotification('Failed to load tenants', 'error');
      }
    } finally {
      if (!isAutoRefresh) {
        setLoading(false);
      }
    }
  };

  useEffect(() => {
    loadTenants();
  }, [searchTerm, statusFilter, tierFilter]);

  // Auto-refresh for tenants in provisioning status
  useEffect(() => {
    const hasProvisioningTenants = tenants.some(tenant => tenant.status === 'provisioning');
    
    if (hasProvisioningTenants) {
      setAutoRefreshing(true);
      console.log('[TenantList] Starting auto-refresh for provisioning tenants');
      
      const interval = setInterval(async () => {
        console.log('[TenantList] Auto-refreshing due to provisioning tenants');
        await loadTenants(true); // Pass true to indicate this is an auto-refresh
      }, 5000); // Poll every 5 seconds
      
      return () => {
        clearInterval(interval);
        setAutoRefreshing(false);
        console.log('[TenantList] Stopped auto-refresh');
      };
    } else {
      setAutoRefreshing(false);
    }
  }, [tenants, searchTerm, statusFilter, tierFilter]);

  // Status color mapping
  const getStatusColor = (status: TenantStatus): 'default' | 'primary' | 'secondary' | 'error' | 'info' | 'success' | 'warning' => {
    switch (status) {
      case 'active':
        return 'success';
      case 'pending':
        return 'warning';
      case 'provisioning':
        return 'info';
      case 'suspended':
        return 'error';
      case 'terminated':
        return 'default';
      default:
        return 'default';
    }
  };

  // Tier color mapping
  const getTierColor = (tier: TenantTier): 'default' | 'primary' | 'secondary' | 'error' | 'info' | 'success' | 'warning' => {
    switch (tier) {
      case 'basic':
        return 'default';
      case 'standard':
        return 'primary';
      case 'premium':
        return 'secondary';
      case 'enterprise':
        return 'success';
      default:
        return 'default';
    }
  };

  // Handle menu actions
  const handleMenuClick = (event: React.MouseEvent<HTMLElement>, tenant: Tenant) => {
    setAnchorEl(event.currentTarget);
    setSelectedTenant(tenant);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
    setSelectedTenant(null);
  };

  // Tenant actions
  const handleProvisionTenant = async (tenant: Tenant) => {
    try {
      const result = await tenantApi.provisionTenant(tenant.id, {
        force_reprovision: tenant.status === 'terminated'
      });
      showNotification(
        `Provisioning started for ${tenant.name}. Task ID: ${result.task_id}`,
        'success'
      );
      loadTenants();
    } catch (err) {
      showNotification(getErrorMessage(err, 'Failed to start provisioning'), 'error');
    }
    handleMenuClose();
  };

  const handleSuspendTenant = async (tenant: Tenant) => {
    setConfirmDialog({
      open: true,
      title: 'Suspend Tenant',
      message: `Are you sure you want to suspend "${tenant.name}"? This will make the tenant inaccessible.`,
      action: async () => {
        try {
          await tenantApi.updateTenantStatus(tenant.id, 'suspended');
          showNotification(`${tenant.name} has been suspended`, 'success');
          loadTenants();
        } catch (err) {
          showNotification('Failed to suspend tenant', 'error');
        }
        setConfirmDialog({ ...confirmDialog, open: false });
      },
    });
    handleMenuClose();
  };

  const handleActivateTenant = async (tenant: Tenant) => {
    try {
      await tenantApi.updateTenantStatus(tenant.id, 'active');
      showNotification(`${tenant.name} has been activated`, 'success');
      loadTenants();
    } catch (err) {
      showNotification('Failed to activate tenant', 'error');
    }
    handleMenuClose();
  };

  const handleDeleteTenant = async (tenant: Tenant) => {
    setConfirmDialog({
      open: true,
      title: 'Delete Tenant',
      message: `Are you sure you want to delete "${tenant.name}"? This action cannot be undone and will permanently remove all tenant data.`,
      action: async () => {
        try {
          await tenantApi.deleteTenant(tenant.id);
          showNotification(`${tenant.name} has been deleted`, 'success');
          loadTenants();
        } catch (err) {
          showNotification('Failed to delete tenant', 'error');
        }
        setConfirmDialog({ ...confirmDialog, open: false });
      },
    });
    handleMenuClose();
  };

  // Filter tenants
  const filteredTenants = tenants.filter(tenant => {
    const matchesSearch = tenant.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         tenant.slug.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = !statusFilter || tenant.status === statusFilter;
    const matchesTier = !tierFilter || tenant.tier === tierFilter;
    
    return matchesSearch && matchesStatus && matchesTier;
  });

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1">
          Tenant Management
        </Typography>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={() => navigate('/tenants/create')}
        >
          Create Tenant
        </Button>
      </Box>

      {/* Filters */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                placeholder="Search tenants..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                InputProps={{
                  startAdornment: <SearchIcon sx={{ mr: 1, color: 'text.secondary' }} />,
                }}
              />
            </Grid>
            <Grid item xs={12} md={3}>
              <FormControl fullWidth>
                <InputLabel>Status</InputLabel>
                <Select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value as TenantStatus)}
                  label="Status"
                >
                  <MenuItem value="">All Statuses</MenuItem>
                  <MenuItem value="pending">Pending</MenuItem>
                  <MenuItem value="provisioning">Provisioning</MenuItem>
                  <MenuItem value="active">Active</MenuItem>
                  <MenuItem value="suspended">Suspended</MenuItem>
                  <MenuItem value="terminated">Terminated</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} md={3}>
              <FormControl fullWidth>
                <InputLabel>Tier</InputLabel>
                <Select
                  value={tierFilter}
                  onChange={(e) => setTierFilter(e.target.value as TenantTier)}
                  label="Tier"
                >
                  <MenuItem value="">All Tiers</MenuItem>
                  <MenuItem value="basic">Basic</MenuItem>
                  <MenuItem value="standard">Standard</MenuItem>
                  <MenuItem value="premium">Premium</MenuItem>
                  <MenuItem value="enterprise">Enterprise</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} md={2}>
              <Button
                fullWidth
                variant="outlined"
                startIcon={autoRefreshing ? <CircularProgress size={16} /> : <RefreshIcon />}
                onClick={() => loadTenants(false)}
                disabled={loading}
              >
                {autoRefreshing ? 'Auto-refreshing...' : 'Refresh'}
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Error Alert */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {/* Tenants Table */}
      <Card>
        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Name</TableCell>
                <TableCell>Slug</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Tier</TableCell>
                <TableCell>Users</TableCell>
                <TableCell>Created</TableCell>
                <TableCell align="right">Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {filteredTenants.map((tenant) => (
                <TableRow
                  key={tenant.id}
                  hover
                  onClick={() => onTenantSelect?.(tenant)}
                  sx={{ cursor: onTenantSelect ? 'pointer' : 'default' }}
                >
                  <TableCell>
                    <Box>
                      <Typography variant="subtitle2">{tenant.name}</Typography>
                      {tenant.description && (
                        <Typography variant="body2" color="text.secondary">
                          {tenant.description}
                        </Typography>
                      )}
                    </Box>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2" fontFamily="monospace">
                      {tenant.slug}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Box display="flex" alignItems="center" gap={1}>
                      <Chip
                        label={tenant.status}
                        color={getStatusColor(tenant.status)}
                        size="small"
                      />
                      {tenant.status === 'provisioning' && (
                        <Tooltip title="Infrastructure is being provisioned">
                          <CircularProgress size={16} />
                        </Tooltip>
                      )}
                      {tenant.status === 'pending' && (
                        <Tooltip title="Ready for provisioning">
                          <CloudIcon fontSize="small" color="action" />
                        </Tooltip>
                      )}
                    </Box>
                  </TableCell>
                  <TableCell>
                    <Chip
                      label={tenant.tier}
                      color={getTierColor(tenant.tier)}
                      size="small"
                      variant="outlined"
                    />
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">
                      {tenant.user_count || 0} / {tenant.max_users}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">
                      {new Date(tenant.created_at).toLocaleDateString('en-US')}
                    </Typography>
                  </TableCell>
                  <TableCell align="right">
                    <IconButton
                      onClick={(e) => {
                        e.stopPropagation();
                        handleMenuClick(e, tenant);
                      }}
                    >
                      <MoreVertIcon />
                    </IconButton>
                  </TableCell>
                </TableRow>
              ))}
              {filteredTenants.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7} align="center">
                    <Typography variant="body2" color="text.secondary">
                      No tenants found
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>

      {/* Action Menu */}
      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleMenuClose}
      >
        <MenuItem onClick={() => navigate(`/tenants/${selectedTenant?.id}`)}>
          <ViewIcon sx={{ mr: 1 }} />
          View Details
        </MenuItem>
        <MenuItem onClick={() => navigate(`/tenants/${selectedTenant?.id}/edit`)}>
          <EditIcon sx={{ mr: 1 }} />
          Edit
        </MenuItem>
        {(selectedTenant?.status === 'pending' || selectedTenant?.status === 'terminated') && (
          <MenuItem onClick={() => handleProvisionTenant(selectedTenant)}>
            <CloudIcon sx={{ mr: 1 }} />
            {selectedTenant?.status === 'terminated' ? 'Re-provision' : 'Provision Infrastructure'}
          </MenuItem>
        )}
        {selectedTenant?.status === 'active' && (
          <MenuItem onClick={() => handleSuspendTenant(selectedTenant)}>
            <StopIcon sx={{ mr: 1 }} />
            Suspend
          </MenuItem>
        )}
        {selectedTenant?.status === 'suspended' && (
          <MenuItem onClick={() => handleActivateTenant(selectedTenant)}>
            <PlayIcon sx={{ mr: 1 }} />
            Activate
          </MenuItem>
        )}
        <MenuItem onClick={() => selectedTenant && handleDeleteTenant(selectedTenant)} sx={{ color: 'error.main' }}>
          <DeleteIcon sx={{ mr: 1 }} />
          Delete
        </MenuItem>
      </Menu>

      {/* Confirmation Dialog */}
      <Dialog
        open={confirmDialog.open}
        onClose={() => setConfirmDialog({ ...confirmDialog, open: false })}
      >
        <DialogTitle>{confirmDialog.title}</DialogTitle>
        <DialogContent>
          <Typography>{confirmDialog.message}</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmDialog({ ...confirmDialog, open: false })}>
            Cancel
          </Button>
          <Button onClick={confirmDialog.action} color="primary" variant="contained">
            Confirm
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default TenantList;