import { Accordion, AccordionDetails, AccordionSummary, Box, Checkbox, Chip, FormControl, FormControlLabel, FormHelperText, IconButton, InputAdornment, InputLabel, MenuItem, Select, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { Controller } from "react-hook-form";
import {
  ExpandMore as ExpandMoreIcon,
  Visibility,
  VisibilityOff,
} from '@mui/icons-material';

interface DynamicFieldProps {
  control: any;
  errors: any;
  config: any;
  fieldPath: string;
  isRequired?: boolean;
  disabled?: boolean;
}

export const DynamicField: React.FC<DynamicFieldProps> = ({
  control, 
  errors, 
  config, 
  fieldPath, 
  isRequired = false,
  disabled = false
}) => {
  const [showPassword, setShowPassword] = useState(false);
  // Show validation error when present, otherwise the field's hint (schema-provided).
  const hint = config.hint || config.description || '';

  const renderField = () => {
    if (config.type === 'list') {
      return (
        <div className="formField" key={fieldPath}>
          <Controller
            name={fieldPath}
            control={control}
            rules={{ required: isRequired ? `${config.title} is required` : false }}
            render={({ field }) => (
              <FormControl fullWidth variant="outlined" disabled={disabled} error={!!errors} required={isRequired}>
                <InputLabel>{config.title}</InputLabel>
                <Select
                  {...field}
                  label={config.title}
                  value={field.value || ''}
                >
                  {config.enum.map((option: any) => (
                    <MenuItem key={option} value={option}>
                      {option}
                    </MenuItem>
                  ))}
                </Select>
                {(errors?.message || hint) && (
                  <FormHelperText error={!!errors}>
                    {errors?.message || hint}
                  </FormHelperText>
                )}
              </FormControl>
            )}
          />
        </div>
      );
    } else if (config.type === 'boolean') {
      return (
        <div className="formField" key={fieldPath}>
          <Controller
            name={fieldPath}
            control={control}
            render={({ field }) => (
              <FormControl error={!!errors} disabled={disabled} component="fieldset" variant="standard">
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={field.value || false}
                      onChange={(e) => field.onChange(e.target.checked)}
                      disabled={disabled}
                    />
                  }
                  label={
                    config.badge ? (
                      <Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 1 }}>
                        {config.title}
                        <Chip label={config.badge} size="small" color="warning" variant="outlined" />
                      </Box>
                    ) : (
                      config.title
                    )
                  }
                />
                {(errors?.message || hint) && (
                  <FormHelperText error={!!errors}>
                    {errors?.message || hint}
                  </FormHelperText>
                )}
              </FormControl>
            )}
          />
        </div>
      );
    } else if (config.type === 'integer') {
      return (
        <div className="formField" key={fieldPath}>
          <Controller
            name={fieldPath}
            control={control}
            rules={{
              required: isRequired ? `${config.title} is required` : false,
              min: config.min !== undefined ? { value: config.min, message: `Minimum value is ${config.min}` } : undefined,
              max: config.max !== undefined ? { value: config.max, message: `Maximum value is ${config.max}` } : undefined,
            }}
            render={({ field }) => (
              <TextField
                {...field}
                label={config.title}
                type="number"
                fullWidth
                required={isRequired}
                InputProps={{
                  inputProps: {
                    min: config.min,
                    max: config.max,
                  },
                }}
                error={!!errors}
                helperText={errors?.message || hint}
                variant="outlined"
                value={field.value || ''}
                onChange={(e) => field.onChange(e.target.value === '' ? '' : Number(e.target.value))}
                disabled={disabled}
              />
            )}
          />
        </div>
      );
    } else if (config.type === 'password') {
      return (
        <div className="formField" key={fieldPath}>
          <Controller
            name={fieldPath}
            control={control}
            rules={{ required: isRequired ? `${config.title} is required` : false }}
            render={({ field }) => (
              <TextField
                {...field}
                label={config.title}
                type={showPassword ? 'text' : 'password'}
                fullWidth
                required={isRequired}
                autoComplete="new-password"
                error={!!errors}
                helperText={errors?.message || hint}
                variant="outlined"
                value={field.value || ''}
                disabled={disabled}
                InputProps={{
                  endAdornment: (
                    <InputAdornment position="end">
                      <IconButton
                        aria-label={showPassword ? 'Hide value' : 'Show value'}
                        onClick={() => setShowPassword((v) => !v)}
                        edge="end"
                        size="small"
                        tabIndex={-1}
                      >
                        {showPassword ? <VisibilityOff fontSize="small" /> : <Visibility fontSize="small" />}
                      </IconButton>
                    </InputAdornment>
                  ),
                }}
              />
            )}
          />
        </div>
      );
    }

    // Default to text field for other types (e.g. "text", "string")
    return (
      <div className="formField" key={fieldPath}>
        <Controller
          name={fieldPath}
          control={control}
          rules={{ required: isRequired ? `${config.title} is required` : false }}
          render={({ field }) => (
            <TextField
              {...field}
              label={config.title}
              fullWidth
              required={isRequired}
              error={!!errors}
              helperText={errors?.message || hint}
              variant="outlined"
              value={field.value || ''}
              disabled={disabled}
            />
          )}
        />
      </div>
    );
  };

  return renderField();
};

// Component to render resource configuration section
interface ResourceConfigSectionProps {
  control: any;
  errors: any;
  resourceType: string;
  resourceConfig: any;
  existingResources?: any;
}

const ResourceConfigSection: React.FC<ResourceConfigSectionProps> = ({
  control,
  errors,
  resourceType,
  resourceConfig,
  existingResources,
}) => {
  if (!resourceConfig.properties) return null;

  const requiredFields = resourceConfig.required || [];
  const isProvisioned = existingResources?.[resourceType]?.provisioned || false;

  return (
    <Accordion defaultExpanded>
      <AccordionSummary expandIcon={<ExpandMoreIcon />}>
        <Typography variant="h6">
          {resourceType.charAt(0).toUpperCase() + resourceType.slice(1)} Configuration
          {isProvisioned && (
            <Typography variant="caption" color="text.secondary" sx={{ ml: 1 }}>
              (Provisioned)
            </Typography>
          )}
        </Typography>
      </AccordionSummary>
      <AccordionDetails>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <div className="fieldWrapper">
            {Object.entries(resourceConfig.properties).map(([key, config]: [string, any]) => {
              const fieldPath = `organization.infraConfig.resources.${resourceType}.${key}`;
              const isRequired = requiredFields.includes(key);
              const fieldErrors = errors?.organization?.infraConfig?.resources?.[resourceType]?.[key];

              // Editability is decided server-side per field (schema `editable`).
              // Absent ⇒ editable (create flow / older schemas). Fall back to the
              // legacy per-resource provisioned flag only when no `editable` key.
              const fieldDisabled =
                config.editable === undefined ? isProvisioned : config.editable === false;

              return (
                <DynamicField
                  key={fieldPath}
                  control={control}
                  errors={fieldErrors}
                  config={config}
                  fieldPath={fieldPath}
                  isRequired={isRequired}
                  disabled={fieldDisabled}
                />
              );
            })}
          </div>
        </Box>
      </AccordionDetails>
    </Accordion>
  );
};

export default ResourceConfigSection;