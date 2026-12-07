import {
  CheckCircleOutline as AppliedIcon,
  ErrorOutline as FailedIcon,
  HelpOutline as UnsupportedIcon,
  Sync as SyncIcon,
} from '@mui/icons-material';
import {
  Alert,
  Autocomplete,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Snackbar,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import { skipToken } from '@reduxjs/toolkit/query/react';
import React, { useEffect, useState } from 'react';

import {
  StorageCorsApplyResult,
  useApplyCorsConfigMutation,
  useGetCorsApplyStatusQuery,
  useGetCorsConfigQuery,
  useUpdateCorsConfigMutation,
} from '../../store/api/storageConfigApi';

const statusMeta: Record<StorageCorsApplyResult['status'], { label: string; color: 'success' | 'default' | 'error'; icon: React.ReactNode }> = {
  applied: { label: 'Applied', color: 'success', icon: <AppliedIcon fontSize="small" color="success" /> },
  unsupported: { label: 'Unsupported', color: 'default', icon: <UnsupportedIcon fontSize="small" color="disabled" /> },
  failed: { label: 'Failed', color: 'error', icon: <FailedIcon fontSize="small" color="error" /> },
};

const CorsOriginsForm: React.FC = () => {
  const { data, isLoading } = useGetCorsConfigQuery();
  const [updateCorsConfig, { isLoading: isSaving }] = useUpdateCorsConfigMutation();
  const [applyCorsConfig, { isLoading: isStartingApply }] = useApplyCorsConfigMutation();

  const [origins, setOrigins] = useState<string[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [applyResults, setApplyResults] = useState<StorageCorsApplyResult[] | null>(null);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [snackbar, setSnackbar] = useState<{ open: boolean; message: string; severity: 'success' | 'error' }>({
    open: false,
    message: '',
    severity: 'success',
  });

  const { data: applyStatus } = useGetCorsApplyStatusQuery(taskId ?? skipToken, {
    pollingInterval: taskId ? 2000 : 0,
  });

  const isApplying = isStartingApply || !!taskId;

  useEffect(() => {
    if (data) {
      setOrigins(data.allowed_origins);
    }
  }, [data]);

  useEffect(() => {
    if (!applyStatus) return;
    if (applyStatus.status === 'SUCCESS') {
      setApplyResults(applyStatus.result?.results ?? []);
      setTaskId(null);
      showSnackbar('CORS configuration applied to organization storage backends.', 'success');
    } else if (applyStatus.status === 'FAILURE') {
      setTaskId(null);
      showSnackbar(applyStatus.error || 'Failed to apply CORS configuration.', 'error');
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [applyStatus]);

  const showSnackbar = (message: string, severity: 'success' | 'error') => {
    setSnackbar({ open: true, message, severity });
  };

  const addOrigin = (value: string) => {
    const trimmed = value.trim();
    if (!trimmed || /\s/.test(trimmed)) return;
    setOrigins((prev) => (prev.includes(trimmed) ? prev : [...prev, trimmed]));
    setInputValue('');
  };

  const handleSave = async () => {
    try {
      await updateCorsConfig({ allowed_origins: origins }).unwrap();
      setApplyResults(null);
      showSnackbar('CORS allowed-origins list saved.', 'success');
    } catch (err: any) {
      showSnackbar(err?.data?.error || 'Failed to save CORS configuration.', 'error');
    }
  };

  const handleApply = async () => {
    setConfirmOpen(false);
    try {
      const result = await applyCorsConfig().unwrap();
      setApplyResults(null);
      setTaskId(result.task_id);
      showSnackbar(result.message || 'CORS configuration apply started.', 'success');
    } catch (err: any) {
      showSnackbar(err?.data?.error || 'Failed to apply CORS configuration.', 'error');
    }
  };

  const isDirty = JSON.stringify(origins) !== JSON.stringify(data?.allowed_origins ?? []);

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
        <CircularProgress size={24} />
      </Box>
    );
  }

  return (
    <Box>
      <Stack spacing={2.5}>
        <Box>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            CORS Allowed Origins
          </Typography>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1.5 }}>
            Domains allowed to access tenant storage (e.g. https://app.client.com). Type a domain and press
            Enter to add it. Saving here only persists the list — use &quot;Apply to Storage&quot; below to push
            it out to organizations.
          </Typography>
          <Autocomplete
            multiple
            freeSolo
            options={[]}
            value={origins}
            inputValue={inputValue}
            onInputChange={(_, value, reason) => {
              if (reason !== 'reset') setInputValue(value);
            }}
            onChange={(_, value) => setOrigins(value as string[])}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && inputValue.trim()) {
                e.preventDefault();
                addOrigin(inputValue);
              }
            }}
            renderTags={(value, getTagProps) =>
              value.map((option, index) => (
                <Chip label={option} size="small" {...getTagProps({ index })} key={option} />
              ))
            }
            renderInput={(params) => (
              <TextField
                {...params}
                placeholder="https://app.client.com"
                onBlur={() => {
                  if (inputValue.trim()) addOrigin(inputValue);
                }}
              />
            )}
          />
        </Box>

        <Stack direction="row" spacing={2}>
          <Button
            variant="contained"
            disabled={isSaving || !isDirty}
            onClick={handleSave}
            startIcon={isSaving ? <CircularProgress size={16} color="inherit" /> : undefined}
            sx={{ backgroundColor: 'primary.main', '&:hover': { backgroundColor: 'primary.dark' } }}
          >
            <Typography sx={{ color: 'primary.contrastText' }}>
              {isSaving ? 'Saving...' : 'Save'}
            </Typography>
          </Button>
          <Tooltip title="Replaces the CORS configuration on every active organization's storage backend with the saved list above">
            <span>
              <Button
                variant="outlined"
                color="warning"
                disabled={isApplying || isDirty || origins.length === 0}
                onClick={() => setConfirmOpen(true)}
                startIcon={isApplying ? <CircularProgress size={16} color="inherit" /> : <SyncIcon fontSize="small" />}
              >
                {isStartingApply ? 'Starting...' : isApplying ? 'Applying...' : 'Apply to Storage'}
              </Button>
            </span>
          </Tooltip>
        </Stack>

        {isDirty && (
          <Alert severity="info" variant="outlined">
            Save your changes before applying them to storage.
          </Alert>
        )}

        {applyResults && (
          <Box>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Apply Results
            </Typography>
            <List dense disablePadding>
              {applyResults.map((result) => {
                const meta = statusMeta[result.status];
                return (
                  <ListItem key={result.organization} disableGutters>
                    <ListItemIcon sx={{ minWidth: 32 }}>{meta.icon}</ListItemIcon>
                    <Tooltip title={result.detail || ''} disableHoverListener={!result.detail}>
                      <ListItemText
                        primary={result.organization}
                        secondary={meta.label}
                      />
                    </Tooltip>
                  </ListItem>
                );
              })}
            </List>
          </Box>
        )}
      </Stack>

      <Dialog open={confirmOpen} onClose={() => setConfirmOpen(false)}>
        <DialogTitle>Apply CORS configuration?</DialogTitle>
        <DialogContent>
          <DialogContentText>
            This replaces the CORS allowed-origins list on every active organization&apos;s storage backend
            with the list saved above. Any previously configured CORS rules (including ones set via the
            per-organization action trigger) will be overwritten, not merged. This cannot be undone.
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmOpen(false)}>Cancel</Button>
          <Button onClick={handleApply} color="warning" variant="contained">
            Apply
          </Button>
        </DialogActions>
      </Dialog>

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

export default CorsOriginsForm;
