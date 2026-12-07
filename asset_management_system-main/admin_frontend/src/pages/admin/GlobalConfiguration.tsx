import { yupResolver } from '@hookform/resolvers/yup';
import {
  CloudQueueOutlined as StorageIcon,
  EmailOutlined as EmailIcon,
  ExpandMore as ExpandMoreIcon,
  SendOutlined as SendIcon,
  DnsOutlined as EnvironmentIcon,
  Visibility,
  VisibilityOff,
} from '@mui/icons-material';
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Alert,
  Box,
  Button,
  CircularProgress,
  Divider,
  FormControl,
  FormControlLabel,
  FormHelperText,
  IconButton,
  InputAdornment,
  InputLabel,
  OutlinedInput,
  Radio,
  RadioGroup,
  Snackbar,
  Stack,
  Switch,
  TextField,
  Typography,
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import { useSearchParams } from 'react-router-dom';
import * as yup from 'yup';

import MicrosoftOAuth2Form from '../../components/emailConfig/MicrosoftOAuth2Form';
import { IS_ONPREM } from '../../config/infra';
import CorsOriginsForm from '../../components/storageConfig/CorsOriginsForm';
import EnvironmentStatus from '../../components/environmentConfig/EnvironmentStatus';
import {
  EmailProvider,
  useGetEmailProviderQuery,
  useGetMailchimpConfigQuery,
  useGetMicrosoftGraphConfigQuery,
  useGetSendgridConfigQuery,
  useGetSmtpConfigQuery,
  useGetSmtpOAuth2MicrosoftConfigQuery,
  useGetSmtpOAuth2MicrosoftStatusQuery,
  useLazyGetSmtpOAuth2MicrosoftAuthUrlQuery,
  useSetEmailProviderMutation,
  useTestEmailConfigMutation,
  useUpdateMailchimpConfigMutation,
  useUpdateMicrosoftGraphConfigMutation,
  useUpdateSendgridConfigMutation,
  useUpdateSmtpConfigMutation,
  useUpdateSmtpOAuth2MicrosoftConfigMutation,
} from '../../store/api/emailConfigApi';
import { parseApiError } from '../../utils/apiFieldErrors';

const MASKED = '***';

// A whitespace-only value counts as empty.
const hasText = (value?: string | null) => !!value && value.trim().length > 0;
// The password is sent exactly as typed (spaces can be part of a password),
// except that a whitespace-only password is sent as empty.
const blankIfWhitespace = (value: unknown) => (typeof value === 'string' && !value.trim() ? '' : value);

// --- Yup schemas ---
const smtpSchema = yup.object({
  host: yup.string().trim().required('Host is required'),
  port: yup
    .number()
    .typeError('Port must be a number')
    .min(1, 'Port must be between 1 and 65535')
    .max(65535, 'Port must be between 1 and 65535')
    .required('Port is required'),
  // On-prem customers may use an SMTP server that needs no login, so the
  // credentials are optional there — but must be given together.
  username: IS_ONPREM
    ? yup
        .string()
        .trim()
        .test('username-paired', 'Enter a username, or clear the password as well', function (value) {
          return hasText(value) || !hasText(this.parent.password);
        })
    : yup.string().trim().required('Username is required'),
  password: IS_ONPREM
    ? yup
        .string()
        .transform(blankIfWhitespace)
        .test('password-paired', 'Enter a password, or clear the username as well', function (value) {
          return hasText(value) || !hasText(this.parent.username);
        })
    : yup.string().transform(blankIfWhitespace).required('Password is required'),
  from_email: yup.string().trim().email('Must be a valid email').required('From email is required'),
  use_tls: yup.boolean(),
  from_name: yup.string().trim(),
});

const apiKeySchema = yup.object({
  api_key: yup.string().required('API key is required'),
  from_email: yup.string().email('Must be a valid email').required('From email is required'),
  from_name: yup.string(),
});

type SmtpFormValues = {
  host: string;
  port: number | '';
  username: string;
  password: string;
  from_email: string;
  use_tls: boolean;
  from_name: string;
};

type ApiKeyFormValues = {
  api_key: string;
  from_email: string;
  from_name: string;
};

// --- Password field component ---
const PasswordField: React.FC<{
  label: string;
  value: string;
  onChange: (v: string) => void;
  error?: string;
  helperText?: string;
}> = ({ label, value, onChange, error, helperText }) => {
  const [show, setShow] = useState(false);
  return (
    <FormControl fullWidth error={!!error}>
      <InputLabel>{label}</InputLabel>
      <OutlinedInput
        type={show ? 'text' : 'password'}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        label={label}
        endAdornment={
          <InputAdornment position="end">
            <IconButton onClick={() => setShow((s) => !s)} edge="end" size="small">
              {show ? <VisibilityOff fontSize="small" /> : <Visibility fontSize="small" />}
            </IconButton>
          </InputAdornment>
        }
      />
      {(error || helperText) && (
        <FormHelperText>{error || helperText}</FormHelperText>
      )}
    </FormControl>
  );
};

// --- SMTP form ---
const SmtpForm: React.FC<{
  initialData?: Partial<SmtpFormValues>;
  onSave: (data: Partial<SmtpFormValues>) => Promise<void>;
  isSaving: boolean;
}> = ({ initialData, onSave, isSaving }) => {
  const {
    control,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<SmtpFormValues>({
    resolver: yupResolver(smtpSchema) as any,
    defaultValues: {
      host: '',
      port: '',
      username: '',
      password: '',
      from_email: '',
      use_tls: true,
      from_name: '',
    },
  });

  useEffect(() => {
    if (initialData) {
      reset({
        host: initialData.host ?? '',
        port: initialData.port ?? '',
        username: initialData.username ?? '',
        password: initialData.password ?? MASKED,
        from_email: initialData.from_email ?? '',
        use_tls: initialData.use_tls ?? true,
        from_name: initialData.from_name ?? '',
      });
    }
  }, [initialData, reset]);

  const submit = handleSubmit(async (values) => {
    const payload: Partial<SmtpFormValues> = { ...values };
    if (payload.password === MASKED) delete payload.password;
    await onSave(payload);
  });

  return (
    <Box component="form" onSubmit={submit}>
      <Stack spacing={2.5}>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <Controller
            name="host"
            control={control}
            render={({ field }) => (
              <TextField
                {...field}
                label="SMTP Host"
                fullWidth
                error={!!errors.host}
                helperText={errors.host?.message}
                placeholder="smtp.gmail.com"
              />
            )}
          />
          <Controller
            name="port"
            control={control}
            render={({ field }) => (
              <TextField
                {...field}
                label="Port"
                type="number"
                fullWidth
                sx={{ maxWidth: { sm: 140 } }}
                error={!!errors.port}
                helperText={errors.port?.message}
                placeholder="587"
              />
            )}
          />
        </Stack>
        <Box>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <Controller
              name="username"
              control={control}
              rules={IS_ONPREM ? { deps: ['password'] } : undefined}
              render={({ field }) => (
                <TextField
                  {...field}
                  label={IS_ONPREM ? 'Username (optional)' : 'Username'}
                  fullWidth
                  error={!!errors.username}
                  helperText={errors.username?.message}
                />
              )}
            />
            <Controller
              name="password"
              control={control}
              rules={IS_ONPREM ? { deps: ['username'] } : undefined}
              render={({ field }) => (
                <PasswordField
                  label={IS_ONPREM ? 'Password (optional)' : 'Password'}
                  value={field.value as string}
                  onChange={field.onChange}
                  error={errors.password?.message}
                />
              )}
            />
          </Stack>
          {IS_ONPREM && (
            <FormHelperText sx={{ mx: 1.75 }}>
              Leave Username and Password blank if your SMTP server does not require login.
            </FormHelperText>
          )}
        </Box>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <Controller
            name="from_email"
            control={control}
            render={({ field }) => (
              <TextField
                {...field}
                label="From Email"
                fullWidth
                error={!!errors.from_email}
                helperText={errors.from_email?.message}
                placeholder="noreply@example.com"
              />
            )}
          />
          <Controller
            name="from_name"
            control={control}
            render={({ field }) => (
              <TextField
                {...field}
                label="From Name (optional)"
                fullWidth
                error={!!errors.from_name}
                helperText={errors.from_name?.message}
                placeholder="My App"
              />
            )}
          />
        </Stack>
        <Controller
          name="use_tls"
          control={control}
          render={({ field }) => (
            <FormControlLabel
              control={
                <Switch
                  checked={field.value}
                  onChange={(e) => field.onChange(e.target.checked)}
                />
              }
              label="Use TLS"
            />
          )}
        />
        <Box>
          <Button
            type="submit"
            disabled={isSaving}
            startIcon={isSaving ? <CircularProgress size={16} color="inherit" /> : undefined}
            color="primary"
            sx={{backgroundColor:"primary.main", '&:hover': {backgroundColor:"primary.dark"}  }}
          >
             <Typography sx={{ color: 'primary.contrastText' }}>{isSaving ? 'Saving...' : 'Save Configuration'}</Typography>
          
          </Button>
        </Box>
      </Stack>
    </Box>
  );
};

// --- API Key form (SendGrid / Mailchimp) ---
const ApiKeyForm: React.FC<{
  providerLabel: string;
  initialData?: Partial<ApiKeyFormValues>;
  onSave: (data: Partial<ApiKeyFormValues>) => Promise<void>;
  isSaving: boolean;
}> = ({ providerLabel, initialData, onSave, isSaving }) => {
  const {
    control,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ApiKeyFormValues>({
    resolver: yupResolver(apiKeySchema) as any,
    defaultValues: { api_key: '', from_email: '', from_name: '' },
  });

  useEffect(() => {
    if (initialData) {
      reset({
        api_key: initialData.api_key ?? MASKED,
        from_email: initialData.from_email ?? '',
        from_name: initialData.from_name ?? '',
      });
    }
  }, [initialData, reset]);

  const submit = handleSubmit(async (values) => {
    const payload: Partial<ApiKeyFormValues> = { ...values };
    if (payload.api_key === MASKED) delete payload.api_key;
    await onSave(payload);
  });

  return (
    <Box component="form" onSubmit={submit}>
      <Stack spacing={2.5}>
        <Controller
          name="api_key"
          control={control}
          render={({ field }) => (
            <PasswordField
              label={`${providerLabel} API Key`}
              value={field.value}
              onChange={field.onChange}
              error={errors.api_key?.message}
            />
          )}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <Controller
            name="from_email"
            control={control}
            render={({ field }) => (
              <TextField
                {...field}
                label="From Email"
                fullWidth
                error={!!errors.from_email}
                helperText={errors.from_email?.message}
                placeholder="noreply@example.com"
              />
            )}
          />
          <Controller
            name="from_name"
            control={control}
            render={({ field }) => (
              <TextField
                {...field}
                label="From Name (optional)"
                fullWidth
                error={!!errors.from_name}
                helperText={errors.from_name?.message}
                placeholder="My App"
              />
            )}
          />
        </Stack>
        <Box>
          <Button
            type="submit"
            disabled={isSaving}
            startIcon={isSaving ? <CircularProgress size={16} color="inherit" /> : undefined}
            sx={{backgroundColor:"primary.main", '&:hover': {backgroundColor:"primary.dark"}  }}
          >
            <Typography sx={{ color: 'primary.contrastText' }}>{isSaving ? 'Saving...' : 'Save Configuration'}</Typography>
          </Button>
        </Box>
      </Stack>
    </Box>
  );
};

// --- Email Sender Configuration Section ---
const EmailSenderConfig: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();

  const { data: providerData, isLoading: providerLoading } = useGetEmailProviderQuery();
  const { data: smtpData, isLoading: smtpLoading } = useGetSmtpConfigQuery();
  const { data: mailchimpData, isLoading: mailchimpLoading } = useGetMailchimpConfigQuery();
  const { data: sendgridData, isLoading: sendgridLoading } = useGetSendgridConfigQuery();
  const { data: smtpOAuth2Data, isLoading: smtpOAuth2Loading } = useGetSmtpOAuth2MicrosoftConfigQuery();
  const { data: smtpOAuth2Status, isLoading: smtpOAuth2StatusLoading, refetch: refetchOAuth2Status } =
    useGetSmtpOAuth2MicrosoftStatusQuery();
  const { data: graphData, isLoading: graphLoading } = useGetMicrosoftGraphConfigQuery();

  const [setProvider, { isLoading: providerSaving }] = useSetEmailProviderMutation();
  const [updateSmtp, { isLoading: smtpSaving }] = useUpdateSmtpConfigMutation();
  const [updateMailchimp, { isLoading: mailchimpSaving }] = useUpdateMailchimpConfigMutation();
  const [updateSendgrid, { isLoading: sendgridSaving }] = useUpdateSendgridConfigMutation();
  const [updateSmtpOAuth2, { isLoading: smtpOAuth2Saving }] = useUpdateSmtpOAuth2MicrosoftConfigMutation();
  const [updateGraph, { isLoading: graphSaving }] = useUpdateMicrosoftGraphConfigMutation();
  const [testEmail, { isLoading: testLoading }] = useTestEmailConfigMutation();
  const [fetchAuthUrl, { isFetching: authUrlFetching }] = useLazyGetSmtpOAuth2MicrosoftAuthUrlQuery();

  const [selectedProvider, setSelectedProvider] = useState<EmailProvider>('SMTP');
  const [testAddress, setTestAddress] = useState('');
  const [snackbar, setSnackbar] = useState<{ open: boolean; message: string; severity: 'success' | 'error' }>({
    open: false,
    message: '',
    severity: 'success',
  });
  const [oauth2FieldErrors, setOauth2FieldErrors] = useState<Record<string, string>>({});
  const [graphFieldErrors, setGraphFieldErrors] = useState<Record<string, string>>({});

  // Handle OAuth2 callback redirect params on page load
  useEffect(() => {
    const oauth2Status = searchParams.get('oauth2_status');
    const provider = searchParams.get('provider');
    const message = searchParams.get('message');
    if (oauth2Status) {
      if (oauth2Status === 'success') {
        showSnackbar(
          `Microsoft OAuth2 connected successfully${provider ? ` for ${provider}` : ''}.`,
          'success',
        );
        refetchOAuth2Status();
      } else {
        showSnackbar(
          `Microsoft OAuth2 connection failed: ${message || 'Unknown error'}.`,
          'error',
        );
      }
      // Clean up URL params
      setSearchParams((prev) => {
        prev.delete('oauth2_status');
        prev.delete('provider');
        prev.delete('message');
        return prev;
      });
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (providerData?.active_provider) {
      setSelectedProvider(providerData.active_provider);
    }
  }, [providerData]);

  const showSnackbar = (message: string, severity: 'success' | 'error') => {
    setSnackbar({ open: true, message, severity });
  };

  const handleProviderChange = (provider: EmailProvider) => {
    setSelectedProvider(provider);
  };

  const handleSmtpSave = async (data: any) => {
    try {
      await setProvider({ provider: 'SMTP' }).unwrap();
      await updateSmtp(data).unwrap();
      showSnackbar('SMTP configuration saved.', 'success');
    } catch (err: any) {
      showSnackbar(err?.data?.error || 'Failed to save SMTP configuration.', 'error');
    }
  };

  const handleSendgridSave = async (data: any) => {
    try {
      await setProvider({ provider: 'SENDGRID' }).unwrap();
      await updateSendgrid(data).unwrap();
      showSnackbar('SendGrid configuration saved.', 'success');
    } catch (err: any) {
      showSnackbar(err?.data?.error || 'Failed to save SendGrid configuration.', 'error');
    }
  };

  const handleMailchimpSave = async (data: any) => {
    try {
      await setProvider({ provider: 'MAILCHIMP' }).unwrap();
      await updateMailchimp(data).unwrap();
      showSnackbar('Mailchimp configuration saved.', 'success');
    } catch (err: any) {
      showSnackbar(err?.data?.error || 'Failed to save Mailchimp configuration.', 'error');
    }
  };

  const handleSmtpOAuth2Save = async (data: any) => {
    try {
      setOauth2FieldErrors({});
      await setProvider({ provider: 'SMTP_OAUTH2_MICROSOFT' }).unwrap();
      await updateSmtpOAuth2(data).unwrap();
      showSnackbar('SMTP OAuth2 (Microsoft) configuration saved.', 'success');
    } catch (err: unknown) {
      const { fieldErrors, message } = parseApiError(err);
      if (Object.keys(fieldErrors).length > 0) {
        setOauth2FieldErrors(fieldErrors);
      } else {
        showSnackbar(message || 'Failed to save SMTP OAuth2 configuration.', 'error');
      }
    }
  };

  const handleMicrosoftGraphSave = async (data: any) => {
    try {
      setGraphFieldErrors({});
      await setProvider({ provider: 'MICROSOFT_GRAPH' }).unwrap();
      await updateGraph(data).unwrap();
      showSnackbar('Microsoft Graph API configuration saved.', 'success');
    } catch (err: unknown) {
      const { fieldErrors, message } = parseApiError(err);
      if (Object.keys(fieldErrors).length > 0) {
        setGraphFieldErrors(fieldErrors);
      } else {
        showSnackbar(message || 'Failed to save Microsoft Graph configuration.', 'error');
      }
    }
  };

  const handleMicrosoftConnect = async () => {
    try {
      const result = await fetchAuthUrl().unwrap();
      window.open(result.auth_url, '_blank', 'noopener,noreferrer');
    } catch (err: any) {
      showSnackbar(err?.data?.error || 'Failed to get Microsoft authorization URL.', 'error');
    }
  };

  const handleTestEmail = async () => {
    if (!testAddress) {
      showSnackbar('Enter a recipient email address.', 'error');
      return;
    }
    try {
      if (providerData?.active_provider !== selectedProvider) {
        await setProvider({ provider: selectedProvider }).unwrap();
      }
      const res = await testEmail({ to: testAddress }).unwrap();
      showSnackbar(res.detail, 'success');
    } catch (err: any) {
      showSnackbar(err?.data?.error || 'Test email failed.', 'error');
    }
  };

  const configLoading =
    smtpLoading || mailchimpLoading || sendgridLoading || smtpOAuth2Loading || graphLoading;

  const oauth2ConnectionStatus = smtpOAuth2StatusLoading
    ? 'loading'
    : smtpOAuth2Status?.connected
    ? 'connected'
    : 'disconnected';

  return (
    <Box>
      {providerLoading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
          <CircularProgress size={24} />
        </Box>
      ) : (
        <Stack spacing={3}>
          {/* Provider selection */}
          <Box>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Select Email Provider
            </Typography>
            <RadioGroup
              row
              value={selectedProvider}
              onChange={(e) => handleProviderChange(e.target.value as EmailProvider)}
            >
              <FormControlLabel
                value="SMTP"
                control={<Radio disabled={providerSaving} />}
                label="SMTP"
              />
              <FormControlLabel
                value="SENDGRID"
                control={<Radio disabled={providerSaving} />}
                label="SendGrid"
              />
              <FormControlLabel
                value="MAILCHIMP"
                control={<Radio disabled={providerSaving} />}
                label="Mailchimp (Mandrill)"
              />
              <FormControlLabel
                value="SMTP_OAUTH2_MICROSOFT"
                control={<Radio disabled={providerSaving} />}
                label="SMTP with OAuth2 (Microsoft)"
              />
              <FormControlLabel
                value="MICROSOFT_GRAPH"
                control={<Radio disabled={providerSaving} />}
                label="Microsoft Graph API"
              />
            </RadioGroup>
            {providerSaving && (
              <Typography variant="caption" color="text.secondary">
                Switching provider...
              </Typography>
            )}
          </Box>

          <Divider />

          {/* Provider-specific config form */}
          {configLoading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', py: 3 }}>
              <CircularProgress size={20} />
            </Box>
          ) : (
            <>
              {selectedProvider === 'SMTP' && (
                <SmtpForm
                  initialData={smtpData as any}
                  onSave={handleSmtpSave}
                  isSaving={smtpSaving}
                />
              )}
              {selectedProvider === 'SENDGRID' && (
                <ApiKeyForm
                  providerLabel="SendGrid"
                  initialData={sendgridData as any}
                  onSave={handleSendgridSave}
                  isSaving={sendgridSaving}
                />
              )}
              {selectedProvider === 'MAILCHIMP' && (
                <ApiKeyForm
                  providerLabel="Mailchimp"
                  initialData={mailchimpData as any}
                  onSave={handleMailchimpSave}
                  isSaving={mailchimpSaving}
                />
              )}
              {selectedProvider === 'SMTP_OAUTH2_MICROSOFT' && (
                <MicrosoftOAuth2Form
                  providerLabel="SMTP OAuth2 (Microsoft)"
                  requiresOAuthDance
                  connectionStatus={oauth2ConnectionStatus as any}
                  onConnectClick={handleMicrosoftConnect}
                  isConnecting={authUrlFetching}
                  initialData={smtpOAuth2Data as any}
                  onSave={handleSmtpOAuth2Save}
                  isSaving={smtpOAuth2Saving}
                  fieldErrors={oauth2FieldErrors}
                />
              )}
              {selectedProvider === 'MICROSOFT_GRAPH' && (
                <MicrosoftOAuth2Form
                  providerLabel="Microsoft Graph API"
                  requiresOAuthDance={false}
                  initialData={graphData as any}
                  onSave={handleMicrosoftGraphSave}
                  isSaving={graphSaving}
                  fieldErrors={graphFieldErrors}
                />
              )}
            </>
          )}

          <Divider />

          {/* Test email */}
          <Box>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Send Test Email
            </Typography>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} alignItems="flex-start">
              <TextField
                label="Recipient Email"
                type="email"
                value={testAddress}
                onChange={(e) => setTestAddress(e.target.value)}
                placeholder="test@example.com"
                size="small"
                sx={{ minWidth: 280 }}
              />
              <Button
                variant="outlined"
                onClick={handleTestEmail}
                disabled={testLoading}
                startIcon={
                  testLoading ? (
                    <CircularProgress size={16} color="inherit" />
                  ) : (
                    <SendIcon fontSize="small" />
                  )
                }
              >
                {testLoading ? 'Sending...' : 'Send Test'}
              </Button>
            </Stack>
          </Box>
        </Stack>
      )}

      <Snackbar
        open={snackbar.open}
        autoHideDuration={5000}
        onClose={() => setSnackbar((s) => ({ ...s, open: false }))}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert
          severity={snackbar.severity}
          onClose={() => setSnackbar((s) => ({ ...s, open: false }))}
          variant="filled"
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

// --- Main Page ---
const GlobalConfiguration: React.FC = () => {
  const [expanded, setExpanded] = useState<string | false>('email');

  const handleAccordionChange =
    (panel: string) => (_: React.SyntheticEvent, isExpanded: boolean) => {
      setExpanded(isExpanded ? panel : false);
    };

  return (
    <Box sx={{ p: { xs: 2, md: 3 }, maxWidth: 900 }}>
      <Typography variant="h5" fontWeight={600} gutterBottom>
        Global Configuration
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Manage system-wide settings for the admin portal.
      </Typography>

      <Accordion
        expanded={expanded === 'email'}
        onChange={handleAccordionChange('email')}
        elevation={1}
        sx={{ borderRadius: 1, '&:before': { display: 'none' } }}
      >
        <AccordionSummary
          expandIcon={<ExpandMoreIcon />}
          sx={{ px: 3, py: 1.5 }}
        >
          <Stack direction="row" alignItems="center" spacing={1.5}>
            <EmailIcon color="primary" fontSize="small" />
            <Typography variant="subtitle1" fontWeight={500}>
              Email Sender Configuration
            </Typography>
          </Stack>
        </AccordionSummary>
        <AccordionDetails sx={{ px: 3, pb: 3 }}>
          <EmailSenderConfig />
        </AccordionDetails>
      </Accordion>

      <Accordion
        expanded={expanded === 'storage'}
        onChange={handleAccordionChange('storage')}
        elevation={1}
        sx={{ mt: 2, borderRadius: 1, '&:before': { display: 'none' } }}
      >
        <AccordionSummary
          expandIcon={<ExpandMoreIcon />}
          sx={{ px: 3, py: 1.5 }}
        >
          <Stack direction="row" alignItems="center" spacing={1.5}>
            <StorageIcon color="primary" fontSize="small" />
            <Typography variant="subtitle1" fontWeight={500}>
              Storage Configuration
            </Typography>
          </Stack>
        </AccordionSummary>
        <AccordionDetails sx={{ px: 3, pb: 3 }}>
          <CorsOriginsForm />
        </AccordionDetails>
      </Accordion>

      <Accordion
        expanded={expanded === 'environment'}
        onChange={handleAccordionChange('environment')}
        elevation={1}
        sx={{ mt: 2, borderRadius: 1, '&:before': { display: 'none' } }}
      >
        <AccordionSummary
          expandIcon={<ExpandMoreIcon />}
          sx={{ px: 3, py: 1.5 }}
        >
          <Stack direction="row" alignItems="center" spacing={1.5}>
            <EnvironmentIcon color="primary" fontSize="small" />
            <Typography variant="subtitle1" fontWeight={500}>
              Environment
            </Typography>
          </Stack>
        </AccordionSummary>
        <AccordionDetails sx={{ px: 3, pb: 3 }}>
          <EnvironmentStatus />
        </AccordionDetails>
      </Accordion>
    </Box>
  );
};

export default GlobalConfiguration;
