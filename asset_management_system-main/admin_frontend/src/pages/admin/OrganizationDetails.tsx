import React from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Box,
  Button,
  CircularProgress,
  InputAdornment,
  Link,
  TextField,
  Tab,
  Tooltip,
  Snackbar,
  Alert,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  TablePagination,
  Typography,
  IconButton,
  Select,
  FormControl,
  InputLabel,
  MenuItem,
  SelectChangeEvent,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
} from '@mui/material';
import { TabContext, TabList, TabPanel } from '@mui/lab';
import Images from '@/assets/Images';
import styles from './OrganizationDetail.module.scss';
import {
  useGetOrganizationDetailQuery,
  usePerformOrganizationActionMutation,
  useGetProvisioningDetailsQuery,
  useGetAuditLogsQuery,
  useGetMigrationHistoryQuery,
  useGetOrganizationSpecificActionQuery,
  useSpecificOrganizationActionMutation,
  OrganizationActionRequest
} from '../../store/api/organizationApi';
import InfrastructureConfigDisplay from '../../components/organizations/InfrastructureConfigDisplay';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import InfoIcon from '@mui/icons-material/Info';

const OrganizationDetailPage: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  const [value, setValue] = React.useState('provisioning');
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [successMessage, setSuccessMessage] = React.useState<string | null>(null);
  const [selectedAction, setSelectedAction] = React.useState<string>('');
  const [confirmDialog, setConfirmDialog] = React.useState<{
    open: boolean;
    title: string;
    message: string;
    onConfirm?: () => void;
  }>({ open: false, title: '', message: '' });
  const [performAction, { isLoading: isActionLoading }] = usePerformOrganizationActionMutation();
  const [specificOrganizationAction, { isLoading: isSpecificActionLoading }] = useSpecificOrganizationActionMutation();
  const {
    data: organization,
    isLoading,
    error,
    refetch,
  } = useGetOrganizationDetailQuery(id || '');

  const {data: specificAction, isLoading: specificLoading, error: specificError} = useGetOrganizationSpecificActionQuery(
    { organizationId: id || '' },
    { skip: !id }
  );  

  const handleChange = (event: React.SyntheticEvent, newValue: string) => {
    setValue(newValue);
  };

  const handleEdit = () => {
    navigate(`/admin/organization/${id}/edit`);
  };

  const handleViewHistory = () => {
    navigate(`/admin/organization/${id}/history`);
  };

  const handleCloseError = () => {
    setErrorMessage(null);
  };

  const handleCloseSuccess = () => {
    setSuccessMessage(null);
  };

  const extractErrorDetail = (error: any): string => {
    console.log('Error object:', error);
    
    // Check for RTK Query error format
    if (error?.data?.errors?.detail) {
      return error.data.errors.detail;
    }
    
    // Check for standard error format
    if (error?.message) {
      return error.message;
    }
    
    return 'An unexpected error occurred';
  };

  const handleToggleActive = async () => {
    try {
      const action = organization?.is_active ? 'disable_organization' : 'enable_organization';
      const result = await performAction({
        organizationId: id || '',
        action,
      });
      
      if ('error' in result) {
        console.error('Failed to toggle organization status:', result.error);
        setErrorMessage(extractErrorDetail(result.error));
      } else {
        console.log('Toggle organization success:', result.data);
        const message = result.data?.message ||
          `Organization ${organization?.is_active ? 'disabled' : 'enabled'} successfully`;
        setSuccessMessage(message);
        refetch();
      }
    } catch (error) {
      console.error('Failed to toggle organization status (catch):', error);
      setErrorMessage(extractErrorDetail(error));
    }
  };

  const handleRunMigration = async () => {
    try {
      const result = await performAction({
        organizationId: id || '',
        action: 'run_migration',
      });
      
      if ('error' in result) {
        console.error('Failed to run migration:', result.error);
        setErrorMessage(extractErrorDetail(result.error));
      } else {
        console.log('Run migration success:', result.data);
        const message = result.data?.message || 'Migration started successfully';
        setSuccessMessage(message);
        refetch();
      }
    } catch (error) {
      console.error('Failed to run migration (catch):', error);
      setErrorMessage(extractErrorDetail(error));
    }
  };

  const handleRunProvisioning = async () => {
    try {
      const result = await performAction({
        organizationId: id || '',
        action: 'run_provisioning',
      });
      
      if ('error' in result) {
        console.error('Failed to run provisioning:', result.error);
        setErrorMessage(extractErrorDetail(result.error));
      } else {
        console.log('Run provisioning success:', result.data);
        const message = result.data?.message || 'Provisioning started successfully';
        setSuccessMessage(message);
        refetch();
      }
    } catch (error) {
      console.error('Failed to run provisioning (catch):', error);
      setErrorMessage(extractErrorDetail(error));
    }
  };

  const handleTriggerSpecificAction = async () => {
    const payload: OrganizationActionRequest = {
      action: 'specific_action',
      params: {
        action: selectedAction,
      },
    };    
    await specificOrganizationAction({
        organizationId: id || '',
        action: payload
      }).unwrap();
  }

  const openConfirmDialog = (title: string, message: string, onConfirm: () => void) => {
    setConfirmDialog({ open: true, title, message, onConfirm });
  };

  const closeConfirmDialog = () => {
    setConfirmDialog((prev) => ({ ...prev, open: false }));
  };

  if (isLoading || isActionLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => navigate('/admin/organizations')} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Error
        </h3>
        <div>Failed to load organizations</div>
        <Button onClick={refetch} variant="contained" color="primary">
          Retry
        </Button>
      </div>
    );
  }

  if (!organization) {
    return (
      <div className="appWrapper">
        <h3 className="pageTitle">
          <Link onClick={() => navigate('/admin/organizations')} className="back">
            <img src={Images.BACK} alt="Back" width="22" />
          </Link>
          Error
        </h3>
        <div>Failed to load organization details</div>
        <Button onClick={refetch} variant="contained" color="primary">
          Retry
        </Button>
      </div>
    );
  }

  // Move console.log outside of JSX
  console.log('Organization Data:', organization);

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link onClick={() => navigate(-1)} className="back">
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Organization View
      </h3>

      <div className="appGridContainer">
        <div className="gridHeader">
          <div className="gridHeadLeft">
            {/* <div className="fields">
              <TextField
                placeholder=""
                sx={{ maxWidth: 500 }}
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <img src={Images.SEARCH} alt="Search" width="20" />
                    </InputAdornment>
                  ),
                }}
              />
            </div> */}
          </div>
          <div className="gridHeadRight">
            <ul className="iconsList">
              <li>
                <Tooltip
                  title={
                    !organization?.is_active && organization?.provisioning_status !== 'completed'
                      ? 'Provisioning must be completed before this organization can be enabled.'
                      : ''
                  }
                >
                  <span>
                    <Button
                      variant="contained"
                      color="primary"
                      onClick={() =>
                        openConfirmDialog(
                          `${organization?.is_active ? 'Disable' : 'Enable'} Organization`,
                          `Are you sure you want to ${organization?.is_active ? 'disable' : 'enable'} this organization?`,
                          handleToggleActive
                        )
                      }
                      className="button button__solid--primary"
                      disabled={
                        isActionLoading ||
                        (!organization?.is_active && organization?.provisioning_status !== 'completed')
                      }
                    >
                      {organization?.is_active ? 'Disable' : 'Enable'}
                    </Button>
                  </span>
                </Tooltip>
              </li>
              <li>
                <FormControl size="small" sx={{ minWidth: 250 }}>
                  <InputLabel>Select Action</InputLabel>
                  <Select
                    value={selectedAction}
                    label="Select Action"
                    onChange={(e: SelectChangeEvent<string>) =>
                      setSelectedAction(e.target.value)
                    }
                    MenuProps={{
                      PaperProps: {
                        sx: {
                          maxHeight: 300,
                        },
                      },
                    }}
                  >
                    {specificLoading ? (
                      <MenuItem disabled>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                          <CircularProgress size={18} /> <Typography>Loading...</Typography>
                        </Box>
                      </MenuItem>
                    ) : specificError ? (
                      <MenuItem disabled>
                        <Typography color="error">Failed to load actions</Typography>
                      </MenuItem>
                    ) : Array.isArray(specificAction) && specificAction.length > 0 ? (
                      specificAction.map((action) => (
                        <MenuItem key={action.value} value={action.value}>
                          {action.name}
                        </MenuItem>
                      ))
                    ) : (
                      <MenuItem disabled>
                        <Typography>No actions available</Typography>
                      </MenuItem>
                    )}
                  </Select>
                </FormControl>
              </li>
              <li>
                <Button
                  variant="contained"
                  color="primary"
                  onClick={handleTriggerSpecificAction}
                  className={isSpecificActionLoading || !selectedAction ? "" : "button button__solid--primary"}
                  disabled={isSpecificActionLoading || !selectedAction}
                >
                  Trigger
                </Button>
              </li>
              <li>
                <Tooltip title="Run database migrations for this organization">
                  <Button
                    variant="contained"
                    color="primary"
                    onClick={() =>
                      openConfirmDialog(
                        'Run Migrations',
                        'Are you sure you want to run database migrations for this organization?',
                        handleRunMigration
                      )
                    }
                    className="button button__solid--primary"
                    disabled={isActionLoading}
                  >
                    Run Migrations
                  </Button>
                </Tooltip>
              </li>
              <li>
                <Tooltip title="Run provisioning for this organization">
                  <Button
                    variant="contained"
                    color="primary"
                    onClick={() =>
                      openConfirmDialog(
                        'Run Provisioning',
                        'Are you sure you want to start provisioning for this organization?',
                        handleRunProvisioning
                      )
                    }
                    className="button button__solid--primary"
                    disabled={isActionLoading}
                  >
                    Run Provisioning
                  </Button>
                </Tooltip>
              </li>
              <li>
                <Button
                  variant="contained"
                  color="primary"
                  onClick={handleEdit}
                  className="button button__solid--primary"
                  disabled={isActionLoading}
                >
                  Edit
                </Button>
              </li>
            </ul>
          </div>
        </div>
        { organization.infra_provider?.resources?.database?.provisioning_status === 'in_progress' && (
          <Alert severity='error' sx={{backgroundColor: "#FCBAAE", margin: "0px 20px 20px"}}>
            <Typography>Tenant Provisioning is in progress</Typography>
          </Alert>
          )}
        <div className="gridWrapper">
          <div className={`${styles.orgDetWrapper}`}>
            <div className={`${styles.orgDetContainer} bordered r10`}>
              <h4>{organization.display_name || organization.name}</h4>
              
              {/* Organization Details Section - Updated */}
              <section className="border_bottom">
                <h5 className="sectionTitle">Organization Details</h5>
                <div className="d_flex wrap">
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Organization ID</label>
                    <h5 className="body1">{organization.organization_id}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Status</label>
                    <h5 className="body1">
                      <span>
                        {organization.is_active ? (
                          <Chip label="Active" color="success" size="small" />
                        ) : (
                          <Chip label="Inactive" color="error" size="small" />
                        )}
                      </span>
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Currency</label>
                    <h5 className="body1">{organization.profile?.currency_code || '--'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Description</label>
                    <h5 className="body1">{organization.description || '--'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Slug</label>
                    <h5 className="body1">{organization.slug || '--'}</h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">SSO Enabled</label>
                    <h5 className="body1">
                      {organization.sso_enabled ? (
                        <Chip label="Yes" color="success" size="small" />
                      ) : (
                        <Chip label="No" color="error" size="small" />
                      )}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Provisioning Status</label>
                    <h5 className="body1">
                      <Chip
                        label={organization.provisioning_status || 'Not Started'}
                        color={
                          organization.provisioning_status === 'completed' ? 'success' :
                          organization.provisioning_status === 'pending' ? 'warning' :
                          organization.provisioning_status === 'failed' ? 'error' : 'default'
                        }
                        size="small"
                      />
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Provisioning Started At</label>
                    <h5 className="body1">
                      {organization.provisioning_started_at
                        ? new Date(organization.provisioning_started_at).toLocaleString()
                        : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Provisioning Completed At</label>
                    <h5 className="body1">
                      {organization.provisioning_completed_at
                        ? new Date(organization.provisioning_completed_at).toLocaleString()
                        : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Migration Lock Status</label>
                    <h5 className="body1">
                      <Chip
                        label={organization.migration_locked ? 'Locked' : 'Unlocked'}
                        color={organization.migration_locked ? 'warning' : 'success'}
                        size="small"
                      />
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Migration Locked At</label>
                    <h5 className="body1">
                      {organization.migration_locked_at
                        ? new Date(organization.migration_locked_at).toLocaleString()
                        : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Migration Lock Expires At</label>
                    <h5 className="body1">
                      {organization.migration_lock_expires_at
                        ? new Date(organization.migration_lock_expires_at).toLocaleString()
                        : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Created At</label>
                    <h5 className="body1">
                      {organization.created_at
                        ? new Date(organization.created_at).toLocaleString()
                        : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">Last Updated</label>
                    <h5 className="body1">
                      {organization.updated_at
                        ? new Date(organization.updated_at).toLocaleString()
                        : '--'}
                    </h5>
                  </div>
                  <div className="col_33 mt_10 mb_10">
                    <label className="label">User Count</label>
                    <h5 className="body1">{organization.user_count ?? '--'}</h5>
                  </div>
                </div>
              </section>

              {/* Created By Details Section */}
              {organization.created_by_detail && (
                <section className="border_bottom">
                  <h5 className="sectionTitle">Created By</h5>
                  <div className="d_flex wrap">
                    <div className="col_33 mt_10 mb_10">
                      <label className="label">Full Name</label>
                      <h5 className="body1">
                        {`${organization.created_by_detail.first_name} ${organization.created_by_detail.last_name}` || '--'}
                      </h5>
                    </div>
                    <div className="col_33 mt_10 mb_10">
                      <label className="label">Email</label>
                      <h5 className="body1">
                        {organization.created_by_detail.email || '--'}
                      </h5>
                    </div>
                    <div className="col_33 mt_10 mb_10">
                      <label className="label">Username</label>
                      <h5 className="body1">
                        {organization.created_by_detail.username || '--'}
                      </h5>
                    </div>
                    <div className="col_33 mt_10 mb_10">
                      <label className="label">Mobile Number</label>
                      <h5 className="body1">
                        {organization.created_by_detail.mobile || '--'}
                      </h5>
                    </div>
                    <div className="col_33 mt_10 mb_10">
                      <label className="label">Role</label>
                      <h5 className="body1">
                        <Chip
                          label={organization.created_by_detail.is_superuser ? 'Super Admin' : 
                                organization.created_by_detail.is_staff ? 'Staff' : 'User'}
                          color={organization.created_by_detail.is_superuser ? 'error' : 
                                organization.created_by_detail.is_staff ? 'warning' : 'default'}
                          size="small"
                        />
                      </h5>
                    </div>
                    <div className="col_33 mt_10 mb_10">
                      <label className="label">Account Status</label>
                      <h5 className="body1">
                        <Chip
                          label={organization.created_by_detail.is_active ? 'Active' : 'Inactive'}
                          color={organization.created_by_detail.is_active ? 'success' : 'error'}
                          size="small"
                        />
                      </h5>
                    </div>
                  </div>
                </section>
              )}

              {/* Updated By Details Section */}
              {organization.updated_by_detail && (
                <section className="border_bottom">
                  <h5 className="sectionTitle">Updated By</h5>
                  <div className="d_flex wrap">
                    <div className="col_33 mt_10 mb_10">
                      <label className="label">Full Name</label>
                      <h5 className="body1">
                        {`${organization.updated_by_detail.first_name} ${organization.updated_by_detail.last_name}` || '--'}
                      </h5>
                    </div>
                  </div>
                </section>
              )}

              {/* SSO Configuration Section */}
              <section className="border_bottom pb_20">
                <h5 className="sectionTitle mb_10">SSO Configuration</h5>
                <div className="d_flex">
                  <div className="col">
                    <label className="label">SSO Enabled</label>
                    <h5 className="body1">
                      {organization.sso_enabled ? 'Yes' : 'No'}
                    </h5>
                  </div>
                  <div className="col">
                    <label className="label">SSO Provider</label>
                    <h5 className="body1">
                      {organization.sso_provider || '--'}
                    </h5>
                  </div>
                </div>

                {organization.sso_enabled && organization.sso_settings && (
                  <div className="d_flex wrap mt_20">
                    {organization.sso_settings.connection_name && (
                      <div className="col_50 mt_10 mb_10">
                        <label className="label">Connection Name</label>
                        <h5 className="body1">
                          {organization.sso_settings.connection_name}
                        </h5>
                      </div>
                    )}
                    {organization.sso_settings.display_name && (
                      <div className="col_50 mt_10 mb_10">
                        <label className="label">Display Name</label>
                        <h5 className="body1">
                          {organization.sso_settings.display_name}
                        </h5>
                      </div>
                    )}
                    {organization.sso_settings.tenant_domain && (
                      <div className="col_50 mt_10 mb_10">
                        <label className="label">Tenant Domain</label>
                        <h5 className="body1">
                          {organization.sso_settings.tenant_domain}
                        </h5>
                      </div>
                    )}
                    {organization.sso_settings.client_id && (
                      <div className="col_50 mt_10 mb_10">
                        <label className="label">Client ID</label>
                        <h5 className="body1">
                          {organization.sso_settings.client_id}
                        </h5>
                      </div>
                    )}
                    {organization.sso_settings.use_common_endpoint !== undefined && (
                      <div className="col_50 mt_10 mb_10">
                        <label className="label">Use Common Endpoint</label>
                        <h5 className="body1">
                          {organization.sso_settings.use_common_endpoint ? 'Yes' : 'No'}
                        </h5>
                      </div>
                    )}
                    {organization.sso_settings.identity_api_version && (
                      <div className="col_50 mt_10 mb_10">
                        <label className="label">Identity API Version</label>
                        <h5 className="body1">
                          {organization.sso_settings.identity_api_version}
                        </h5>
                      </div>
                    )}
                  </div>
                )}
              </section>

              {/* Infrastructure Configuration Section */}
              {organization.infra_provider && (
                <section>
                  <h5 className="sectionTitle mb_10">Infrastructure Configuration</h5>
                  <div className="d_flex mb_20">
                    <div className="col">
                      <label className="label">Provider</label>
                      <h5 className="body1">{organization.infra_provider.provider || '--'}</h5>
                    </div>
                    <div className="col">
                      <label className="label">Region</label>
                      <h5 className="body1">{organization.infra_provider.region || '--'}</h5>
                    </div>
                  </div>
                  <div className="border_bottom"></div>
                  
                  {/* Dynamically render all resources */}
                  {organization.infra_provider.resources && 
                    Object.entries(organization.infra_provider.resources).map(([resourceKey, resourceData]) => {
                      const resourceSchema = organization?.infra_provider?.form_builder_schema?.resources?.[resourceKey];
                      
                      if (resourceData && resourceSchema) {
                        return (
                          <InfrastructureConfigDisplay
                            key={resourceKey}
                            configData={resourceData}
                            schema={resourceSchema}
                            resourceName={resourceKey}
                          />
                        );
                      }
                      return null;
                    })
                  }
                </section>
              )}

              <section className="tab_container mt_30">
                <TabContext value={value}>
                  <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
                    <TabList
                      onChange={handleChange}
                      aria-label="organization tabs"
                    >
                      <Tab label="Provisioning" value="provisioning" />
                      <Tab label="Audit Log" value="audit" />
                      <Tab label="Migration History" value="migration" />
                    </TabList>
                  </Box>
                  <TabPanel value="provisioning">
                    <ProvisioningTab organizationId={id || ''} />
                  </TabPanel>
                  <TabPanel value="audit">
                    <AuditLogTab organizationId={id || ''} />
                  </TabPanel>
                  <TabPanel value="migration">
                    <MigrationHistoryTab organizationId={id || ''} />
                  </TabPanel>
                </TabContext>
              </section>
            </div>
          </div>
        </div>
      </div>
      <Dialog
        open={confirmDialog.open}
        onClose={closeConfirmDialog}
        aria-labelledby="confirm-dialog-title"
      >
        <DialogTitle id="confirm-dialog-title">{confirmDialog.title}</DialogTitle>
        <DialogContent>
          <Typography>{confirmDialog.message}</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={closeConfirmDialog} color="inherit">
            Cancel
          </Button>
          <Button
            onClick={() => {
              if (confirmDialog.onConfirm) confirmDialog.onConfirm();
              closeConfirmDialog();
            }}
            color="primary"
            variant="contained"
          >
            Confirm
          </Button>
        </DialogActions>
      </Dialog>
      <Snackbar
        open={!!errorMessage}
        autoHideDuration={6000}
        onClose={handleCloseError}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert onClose={handleCloseError} severity="error" sx={{ width: '100%' }}>
          {errorMessage}
        </Alert>
      </Snackbar>
      <Snackbar
        open={!!successMessage}
        autoHideDuration={6000}
        onClose={handleCloseSuccess}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert onClose={handleCloseSuccess} severity="success" sx={{ width: '100%' }}>
          {successMessage}
        </Alert>
      </Snackbar>
    </div>
  );
};

// Provisioning Tab Component
const ProvisioningTab: React.FC<{ organizationId: string }> = ({ organizationId }) => {
  const [page, setPage] = React.useState(0);
  const [rowsPerPage, setRowsPerPage] = React.useState(5);

  // Fetch data using API pagination
  const { data, isLoading, error } = useGetProvisioningDetailsQuery({
    organizationId,
    page: page + 1,
    limit: rowsPerPage,
  });

  const handleChangePage = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return <div>Failed to load provisioning details</div>;
  }

  if (!data || data.results.length === 0) {
    return <div className="empty_state">No provisioning details found</div>;
  }

  return (
    <TableContainer component={Paper}>
      <Table sx={{ minWidth: 650 }} aria-label="provisioning details table">
        <TableHead>
          <TableRow>
            <TableCell>Step Name</TableCell>
            <TableCell>Description</TableCell>
            <TableCell>Status</TableCell>
            <TableCell>Started At</TableCell>
            <TableCell>Completed At</TableCell>
            <TableCell>Retry Count</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {data.results.map((row) => (
            <TableRow
              key={row.id}
              sx={{ '&:last-child td, &:last-child th': { border: 0 } }}
            >
              <TableCell component="th" scope="row">
                {row.step_name}
              </TableCell>
              <TableCell>{row.step_description}</TableCell>
              <TableCell>
                <Chip
                  label={row.status}
                  color={
                    row.status === 'completed'
                      ? 'success'
                      : row.status === 'pending'
                      ? 'warning'
                      : row.status === 'failed'
                      ? 'error'
                      : 'default'
                  }
                />
              </TableCell>
              <TableCell>
                {row.started_at ? new Date(row.started_at).toLocaleString() : '--'}
              </TableCell>
              <TableCell>
                {row.completed_at ? new Date(row.completed_at).toLocaleString() : '--'}
              </TableCell>
              <TableCell>{row.retry_count}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      <TablePagination
        rowsPerPageOptions={[5, 10, 25]}
        component="div"
        count={data.count ?? 0}
        rowsPerPage={rowsPerPage}
        page={page}
        onPageChange={handleChangePage}
        onRowsPerPageChange={handleChangeRowsPerPage}
      />
    </TableContainer>
  );
};

// Audit Log Tab Component
const AuditLogTab: React.FC<{ organizationId: string }> = ({ organizationId }) => {
  const [page, setPage] = React.useState(0);
  const [rowsPerPage, setRowsPerPage] = React.useState(5);
  const [snackbarOpen, setSnackbarOpen] = React.useState(false);
  const [snackBarMessage, setSnackBarMessage] = React.useState("");

  // Fetch paginated data from API
  const { data, isLoading, error } = useGetAuditLogsQuery({
    organizationId,
    page: page + 1,
    limit: rowsPerPage,
  });

  const handleCopyError = (errorText: string, message: string) => {
    navigator.clipboard.writeText(errorText);
    setSnackBarMessage(message);
    setSnackbarOpen(true);
  };

  const handleChangePage = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return <div>Failed to load audit logs</div>;
  }

  if (!data || data.results.length === 0) {
    return <div className="empty_state">No audit logs found</div>;
  }

  return (
    <>
      <TableContainer component={Paper}>
        <Table sx={{ minWidth: 650 }} aria-label="audit logs table">
          <TableHead>
            <TableRow>
              <TableCell>Action</TableCell>
              <TableCell>Action Type</TableCell>
              <TableCell>Resource Type</TableCell>
              <TableCell>User Details</TableCell>
              <TableCell>IP Address</TableCell>
              <TableCell>Messages</TableCell>
              <TableCell>Timestamp</TableCell>
              <TableCell>Error Details</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {data.results.map((row) => (
              <TableRow key={row.id}>
                <TableCell>{row.action}</TableCell>
                <TableCell>{row.action_type}</TableCell>
                <TableCell>{row.resource_type}</TableCell>
                <TableCell>
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
                    <Typography variant="body2">{row.user_name || 'N/A'}</Typography>
                    <Typography variant="caption" color="text.secondary">
                      {row.user_email}
                    </Typography>
                    {row.user_role && (
                      <Chip
                        label={row.user_role}
                        size="small"
                        sx={{ maxWidth: 'fit-content' }}
                      />
                    )}
                  </Box>
                </TableCell>
                <TableCell>{row.ip_address || '--'}</TableCell>
                <TableCell>
                  {row.message ? (
                      <Tooltip title="Copy messages">
                        <IconButton
                          size="small"
                          onClick={() =>
                            handleCopyError(
                              typeof row.message === 'string'
                                ? row.message
                                : JSON.stringify(row.message, null, 2),
                                "Message copied to clipboard"
                            )
                          }
                        >
                          <ContentCopyIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                  ) : (
                    '--'
                  )}
                </TableCell>
                <TableCell>
                  {row.timestamp ? new Date(row.timestamp).toLocaleString() : '--'}
                </TableCell>
                <TableCell>
                  {row.details ? (
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Tooltip
                        title={
                          <Box sx={{ whiteSpace: 'pre-wrap' }}>
                            {typeof row.details_string === 'string'
                              ? row.details_string
                              : JSON.stringify(row.details_string, null, 2)}
                          </Box>
                        }
                      >
                        <InfoIcon color="error" fontSize="small" />
                      </Tooltip>
                      <Tooltip title="Copy error details">
                        <IconButton
                          size="small"
                          onClick={() =>
                            handleCopyError(
                              typeof row.details_string === 'string'
                                ? row.details_string
                                : JSON.stringify(row.details_string, null, 2),
                                "Error details copied to clipboard"
                            )
                          }
                        >
                          <ContentCopyIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </Box>
                  ) : (
                    '--'
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        <TablePagination
          rowsPerPageOptions={[5, 10, 25]}
          component="div"
          count={data.count ?? 0}
          rowsPerPage={rowsPerPage}
          page={page}
          onPageChange={handleChangePage}
          onRowsPerPageChange={handleChangeRowsPerPage}
        />
      </TableContainer>

      <Snackbar
        open={snackbarOpen}
        autoHideDuration={3000}
        onClose={() => setSnackbarOpen(false)}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert
          onClose={() => setSnackbarOpen(false)}
          severity="success"
          sx={{ width: '100%' }}
        >
          {snackBarMessage}
        </Alert>
      </Snackbar>
    </>
  );
};

// Migration History Tab Component
const MigrationHistoryTab: React.FC<{ organizationId: string }> = ({ organizationId }) => {
  const { data, isLoading, error } = useGetMigrationHistoryQuery(organizationId);
  const [page, setPage] = React.useState(0);
  const [rowsPerPage, setRowsPerPage] = React.useState(5);

  const handleChangePage = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return <div>Failed to load migration history</div>;
  }

  if (!data || data.results.length === 0) {
    return <div className="empty_state">No migration history found</div>;
  }

  // Calculate pagination
  const startIndex = page * rowsPerPage;
  const endIndex = startIndex + rowsPerPage;
  const paginatedData = data.results.slice(startIndex, endIndex);

  return (
    <TableContainer component={Paper}>
      <Table sx={{ minWidth: 650 }} aria-label="migration history table">
        <TableHead>
          <TableRow>
            <TableCell>App</TableCell>
            <TableCell>Migration Name</TableCell>
            <TableCell>Status</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {paginatedData.map((row, index) => (
            <TableRow
              key={index}
              sx={{ '&:last-child td, &:last-child th': { border: 0 } }}
            >
              <TableCell component="th" scope="row">
                {row[0]}
              </TableCell>
              <TableCell>{row[1]}</TableCell>
              <TableCell>
                <Chip
                  label={row[2]}
                  color={row[2] === 'applied' ? 'success' : 'warning'}
                />
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      <TablePagination
        rowsPerPageOptions={[5, 10, 25]}
        component="div"
        count={data.results.length}
        rowsPerPage={rowsPerPage}
        page={page}
        onPageChange={handleChangePage}
        onRowsPerPageChange={handleChangeRowsPerPage}
      />
    </TableContainer>
  );
};

export default OrganizationDetailPage;
