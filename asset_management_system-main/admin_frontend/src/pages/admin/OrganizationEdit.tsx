// src/pages/admin/OrganizationEdit.tsx
import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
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
  Switch,
  FormControlLabel,
  Checkbox,
  FormHelperText,
  Tooltip,
  IconButton,
  Avatar,
} from '@mui/material';
import { Controller, useForm, FormProvider } from 'react-hook-form';
import { yupResolver } from '@hookform/resolvers/yup';
import * as yup from 'yup';
import {
  useGetOrganizationDetailQuery,
  useUpdateOrganizationMutation,
  useGetCurrencySymbolQuery,
  CurrencyConfig,
} from '../../store/api/organizationApi';
import { useGetPhoneCountryCodesQuery } from '../../store/api/phoneCodeApi';
import {
  HelpOutline as HelpOutlineIcon,
  CloudUpload,
  ClearRounded,
} from '@mui/icons-material';
import Images from '@/assets/Images';
import { IS_ONPREM } from '@/config/infra';
import ResourceConfigSection from '@/components/organizations/ResourceConfigSection';
import FeatureFlagsSection from '@/components/organizations/FeatureFlagsSection';
import PhoneInput from '@/components/common/PhoneInput/PhoneInput';
import { parseApiFieldErrors } from '../../utils/apiFieldErrors';

// Form validation schema - updated for dynamic resources and profile settings
const organizationSchema = yup.object().shape({
  name: yup.string().required('Organization name is required'),
  description: yup.string(),
  is_active: yup.boolean().default(true),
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

// Admin user schema
const adminUserSchema = yup.object().shape({
  first_name: yup.string().required('First name is required'),
  last_name: yup.string().required('Last name is required'),
  phone_number: yup
    .string()
    .test('valid-phone', 'Invalid phone number format', (value) => {
      if (!value) return true; // Optional field
      const parts = value.trim().split(' ');
      return parts.length === 2 && parts[0].startsWith('+') && /^\d+$/.test(parts[1]);
    }),
});

// Combined schema
const combinedSchema = yup.object().shape({
  organization: organizationSchema,
  admin: adminUserSchema,
});

// Form data types - updated for dynamic resources and profile settings
interface ProfileSettingsFormData {
  logo?: File | string | null;
  currency: string;
}

interface OrganizationFormData {
  name: string;
  description?: string;
  is_active: boolean;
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
  phone_number?: string;
}

interface CombinedFormData {
  organization: OrganizationFormData;
  admin: AdminUserFormData;
}

// Fills in schema defaults for any feature flag missing from the org's
// stored values (e.g. an org created before a given flag existed).
function buildFeatureFlagsDefaults(
  existingFlags: Record<string, any> | undefined,
  schema: { properties: Record<string, any> } | undefined
): Record<string, any> {
  const defaults: Record<string, any> = { ...(existingFlags || {}) };
  if (!schema?.properties) return defaults;

  Object.entries(schema.properties).forEach(([key, fieldConfig]: [string, any]) => {
    if (defaults[key] !== undefined) return;
    if (fieldConfig.default !== undefined) {
      defaults[key] = fieldConfig.default;
    } else if (fieldConfig.type === 'list' && fieldConfig.enum?.length > 0) {
      defaults[key] = fieldConfig.enum[0];
    } else if (fieldConfig.type === 'boolean') {
      defaults[key] = false;
    }
  });
  return defaults;
}

const OrganizationEdit: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  // The list hands over the URL it was left on so its pagination/filter state
  // is restored when we navigate back to it.
  const organizationListPath =
    (location.state as { from?: string } | null)?.from ?? '/admin/organization';
  const [snackbarOpen, setSnackbarOpen] = useState(false);
  const [snackbarMessage, setSnackbarMessage] = useState('');
  const [snackbarSeverity, setSnackbarSeverity] = useState<'success' | 'error'>(
    'success'
  );

  // SSO state
  const [ssoEnabled, setSsoEnabled] = useState(false);

  // Profile settings state
  const [logoPreview, setLogoPreview] = useState<string | null>(null);

  // Infrastructure configuration state
  const [infraProvider, setInfraProvider] = useState('azure');
  const [infraRegion, setInfraRegion] = useState('');
  const [regions, setRegions] = useState<string[]>([]);
  const [resourcesConfig, setResourcesConfig] = useState<Record<string, any>>({});
  const [isLoadingConfig, setIsLoadingConfig] = useState(false);
  const [configError, setConfigError] = useState<string | null>(null);
  const [featureFlagsSchema, setFeatureFlagsSchema] = useState<Record<string, any> | null>(null);

  // Fetch organization details
  const {
    data: organization,
    isLoading: isFetching,
    error: fetchError,
    refetch
  } = useGetOrganizationDetailQuery(id || '', {
    skip: !id,
  });

  // Currency symbols query
  const { data: currencySymbol, isLoading: currencyLoading, error: currencyError } =
    useGetCurrencySymbolQuery();

  // Phone country codes query
  const { data: phoneCountryCodes = [], isLoading: isPhoneCodesLoading, error: phoneCodesError } = useGetPhoneCountryCodesQuery();

  // Ensure the organization details are fetched when the component mounts
  useEffect(() => {
    if (id) {
      refetch();
      console.log('Fetching organization details for ID:', id);
    }
  }, [id, refetch]);

  // Update mutation
  const [updateOrganization, { isLoading: isUpdating }] =
    useUpdateOrganizationMutation();

  // Form setup
  const methods = useForm<CombinedFormData>({
    resolver: yupResolver(combinedSchema) as any,
    defaultValues: {
      organization: {
        name: '',
        description: '',
        is_active: true,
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
        infraProvider: 'azure',
        infraRegion: '',
        infraConfig: {
          resources: {}
        },
        featureFlags: {}
      },
      admin: {
        first_name: '',
        last_name: '',
        phone_number: '',
      },
    },
  });

  const {
    control,
    handleSubmit,
    reset,
    setError,
    formState: { errors },
  } = methods;

  // Handle logo upload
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

  // Function to process infrastructure configuration from the organization response
  const processInfrastructureConfig = () => {
    if (!organization || !organization.infra_provider || !organization.infra_provider.form_builder_schema) {
      console.error('No form_builder_schema found in the API response');
      setConfigError('Failed to load infrastructure configuration schema.');
      return;
    }

    setIsLoadingConfig(true);
    setConfigError(null);
    
    try {
      const schema = organization.infra_provider.form_builder_schema;
      console.log('Using form_builder_schema from API response:', schema);
      
      // Set regions
      if (schema.region && schema.region.enum) {
        setRegions(schema.region.enum);
        
        // Set region from the organization data
        if (organization.infra_provider.region) {
          setInfraRegion(organization.infra_provider.region);
          methods.setValue('organization.infraRegion', organization.infra_provider.region);
        }
        // Otherwise set first region as default if available
        else if (schema.region.enum.length > 0) {
          setInfraRegion(schema.region.enum[0]);
          methods.setValue('organization.infraRegion', schema.region.enum[0]);
        }
      }
      
      // Set resources config
      if (schema.resources) {
        setResourcesConfig(schema.resources);
        
        // Use the existing resources configuration from the organization
        if (organization.infra_provider.resources) {
          methods.setValue(
            'organization.infraConfig.resources',
            organization.infra_provider.resources
          );
        } else {
          // Initialize resources config values in form if not available
          const resourcesConfig: Record<string, any> = {};
          
          Object.entries(schema.resources).forEach(([resourceType, resourceSchema]: [string, any]) => {
            if (resourceSchema.properties) {
              const resourceConfig: Record<string, any> = {};
              
              Object.entries(resourceSchema.properties).forEach(([key, config]: [string, any]) => {
                // Set default value if available
                if (config.default !== undefined) {
                  resourceConfig[key] = config.default;
                } else if (config.type === 'list' && config.enum && config.enum.length > 0) {
                  // For lists, set first enum value as default
                  resourceConfig[key] = config.enum[0];
                } else if (config.type === 'boolean') {
                  resourceConfig[key] = false;
                } else if (config.type === 'integer') {
                  resourceConfig[key] = config.min || 0;
                } else {
                  resourceConfig[key] = '';
                }
              });
              
              resourcesConfig[resourceType] = resourceConfig;
            }
          });
          
          methods.setValue('organization.infraConfig.resources', resourcesConfig);
        }
      }
    } catch (error) {
      console.error('Failed to process infrastructure config:', error);
      setConfigError('Failed to process infrastructure configuration. Please try again.');
    } finally {
      setIsLoadingConfig(false);
    }
  };
  
  // Call this when organization data changes
  React.useEffect(() => {
    if (organization && organization.infra_provider) {
      processInfrastructureConfig();
    }
  }, [organization]);

  // Track the feature-flags schema (fields, locked/editable per
  // FeatureFlagService) for rendering + the required-field check in
  // onSubmit. Actual form values are seeded in the methods.reset() below
  // (not here) — that reset call runs in a later effect and replaces the
  // whole form state, so setting values here would just get overwritten,
  // the same reason schema-default-filling for infra resources lives in the
  // reset() payload rather than a separate setValue.
  React.useEffect(() => {
    if (organization?.feature_flags_schema?.properties) {
      setFeatureFlagsSchema(organization.feature_flags_schema);
    }
  }, [organization]);

  // SSO toggle handler
  const handleSsoToggle = (event: React.ChangeEvent<HTMLInputElement>): void => {
    setSsoEnabled(event.target.checked);
    methods.setValue('organization.ssoEnabled', event.target.checked);
  };

  // Reset form when organization data is fetched
  useEffect(() => {
    if (organization) {
      // Set SSO enabled state
      const isSsoEnabled = organization.sso_enabled || false;
      setSsoEnabled(isSsoEnabled);
      
      // Set infrastructure provider
      const provider = organization.infra_provider?.provider || 'azure';
      
      setInfraProvider(provider);
      methods.setValue('organization.infraProvider', provider);
            
      // Get admin user data if available (the org's own admin, not the
      // staff/superadmin who submitted the org-creation form)
      const adminUser = organization.admin_user_detail || null;
      
      // Get SSO settings if available
      const ssoSettings = organization.sso_settings || null;
      const formattedSsoSettings = ssoSettings ? {
        connectionName: ssoSettings.connection_name || '',
        displayName: ssoSettings.display_name || '',
        tenantDomain: ssoSettings.tenant_domain || '',
        clientId: ssoSettings.client_id || '',
        clientSecret: ssoSettings.client_secret || '',
        useCommonEndpoint: ssoSettings.use_common_endpoint || false,
        identityApiVersion: ssoSettings.identity_api_version || 'microsoft-identity-platform-v2.0',
      } : {
        connectionName: '',
        displayName: '',
        tenantDomain: '',
        clientId: '',
        clientSecret: '',
        useCommonEndpoint: false,
        identityApiVersion: 'microsoft-identity-platform-v2.0',
      };

      const profileSettings = organization.custom_metadata?.profile  || {};
      const logoUrl = profileSettings.logo || null;
      
      if (logoUrl) {
        setLogoPreview(logoUrl);
      }
      
      // Extract phone number from the admin's phone_number_detail
      let formattedPhone = '';
      if (adminUser?.phone_number_detail) {
        const { dial_code, national_number } = adminUser.phone_number_detail;
        if (dial_code && national_number) {
          formattedPhone = `${dial_code} ${national_number}`;
        }
      }

      methods.reset({
        organization: {
          name: organization.name,
          description: organization.description || '',
          is_active: organization.is_active,
          ssoEnabled: isSsoEnabled,
          ssoSettings: formattedSsoSettings,
          profile: {
            logo: logoUrl,
            currency: organization.profile?.currency_code || '',
          },
          infraProvider: provider,
          infraRegion: organization.infra_provider?.region || '',
          infraConfig: {
            resources: organization.infra_provider?.resources || {}
          },
          featureFlags: buildFeatureFlagsDefaults(
            organization.feature_flags,
            organization.feature_flags_schema
          )
        },
        admin: {
          first_name: adminUser?.first_name || '',
          last_name: adminUser?.last_name || '',
          phone_number: formattedPhone,
        }
      });
    }
  }, [organization, reset, methods]);

  const handleCancel = (): void => {
    navigate(organizationListPath);
  };

  const onSubmit = async (data: CombinedFormData) => {
    if (!id) return;

    // Enforce required infra-resource fields (e.g. database_name) client-side.
    // The yup resolver bypasses DynamicField's per-field rules, so validate
    // against the fetched schema here. Only fields that are (a) present in the
    // org's stored metadata and (b) still editable are enforced: vault-only
    // secrets (DB user/password) are never in the metadata, so a blank there
    // means "keep the stored value" and must not block the edit; locked fields
    // (e.g. database_name on a provisioned org) cannot be changed here anyway.
    const resourceValues = data.organization?.infraConfig?.resources || {};
    const existingResources = organization?.infra_provider?.resources || {};
    const missingLabels: string[] = [];
    let firstInvalidPath: string | null = null;
    Object.entries(resourcesConfig).forEach(([resourceType, resourceConfig]: [string, any]) => {
      const requiredFields: string[] = resourceConfig?.required || [];
      const properties = resourceConfig?.properties || {};
      const existingResourceMeta = existingResources?.[resourceType] || {};
      const isProvisioned = existingResourceMeta?.provisioned || false;
      requiredFields.forEach((fieldKey: string) => {
        if (!(fieldKey in existingResourceMeta)) return; // not pre-filled (e.g. secret)
        const fieldSchema = properties[fieldKey] || {};
        const fieldDisabled =
          fieldSchema.editable === undefined ? isProvisioned : fieldSchema.editable === false;
        if (fieldDisabled) return; // cannot be edited here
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
    // user_creation_mode) against the fetched featureFlagsSchema. Locked
    // fields (editable === false, e.g. on-prem's fixed 'direct' mode) are
    // skipped since they can't be changed here anyway.
    const featureFlagValues = data.organization?.featureFlags || {};
    const featureFlagRequired: string[] = featureFlagsSchema?.required || [];
    const featureFlagProperties = featureFlagsSchema?.properties || {};
    featureFlagRequired.forEach((fieldKey: string) => {
      const fieldSchema = featureFlagProperties[fieldKey] || {};
      if (fieldSchema.editable === false) return;
      const value = featureFlagValues?.[fieldKey];
      if (value === undefined || value === null || value === '') {
        const fieldPath = `organization.featureFlags.${fieldKey}`;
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

    if (firstInvalidPath) {
      setSnackbarMessage(`Please fill the required field(s): ${missingLabels.join(', ')}`);
      setSnackbarSeverity('error');
      setSnackbarOpen(true);
      return;
    }

    try {
      // Filter out any fields that shouldn't be sent to the API
      const filteredResources: Record<string, any> = {};
      
      Object.entries(data.organization.infraConfig.resources).forEach(([resourceType, resourceConfig]) => {
        if (resourcesConfig[resourceType] && resourcesConfig[resourceType].properties) {
          const validFields = Object.keys(resourcesConfig[resourceType].properties);
          filteredResources[resourceType] = Object.fromEntries(
            Object.entries(resourceConfig).filter(([key]) => validFields.includes(key))
          );
        }
      });

      // Create FormData for file upload
      const formDataPayload = new FormData();

      // Transform data for API
      const organizationData = {
        name: data.organization.name,
        description: data.organization.description,
        is_active: data.organization.is_active,
        sso_enabled: data.organization.ssoEnabled,
        sso_settings: data.organization.ssoEnabled && data.organization.ssoSettings
          ? {
              connection_name: data.organization.ssoSettings.connectionName || '',
              display_name: data.organization.ssoSettings.displayName || '',
              tenant_domain: data.organization.ssoSettings.tenantDomain || '',
              client_id: data.organization.ssoSettings.clientId || '',
              client_secret: data.organization.ssoSettings.clientSecret || '',
              use_common_endpoint: data.organization.ssoSettings.useCommonEndpoint || false,
              identity_api_version: data.organization.ssoSettings.identityApiVersion || 'microsoft-identity-platform-v2.0',
            }
          : {},
        profile: {
          currency_code: data.organization.profile.currency,
          // logo_url: data.organization.profile.logo instanceof File ? null : data.organization.profile.logo,
        },
        infra_provider: data.organization.infraProvider,
        infra_region: data.organization.infraRegion,
        infra_config: {
          resources: filteredResources
        },
        feature_flags: data.organization.featureFlags
      };

      // Add organization data as JSON
      formDataPayload.append('organization', JSON.stringify(organizationData));

      // Add admin data as JSON
      formDataPayload.append('admin', JSON.stringify(data.admin));

      // Add logo file if exists and is a new file (not a URL)
      if (data.organization.profile.logo instanceof File) {
        formDataPayload.append('logo', data.organization.profile.logo);
      }

      const response = await updateOrganization({ id, data: formDataPayload }).unwrap();

      // Use only the message from the API response
      let successMessage = 'Organization updated successfully';
      
      // Check if the response has a message field
      if (response && response.message) {
        successMessage = response.message;
      }

      setSnackbarMessage(successMessage);
      setSnackbarSeverity('success');
      setSnackbarOpen(true);

      // Navigate back after success
      setTimeout(() => {
        navigate(organizationListPath);
      }, 2000);
    } catch (error: unknown) {
      console.error('Failed to update organization:', error);

      // Default error message
      let errorMessage = 'Failed to update organization. Please try again.';

      // Type guard for error object
      const isErrorWithData = (
        err: unknown
      ): err is {
        status?: number;
        data?: any;
      } => {
        return typeof err === 'object' && err !== null;
      };

      // Maps backend (snake_case) "organization.*" field names to this
      // form's react-hook-form field names, for the ones this form actually
      // renders a field for. Anything else (e.g. "slug", which isn't
      // editable here) has nowhere to display inline, so it falls back to
      // the generic snackbar message below instead.
      const ORG_FIELD_TO_FORM_FIELD: Record<string, string> = {
        name: 'organization.name',
        description: 'organization.description',
        is_active: 'organization.is_active',
        sso_enabled: 'organization.ssoEnabled',
        sso_settings: 'organization.ssoSettings',
        infra_provider: 'organization.infraProvider',
        infra_region: 'organization.infraRegion',
      };

      if (isErrorWithData(error) && error.data && typeof error.data === 'object') {
        const unmatchedMessages: string[] = [];
        let matchedAnyField = false;

        // Surface organization field errors directly under their field.
        if (error.data.organization && typeof error.data.organization === 'object') {
          const { fieldErrors } = parseApiFieldErrors(error.data.organization);
          Object.entries(fieldErrors).forEach(([field, message]) => {
            const formField = ORG_FIELD_TO_FORM_FIELD[field];
            if (formField) {
              setError(formField as any, { type: 'server', message });
              matchedAnyField = true;
            } else {
              unmatchedMessages.push(`${field.charAt(0).toUpperCase() + field.slice(1).replace('_', ' ')}: ${message}`);
            }
          });
        }

        // Surface admin field errors directly under their field — the
        // backend's "admin.*" field names already match this form's
        // "admin.*" react-hook-form paths 1:1.
        if (error.data.admin && typeof error.data.admin === 'object') {
          const { fieldErrors } = parseApiFieldErrors(error.data.admin);
          Object.entries(fieldErrors).forEach(([field, message]) => {
            setError(`admin.${field}` as any, { type: 'server', message });
            matchedAnyField = true;
          });
        }

        // Check for simple message/error format
        if (error.data.message && typeof error.data.message === 'string') {
          errorMessage = error.data.message;
        } else if (error.data.error && typeof error.data.error === 'string') {
          errorMessage = error.data.error;
        } else if (unmatchedMessages.length > 0) {
          errorMessage = `Validation errors:\n${unmatchedMessages.join('\n')}`;
        } else if (matchedAnyField) {
          errorMessage = 'Please fix the highlighted errors and try again';
        }
      }

      setSnackbarMessage(errorMessage);
      setSnackbarSeverity('error');
      setSnackbarOpen(true);
    }
  };

  const handleSnackbarClose = (): void => {
    setSnackbarOpen(false);
  };

  // Render loading
  if (isFetching) {
    return (
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          height: '50vh',
        }}
      >
        <CircularProgress />
      </Box>
    );
  }

  // Render error
  if (fetchError) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error">
          Failed to load organization details. Please try again later.
        </Alert>
        <Button
          variant="outlined"
          sx={{ mt: 2 }}
          onClick={() => navigate(organizationListPath)}
        >
          Back to Organizations
        </Button>
      </Box>
    );
  }

  return (
    <div className="appWrapper">
      <Box
        className="pageHeader"
        sx={{
          display: 'flex',
          flexDirection: 'row',
          justifyContent: 'start',
          margin: '10px'
        }}
      >
        <Link
          onClick={() => navigate(-1)}
          className="back"
          style={{ display: 'flex', alignItems: 'center', marginRight: '10px' }}
          to={''}
        >
          <img src={Images.BACK} alt="Back" width="22" />
        </Link>
        <Typography variant="h6" className="" style={{fontSize: '1.5rem'}}>
          Edit Organization
        </Typography>
      </Box>

      <div className="appGridContainer">
        <div className="gridWrapper">
          <div className="formWrapper">
            <div className="formContainer">
              <FormProvider {...methods}>
                <form onSubmit={handleSubmit(onSubmit)}>
                <Box sx={{ mb: 4 }}>
                  <Typography variant="h6" sx={{ mb: 2 }}>
                    Organization Details
                  </Typography>
                  <Box
                    sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}
                  >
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
                          name="organization.description"
                          control={control}
                          render={({ field }) => (
                            <TextField
                              {...field}
                              value={field.value ?? ''}
                              label="Description"
                              fullWidth
                              multiline
                              rows={3}
                              variant="outlined"
                            />
                          )}
                        />
                      </div>

                      <div className="formField">
                        <Controller
                          name="organization.is_active"
                          control={control}
                          render={({ field }) => {
                            const cannotEnable =
                              !field.value && organization?.provisioning_status !== 'completed';
                            return (
                              <>
                                <FormControlLabel
                                  control={
                                    <Switch
                                      checked={field.value}
                                      onChange={field.onChange}
                                      disabled={cannotEnable}
                                    />
                                  }
                                  label="Active"
                                />
                                {cannotEnable && (
                                  <FormHelperText>
                                    Provisioning must be completed before this organization can be enabled.
                                  </FormHelperText>
                                )}
                              </>
                            );
                          }}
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
                  {organization?.is_active && (
                    <Alert severity="info" sx={{ mb: 2 }}>
                      Disable the organization to edit its infrastructure configuration. Changes require re-running provisioning.
                    </Alert>
                  )}
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                    <div className="fieldWrapper">
                      <div className="formField">
                        <Controller
                          name="organization.infraProvider"
                          control={control}
                          render={({ field }) => (
                            <FormControl fullWidth variant="outlined" disabled={isLoadingConfig || regions.length === 0}>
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
                                {regions.map((region: string) => (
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
                            existingResources={organization?.infra_provider?.resources}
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
                          disabled={organization?.sso_enabled}
                        />
                      }
                      label=""
                    />
                  </Box>

                  {ssoEnabled && (
                    <Box
                      sx={{
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 2,
                      }}
                    >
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
                                error={
                                  !!errors.organization?.ssoSettings
                                    ?.connectionName
                                }
                                helperText={
                                  errors.organization?.ssoSettings
                                    ?.connectionName?.message
                                }
                                variant="outlined"
                                InputProps={{
                                  endAdornment: (
                                    <Tooltip title="The name that will be used internally for this connection">
                                      <IconButton size="small">
                                        <HelpOutlineIcon fontSize="small" />
                                      </IconButton>
                                    </Tooltip>
                                  ),
                                }}
                                disabled={organization?.sso_enabled}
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
                                error={
                                  !!errors.organization?.ssoSettings
                                    ?.displayName
                                }
                                helperText={
                                  errors.organization?.ssoSettings
                                    ?.displayName?.message
                                }
                                variant="outlined"
                                InputProps={{
                                  endAdornment: (
                                    <Tooltip title="The name that will be shown to users on the login page">
                                      <IconButton size="small">
                                        <HelpOutlineIcon fontSize="small" />
                                      </IconButton>
                                    </Tooltip>
                                  ),
                                }}
                                disabled={organization?.sso_enabled}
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
                                error={
                                  !!errors.organization?.ssoSettings
                                    ?.tenantDomain
                                }
                                helperText={
                                  errors.organization?.ssoSettings
                                    ?.tenantDomain?.message
                                }
                                variant="outlined"
                                InputProps={{
                                  endAdornment: (
                                    <Tooltip title="Your Azure AD tenant domain (e.g., company.onmicrosoft.com)">
                                      <IconButton size="small">
                                        <HelpOutlineIcon fontSize="small" />
                                      </IconButton>
                                    </Tooltip>
                                  ),
                                }}
                                disabled={organization?.sso_enabled}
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
                                error={
                                  !!errors.organization?.ssoSettings?.clientId
                                }
                                helperText={
                                  errors.organization?.ssoSettings?.clientId
                                    ?.message
                                }
                                variant="outlined"
                                InputProps={{
                                  endAdornment: (
                                    <Tooltip title="The Application (client) ID from your Azure AD app registration">
                                      <IconButton size="small">
                                        <HelpOutlineIcon fontSize="small" />
                                      </IconButton>
                                    </Tooltip>
                                  ),
                                }}
                                disabled={organization?.sso_enabled}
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
                                error={
                                  !!errors.organization?.ssoSettings
                                    ?.clientSecret
                                }
                                helperText={
                                  errors.organization?.ssoSettings
                                    ?.clientSecret?.message
                                }
                                variant="outlined"
                                InputProps={{
                                  endAdornment: (
                                    <Tooltip title="The client secret from your Azure AD app registration">
                                      <IconButton size="small">
                                        <HelpOutlineIcon fontSize="small" />
                                      </IconButton>
                                    </Tooltip>
                                  ),
                                }}
                                disabled={organization?.sso_enabled}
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
                                control={
                                  <Checkbox
                                    {...field}
                                    checked={field.value}
                                    disabled={organization?.sso_enabled}
                                  />
                                }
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
                                <Select
                                  {...field}
                                  label="Identity API Version"
                                  disabled={organization?.sso_enabled}
                                >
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
                    </Box>
                  )}
                </Box>
                )}

                {/* Two-column layout for Admin User and Profile Settings */}
                <Box sx={{ display: 'flex', gap: 4, mb: 4, flexDirection: { xs: 'column', md: 'column' } }}>
                  {/* Admin User Information Section */}
                  <Box sx={{ flex: 1 }}>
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
                                {errors.organization?.profile?.currency && (
                                  <FormHelperText error>
                                    {errors.organization.profile.currency.message}
                                  </FormHelperText>
                                )}
                              </FormControl>
                            )}
                          />
                        </div>
                      </div>
                    </Box>
                  </Box>
                </Box>

                <Box
                  sx={{
                    display: 'flex',
                    justifyContent: 'flex-end',
                    mt: 2,
                    gap: 2,
                  }}
                >
                  <Button
                    variant="outlined"
                    color="primary"
                    onClick={handleCancel}
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="contained"
                    color="primary"
                    disabled={isUpdating}
                    className="button button__solid--primary"
                  >
                    {isUpdating ? (
                      <CircularProgress size={24} />
                    ) : (
                      'Update Organization'
                    )}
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

export default OrganizationEdit;
