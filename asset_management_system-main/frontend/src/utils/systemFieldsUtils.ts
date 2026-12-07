/**
 * System Fields Configuration Utilities
 * 
 * These utilities help manage system field visibility and mandatory status
 * based on the Form Schema API configuration.
 */

export type SystemFieldsConfig = Record<string, { is_hidden: boolean; is_mandatory: boolean }>;

/**
 * Check if a field should be hidden based on system fields configuration
 * @param fieldSlug - The field slug to check
 * @param systemFieldsConfig - The system fields configuration from Form Schema API
 * @returns true if the field should be hidden, false otherwise
 */
export const isFieldHidden = (fieldSlug: string, systemFieldsConfig: SystemFieldsConfig): boolean => {
  return systemFieldsConfig[fieldSlug]?.is_hidden || false;
};

/**
 * Check if a field is mandatory based on system fields configuration
 * @param fieldSlug - The field slug to check
 * @param systemFieldsConfig - The system fields configuration from Form Schema API
 * @returns true if the field is mandatory, false otherwise
 */
export const isFieldMandatory = (fieldSlug: string, systemFieldsConfig: SystemFieldsConfig): boolean => {
  return systemFieldsConfig[fieldSlug]?.is_mandatory || false;
};

/**
 * Get field label with mandatory indicator based on system fields configuration
 * @param baseLabel - The base label for the field
 * @param fieldSlug - The field slug to check
 * @param systemFieldsConfig - The system fields configuration from Form Schema API
 * @returns The field label with * if mandatory
 */
export const getFieldLabel = (baseLabel: string, fieldSlug: string, systemFieldsConfig: SystemFieldsConfig): string => {
  const isMandatory = isFieldMandatory(fieldSlug, systemFieldsConfig);
  return isMandatory ? `${baseLabel} *` : baseLabel;
};

/**
 * Create a field configuration object for a specific field
 * @param fieldSlug - The field slug to get configuration for
 * @param systemFieldsConfig - The system fields configuration from Form Schema API
 * @returns Object with field configuration properties
 */
export const getFieldConfig = (fieldSlug: string, systemFieldsConfig: SystemFieldsConfig) => {
  return {
    isHidden: isFieldHidden(fieldSlug, systemFieldsConfig),
    isMandatory: isFieldMandatory(fieldSlug, systemFieldsConfig),
    label: (baseLabel: string) => getFieldLabel(baseLabel, fieldSlug, systemFieldsConfig),
  };
};

/**
 * Filter visible fields from a list of field slugs
 * @param fieldSlugs - Array of field slugs to filter
 * @param systemFieldsConfig - The system fields configuration from Form Schema API
 * @returns Array of field slugs that should be visible
 */
export const getVisibleFields = (fieldSlugs: string[], systemFieldsConfig: SystemFieldsConfig): string[] => {
  return fieldSlugs.filter(fieldSlug => !isFieldHidden(fieldSlug, systemFieldsConfig));
};

/**
 * Get all mandatory field slugs from the system fields configuration
 * @param systemFieldsConfig - The system fields configuration from Form Schema API
 * @returns Array of field slugs that are mandatory
 */
export const getMandatoryFields = (systemFieldsConfig: SystemFieldsConfig): string[] => {
  return Object.keys(systemFieldsConfig).filter(fieldSlug => 
    isFieldMandatory(fieldSlug, systemFieldsConfig)
  );
};