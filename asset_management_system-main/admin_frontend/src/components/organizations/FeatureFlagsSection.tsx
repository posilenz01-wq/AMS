import { Accordion, AccordionDetails, AccordionSummary, Box, Typography } from "@mui/material";
import {
  ExpandMore as ExpandMoreIcon,
} from '@mui/icons-material';
import { DynamicField } from './ResourceConfigSection';

// Renders the organization's feature-flags form (currently: user_creation_mode)
// from the schema served by feature_flags_schema_for() on the backend
// (GET client-organizations/feature_flags_schema/ on create, or embedded as
// feature_flags_schema on the org-detail response on edit). Mirrors
// ResourceConfigSection/DynamicField's dynamic-form pattern — reuses the same
// field renderer, just without the per-resource nesting since feature flags
// are a flat set of properties.
interface FeatureFlagsSectionProps {
  control: any;
  errors: any;
  featureFlagsSchema: any;
}

const FeatureFlagsSection: React.FC<FeatureFlagsSectionProps> = ({
  control,
  errors,
  featureFlagsSchema,
}) => {
  if (!featureFlagsSchema?.properties) return null;

  const requiredFields = featureFlagsSchema.required || [];

  return (
    <Accordion defaultExpanded>
      <AccordionSummary expandIcon={<ExpandMoreIcon />}>
        <Typography variant="h6">Feature Configuration</Typography>
      </AccordionSummary>
      <AccordionDetails>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <div className="fieldWrapper">
            {Object.entries(featureFlagsSchema.properties).map(([key, config]: [string, any]) => {
              const fieldPath = `organization.featureFlags.${key}`;
              const isRequired = requiredFields.includes(key);
              const fieldErrors = errors?.organization?.featureFlags?.[key];

              // Editability is decided server-side per field (schema `editable`,
              // e.g. on-prem locks user_creation_mode to 'direct'). Absent ⇒
              // editable (create flow / older schemas).
              const fieldDisabled = config.editable === false;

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

export default FeatureFlagsSection;
