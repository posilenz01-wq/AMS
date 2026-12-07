import React from 'react';
import {
  Box,
  Card,
  CardContent,
  CircularProgress,
  Divider,
  Typography,
} from '@mui/material';
import { CustomFormRendererProps, CustomSection } from '../../types/customForms.types';
import { useGetCustomSectionsQuery, useGetCustomFieldBySectionIdQuery } from '../../store/api/customFormsApi';
import CustomFieldRenderer from './CustomFieldRenderer';

const CustomFormRenderer: React.FC<CustomFormRendererProps> = ({
  contentType,
  formData,
  onChange,
  errors = {},
  disabled = false,
}) => {
  const {
    data: sectionsData,
    isLoading: sectionsLoading,
    error: sectionsError,
  } = useGetCustomSectionsQuery({
    content_type: contentType,
  });

  const sections = sectionsData?.results || [];

  const handleFieldChange = (fieldSlug: string, value: any) => {
    const newFormData = {
      ...formData,
      [fieldSlug]: value,
    };
    onChange(newFormData);
  };

  if (sectionsLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (sectionsError) {
    return (
      <Box sx={{ p: 2 }}>
        <Typography color="error">
          Error loading custom form: {sectionsError.toString()}
        </Typography>
      </Box>
    );
  }

  if (sections.length === 0) {
    return null; // No custom sections configured
  }

  return (
    <Box sx={{ mt: 2 }}>
      {sections.map((section, index) => (
        <CustomSectionRenderer
          key={section.id}
          section={section}
          formData={formData}
          onFieldChange={handleFieldChange}
          errors={errors}
          disabled={disabled}
          showDivider={index > 0}
        />
      ))}
    </Box>
  );
};

interface CustomSectionRendererProps {
  section: CustomSection;
  formData: Record<string, any>;
  onFieldChange: (fieldSlug: string, value: any) => void;
  errors: Record<string, string>;
  disabled: boolean;
  showDivider: boolean;
}

const CustomSectionRenderer: React.FC<CustomSectionRendererProps> = ({
  section,
  formData,
  onFieldChange,
  errors,
  disabled,
  showDivider,
}) => {
  const {
    data: fieldsData,
    isLoading: fieldsLoading,
    error: fieldsError,
  } = useGetCustomFieldBySectionIdQuery({
    sectionId: section.id,
  });

  const fields = Array.isArray(fieldsData) ? fieldsData : fieldsData ? [fieldsData] : [];

  if (fieldsLoading) {
    return (
      <Box sx={{ p: 2 }}>
        <Typography variant="h6" gutterBottom>
          {section.name}
        </Typography>
        <CircularProgress size={20} />
      </Box>
    );
  }

  if (fieldsError) {
    return (
      <Box sx={{ p: 2 }}>
        <Typography variant="h6" gutterBottom>
          {section.name}
        </Typography>
        <Typography color="error" variant="body2">
          Error loading fields: {fieldsError.toString()}
        </Typography>
      </Box>
    );
  }

  if (fields.length === 0) {
    return null; // No fields in this section
  }

  return (
    <>
      {showDivider && <Divider sx={{ my: 3 }} />}
      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography variant="h5" gutterBottom>
            {section.name}
          </Typography>
          <Box sx={{ mt: 2 }}>
            {fields
              .filter(field => !field.is_hidden)
              .map((field) => (
                <CustomFieldRenderer
                  key={field.id}
                  field={field}
                  value={formData[field.slug]}
                  onChange={(value) => onFieldChange(field.slug, value)}
                  error={errors[field.slug]}
                  disabled={disabled}
                />
              ))}
          </Box>
        </CardContent>
      </Card>
    </>
  );
};

export default CustomFormRenderer;