import React from 'react';
import { Typography, CircularProgress } from '@mui/material';
import { useGetEntityContentTypesQuery, useGetEntityFormSchemaQuery } from '@/store/api/customFormsApi';

interface CustomFieldsDisplayProps {
  customFields: Record<string, any>;
  title?: string;
  sectionClassName?: string;
  columnClassName?: string;
  entityType?: 'asset' | 'asset_category' | 'asset_transfer' | 'asset_disposal' | 'location' | 'audit';
}

/**
 * Reusable component for displaying custom fields in a consistent format
 * Used across different detail pages like Asset Details and Asset Category Details
 * Now fetches schema to show all fields consistently, even if they don't have values
 */
const CustomFieldsDisplay: React.FC<CustomFieldsDisplayProps> = ({
  customFields,
  title = 'Custom Fields',
  sectionClassName = 'border_bottom pb_30 pt_30',
  columnClassName = 'col_33 mt_10 mb_10',
  entityType = 'asset', // Default to asset
}) => {
  // Get entity content types to find the content type ID
  const { data: entityContentTypes, isLoading: isLoadingContentTypes } = useGetEntityContentTypesQuery();
  const contentTypeId = entityContentTypes?.find(
    (entity) => entity.value === entityType
  )?.content_type_id;

  // Get form schema to get all custom field definitions
  const {
    data: formSchema,
    isLoading: isLoadingFormSchema,
    error: formSchemaError
  } = useGetEntityFormSchemaQuery(contentTypeId!, {
    skip: !contentTypeId,
  });

  /**
   * Formats the field slug into a human-readable label
   * Converts underscores to spaces and capitalizes each word
   */
  const formatLabel = (slug: string): string => {
    return slug
      .replace(/_/g, ' ')
      .replace(/\b\w/g, (c) => c.toUpperCase());
  };

  /**
   * Formats the field value for display
   * Handles different data types: null/undefined, arrays, objects with labels, and primitives
   */
  const formatValue = (value: any): string => {
    if (value === null || value === undefined || value === '') {
      return '--';
    }
    
    if (Array.isArray(value)) {
      return value
        .map((v: any) => 
          v && typeof v === 'object' ? v.label : String(v)
        )
        .join(', ') || '--';
    }
    
    if (typeof value === 'object' && value.label) {
      return value.label;
    }
    
    return String(value);
  };

  // Show loading state while fetching schema
  if (isLoadingContentTypes || isLoadingFormSchema) {
    return (
      <section className={sectionClassName}>
        <Typography variant="h5" sx={{ mb: 2 }}>
          {title}
        </Typography>
        <div style={{ display: 'flex', justifyContent: 'center', padding: '20px' }}>
          <CircularProgress size={24} />
        </div>
      </section>
    );
  }

  // Show error state if schema loading failed
  if (formSchemaError) {
    return (
      <section className={sectionClassName}>
        <Typography variant="h5" sx={{ mb: 2 }}>
          {title}
        </Typography>
        <Typography color="error" variant="body2">
          Failed to load custom fields schema
        </Typography>
      </section>
    );
  }

  // Get all custom fields from schema, organized by section
  const customSections = formSchema?.custom_sections || [];
  
  // If no custom sections are defined, don't render anything
  if (customSections.length === 0) {
    return null;
  }

  return (
    <>
      {customSections.map((section) => (
        <section key={section.id} className={sectionClassName}>
          <Typography variant="h5" sx={{ mb: 2 }}>
            {section.name}
          </Typography>
          <div className="d_flex wrap">
            {section.fields.map((field) => {
              // Get the value from customFields or default to null
              const fieldValue = customFields?.[field.slug] || null;
              
              return (
                <div key={field.slug} className={columnClassName}>
                  <label className="label">{field.label || formatLabel(field.slug)}</label>
                  <h5 className="body1">{formatValue(fieldValue)}</h5>
                </div>
              );
            })}
          </div>
        </section>
      ))}
    </>
  );
};

export default CustomFieldsDisplay;