import React from 'react';
import { Typography } from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { CustomFieldRendererProps } from '../../../types/customForms.types';

const DateField: React.FC<CustomFieldRendererProps> = ({
  field,
  value,
  onChange,
  error,
  disabled = false,
}) => {
  const handleChange = (newValue: Date | null) => {
    if (newValue && !isNaN(newValue.getTime())) {
      // Convert Date to ISO string format (YYYY-MM-DD)
      const dateString = newValue.toISOString().split('T')[0];
      onChange(dateString);
    } else {
      onChange('');
    }
  };  

  const getDateValue = () => {
    if (!value) return null;
    try {
      return new Date(value);
    } catch {
      return null;
    }
  };

  const getMinDate = () => {
    const today = new Date();
    today.setHours(0, 0, 0, 0); // Reset time to start of day
    
    // Check for explicit min_date first
    if (field.validation_rules?.min_date) {
      try {
        return new Date(field.validation_rules.min_date);
      } catch {
        // Fall through to other validation rules
      }
    }
    
    // If past dates are not allowed, set min date to today
    if (field.validation_rules?.allow_past_date === false) {
      return today;
    }
    
    return undefined;
  };

  const getMaxDate = () => {
    const today = new Date();
    today.setHours(0, 0, 0, 0); // Reset time to start of day
    
    // Check for explicit max_date first
    if (field.validation_rules?.max_date) {
      try {
        return new Date(field.validation_rules.max_date);
      } catch {
        // Fall through to other validation rules
      }
    }
    
    // Handle max_days_from_today
    if (field.validation_rules?.max_days_from_today !== undefined) {
      const maxDate = new Date(today);
      maxDate.setDate(today.getDate() + field.validation_rules.max_days_from_today);
      return maxDate;
    }
    
    // If future dates are not allowed, set max date to today
    if (field.validation_rules?.allow_future_date === false) {
      return today;
    }
    
    return undefined;
  };

  // Set default to today if specified
  React.useEffect(() => {
    if (field.validation_rules?.default_to_today && !value) {
      const today = new Date().toISOString().split('T')[0];
      onChange(today);
    }
  }, [field.validation_rules?.default_to_today, value, onChange]);

  return (
    <>
      <Typography variant="subtitle2" gutterBottom>
        {field.label} {field.is_mandatory && <span>*</span>}
      </Typography>
      <LocalizationProvider dateAdapter={AdapterDateFns}>
        <DatePicker
          label={field.label}
          value={getDateValue()}
          onChange={handleChange}
          minDate={getMinDate()}
          maxDate={getMaxDate()}
          disabled={disabled}
          slotProps={{
            textField: {
              fullWidth: true,
              size: "small",
              margin: "normal",
              error: !!error,
              helperText: error || field.hint_text,
              required: field.is_mandatory,
            },
            actionBar: {
              actions: ['clear'],
            },
          }}
        />
      </LocalizationProvider>
    </>
  );
};

export default DateField;