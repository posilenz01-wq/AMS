import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  CircularProgress,
  TextField,
  Alert,
  Snackbar,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  InputAdornment,
  IconButton,
  Switch,
  FormControlLabel,
  Checkbox,
  Link,
  Tooltip,
  FormHelperText,
  Avatar,
} from '@mui/material';
import { Controller, useForm, FormProvider } from 'react-hook-form';
import { yupResolver } from '@hookform/resolvers/yup';
import * as yup from 'yup';
import {
  Visibility,
  VisibilityOff,
  HelpOutline as HelpOutlineIcon,
  CloudUpload,
  ClearRounded
} from '@mui/icons-material';
import { CurrencyConfig, useCreateOrganizationWithAdminMutation, useGetCurrencySymbolQuery, useGetInfraConfigQuery, useGetFeatureFlagsSchemaQuery } from '../../store/api/organizationApi';
import { IS_ONPREM, DEFAULT_INFRA_PROVIDER } from '@/config/infra';
import Images from '@/assets/Images';
import ResourceConfigSection from '@/components/organizations/ResourceConfigSection';
import FeatureFlagsSection from '@/components/organizations/FeatureFlagsSection';
import PhoneInput from '@/components/common/PhoneInput/PhoneInput';
import { useGetPhoneCountryCodesQuery } from '@/store/api/phoneCodeApi';

// Form validation schema - updated to handle dynamic resources
const organizationSchema = yup.object().shape({
  name: yup.string().required('Organization name is required'),
  slug: yup.string().required('Slug is required'),
  description: yup.string(),
  status: yup.string().oneOf(['active', 'inactive']).default('active'),
  ssoEnabled: yup.boolean().default(false),
  ssoSettings: yup.object().when('ssoEnabled', {
    is: true,
    then: (schema) =>
      schema.shape({
        connectionName: yup.string().required('Connection name is required'),
        displayName: yup.string().required('Display name is required'),
        tenantDomain: yup.string().required('Tenant domain is required'),
        clientId: yup.string().required('Client ID is required'),
        clientSecret: yup.string().required('Client secret is required'),
        useCommonEndpoint: yup.boolean().default(false),
        identityApiVersion: yup
          .string()
          .default('microsoft-identity-platform-v2.0'),
      }),
    otherwise: (schema) => schema.nullable(),
  }),
  profile: yup.object().shape({
    logo: yup.mixed().nullable(),
    currency: yup.string().required('Currency symbol is required'),
  }),
  infraProvider: yup.string().required('Infrastructure provider is required').default('azure'),
  infraRegion: yup.string().required('Infrastructure region is required'),
  infraConfig: yup.object().shape({
    resources: yup.lazy((obj) => {
      // Dynamically create schema based on available resources
      const shape: Record<string, yup.AnySchema> = {};
      if (obj) {
        Object.keys(obj).forEach(key => {
          shape[key] = yup.object();
        });
      }
      return yup.object().shape(shape);
    })
  }),
  // Loosely typed like infraConfig.resources above — required-ness of
  // individual flags (e.g. user_creation_mode) is enforced manually in
  // onSubmit against the fetched featureFlagsSchema, not via yup.
  featureFlags: yup.object(),
});

const adminUserSchema = yup.object().shape({
  first_name: yup
    .string()
    .required('First name is required')
    .matches(/^[A-Za-z\s]+$/, 'First name should not contain numerical values'),
  last_name: yup
    .string()
    .required('Last name is required')
    .matches(/^[A-Za-z\s]+$/, 'First name should not contain numerical values'),
  email: yup
    .string()
    .email('Invalid email format')
    .required('Email is required'),
  password: yup
    .string()
    .required('Password is required')
    .min(8, 'Password must be at least 8 characters')
    .matches(
      /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]/,
      'Password must contain at least one uppercase letter, one lowercase letter, one number, and one special character'
    ),
  confirmPassword: yup
    .string()
    .oneOf([yup.ref('password')], 'Passwords must match')
    .required('Confirm password is required'),
  phone_number: yup
    .string()
    .test('valid-phone', 'Invalid phone number format', (value) => {
      if (!value) return true; // Optional field
      const parts = value.trim().split(' ');
      return parts.length === 2 && parts[0].startsWith('+') && /^\d+$/.test(parts[1]);
    }),
});

const combinedSchema = yup.object().shape({
  organization: organizationSchema,
  admin: adminUserSchema,
});

interface ProfileSettingsFormData {
  logo?: File | null;
  currency: string;
}

// Form data types - updated for dynamic resources
interface OrganizationFormData {
  name: string;
  slug: string;
  description?: string;
  status: 'active' | 'inactive';
  ssoEnabled: boolean;
  ssoSettings?: {
    connectionName: string;
    displayName: string;
    tenantDomain: string;
    clientId: string;
    clientSecret: string;
    useCommonEndpoint: boolean;
    identityApiVersion: string;
  };
  profile: ProfileSettingsFormData;
  infraProvider: string;
  infraRegion: string;
  infraConfig: {
    resources: {
      [key: string]: Record<string, any>;
    };
  };
  featureFlags: {
    [key: string]: any;
  };
}

interface AdminUserFormData {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
  confirmPassword: string;
  phone_number?: string;
}

interface CombinedFormData {
  organization: OrganizationFormData;
  admin: AdminUserFormData;
}

const OrganizationCreation: React.FC = () => {
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [snackbarOpen, setSnackbarOpen] = useState(false);
  const [snackbarMessage, setSnackbarMessage] = useState('');
  const [snackbarSeverity, setSnackbarSeverity] = useState<'success' | 'error'>(
    'success'
  );
  const [ssoEnabled, setSsoEnabled] = useState(false);

  const [logoPreview, setLogoPreview] = useState<string | null>(null);
  
  // Infrastructure configuration state
  const [infraProvider, setInfraProvider] = useState(DEFAULT_INFRA_PROVIDER);
  const [infraRegion, setInfraRegion] = useState('');
  const [regions, setRegions] = useState<string[]>([]);
  const [resourcesConfig, setResourcesConfig] = useState<Record<string, any>>({});
  const [isLoadingConfig, setIsLoadingConfig] = useState(false);
  const [configError, setConfigError] = useState<string | null>(null);

  const { data: phoneCountryCodes = [], isLoading: isPhoneCodesLoading, error: phoneCodesError } = useGetPhoneCountryCodesQuery();

  // API hooks
  const [createOrganizationWithAdmin, { isLoading }] =
    useCreateOrganizationWithAdminMutation();
  const { data: infraConfigData, isLoading: isLoadingInfraConfig } =
    useGetInfraConfigQuery(infraProvider, { skip: !infraProvider });
  const { data: featureFlagsSchema } =
    useGetFeatureFlagsSchemaQuery(infraProvider, { skip: !infraProvider });
  const {data: currencySymbol, isLoading: currencyLoading, error: currencyError} =
    useGetCurrencySymbolQuery();
  
  const handleCancel = () => {
    navigate(-1);
  };

  const handleLogoUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      // Validate file type
      if (!file.type.startsWith('image/')) {
        setSnackbarMessage('Please upload an image file');
        setSnackbarSeverity('error');
        setSnackbarOpen(true);
        return;
      }
      
      // Validate file size (max 10MB)
      if (file.size > 10 * 1024 * 1024) {
        setSnackbarMessage('File size should be less than 10MB');
        setSnackbarSeverity('error');
        setSnackbarOpen(true);
        return;
      }
      
      methods.setValue('organization.profile.logo', file);
      
      // Create preview
      const reader = new FileReader();
      reader.onload = (e) => {
        setLogoPreview(e.target?.result as string);
      };
      reader.readAsDataURL(file);
    }
  };

// Clear logo handler
const handleClearLogo = () => {
  methods.setValue('organization.profile.logo', null);
  setLogoPreview(null);
  const fileInput = document.getElementById('logo-upload') as HTMLInputElement;
  if (fileInput) {
    fileInput.value = '';
  }
};
  
  // Function to fetch and process infrastructure configuration
  const fetchInfrastructureConfig = async () => {
    if (infraConfigData) {
      setIsLoadingConfig(true);
      setConfigError(null);
      
      try {
        // Set regions
        if (infraConfigData.region && infraConfigData.region.enum) {
          setRegions(infraConfigData.region.enum);
          // Set first region as default if available
          if (infraConfigData.region.enum.length > 0) {
            setInfraRegion(infraConfigData.region.enum[0]);
            methods.setValue('organization.infraRegion', infraConfigData.region.enum[0]);
          }
        }
        
        // Set resources config
        if (infraConfigData.resources) {
          setResourcesConfig(infraConfigData.resources);
          
          // Initialize all resource configurations in form
          Object.entries(infraConfigData.resources).forEach(([resourceType, config]: [string, any]) => {
            if (config.properties) {
              const resourceConfig: Record<string, any> = {};
              
              Object.entries(config.properties).forEach(([key, fieldConfig]: [string, any]) => {
                // Set default value if available
                if (fieldConfig.default !== undefined) {
                  resourceConfig[key] = fieldConfig.default;
                } else if (fieldConfig.type === 'list' && fieldConfig.enum && fieldConfig.enum.length > 0) {
                  // For lists, set first enum value as default
                  resourceConfig[key] = fieldConfig.enum[0];
                } else if (fieldConfig.type === 'boolean') {
                  resourceConfig[key] = false;
                } else if (fieldConfig.type === 'integer') {
                  resourceConfig[key] = fieldConfig.min || 0;
                } else {
                  resourceConfig[key] = '';
                }
              });
              
              methods.setValue(`organization.infraConfig.resources.${resourceType}`, resourceConfig);
            }
          });
        }
      } catch (error) {
        console.error('Failed to process infrastructure config:', error);
        setConfigError('Failed to process infrastructure configuration. Please try again.');
      } finally {
        setIsLoadingConfig(false);
      }
    }
  };
  
  // Call this when infraConfigData changes
  React.useEffect(() => {
    if (infraConfigData) {
      fetchInfrastructureConfig();
    }
  }, [infraConfigData]);

  // Seed feature-flag defaults from the fetched schema (mirrors the resources
  // default-value logic above, just without the per-resource nesting).
  React.useEffect(() => {
    if (!featureFlagsSchema?.properties) return;

    const defaults: Record<string, any> = {};
    Object.entries(featureFlagsSchema.properties).forEach(([key, fieldConfig]: [string, any]) => {
      if (fieldConfig.default !== undefined) {
        defaults[key] = fieldConfig.default;
      } else if (fieldConfig.type === 'list' && fieldConfig.enum?.length > 0) {
        defaults[key] = fieldConfig.enum[0];
      } else if (fieldConfig.type === 'boolean') {
        defaults[key] = false;
      }
    });
    methods.setValue('organization.featureFlags', defaults);
  }, [featureFlagsSchema]);

  // Form setup
  const methods = useForm<CombinedFormData>({
    // @ts-expect-error - Complex nested form types cause resolver type issues
    resolver: yupResolver(combinedSchema),
    defaultValues: {
      organization: {
        name: '',
        slug: '',
        description: '',
        status: 'active',
        ssoEnabled: false,
        ssoSettings: {
          connectionName: '',
          displayName: '',
          tenantDomain: '',
          clientId: '',
          clientSecret: '',
          useCommonEndpoint: false,
          identityApiVersion: 'microsoft-identity-platform-v2.0',
        },
        profile: {
          logo: null,
          currency: '',
        },
        infraProvider: DEFAULT_INFRA_PROVIDER,
        infraRegion: '',
        infraConfig: {
          resources: {}
        },
        featureFlags: {}
      },
      admin: {
        first_name: '',
        last_name: '',
        email: '',
        password: '',
        confirmPassword: '',
        phone_number: '',
      },
    },
  });

  const {
    handleSubmit,
    control,
    formState: { errors },
  } = methods;

  // Password visibility toggle
  const togglePasswordVisibility = () => {
    setShowPassword(!showPassword);
  };

  const toggleConfirmPasswordVisibility = () => {
    setShowConfirmPassword(!showConfirmPassword);
  };

  // SSO toggle handler
  const handleSsoToggle = (event: React.ChangeEvent<HTMLInputElement>) => {
    setSsoEnabled(event.target.checked);
    methods.setValue('organization.ssoEnabled', event.target.checked);
  };

  // Form submission handler - updated to handle dynamic resources
  const onSubmit = async (data: unknown) => {
    const formData = data as CombinedFormData;

    // Enforce required infra-resource fields (e.g. database_name) client-side.
    // The yup resolver bypasses the per-field `rules` on DynamicField, so we
    // validate against the fetched schema (resourcesConfig) here and abort the
    // submit if any required field is empty/blank.
    const resourceValues = formData.organization?.infraConfig?.resources || {};
    const missingLabels: string[] = [];
    let firstInvalidPath: string | null = null;
    Object.entries(resourcesConfig).forEach(([resourceType, resourceConfig]: [string, any]) => {
      const requiredFields: string[] = resourceConfig?.required || [];
      const properties = resourceConfig?.properties || {};
      requiredFields.forEach((fieldKey: string) => {
        const fieldSchema = properties[fieldKey] || {};
        const value = resourceValues?.[resourceType]?.[fieldKey];
        const isTextLike = ['text', 'password', 'string'].includes(fieldSchema.type);
        const isEmpty =
          value === undefined ||
          value === null ||
          (isTextLike && String(value).trim() === '');
        if (isEmpty) {
          const fieldPath = `organization.infraConfig.resources.${resourceType}.${fieldKey}`;
          const label = fieldSchema.title || fieldKey;
          methods.setError(
            fieldPath as any,
            { type: 'required', message: `${label} is required` },
            { shouldFocus: firstInvalidPath === null }
          );
          if (firstInvalidPath === null) firstInvalidPath = fieldPath;
          missingLabels.push(label);
        }
      });
    });

    // Same manual required-field enforcement, for feature flags (e.g.
    // user_creation_mode) against the fetched featureFlagsSchema.
    const featureFlagValues = formData.organization?.featureFlags || {};
    const featureFlagRequired: string[] = featureFlagsSchema?.required || [];
    const featureFlagProperties = featureFlagsSchema?.properties || {};
    featureFlagRequired.forEach((fieldKey: string) => {
      const value = featureFlagValues?.[fieldKey];
      if (value === undefined || value === null || value === '') {
        const fieldPath = `organization.featureFlags.${fieldKey}`;
        const label = featureFlagProperties[fieldKey]?.title || fieldKey;
        methods.setError(
          fieldPath as any,
          { type: 'required', message: `${label} is required` },
          { shouldFocus: firstInvalidPath === null }
        );
        if (firstInvalidPath === null) firstInvalidPath = fieldPath;
        missingLabels.push(label);
      }
    });

    if (firstInvalidPath) {
      setSnackbarMessage(`Please fill the required field(s): ${missingLabels.join(', ')}`);
      setSnackbarSeverity('error');
      setSnackbarOpen(true);
      return;
    }

    try {
      // Remove confirmPassword from the request
      // eslint-disable-next-line @typescript-eslint/no-unused-vars
      const { confirmPassword, ...adminData } = formData.admin;

      const formDataPayload = new FormData();

      // Transform data for API (camelCase to snake_case for SSO fields)
      const organizationData = {
          name: formData.organization.name,
          slug: formData.organization.slug,
          description: formData.organization.description,
          status: formData.organization.status,
          sso_enabled: formData.organization.ssoEnabled,
          sso_settings:
            formData.organization.ssoEnabled &&
            formData.organization.ssoSettings
              ? {
                  connection_name:
                    formData.organization.ssoSettings.connectionName || '',
                  display_name:
                    formData.organization.ssoSettings.displayName || '',
                  tenant_domain:
                    formData.organization.ssoSettings.tenantDomain || '',
                  client_id: formData.organization.ssoSettings.clientId || '',
                  client_secret:
                    formData.organization.ssoSettings.clientSecret || '',
                  use_common_endpoint:
                    formData.organization.ssoSettings.useCommonEndpoint ||
                    false,
                  identity_api_version:
                    formData.organization.ssoSettings.identityApiVersion ||
                    'microsoft-identity-platform-v2.0',
                }
              : {},
          profile: {
            currency_code: formData.organization.profile.currency,
          },
          infra_provider: formData.organization.infraProvider,
          infra_region: formData.organization.infraRegion,
          infra_config: {
            resources: formData.organization.infraConfig.resources
        },
          feature_flags: formData.organization.featureFlags,
      };

       // Add organization data as JSON
      formDataPayload.append('organization', JSON.stringify(organizationData));

      // Add admin data as JSON
      formDataPayload.append('admin', JSON.stringify(adminData));

      // Add logo file if exists
      if (formData.organization.profile.logo instanceof File) {
        formDataPayload.append('logo', formData.organization.profile.logo);
      }
      
      const response = await createOrganizationWithAdmin(formDataPayload).unwrap();

      // Use only the message from the API response
      let successMessage = 'Organization and admin user created successfully';
      
      // Check if the response has a message field
      if (response && response.message) {
        successMessage = response.message;
      }

      setSnackbarMessage(successMessage);
      setSnackbarSeverity('success');
      setSnackbarOpen(true);

      // Navigate after success
      setTimeout(() => {
        navigate('/admin/organization');
      }, 2000);
    } catch (error: unknown) {
      console.error('Failed to create organization and admin:', error);

      // Default error message
      let errorMessage = 'Failed to create organization and admin user';

      // Type guard for error object
      const isErrorWithData = (
        err: unknown
      ): err is {
        status?: number;
        data?: any;
      } => {
        return typeof err === 'object' && err !== null;
      };

      if (isErrorWithData(error)) {
        // Handle nested error format
        if (error.data && typeof error.data === 'object') {
          // Check for organization field errors
          if (error.data.organization && typeof error.data.organization === 'object') {
            const orgErrors = error.data.organization;
            
            // Process field errors
            const fieldErrors: string[] = [];
            
            // Process slug errors
            if (orgErrors.slug && Array.isArray(orgErrors.slug) && orgErrors.slug.length > 0) {
              fieldErrors.push(`Slug: ${orgErrors.slug[0]}`);
            }
            
            // Process sso_settings errors
            if (orgErrors.sso_settings && Array.isArray(orgErrors.sso_settings) && orgErrors.sso_settings.length > 0) {
              fieldErrors.push(`SSO Settings: ${orgErrors.sso_settings[0]}`);
            }
            
            // Process other field errors
            Object.entries(orgErrors).forEach(([field, messages]) => {
              if (field !== 'slug' && field !== 'sso_settings' && Array.isArray(messages) && messages.length > 0) {
                fieldErrors.push(`${field.charAt(0).toUpperCase() + field.slice(1).replace('_', ' ')}: ${messages[0]}`);
              }
            });
            
            if (fieldErrors.length > 0) {
              errorMessage = `Validation errors:\n${fieldErrors.join('\n')}`;
            }
          }
          
          // Check for admin field errors
          if (error.data.admin && typeof error.data.admin === 'object') {
            const adminErrors = error.data.admin;
            const fieldErrors: string[] = [];
            
            Object.entries(adminErrors).forEach(([field, messages]) => {
              if (Array.isArray(messages) && messages.length > 0) {
                fieldErrors.push(`${field.charAt(0).toUpperCase() + field.slice(1).replace('_', ' ')}: ${messages[0]}`);
              }
            });
            
            if (fieldErrors.length > 0) {
              errorMessage = `Admin validation errors:\n${fieldErrors.join('\n')}`;
            }
          }
          
          // Check for simple message format
          if (error.data.message && typeof error.data.message === 'string') {
            errorMessage = error.data.message;
          }
          
          // Check for simple error format
          if (error.data.error && typeof error.data.error === 'string') {
            errorMessage = error.data.error;
          }
          
          // Check for user already exists error
          if (
            error.status === 409 ||
            (errorMessage.toLowerCase().includes('already exists'))
          ) {
            errorMessage = 'A user with this email already exists. Please use a different email address.';
          }
        }
      }

      setSnackbarMessage(errorMessage);
      setSnackbarSeverity('error');
      setSnackbarOpen(true);
    }
  };

  const handleSnackbarClose = () => {
    setSnackbarOpen(false);
  };

  return (
    <div className="appWrapper">
      <h3 className="pageTitle">
        <Link
          onClick={() => navigate(-1)}
          className="back"
          style={{ display: 'flex', alignItems: 'center', marginRight: '10px' }}
        >
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        Create Organization and Admin User
      </h3>

      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className="formWrapper">
            <div className="formContainer">
              <FormProvider {...methods}>
                <form onSubmit={handleSubmit(onSubmit)}>
                  {/* Organization Information Section */}
                  <Box sx={{ mb: 4 }}>
                    <Typography variant="h6" sx={{ mb: 2 }}>
                      Basic Information
                    </Typography>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                      <div className="fieldWrapper">
                        <div className="formField">
                          <Controller
                            name="organization.name"
                            control={control}
                            render={({ field }) => (
                              <TextField
                                {...field}
                                label="Organization Name"
                                fullWidth
                                error={!!errors.organization?.name}
                                helperText={errors.organization?.name?.message}
                                variant="outlined"
                              />
                            )}
                          />
                        </div>

                        <div className="formField">
                          <Controller
                            name="organization.slug"
                            control={control}
                            render={({ field }) => (
                              <TextField
                                {...field}
                                label="Slug"
                                fullWidth
                                error={!!errors.organization?.slug}
                                helperText={errors.organization?.slug?.message}
                                variant="outlined"
                              />
                            )}
                          />
                        </div>

                        <div className="formField">
                          <Controller
                            name="organization.description"
                            control={control}
                            render={({ field }) => (
                              <TextField
                                {...field}
                                label="Description"
                                fullWidth
                                multiline
                                rows={3}
                                variant="outlined"
                              />
                            )}
                          />
                        </div>
                      </div>
                    </Box>
                  </Box>

                  {/* Infrastructure Configuration Section */}
                  <Box sx={{ mb: 4 }}>
                    <Typography variant="h6" sx={{ mb: 2 }}>
                      Infrastructure Configuration
                    </Typography>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                      <div className="fieldWrapper">
                        <div className="formField">
                          <Controller
                            name="organization.infraProvider"
                            control={control}
                            render={({ field }) => (
                              <FormControl fullWidth variant="outlined">
                                <InputLabel>Infrastructure Provider</InputLabel>
                                <Select
                                  {...field}
                                  label="Infrastructure Provider"
                                  onChange={(e) => {
                                    field.onChange(e);
                                    setInfraProvider(e.target.value as string);
                                  }}
                                >
                                  {IS_ONPREM ? (
                                    <MenuItem value="onpremise">On-Premise</MenuItem>
                                  ) : (
                                    <MenuItem value="azure">Azure</MenuItem>
                                  )}
                                </Select>
                                {errors.organization?.infraProvider && (
                                  <FormHelperText error>
                                    {errors.organization.infraProvider.message}
                                  </FormHelperText>
                                )}
                              </FormControl>
                            )}
                          />
                        </div>

                        <div className="formField">
                          <Controller
                            name="organization.infraRegion"
                            control={control}
                            render={({ field }) => (
                              <FormControl fullWidth variant="outlined" disabled={isLoadingConfig || regions.length === 0}>
                                <InputLabel>Infrastructure Region</InputLabel>
                                <Select
                                  {...field}
                                  label="Infrastructure Region"
                                  value={field.value || ''}
                                >
                                  {regions.map((region) => (
                                    <MenuItem key={region} value={region}>
                                      {region}
                                    </MenuItem>
                                  ))}
                                </Select>
                                {errors.organization?.infraRegion && (
                                  <FormHelperText error>
                                    {errors.organization.infraRegion.message}
                                  </FormHelperText>
                                )}
                              </FormControl>
                            )}
                          />
                        </div>
                      </div>
                    </Box>

                    {/* Loading indicator */}
                    {isLoadingConfig && (
                      <Box sx={{ display: 'flex', justifyContent: 'center', my: 2 }}>
                        <CircularProgress size={24} />
                        <Typography variant="body2" sx={{ ml: 2 }}>
                          Loading infrastructure configuration...
                        </Typography>
                      </Box>
                    )}

                    {/* Error message */}
                    {configError && (
                      <Alert severity="error" sx={{ my: 2 }}>
                        {configError}
                      </Alert>
                    )}

                    {/* Dynamic Resources Configuration Sections */}
                    {Object.keys(resourcesConfig).length > 0 && (
                      <Box sx={{ mt: 3 }}>
                        <Typography variant="h6" sx={{ mb: 2 }}>
                          Resources Configuration
                        </Typography>
                        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                          {Object.entries(resourcesConfig).map(([resourceType, resourceConfig]) => (
                            <ResourceConfigSection
                              key={resourceType}
                              control={control}
                              errors={errors}
                              resourceType={resourceType}
                              resourceConfig={resourceConfig}
                            />
                          ))}
                        </Box>
                      </Box>
                    )}

                    {/* Feature Flags Configuration */}
                    {featureFlagsSchema?.properties && Object.keys(featureFlagsSchema.properties).length > 0 && (
                      <Box sx={{ mt: 3 }}>
                        <FeatureFlagsSection
                          control={control}
                          errors={errors}
                          featureFlagsSchema={featureFlagsSchema}
                        />
                      </Box>
                    )}
                  </Box>

                  {/* SSO Configuration Section — cloud only (on-prem uses global Authentik OIDC) */}
                  {!IS_ONPREM && (
                  <Box sx={{ mb: 4 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                      <Typography variant="h6" sx={{ mr: 2 }}>
                        Enable SSO
                      </Typography>
                      <FormControlLabel
                        control={
                          <Switch
                            checked={ssoEnabled}
                            onChange={handleSsoToggle}
                            name="ssoEnabled"
                          />
                        }
                        label=""
                      />
                    </Box>

                    {ssoEnabled && (
                      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                        <div className="fieldWrapper">
                          <div className="formField">
                            <Controller
                              name="organization.ssoSettings.connectionName"
                              control={control}
                              render={({ field }) => (
                                <TextField
                                  {...field}
                                  label="Connection Name"
                                  fullWidth
                                  error={!!errors.organization?.ssoSettings?.connectionName}
                                  helperText={errors.organization?.ssoSettings?.connectionName?.message}
                                  variant="outlined"
                                  InputProps={{
                                    endAdornment: (
                                      <InputAdornment position="end">
                                        <Tooltip title="The name that will be used internally for this connection">
                                          <IconButton size="small">
                                            <HelpOutlineIcon fontSize="small" />
                                          </IconButton>
                                        </Tooltip>
                                      </InputAdornment>
                                    ),
                                  }}
                                />
                              )}
                            />
                          </div>

                          <div className="formField">
                            <Controller
                              name="organization.ssoSettings.displayName"
                              control={control}
                              render={({ field }) => (
                                <TextField
                                  {...field}
                                  label="Display Name"
                                  fullWidth
                                  error={!!errors.organization?.ssoSettings?.displayName}
                                  helperText={errors.organization?.ssoSettings?.displayName?.message}
                                  variant="outlined"
                                  InputProps={{
                                    endAdornment: (
                                      <InputAdornment position="end">
                                        <Tooltip title="The name that will be shown to users on the login page">
                                          <IconButton size="small">
                                            <HelpOutlineIcon fontSize="small" />
                                          </IconButton>
                                        </Tooltip>
                                      </InputAdornment>
                                    ),
                                  }}
                                />
                              )}
                            />
                          </div>

                          <div className="formField">
                            <Controller
                              name="organization.ssoSettings.tenantDomain"
                              control={control}
                              render={({ field }) => (
                                <TextField
                                  {...field}
                                  label="Tenant Domain"
                                  fullWidth
                                  error={!!errors.organization?.ssoSettings?.tenantDomain}
                                  helperText={errors.organization?.ssoSettings?.tenantDomain?.message}
                                  variant="outlined"
                                  InputProps={{
                                    endAdornment: (
                                      <InputAdornment position="end">
                                        <Tooltip title="Your Azure AD tenant domain (e.g., company.onmicrosoft.com)">
                                          <IconButton size="small">
                                            <HelpOutlineIcon fontSize="small" />
                                          </IconButton>
                                        </Tooltip>
                                      </InputAdornment>
                                    ),
                                  }}
                                />
                              )}
                            />
                          </div>

                          <div className="formField">
                            <Controller
                              name="organization.ssoSettings.clientId"
                              control={control}
                              render={({ field }) => (
                                <TextField
                                  {...field}
                                  label="Azure AD Client ID"
                                  fullWidth
                                  error={!!errors.organization?.ssoSettings?.clientId}
                                  helperText={errors.organization?.ssoSettings?.clientId?.message}
                                  variant="outlined"
                                  InputProps={{
                                    endAdornment: (
                                      <InputAdornment position="end">
                                        <Tooltip title="The Application (client) ID from your Azure AD app registration">
                                          <IconButton size="small">
                                            <HelpOutlineIcon fontSize="small" />
                                          </IconButton>
                                        </Tooltip>
                                      </InputAdornment>
                                    ),
                                  }}
                                />
                              )}
                            />
                          </div>

                          <div className="formField">
                            <Controller
                              name="organization.ssoSettings.clientSecret"
                              control={control}
                              render={({ field }) => (
                                <TextField
                                  {...field}
                                  label="Azure AD Client Secret"
                                  fullWidth
                                  type="password"
                                  error={!!errors.organization?.ssoSettings?.clientSecret}
                                  helperText={errors.organization?.ssoSettings?.clientSecret?.message}
                                  variant="outlined"
                                  InputProps={{
                                    endAdornment: (
                                      <InputAdornment position="end">
                                        <Tooltip title="The client secret from your Azure AD app registration">
                                          <IconButton size="small">
                                            <HelpOutlineIcon fontSize="small" />
                                          </IconButton>
                                        </Tooltip>
                                      </InputAdornment>
                                    ),
                                  }}
                                />
                              )}
                            />
                          </div>

                          <div className="formField">
                            <Controller
                              name="organization.ssoSettings.useCommonEndpoint"
                              control={control}
                              render={({ field }) => (
                                <FormControlLabel
                                  control={<Checkbox {...field} checked={field.value} />}
                                  label="Use Common Endpoint"
                                />
                              )}
                            />
                          </div>

                          <div className="formField">
                            <Controller
                              name="organization.ssoSettings.identityApiVersion"
                              control={control}
                              render={({ field }) => (
                                <FormControl fullWidth variant="outlined">
                                  <InputLabel>Identity API Version</InputLabel>
                                  <Select {...field} label="Identity API Version">
                                    <MenuItem value="microsoft-identity-platform-v2.0">
                                      Microsoft Identity Platform v2.0
                                    </MenuItem>
                                    <MenuItem value="azure-active-directory-v1.0">
                                      Azure Active Directory v1.0
                                    </MenuItem>
                                  </Select>
                                </FormControl>
                              )}
                            />
                          </div>
                        </div>

                        <Box sx={{ mt: 2, mb: 4 }}>
                          <Typography variant="body2" color="text.secondary">
                            Need help configuring Azure AD?{' '}
                            <Link
                              href="https://auth0.com/docs/connections/enterprise/azure-active-directory/v2"
                              target="_blank"
                              rel="noopener noreferrer"
                            >
                              View Azure AD configuration guide
                            </Link>
                          </Typography>
                        </Box>
                      </Box>
                    )}
                  </Box>
                  )}

                  {/* Admin User Information Section */}
                  <Box sx={{ mb: 4 }}>
                    <Typography variant="h6" sx={{ mb: 2 }}>
                      Admin User Information
                    </Typography>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                      <div className="fieldWrapper">
                        <div className="formField">
                          <Controller
                            name="admin.first_name"
                            control={control}
                            render={({ field }) => (
                              <TextField
                                {...field}
                                label="First Name"
                                fullWidth
                                error={!!errors.admin?.first_name}
                                helperText={errors.admin?.first_name?.message}
                                variant="outlined"
                              />
                            )}
                          />
                        </div>

                        <div className="formField">
                          <Controller
                            name="admin.last_name"
                            control={control}
                            render={({ field }) => (
                              <TextField
                                {...field}
                                label="Last Name"
                                fullWidth
                                error={!!errors.admin?.last_name}
                                helperText={errors.admin?.last_name?.message}
                                variant="outlined"
                              />
                            )}
                          />
                        </div>

                        <div className="formField">
                          <Controller
                            name="admin.email"
                            control={control}
                            render={({ field }) => (
                              <TextField
                                {...field}
                                label="Email"
                                fullWidth
                                error={!!errors.admin?.email}
                                helperText={errors.admin?.email?.message}
                                variant="outlined"
                              />
                            )}
                          />
                        </div>

                        <div className="formField">
                          <Controller
                            name="admin.password"
                            control={control}
                            render={({ field }) => (
                              <TextField
                                {...field}
                                type={showPassword ? 'text' : 'password'}
                                label="Password"
                                fullWidth
                                error={!!errors.admin?.password}
                                helperText={errors.admin?.password?.message}
                                variant="outlined"
                                InputProps={{
                                  endAdornment: (
                                    <InputAdornment position="end">
                                      <IconButton
                                        aria-label="toggle password visibility"
                                        onClick={togglePasswordVisibility}
                                        edge="end"
                                      >
                                        {showPassword ? (
                                          <VisibilityOff />
                                        ) : (
                                          <Visibility />
                                        )}
                                      </IconButton>
                                    </InputAdornment>
                                  ),
                                }}
                              />
                            )}
                          />
                        </div>

                        <div className="formField">
                          <Controller
                            name="admin.confirmPassword"
                            control={control}
                            render={({ field }) => (
                              <TextField
                                {...field}
                                type={showConfirmPassword ? 'text' : 'password'}
                                label="Confirm Password"
                                fullWidth
                                error={!!errors.admin?.confirmPassword}
                                helperText={
                                  errors.admin?.confirmPassword?.message
                                }
                                variant="outlined"
                                onPaste={(e) => e.preventDefault()}
                                InputProps={{
                                  endAdornment: (
                                    <InputAdornment position="end">
                                      <IconButton
                                        aria-label="toggle confirm password visibility"
                                        onClick={
                                          toggleConfirmPasswordVisibility
                                        }
                                        edge="end"
                                      >
                                        {showConfirmPassword ? (
                                          <VisibilityOff />
                                        ) : (
                                          <Visibility />
                                        )}
                                      </IconButton>
                                    </InputAdornment>
                                  ),
                                }}
                              />
                            )}
                          />
                        </div>

                        <div className="formField">
                          <Controller
                            name="admin.phone_number"
                            control={control}
                            render={({ field }) => (
                              <PhoneInput
                                control={control}
                                name="admin.phone_number"
                                countryCodes={phoneCountryCodes.map((country) => ({
                                  code: country.dial_code,
                                  flag: country.region,
                                }))}
                                label="Mobile Number"
                                error={errors.admin?.phone_number}
                                isLoading={isPhoneCodesLoading}
                                hasError={!!phoneCodesError}
                              />
                            )}
                          />
                        </div>
                      </div>
                    </Box>
                  </Box>

                  {/* Profile Settings Section */}
                    <Box sx={{ flex: 1 }}>
                      <Typography variant="h6" sx={{ mb: 2 }}>
                        Profile Settings
                      </Typography>
                      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                        <div className="fieldWrapper">
                          {/* Logo Upload */}
                          <div className="formField" style={{ marginBottom: '16px' }}>
                            <Typography variant="body2" sx={{ mb: 1, fontWeight: 'medium' }}>
                              Logo
                            </Typography>
                            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                              <Box sx={{ position: 'relative' }}>
                                <Avatar
                                  src={logoPreview || undefined}
                                  sx={{ width: 80, height: 80, bgcolor: 'grey.300' }}
                                  variant="rounded"
                                >
                                  {!logoPreview && 'Logo'}
                                </Avatar>
                              </Box>
                              <Box>
                                <input
                                  accept="image/*"
                                  style={{ display: 'none' }}
                                  id="logo-upload"
                                  type="file"
                                  onChange={handleLogoUpload}
                                />
                                <label htmlFor="logo-upload">
                                  <Button
                                    variant="outlined"
                                    component="span"
                                    startIcon={<CloudUpload />}
                                    sx={{ mb: 1 }}
                                  >
                                    Upload Logo
                                  </Button>
                                </label>
                                {methods.watch('organization.profile.logo') instanceof File && (
                                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                    <Typography variant="caption" display="block" sx={{ mt: 0.5 }}>
                                      {(methods.watch('organization.profile.logo') as File).name}
                                    </Typography>
                                    <IconButton
                                      size="small"
                                      color="error"
                                      onClick={handleClearLogo}
                                      sx={{ mt: 0.5 }}
                                    >
                                      <ClearRounded />
                                    </IconButton>
                                  </Box>
                                )}
                              </Box>
                            </Box>
                          </div>

                          {/* Currency Selection */}
                          <div className="formField">
                            <Controller
                              name="organization.profile.currency"
                              control={control}
                              render={({ field }) => (
                                <FormControl fullWidth variant="outlined">
                                  <InputLabel>Currency</InputLabel>
                                  <Select
                                    {...field}
                                    label="Currency"
                                  >
                                    {currencyLoading ? (
                                      <MenuItem disabled>
                                        <CircularProgress size={20} />
                                        Loading currency symbols..
                                      </MenuItem>
                                    ) : currencyError ? (
                                      <MenuItem disabled>
                                        Error loading currency symbols
                                      </MenuItem>
                                    ) : Array.isArray(currencySymbol) &&
                                      currencySymbol.map((cur: CurrencyConfig) => 
                                        <MenuItem key={cur?.code} value={cur.code}>{cur.symbol} - {cur.name}({cur.code})</MenuItem>
                                      )
                                    }
                                  </Select>
                                </FormControl>
                              )}
                            />
                          </div>
                        </div>
                      </Box>
                    </Box>

                  <Box sx={{ display: 'flex', justifyContent: 'flex-end', mt: 2, gap: 2 }}>
                    <Button variant="outlined" color="primary" onClick={handleCancel}>
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      variant="contained"
                      color="primary"
                      disabled={isLoading}
                      className="button button__solid--primary"
                    >
                      {isLoading ? <CircularProgress size={24} /> : 'Create Organization & Admin'}
                    </Button>
                  </Box>
                </form>
              </FormProvider>
            </div>
          </div>
        </div>
      </div>

      <Snackbar
        open={snackbarOpen}
        autoHideDuration={6000}
        onClose={handleSnackbarClose}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert onClose={handleSnackbarClose} severity={snackbarSeverity}>
          {snackbarMessage}
        </Alert>
      </Snackbar>
    </div>
  );
};

export default OrganizationCreation;