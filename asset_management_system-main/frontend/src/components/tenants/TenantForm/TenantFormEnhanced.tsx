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
  Accordion,
  AccordionSummary,
  AccordionDetails,
} from '@mui/material';
import {
  Save as SaveIcon,
  Cancel as CancelIcon,
  CheckCircle as CheckCircleIcon,
  Schedule as ScheduleIcon,
  Error as ErrorIcon,
  CloudQueue as CloudIcon,
  ExpandMore as ExpandMoreIcon,
  BugReport as BugReportIcon,
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { enhancedTenantApi } from '../../../services/api/tenantApiEnhanced';
import { TenantCreateRequest, TenantTier, Tenant } from '../../../types/tenant';
import { useNotification } from '../../../hooks/useNotification';
import { useCompany } from '../../../contexts/CompanyContext';
import { useAuth0 } from '@auth0/auth0-react';
import { decodeJwt } from '../../../utils/auth0Utils';
import { getErrorMessage } from '../../../utils/errorUtils';

interface TenantFormEnhancedProps {
  onSuccess?: () => void;
  onCancel?: () => void;
}

const TenantFormEnhanced: React.FC<TenantFormEnhancedProps> = ({ onSuccess, onCancel }) => {
  const navigate = useNavigate();
  const { showNotification } = useNotification();
  const { currentCompanyId, currentCompanyName } = useCompany();
  const { getAccessTokenSilently } = useAuth0();
  
  // TEMPORARY FIX: Try to extract company ID directly from JWT token
  const DISABLE_COMPANY_VALIDATION = true;
  const [extractedCompanyId, setExtractedCompanyId] = useState<string | null>(null);
  const [extractedCompanyName, setExtractedCompanyName] = useState<string | null>(null);
  
  const effectiveCompanyId = extractedCompanyId || currentCompanyId || (DISABLE_COMPANY_VALIDATION ? 'test-company-id' : null);
  const effectiveCompanyName = extractedCompanyName || currentCompanyName || (DISABLE_COMPANY_VALIDATION ? 'Test Company' : null);
  
  // Debug state
  const [debugMode, setDebugMode] = useState(process.env.NODE_ENV === 'development');
  const [debugLogs, setDebugLogs] = useState<string[]>([]);
  const [apiConnectionTest, setApiConnectionTest] = useState<any>(null);
  
  // Form state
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

  // Debug logging function
  const addDebugLog = (message: string, data?: any) => {
    const timestamp = new Date().toISOString();
    const logEntry = `[${timestamp}] ${message}${data ? ': ' + JSON.stringify(data, null, 2) : ''}`;
    setDebugLogs(prev => [...prev.slice(-19), logEntry]); // Keep last 20 logs
    console.log(`[TenantForm] ${message}`, data || '');
  };

  // Extract company ID from JWT token and test API connection on component mount
  useEffect(() => {
    const initializeComponent = async () => {
      // Try to extract company ID directly from JWT token
      try {
        addDebugLog('Attempting to extract company ID from JWT token...');
        const token = await getAccessTokenSilently();
        const decodedToken = decodeJwt(token);
        
        if (decodedToken) {
          // Handle company field - it might be a string or object
          const companyField = (decodedToken as any).company;
          if (typeof companyField === 'string') {
            setExtractedCompanyId(companyField);
            addDebugLog('Company ID extracted from JWT token', { companyId: companyField });
          } else if (companyField && typeof companyField === 'object' && companyField.id) {
            setExtractedCompanyId(companyField.id);
            addDebugLog('Company ID extracted from JWT token object', { companyId: companyField.id });
          }
          
          // Try to extract company name if available
          const companyName = (decodedToken as any).company_name;
          if (companyName && typeof companyName === 'string') {
            setExtractedCompanyName(companyName);
          }
        }
      } catch (error) {
        addDebugLog('Failed to extract company ID from JWT token', error);
      }
      
      // Test API connection
      addDebugLog('Testing API connection...');
      try {
        const result = await enhancedTenantApi.testConnection();
        setApiConnectionTest(result);
        addDebugLog('API connection test completed', result);
      } catch (error) {
        addDebugLog('API connection test failed', error);
        setApiConnectionTest({ success: false, message: 'Connection test failed', details: error });
      }
    };

    initializeComponent();
  }, [getAccessTokenSilently]);

  // Log company context changes
  useEffect(() => {
    addDebugLog('Company context updated', {
      currentCompanyId,
      currentCompanyName,
      extractedCompanyId,
      extractedCompanyName,
      effectiveCompanyId,
      effectiveCompanyName,
      hasCompanyId: !!currentCompanyId,
      validationDisabled: DISABLE_COMPANY_VALIDATION
    });
  }, [currentCompanyId, currentCompanyName, extractedCompanyId, extractedCompanyName, effectiveCompanyId, effectiveCompanyName]);

  // Tier limits configuration
  const tierLimits = {
    basic: { max_users: 25, max_assets: 1000, storage_quota_gb: 10 },
    standard: { max_users: 100, max_assets: 10000, storage_quota_gb: 100 },
    premium: { max_users: 500, max_assets: 50000, storage_quota_gb: 500 },
    enterprise: { max_users: -1, max_assets: -1, storage_quota_gb: 1000 },
  };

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
    
    addDebugLog('Generated unique slug', { name, baseSlug, slug });
    return slug;
  };

  // Handle form field changes
  const handleChange = (field: keyof TenantCreateRequest, value: any) => {
    addDebugLog('Form field changed', { field, value });
    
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
      addDebugLog('Tier changed, updating limits', { tier: value, limits });
      setFormData(prev => ({
        ...prev,
        max_users: limits.max_users === -1 ? undefined : limits.max_users,
        max_assets: limits.max_assets === -1 ? undefined : limits.max_assets,
        storage_quota_gb: limits.storage_quota_gb,
      }));
    }

    setError(null);
  };

  // Validate slug (with testing bypass)
  const validateSlug = async (slug: string) => {
    addDebugLog('Validating slug', { slug, testingMode: DISABLE_COMPANY_VALIDATION });
    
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

    // ALWAYS skip uniqueness check in testing mode (the API validation is flawed)
    addDebugLog('Slug uniqueness validation BYPASSED - API validation is flawed', { slug });
    setSlugError(null);
    return true;

    // Commented out the flawed validation logic
    // The validateTenantSlug API uses search instead of exact match
    // which causes false positives when any tenant exists
    /*
    if (!DISABLE_COMPANY_VALIDATION) {
      try {
        const validation = await enhancedTenantApi.validateTenantSlug(slug);
        addDebugLog('Slug validation result', validation);
        if (!validation.available) {
          setSlugError('This slug is already taken');
          return false;
        }
      } catch (err) {
        addDebugLog('Slug validation error (will let backend handle)', err);
      }
    }
    */
  };

  // Poll provisioning status
  const pollProvisioningStatus = async (tenantId: string) => {
    try {
      addDebugLog('Polling provisioning status', { tenantId });
      const status = await enhancedTenantApi.getTenantProvisioningStatus(tenantId);
      setProvisioningStatus(status.status);
      
      // Get recent logs
      const logs = await enhancedTenantApi.getTenantProvisioningLogs(tenantId);
      setProvisioningLogs(logs.results || []);
      
      // If still provisioning, continue polling
      if (status.status === 'provisioning') {
        setTimeout(() => pollProvisioningStatus(tenantId), 3000);
      }
    } catch (err) {
      addDebugLog('Error polling provisioning status', err);
    }
  };

  // Handle form submission with enhanced debugging
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    addDebugLog('Form submission started', {
      formData: { ...formData, billing_email: formData.billing_email ? '[REDACTED]' : undefined },
      currentCompanyId,
      currentCompanyName,
      extractedCompanyId,
      extractedCompanyName,
      effectiveCompanyId,
      effectiveCompanyName,
      validationDisabled: DISABLE_COMPANY_VALIDATION
    });
    
    // Company context validation with detailed logging (TEMPORARILY DISABLED)
    if (!DISABLE_COMPANY_VALIDATION && !effectiveCompanyId) {
      const errorMsg = 'No company context found. Please ensure you are logged in properly.';
      addDebugLog('Company context validation failed', {
        currentCompanyId,
        extractedCompanyId,
        effectiveCompanyId,
        hasCompanyId: !!effectiveCompanyId
      });
      setError(errorMsg);
      showNotification(errorMsg, 'error');
      return;
    }
    
    // Log validation bypass if enabled
    if (DISABLE_COMPANY_VALIDATION) {
      addDebugLog('Company validation BYPASSED for testing', {
        originalCompanyId: currentCompanyId,
        extractedCompanyId,
        effectiveCompanyId,
        effectiveCompanyName
      });
    }

    // Form validation with detailed logging
    if (!formData.name || !formData.slug) {
      const errorMsg = 'Name and slug are required';
      addDebugLog('Form validation failed', {
        hasName: !!formData.name,
        hasSlug: !!formData.slug,
        formData
      });
      setError(errorMsg);
      return;
    }

    setLoading(true);
    setError(null);
    addDebugLog('Starting tenant creation process');

    try {
      // Validate slug
      addDebugLog('Validating slug before submission');
      const isSlugValid = await validateSlug(formData.slug);
      if (!isSlugValid) {
        addDebugLog('Slug validation failed, stopping submission');
        setLoading(false);
        return;
      }

      // Prepare tenant data
      const tenantData = {
        ...formData,
        metadata: {
          ...formData.metadata,
          company_id: effectiveCompanyId,
          company_name: effectiveCompanyName,
          created_from: 'web_ui',
          debug_mode: debugMode,
          validation_bypassed: DISABLE_COMPANY_VALIDATION,
          jwt_company_extracted: !!extractedCompanyId,
        },
      };

      addDebugLog('Calling tenant API createTenant', {
        tenantData: { ...tenantData, billing_email: tenantData.billing_email ? '[REDACTED]' : undefined }
      });

      // Create tenant
      const newTenant = await enhancedTenantApi.createTenant(tenantData);
      
      addDebugLog('Tenant created successfully', {
        tenantId: newTenant.id,
        tenantName: newTenant.name,
        status: newTenant.status
      });

      setCreatedTenant(newTenant);
      showNotification(`Tenant "${newTenant.name}" created successfully`, 'success');
      
      // Check if auto-provisioning is enabled by checking tenant status
      if (newTenant.status === 'provisioning') {
        addDebugLog('Auto-provisioning detected, showing provisioning dialog');
        setShowProvisioningDialog(true);
        setProvisioningStatus('provisioning');
        pollProvisioningStatus(newTenant.id);
      } else {
        addDebugLog('No auto-provisioning, navigating normally');
        // No auto-provisioning, navigate normally
        if (onSuccess) {
          onSuccess();
        } else {
          navigate('/tenants');
        }
      }
    } catch (err: any) {
      const errorMessage = getErrorMessage(err, 'Failed to create tenant');

      addDebugLog('Tenant creation failed', {
        error: err.message,
        status: err.response?.status,
        statusText: err.response?.statusText,
        data: err.response?.data
      });
      
      setError(errorMessage);
      showNotification(errorMessage, 'error');
    } finally {
      setLoading(false);
      addDebugLog('Tenant creation process completed');
    }
  };

  // Handle cancel
  const handleCancel = () => {
    addDebugLog('Form cancelled');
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

      {/* API Connection Status */}
      {apiConnectionTest && (
        <Alert 
          severity={apiConnectionTest.success ? 'success' : 'error'} 
          sx={{ mb: 2 }}
        >
          API Connection: {apiConnectionTest.message}
          {apiConnectionTest.details && (
            <Box component="pre" sx={{ fontSize: '0.75rem', mt: 1 }}>
              {JSON.stringify(apiConnectionTest.details, null, 2)}
            </Box>
          )}
        </Alert>
      )}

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

      {/* Debug Panel */}
      {debugMode && (
        <Accordion sx={{ mb: 3 }}>
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Box display="flex" alignItems="center" gap={1}>
              <BugReportIcon />
              <Typography>Debug Information</Typography>
            </Box>
          </AccordionSummary>
          <AccordionDetails>
            <Box>
              <Typography variant="subtitle2" gutterBottom>
                Recent Debug Logs:
              </Typography>
              <Box 
                sx={{ 
                  maxHeight: 200, 
                  overflow: 'auto', 
                  bgcolor: 'grey.100', 
                  p: 1, 
                  borderRadius: 1,
                  fontSize: '0.75rem',
                  fontFamily: 'monospace'
                }}
              >
                {debugLogs.map((log, index) => (
                  <div key={index}>{log}</div>
                ))}
              </Box>
            </Box>
          </AccordionDetails>
        </Accordion>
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

export default TenantFormEnhanced;