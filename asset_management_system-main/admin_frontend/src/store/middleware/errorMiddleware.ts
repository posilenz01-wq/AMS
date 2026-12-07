import { Middleware, isRejectedWithValue } from '@reduxjs/toolkit';
import toast from '../../utils/toast';

interface APIErrorData {
  status?: string;
  code?: string;
  message?: string;
  detail?: string;
  errors?: Record<string, string[]>;
}

export const errorMiddleware: Middleware = () => (next) => (action) => {
  if (isRejectedWithValue(action)) {
    console.log(action, 'error action');

    let status: number | undefined;
    let errorMessage = 'Something went wrong. Please try again.';
    let errorData: APIErrorData | undefined;

    if (typeof action.payload === 'string') {
      errorMessage = action.payload;
    } else if (typeof action.payload === 'object' && action.payload) {
      status = (action as any).meta.baseQueryMeta.response.status;
      errorData = (action.payload as any).data;
      errorMessage =
        errorData?.detail ||
        errorData?.message ||
        (action.payload as any).detail ||
        (action.payload as any).message ||
        errorMessage;
    }

    if (errorData?.errors) {
      if (Array.isArray(errorData.errors)) {
        errorData.errors.forEach((msg) => toast.error(msg, 5000));
      } else if (typeof errorData.errors === 'object') {
        if ('detail' in errorData.errors && typeof errorData.errors.detail === 'string') {
          toast.error(errorData.errors.detail, 5000);
        } else {
          Object.entries(errorData.errors).forEach(([key, value]) => {
            if (typeof value === 'string') {
              toast.error(`${key}: ${value}`, 5000);
            } else if (Array.isArray(value)) {
              value.forEach((msg) => toast.error(`${key}: ${msg}`, 5000));
            }
          });
        }
      }
      return next(action);
    }

    if (status !== undefined) {
      switch (status) {
        case 400:
          toast.error(errorMessage || 'Bad request. Please check your input.', 3000);
          break;
        case 401:
          toast.error(errorMessage || 'Unauthorized or Session expired. Please log in again.', 3000);
          // store.dispatch(logout());
          break;
        case 403:
          toast.error(errorMessage || 'You do not have permission to perform this action.', 3000);
          break;
        case 404:
          toast.error('The requested resource was not found.', 3000);
          break;
        case 429:
          toast.error(errorMessage || 'Too many requests. Please slow down and try again later.', 3000);
          break;
        default:
          if (status >= 500) {
            toast.error(errorMessage || 'Server error occurred. Please try again later.', 3000);
          } else {
            toast.error(errorMessage, 3000);
          }
          break;
      }
    } else {
      toast.error(errorMessage, 3000);
    }
  }

  return next(action);
};
