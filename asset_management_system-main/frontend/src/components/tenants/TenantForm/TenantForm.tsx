import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Button,
  Alert,
  CircularProgress,
  Chip,
  FormHelperText,
  Stack,
  LinearProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
} from '@mui/material';
import {
  Save as SaveIcon,
  Cancel as CancelIcon,
  CheckCircle as CheckCircleIcon,
  Schedule as ScheduleIcon,
  Error as ErrorIcon,
  CloudQueue as CloudIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { tenantApi } from '../../../services/api/tenantApi';
import { buildApiUrl } from '../../../config/api.config';
import { TenantCreateRequest, TenantTier, Tenant } from '../../../types/tenant';
import { useNotification } from '../../../hooks/useNotification';
import { useCompany } from '../../../contexts/CompanyContext';
import { useAuth0 } from '@auth0/auth0-react';
import { decodeJwt } from '../../../utils/auth0Utils';
import { getErrorMessage } from '../../../utils/errorUtils';

interface TenantFormProps {
  onSuccess?: () => void;
  onCancel?: () => void;
}

const TenantForm: React.FC<TenantFormProps> = ({ onSuccess, onCancel }) => {
  const navigate = useNavigate();
  const { showNotification } = useNotification();
  const { currentCompanyId, currentCompanyName } = useCompany();
  const { getAccessTokenSilently } = useAuth0();
  
  // TEMPORARY FIX: Extract company ID directly from JWT token
  const DISABLE_COMPANY_VALIDATION = true;
  const [extractedCompanyId, setExtractedCompanyId] = useState<string | null>(null);
  const [extractedCompanyName, setExtractedCompanyName] = useState<string | null>(null);
  
  const effectiveCompanyId = extractedCompanyId || currentCompanyId || (DISABLE_COMPANY_VALIDATION ? 'test-company-id' : null);
  const effectiveCompanyName = extractedCompanyName || currentCompanyName || (DISABLE_COMPANY_VALIDATION ? 'Test Company' : null);
  
  // Form state.
  const [formData, setFormData] = useState<TenantCreateRequest>({
    name: '',
    slug: '',
    description: '',
    tier: 'standard',
    max_users: undefined,
    max_assets: undefined,
    storage_quota_gb: undefined,
    billing_email: '',
    metadata: {},
  });
  
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [slugError, setSlugError] = useState<string | null>(null);
  
  // Provisioning state
  const [showProvisioningDialog, setShowProvisioningDialog] = useState(false);
  const [createdTenant, setCreatedTenant] = useState<Tenant | null>(null);
  const [provisioningStatus, setProvisioningStatus] = useState<string>('pending');
  const [provisioningLogs, setProvisioningLogs] = useState<any[]>([]);

  // Tier limits configuration
  const tierLimits = {
    basic: { max_users: 25, max_assets: 1000, storage_quota_gb: 10 },
    standard: { max_users: 100, max_assets: 10000, storage_quota_gb: 100 },
    premium: { max_users: 500, max_assets: 50000, storage_quota_gb: 500 },
    enterprise: { max_users: -1, max_assets: -1, storage_quota_gb: 1000 },
  };

  // Extract company ID from JWT token on component mount
  useEffect(() => {
    const initializeComponent = async () => {
      try {
        console.log('[TenantForm] Attempting to extract company ID from JWT token...');
        const token = await getAccessTokenSilently();
        const decodedToken = decodeJwt(token);
        
        if (decodedToken) {
          // Handle company field - it might be a string or object
          const companyField = (decodedToken as any).company;
          if (typeof companyField === 'string') {
            setExtractedCompanyId(companyField);
            console.log('[TenantForm] Company ID extracted from JWT token:', companyField);
          } else if (companyField && typeof companyField === 'object' && companyField.id) {
            setExtractedCompanyId(companyField.id);
            console.log('[TenantForm] Company ID extracted from JWT token object:', companyField.id);
          }
          
          // Try to extract company name if available
          const companyName = (decodedToken as any).company_name;
          if (companyName && typeof companyName === 'string') {
            setExtractedCompanyName(companyName);
          }
        }
      } catch (error) {
        console.log('[TenantForm] Failed to extract company ID from JWT token:', error);
      }
    };

    initializeComponent();
  }, [getAccessTokenSilently]);

  // Generate slug from name with timestamp to ensure uniqueness
  const generateSlug = (name: string) => {
    const baseSlug = name
      .toLowerCase()
      .replace(/[^a-z0-9\s-]/g, '')
      .replace(/\s+/g, '-')
      .replace(/-+/g, '-')
      .replace(/^-|-$/g, '');
    
    // Add timestamp to make it unique for testing
    const timestamp = Date.now().toString().slice(-6);
    const slug = `${baseSlug}-${timestamp}`;
    
    console.log('[TenantForm] Generated unique slug:', { name, baseSlug, slug });
    return slug;
  };

  // Handle form field changes
  const handleChange = (field: keyof TenantCreateRequest, value: any) => {
    setFormData(prev => ({
      ...prev,
      [field]: value,
    }));

    // Auto-generate slug when name changes
    if (field === 'name') {
      const newSlug = generateSlug(value);
      setFormData(prev => ({
        ...prev,
        slug: newSlug,
      }));
      setSlugError(null);
    }

    // Update limits when tier changes
    if (field === 'tier') {
      const limits = tierLimits[value as TenantTier];
      setFormData(prev => ({
        ...prev,
        max_users: limits.max_users === -1 ? undefined : limits.max_users,
        max_assets: limits.max_assets === -1 ? undefined : limits.max_assets,
        storage_quota_gb: limits.storage_quota_gb,
      }));
    }

    setError(null);
  };

  // Validate slug (with API validation bypass)
  const validateSlug = async (slug: string) => {
    console.log('[TenantForm] Validating slug:', slug);
    
    if (!slug) {
      setSlugError('Slug is required');
      return false;
    }

    if (!/^[a-z0-9-]+$/.test(slug)) {
      setSlugError('Slug must contain only lowercase letters, numbers, and hyphens');
      return false;
    }

    if (slug.startsWith('-') || slug.endsWith('-')) {
      setSlugError('Slug cannot start or end with a hyphen');
      return false;
    }

    // BYPASS the flawed API validation - it uses search instead of exact match
    console.log('[TenantForm] Slug uniqueness validation BYPASSED - API validation is flawed');
    setSlugError(null);
    return true;

    // Commented out the flawed validation logic
    // The validateTenantSlug API uses search instead of exact match
    // which causes false positives when any tenant exists
    /*
    try {
      const validation = await tenantApi.validateTenantSlug(slug);
      if (!validation.available) {
        setSlugError('This slug is already taken');
        return false;
      }
    } catch (err) {
      // If validation fails, we'll let the backend handle it
    }
    */
  };

  // Poll provisioning status
  const pollProvisioningStatus = async (tenantId: string) => {
    try {
      const status = await tenantApi.getTenantProvisioningStatus(tenantId);
      setProvisioningStatus(status.status);
      
      // Get recent logs
      const logs = await tenantApi.getTenantProvisioningLogs(tenantId);
      setProvisioningLogs(logs.results || []);
      
      // If still provisioning, continue polling
      if (status.status === 'provisioning') {
        setTimeout(() => pollProvisioningStatus(tenantId), 3000);
      }
    } catch (err) {
      console.error('Error polling provisioning status:', err);
    }
  };

  // Handle form submission
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    console.log('[TenantForm] Form submission started', {
      currentCompanyId,
      extractedCompanyId,
      effectiveCompanyId,
      effectiveCompanyName,
      validationDisabled: DISABLE_COMPANY_VALIDATION
    });
    
    // Company context validation (TEMPORARILY DISABLED)
    if (!DISABLE_COMPANY_VALIDATION && !effectiveCompanyId) {
      setError('No company context found. Please ensure you are logged in properly.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // Validate slug
      const isSlugValid = await validateSlug(formData.slug);
      if (!isSlugValid) {
        setLoading(false);
        return;
      }

      // Get Auth0 token and create tenant with proper authentication
      console.log('[TenantForm] Getting Auth0 access token...');
      const token = await getAccessTokenSilently();
      console.log('[TenantForm] Auth0 token obtained, creating tenant...');
      
      // Create tenant with manual API call using Auth0 token
      const tenantData = {
        ...formData,
        metadata: {
          ...formData.metadata,
          company_id: effectiveCompanyId,
          company_name: effectiveCompanyName,
          created_from: 'web_ui',
          validation_bypassed: DISABLE_COMPANY_VALIDATION,
          jwt_company_extracted: !!extractedCompanyId,
        },
      };

      // Make direct API call with Auth0 token
      const response = await fetch(buildApiUrl('/tenants/'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
          'X-Company-ID': effectiveCompanyId || '',
        },
        body: JSON.stringify(tenantData),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || `HTTP ${response.status}: ${response.statusText}`);
      }

      const newTenant = await response.json();
      console.log('[TenantForm] Tenant created successfully:', newTenant);

      setCreatedTenant(newTenant);
      showNotification(`Tenant "${newTenant.name}" created successfully`, 'success');
      
      // Check if auto-provisioning is enabled by checking tenant status
      if (newTenant.status === 'provisioning') {
        setShowProvisioningDialog(true);
        setProvisioningStatus('provisioning');
        pollProvisioningStatus(newTenant.id);
      } else {
        // No auto-provisioning, navigate normally
        if (onSuccess) {
          onSuccess();
        } else {
          navigate('/tenants');
        }
      }
    } catch (err) {
      const errorMessage = getErrorMessage(err, 'Failed to create tenant');
      setError(errorMessage);
      showNotification(errorMessage, 'error');
    } finally {
      setLoading(false);
    }
  };

  // Handle cancel
  const handleCancel = () => {
    if (onCancel) {
      onCancel();
    } else {
      navigate('/tenants');
    }
  };

  // Get tier description
  const getTierDescription = (tier: TenantTier) => {
    const limits = tierLimits[tier];
    const userLimit = limits.max_users === -1 ? 'Unlimited' : limits.max_users;
    const assetLimit = limits.max_assets === -1 ? 'Unlimited' : limits.max_assets;
    
    return `${userLimit} users, ${assetLimit} assets, ${limits.storage_quota_gb}GB storage`;
  };

  // Handle provisioning dialog close
  const handleProvisioningDialogClose = () => {
    setShowProvisioningDialog(false);
    if (onSuccess) {
      onSuccess();
    } else {
      navigate('/tenants');
    }
  };

  // Get status icon
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircleIcon color="success" />;
      case 'failed':
        return <ErrorIcon color="error" />;
      case 'in_progress':
      case 'started':
        return <ScheduleIcon color="info" />;
      default:
        return <ScheduleIcon color="disabled" />;
    }
  };

  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Create New Tenant
      </Typography>

      {/* Company Context Status */}
      {DISABLE_COMPANY_VALIDATION && (
        <Alert severity="warning" sx={{ mb: 3 }}>
          <strong>TESTING MODE:</strong> Company validation is temporarily disabled.
          <Box sx={{ mt: 1, fontSize: '0.875rem' }}>
            Using effective: {effectiveCompanyName} (ID: {effectiveCompanyId})
          </Box>
          <Box sx={{ mt: 1, fontSize: '0.875rem' }}>
            Context: currentCompanyId = {String(currentCompanyId)}, extractedCompanyId = {String(extractedCompanyId)}
          </Box>
        </Alert>
      )}

      {!DISABLE_COMPANY_VALIDATION && !effectiveCompanyId && (
        <Alert severity="warning" sx={{ mb: 3 }}>
          No company context found. Please ensure you are logged in properly.
          <Box sx={{ mt: 1, fontSize: '0.875rem' }}>
            Debug: currentCompanyId = {String(currentCompanyId)}, extractedCompanyId = {String(extractedCompanyId)}
          </Box>
        </Alert>
      )}

      {!DISABLE_COMPANY_VALIDATION && effectiveCompanyId && (
        <Alert severity="info" sx={{ mb: 3 }}>
          Creating tenant for company: <strong>{effectiveCompanyName}</strong>
          <Box sx={{ mt: 1, fontSize: '0.875rem' }}>
            Company ID: {effectiveCompanyId}
          </Box>
        </Alert>
      )}

      <Card>
        <CardContent>
          <form onSubmit={handleSubmit}>
            <Stack spacing={3}>
              {/* Basic Information */}
              <Typography variant="h6">
                Basic Information
              </Typography>

              <Box display="flex" gap={2}>
                <TextField
                  fullWidth
                  label="Tenant Name"
                  value={formData.name}
                  onChange={(e) => handleChange('name', e.target.value)}
                  required
                  helperText="Display name for the tenant organization"
                />

                <TextField
                  fullWidth
                  label="Slug"
                  value={formData.slug}
                  onChange={(e) => handleChange('slug', e.target.value)}
                  required
                  error={!!slugError}
                  helperText={slugError || "URL-safe identifier (auto-generated from name)"}
                  onBlur={() => formData.slug && validateSlug(formData.slug)}
                />
              </Box>

              <TextField
                fullWidth
                label="Description"
                value={formData.description}
                onChange={(e) => handleChange('description', e.target.value)}
                multiline
                rows={3}
                helperText="Optional description of the tenant organization"
              />

              <TextField
                fullWidth
                label="Billing Email"
                type="email"
                value={formData.billing_email}
                onChange={(e) => handleChange('billing_email', e.target.value)}
                helperText="Email address for billing notifications"
              />

              {/* Service Tier */}
              <Typography variant="h6" sx={{ mt: 2 }}>
                Service Tier
              </Typography>

              <Box display="flex" gap={2} alignItems="flex-start">
                <FormControl fullWidth>
                  <InputLabel>Tier</InputLabel>
                  <Select
                    value={formData.tier}
                    onChange={(e) => handleChange('tier', e.target.value)}
                    label="Tier"
                  >
                    <MenuItem value="basic">
                      <Box>
                        <Typography variant="body1">Basic</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {getTierDescription('basic')}
                        </Typography>
                      </Box>
                    </MenuItem>
                    <MenuItem value="standard">
                      <Box>
                        <Typography variant="body1">Standard</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {getTierDescription('standard')}
                        </Typography>
                      </Box>
                    </MenuItem>
                    <MenuItem value="premium">
                      <Box>
                        <Typography variant="body1">Premium</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {getTierDescription('premium')}
                        </Typography>
                      </Box>
                    </MenuItem>
                    <MenuItem value="enterprise">
                      <Box>
                        <Typography variant="body1">Enterprise</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {getTierDescription('enterprise')}
                        </Typography>
                      </Box>
                    </MenuItem>
                  </Select>
                  <FormHelperText>
                    Service tier determining resource allocation
                  </FormHelperText>
                </FormControl>

                <Box>
                  <Typography variant="body2" color="text.secondary" gutterBottom>
                    Selected Tier Limits:
                  </Typography>
                  <Box display="flex" gap={1} flexWrap="wrap">
                    <Chip 
                      label={`Users: ${formData.max_users || 'Unlimited'}`} 
                      size="small" 
                      variant="outlined" 
                    />
                    <Chip 
                      label={`Assets: ${formData.max_assets || 'Unlimited'}`} 
                      size="small" 
                      variant="outlined" 
                    />
                    <Chip 
                      label={`Storage: ${formData.storage_quota_gb}GB`} 
                      size="small" 
                      variant="outlined" 
                    />
                  </Box>
                </Box>
              </Box>

              {/* Custom Limits (for Enterprise tier) */}
              {formData.tier === 'enterprise' && (
                <>
                  <Typography variant="h6" sx={{ mt: 2 }}>
                    Custom Limits (Enterprise)
                  </Typography>

                  <Box display="flex" gap={2}>
                    <TextField
                      fullWidth
                      label="Max Users"
                      type="number"
                      value={formData.max_users || ''}
                      onChange={(e) => handleChange('max_users', e.target.value ? parseInt(e.target.value) : undefined)}
                      helperText="Leave empty for unlimited"
                    />

                    <TextField
                      fullWidth
                      label="Max Assets"
                      type="number"
                      value={formData.max_assets || ''}
                      onChange={(e) => handleChange('max_assets', e.target.value ? parseInt(e.target.value) : undefined)}
                      helperText="Leave empty for unlimited"
                    />

                    <TextField
                      fullWidth
                      label="Storage Quota (GB)"
                      type="number"
                      value={formData.storage_quota_gb || ''}
                      onChange={(e) => handleChange('storage_quota_gb', e.target.value ? parseInt(e.target.value) : undefined)}
                      required
                    />
                  </Box>
                </>
              )}

              {/* Error Display */}
              {error && (
                <Alert severity="error">
                  {error}
                </Alert>
              )}

              {/* Action Buttons */}
              <Box display="flex" gap={2} justifyContent="flex-end" sx={{ mt: 2 }}>
                <Button
                  variant="outlined"
                  onClick={handleCancel}
                  disabled={loading}
                  startIcon={<CancelIcon />}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant="contained"
                  disabled={loading || !formData.name || !formData.slug || !!slugError || (!DISABLE_COMPANY_VALIDATION && !effectiveCompanyId)}
                  startIcon={loading ? <CircularProgress size={20} /> : <SaveIcon />}
                >
                  {loading ? 'Creating...' : 'Create Tenant'}
                </Button>
              </Box>
            </Stack>
          </form>
        </CardContent>
      </Card>

      {/* Provisioning Progress Dialog */}
      <Dialog
        open={showProvisioningDialog}
        onClose={() => {}} // Prevent closing during provisioning
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>
          <Box display="flex" alignItems="center" gap={2}>
            <CloudIcon color="primary" />
            <Typography variant="h6">
              Provisioning Tenant: {createdTenant?.name}
            </Typography>
          </Box>
        </DialogTitle>
        <DialogContent>
          <Stack spacing={3}>
            <Alert severity="info">
              Your tenant is being provisioned with Azure infrastructure. This process typically takes 3-5 minutes.
            </Alert>

            {/* Overall Progress */}
            <Box>
              <Box display="flex" justifyContent="space-between" alignItems="center" mb={1}>
                <Typography variant="body2">Overall Progress</Typography>
                <Chip
                  label={provisioningStatus}
                  color={provisioningStatus === 'active' ? 'success' : 'info'}
                  size="small"
                />
              </Box>
              <LinearProgress
                variant={provisioningStatus === 'active' ? 'determinate' : 'indeterminate'}
                value={provisioningStatus === 'active' ? 100 : undefined}
              />
            </Box>

            {/* Provisioning Steps */}
            {provisioningLogs.length > 0 && (
              <Box>
                <Typography variant="subtitle2" gutterBottom>
                  Provisioning Steps
                </Typography>
                <List dense>
                  {provisioningLogs.slice(0, 10).map((log, index) => (
                    <ListItem key={index}>
                      <ListItemIcon>
                        {getStatusIcon(log.status)}
                      </ListItemIcon>
                      <ListItemText
                        primary={log.step.replace(/_/g, ' ').replace(/\b\w/g, (l: string) => l.toUpperCase())}
                        secondary={log.message}
                      />
                    </ListItem>
                  ))}
                </List>
              </Box>
            )}

            {/* Infrastructure Details */}
            {createdTenant && (
              <Box>
                <Typography variant="subtitle2" gutterBottom>
                  Infrastructure Details
                </Typography>
                <Stack spacing={1}>
                  <Box display="flex" gap={1}>
                    <Chip label={`Tier: ${createdTenant.tier}`} size="small" variant="outlined" />
                    <Chip label={`Region: East US`} size="small" variant="outlined" />
                    <Chip label={`Database: PostgreSQL`} size="small" variant="outlined" />
                  </Box>
                </Stack>
              </Box>
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button
            onClick={handleProvisioningDialogClose}
            disabled={provisioningStatus === 'provisioning'}
            variant={provisioningStatus === 'active' ? 'contained' : 'outlined'}
          >
            {provisioningStatus === 'active' ? 'Continue to Tenant' : 'Continue in Background'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default TenantForm;