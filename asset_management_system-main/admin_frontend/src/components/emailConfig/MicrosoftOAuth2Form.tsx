import { yupResolver } from '@hookform/resolvers/yup';
import {
  CheckCircle as CheckCircleIcon,
  ErrorOutline as ErrorOutlineIcon,
  OpenInNew as OpenInNewIcon,
  Visibility,
  VisibilityOff,
} from '@mui/icons-material';
import {
  Box,
  Button,
  Chip,
  CircularProgress,
  FormControl,
  FormHelperText,
  IconButton,
  InputAdornment,
  InputLabel,
  OutlinedInput,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import React, { useEffect, useState } from 'react';
import { Controller, useForm } from 'react-hook-form';
import * as yup from 'yup';

import type { MicrosoftOAuth2Config } from '../../store/api/emailConfigApi';

const MASKED = '***';

type FormValues = {
  client_id: string;
  client_secret: string;
  tenant_id: string;
  from_email: string;
  from_name: string;
  redirect_uri: string;
};

const buildSchema = (requiresOAuthDance: boolean) =>
  yup.object({
    client_id: yup.string().required('Client ID is required'),
    client_secret: yup.string().required('Client Secret is required'),
    tenant_id: yup.string().required('Tenant ID is required'),
    from_email: yup.string().email('Must be a valid email').required('From email is required'),
    from_name: yup.string(),
    redirect_uri: requiresOAuthDance
      ? yup
          .string()
          .test('is-url', 'Must be a valid URL', (value) => {
            if (!value) return false;
            try {
              new URL(value);
              return true;
            } catch {
              return false;
            }
          })
          .required('Redirect URI is required')
      : yup.string(),
  });

const SecretField: React.FC<{
  label: string;
  value: string;
  onChange: (v: string) => void;
  error?: string;
}> = ({ label, value, onChange, error }) => {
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
      {error && <FormHelperText>{error}</FormHelperText>}
    </FormControl>
  );
};

interface Props {
  providerLabel: string;
  requiresOAuthDance: boolean;
  connectionStatus?: 'connected' | 'disconnected' | 'loading';
  onConnectClick?: () => void;
  initialData?: Partial<MicrosoftOAuth2Config>;
  onSave: (data: Partial<MicrosoftOAuth2Config>) => Promise<void>;
  isSaving: boolean;
  isConnecting?: boolean;
  /** Field-level errors from a failed API save, keyed by backend field name */
  fieldErrors?: Record<string, string>;
}

const MicrosoftOAuth2Form: React.FC<Props> = ({
  providerLabel,
  requiresOAuthDance,
  connectionStatus,
  onConnectClick,
  initialData,
  onSave,
  isSaving,
  isConnecting = false,
  fieldErrors,
}) => {
  const {
    control,
    handleSubmit,
    reset,
    setError,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: yupResolver(buildSchema(requiresOAuthDance)) as any,
    defaultValues: {
      client_id: '',
      client_secret: '',
      tenant_id: '',
      from_email: '',
      from_name: '',
      redirect_uri: '',
    },
  });

  useEffect(() => {
    if (!fieldErrors) return;
    (Object.keys(fieldErrors) as (keyof FormValues)[]).forEach((field) => {
      if (fieldErrors[field]) {
        setError(field, { type: 'server', message: fieldErrors[field] });
      }
    });
  }, [fieldErrors, setError]);

  useEffect(() => {
    if (initialData) {
      reset({
        client_id: initialData.client_id ?? '',
        client_secret: initialData.client_secret ?? MASKED,
        tenant_id: initialData.tenant_id ?? '',
        from_email: initialData.from_email ?? '',
        from_name: initialData.from_name ?? '',
        redirect_uri: initialData.redirect_uri ?? '',
      });
    }
  }, [initialData, reset]);

  const submit = handleSubmit(async (values) => {
    const payload: Partial<MicrosoftOAuth2Config> = { ...values };
    if (payload.client_secret === MASKED) delete payload.client_secret;
    if (!requiresOAuthDance) delete payload.redirect_uri;
    await onSave(payload);
  });

  const connectionChip = () => {
    if (connectionStatus === 'loading') {
      return <Chip icon={<CircularProgress size={12} />} label="Checking..." size="small" />;
    }
    if (connectionStatus === 'connected') {
      return (
        <Chip
          icon={<CheckCircleIcon fontSize="small" />}
          label="Connected"
          color="success"
          size="small"
          variant="outlined"
        />
      );
    }
    return (
      <Chip
        icon={<ErrorOutlineIcon fontSize="small" />}
        label="Not Connected"
        color="warning"
        size="small"
        variant="outlined"
      />
    );
  };

  return (
    <Box component="form" onSubmit={submit}>
      <Stack spacing={2.5}>
        {requiresOAuthDance && (
          <Box>
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              After saving your Azure app credentials below, click "Connect with Microsoft" to
              complete the OAuth2 authorization and grant the app access to send mail on behalf of
              the configured mailbox.
            </Typography>
          </Box>
        )}

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <Controller
            name="client_id"
            control={control}
            render={({ field }) => (
              <TextField
                {...field}
                label="Application (Client) ID"
                fullWidth
                error={!!errors.client_id}
                helperText={errors.client_id?.message}
                placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
              />
            )}
          />
          <Controller
            name="tenant_id"
            control={control}
            render={({ field }) => (
              <TextField
                {...field}
                label="Directory (Tenant) ID"
                fullWidth
                error={!!errors.tenant_id}
                helperText={errors.tenant_id?.message}
                placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
              />
            )}
          />
        </Stack>

        <Controller
          name="client_secret"
          control={control}
          render={({ field }) => (
            <SecretField
              label="Client Secret"
              value={field.value}
              onChange={field.onChange}
              error={errors.client_secret?.message}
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

        {requiresOAuthDance && (
          <Controller
            name="redirect_uri"
            control={control}
            render={({ field }) => (
              <TextField
                {...field}
                label="Redirect URI"
                fullWidth
                error={!!errors.redirect_uri}
                helperText={
                  errors.redirect_uri?.message ||
                  'Register this exact URI in your Azure app registration as an allowed redirect URI.'
                }
                placeholder="https://your-domain.com/api/v1/email-config/smtp-oauth2-microsoft/callback/"
              />
            )}
          />
        )}

        <Stack direction="row" alignItems="center" spacing={2} flexWrap="wrap">
          <Button
            type="submit"
            variant="contained"
            disabled={isSaving}
            startIcon={isSaving ? <CircularProgress size={16} color="inherit" /> : undefined}
          >
            {isSaving ? 'Saving...' : 'Save Configuration'}
          </Button>

          {requiresOAuthDance && (
            <>
              <Button
                variant="outlined"
                onClick={onConnectClick}
                disabled={isConnecting}
                startIcon={
                  isConnecting ? (
                    <CircularProgress size={16} color="inherit" />
                  ) : (
                    <OpenInNewIcon fontSize="small" />
                  )
                }
              >
                {isConnecting ? 'Opening...' : 'Connect with Microsoft'}
              </Button>
              {connectionStatus && connectionChip()}
            </>
          )}
        </Stack>
      </Stack>
    </Box>
  );
};

export default MicrosoftOAuth2Form;
