import React, { forwardRef } from 'react';
import { 
  TextField as MuiTextField, 
  TextFieldProps as MuiTextFieldProps,
  InputAdornment,
  FormHelperText,
  FormControl
} from '@mui/material';

export interface TextFieldProps extends Omit<MuiTextFieldProps, 'variant'> {
  startAdornment?: React.ReactNode;
  endAdornment?: React.ReactNode;
  helperText?: React.ReactNode;
  variant?: 'outlined' | 'filled' | 'standard';
}

const TextField = forwardRef<HTMLDivElement, TextFieldProps>(
  ({ 
    startAdornment, 
    endAdornment, 
    error, 
    helperText, 
    fullWidth = true,
    size = 'medium',
    variant = 'outlined',
    ...props 
  }, ref) => {
    const inputProps = {
      ...(props.InputProps || {}),
      ...(startAdornment || endAdornment
        ? {
            startAdornment: startAdornment ? (
              <InputAdornment position="start">{startAdornment}</InputAdornment>
            ) : undefined,
            endAdornment: endAdornment ? (
              <InputAdornment position="end">{endAdornment}</InputAdornment>
            ) : undefined,
          }
        : {}),
    };

    return (
      <FormControl fullWidth={fullWidth} error={error} ref={ref}>
        <MuiTextField
          variant={variant}
          size={size}
          error={error}
          fullWidth={fullWidth}
          InputProps={inputProps}
          {...props}
        />
        {helperText && (
          <FormHelperText error={error}>{helperText}</FormHelperText>
        )}
      </FormControl>
    );
  }
);

TextField.displayName = 'TextField';

export default TextField;