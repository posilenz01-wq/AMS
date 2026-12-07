import { useCallback } from 'react';
import { useSnackbar, VariantType } from 'notistack';

export interface NotificationOptions {
  variant?: VariantType;
  persist?: boolean;
  preventDuplicate?: boolean;
  autoHideDuration?: number;
}

export const useNotification = () => {
  const { enqueueSnackbar, closeSnackbar } = useSnackbar();

  const showNotification = useCallback(
    (message: string, variant: VariantType = 'default', options?: NotificationOptions) => {
      return enqueueSnackbar(message, {
        variant,
        persist: options?.persist || false,
        preventDuplicate: options?.preventDuplicate || true,
        autoHideDuration: options?.autoHideDuration || 6000,
        anchorOrigin: {
          vertical: 'top',
          horizontal: 'right',
        },
      });
    },
    [enqueueSnackbar]
  );

  const showSuccess = useCallback(
    (message: string, options?: NotificationOptions) => {
      return showNotification(message, 'success', options);
    },
    [showNotification]
  );

  const showError = useCallback(
    (message: string, options?: NotificationOptions) => {
      return showNotification(message, 'error', options);
    },
    [showNotification]
  );

  const showWarning = useCallback(
    (message: string, options?: NotificationOptions) => {
      return showNotification(message, 'warning', options);
    },
    [showNotification]
  );

  const showInfo = useCallback(
    (message: string, options?: NotificationOptions) => {
      return showNotification(message, 'info', options);
    },
    [showNotification]
  );

  const hideNotification = useCallback(
    (key?: string | number) => {
      if (key) {
        closeSnackbar(key);
      } else {
        closeSnackbar();
      }
    },
    [closeSnackbar]
  );

  return {
    showNotification,
    showSuccess,
    showError,
    showWarning,
    showInfo,
    hideNotification,
  };
};