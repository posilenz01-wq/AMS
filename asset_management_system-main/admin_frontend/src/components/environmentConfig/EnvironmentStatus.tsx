import React from 'react';
import {
  Alert,
  Box,
  Chip,
  CircularProgress,
  Divider,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Stack,
  Typography,
} from '@mui/material';
import {
  CheckCircleOutline,
  HelpOutline,
  HighlightOff,
  RadioButtonUnchecked,
  WarningAmber,
} from '@mui/icons-material';

import {
  EnvVarStatus,
  KeyVaultStatus,
  useGetEnvironmentCheckQuery,
  useGetInfraStatusQuery,
} from '../../store/api/environmentConfigApi';

const StatusIcon: React.FC<{ v: EnvVarStatus }> = ({ v }) => {
  if (v.state === 'set') return <CheckCircleOutline color="success" fontSize="small" />;
  // Defined but empty — flag distinctly from a genuinely missing value.
  if (v.state === 'set_empty') return <WarningAmber color="warning" fontSize="small" />;
  // Not defined: red when required, muted when optional.
  return v.required ? (
    <HighlightOff color="error" fontSize="small" />
  ) : (
    <RadioButtonUnchecked color="disabled" fontSize="small" />
  );
};

const envVarSecondary = (v: EnvVarStatus): string => {
  const prefix = v.required ? 'Required' : 'Optional';
  switch (v.state) {
    case 'set':
      return `${prefix} · set`;
    case 'set_empty':
      return `${prefix} · set as empty`;
    default:
      return `${prefix} · not defined`;
  }
};

// ---- Key Vault status helpers -------------------------------------------

const AVAILABILITY_LABEL: Record<KeyVaultStatus['availability'], string> = {
  available: 'Available',
  unavailable: 'Not available',
  not_configured: 'Not configured',
  not_applicable: 'Not applicable',
};

const SEAL_LABEL: Record<KeyVaultStatus['seal_state'], string> = {
  sealed: 'Sealed',
  unsealed: 'Unsealed',
  unknown: 'Unknown',
  not_applicable: 'Not applicable',
};

const kvAvailabilityIcon = (kv: KeyVaultStatus) => {
  switch (kv.availability) {
    case 'available':
      return <CheckCircleOutline color="success" fontSize="small" />;
    case 'unavailable':
      return <HighlightOff color="error" fontSize="small" />;
    case 'not_configured':
      return <WarningAmber color="warning" fontSize="small" />;
    default:
      return <RadioButtonUnchecked color="disabled" fontSize="small" />;
  }
};

const kvSealIcon = (kv: KeyVaultStatus) => {
  switch (kv.seal_state) {
    case 'unsealed':
      return <CheckCircleOutline color="success" fontSize="small" />;
    case 'sealed':
      return <WarningAmber color="error" fontSize="small" />;
    case 'unknown':
      return <HelpOutline color="disabled" fontSize="small" />;
    default:
      return <RadioButtonUnchecked color="disabled" fontSize="small" />;
  }
};

/**
 * Live "Infra Status" sub-section. Auto-runs a network probe on mount.
 * Sealed state is HashiCorp-only; cloud deployments report "Not applicable".
 */
const InfraStatusBlock: React.FC = () => {
  const { data, isLoading, isError } = useGetInfraStatusQuery();

  return (
    <Box sx={{ mb: 2.5 }}>
      <Typography variant="subtitle2" sx={{ mb: 0.5 }}>
        Infra Status
      </Typography>
      <Divider sx={{ mb: 1 }} />
      {isLoading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 1.5 }}>
          <CircularProgress size={20} />
        </Box>
      ) : isError || !data ? (
        <Alert severity="error">Failed to load infra status.</Alert>
      ) : (
        <List dense disablePadding>
          <ListItem disableGutters sx={{ py: 0.25 }}>
            <ListItemIcon sx={{ minWidth: 32 }}>
              {kvAvailabilityIcon(data.keyvault)}
            </ListItemIcon>
            <ListItemText
              primary={
                <Typography component="span" sx={{ fontSize: '0.9rem' }}>
                  Key Vault · Availability
                </Typography>
              }
              secondary={
                data.keyvault.detail &&
                (data.keyvault.availability === 'unavailable' ||
                  data.keyvault.availability === 'not_configured')
                  ? `${AVAILABILITY_LABEL[data.keyvault.availability]} — ${data.keyvault.detail}`
                  : AVAILABILITY_LABEL[data.keyvault.availability]
              }
            />
          </ListItem>
          <ListItem disableGutters sx={{ py: 0.25 }}>
            <ListItemIcon sx={{ minWidth: 32 }}>
              {kvSealIcon(data.keyvault)}
            </ListItemIcon>
            <ListItemText
              primary={
                <Typography component="span" sx={{ fontSize: '0.9rem' }}>
                  Key Vault · Seal state
                </Typography>
              }
              secondary={SEAL_LABEL[data.keyvault.seal_state]}
            />
          </ListItem>
        </List>
      )}
    </Box>
  );
};

/**
 * Read-only view of the environment variables expected for the current
 * deployment (cloud vs on-prem) and whether each is set. Booleans/tri-state
 * only — the backend never returns secret values.
 */
const EnvironmentStatus: React.FC = () => {
  const { data: check, isLoading, isError } = useGetEnvironmentCheckQuery();

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 3 }}>
        <CircularProgress size={24} />
      </Box>
    );
  }

  if (isError || !check) {
    return <Alert severity="error">Failed to load environment status.</Alert>;
  }

  return (
    <Box>
      <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" sx={{ mb: 2 }}>
        <Typography variant="body2" color="text.secondary">
          Deployment mode:
        </Typography>
        <Chip
          size="small"
          label={check.infra_provider}
          color={check.is_onprem ? 'secondary' : 'primary'}
        />
        <Chip
          size="small"
          variant="outlined"
          color={check.all_ok ? 'success' : 'error'}
          label={check.all_ok ? 'All required variables set' : 'Missing required variables'}
        />
      </Stack>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Environment variables expected for this deployment and whether each is set.
        Secret values are never displayed.
      </Typography>

      {check.groups.map((group) => (
        <Box key={group.name} sx={{ mb: 2.5 }}>
          <Typography variant="subtitle2" sx={{ mb: 0.5 }}>
            {group.name}
          </Typography>
          <Divider sx={{ mb: 1 }} />
          <List dense disablePadding>
            {group.variables.map((v) => (
              <ListItem key={v.name} disableGutters sx={{ py: 0.25 }}>
                <ListItemIcon sx={{ minWidth: 32 }}>
                  <StatusIcon v={v} />
                </ListItemIcon>
                <ListItemText
                  primary={
                    <Typography
                      component="span"
                      sx={{ fontFamily: 'monospace', fontSize: '0.85rem' }}
                    >
                      {v.name}
                    </Typography>
                  }
                  secondary={envVarSecondary(v)}
                />
              </ListItem>
            ))}
          </List>
        </Box>
      ))}

      <InfraStatusBlock />
    </Box>
  );
};

export default EnvironmentStatus;
