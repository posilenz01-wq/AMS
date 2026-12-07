// Custom Forms Types
export interface CustomSection {
  id: string;
  content_type: string;
  name: string;
  order: number;
  created_at: string;
}

export interface CustomFieldDefinition {
  id: string;
  section: string;
  section_detail?: {
    id: string;
    content_type: number;
    name: string;
    order: number;
    created_at: string;
  };
  content_type: string;
  slug: string;
  field_type: CFFieldType;
  label: string;
  hint_text?: string;
  is_mandatory: boolean;
  order: number;
  validation_rules: Record<string, any>;
  render_type?: RenderType;
  list_master?: string | null;
  list_master_detail?: {
    id: string;
    name: string;
    description?: string;
  };
  created_at: string;
  updated_at: string;
}

export interface SystemFieldVisibility {
  slug: string;
  content_type: string;
  is_hidden: boolean;
  is_mandatory: boolean;
  created_at: string;
}

export interface ListMaster {
  id: string;
  name: string;
  description?: string;
  options: ListMasterOption[];
  created_at: string;
  updated_at: string;
}

export interface ListMasterOption {
  id: string;
  label: string;
  value?: string;
  display_text?: string;
  order: number;
  is_active?: boolean;
  created_at: string;
  updated_at?: string;
}

export enum CFFieldType {
  TEXTBOX = 'textbox',
  MULTILINE_TEXT = 'multiline_text',
  NUMERIC = 'numeric',
  DECIMAL = 'decimal',
  CHOICES = 'choices',
  MULTI_CHOICES = 'multi_choices',
  DATE = 'date',
  EMAIL = 'email',
}

export enum RenderType {
  SINGLE_SELECT = 'single_select',
  RADIO_BUTTON = 'radio_button',
  MULTI_SELECT = 'multi_select',
  CHECKBOXES = 'checkboxes',
}

export interface FieldTypeOption {
  value: string;
  label: string;
}

export interface EntityOption {
  value: string;
  label: string;
  content_type_id: string;
}

export interface ValidationRulesSchema {
  [key: string]: {
    type: string;
    default?: any;
  };
}

// Form Builder Types
export interface CustomFormBuilderProps {
  entityType: string;
  contentTypeId: string;
  onSave?: () => void;
  onCancel?: () => void;
}

export interface SectionBuilderProps {
  section?: CustomSection;
  onSave: (section: Partial<CustomSection>) => void;
  onCancel: () => void;
}

export interface FieldBuilderProps {
  field?: CustomFieldDefinition;
  sectionId: string;
  onSave: (field: Partial<CustomFieldDefinition>) => void;
  onCancel: () => void;
}

// Custom Field Renderer Types
export interface CustomFormRendererProps {
  contentType: string;
  formData: Record<string, any>;
  onChange: (data: Record<string, any>) => void;
  errors?: Record<string, string>;
  disabled?: boolean;
}

export interface CustomFieldRendererProps {
  field: CustomFieldDefinition | CustomFieldWithOptions;
  value: any;
  onChange: (value: any) => void;
  error?: string;
  disabled?: boolean;
}

// API Response Types
export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface CustomFormCreateInput {
  content_type: number; // Content type ID
  name: string;
  order?: number;
}

export interface CustomFieldCreateInput {
  section: string; // UUID of the section
  content_type: string; // Content type string (e.g., 'assets.asset')
  field_type: CFFieldType;
  label: string;
  hint_text?: string;
  is_mandatory?: boolean;
  order?: number;
  validation_rules?: Record<string, any>;
  render_type?: RenderType | null;
  list_master?: string | null;
}

export interface ListMasterCreateInput {
  name: string;
  description?: string;
}

export interface ListMasterOptionCreateInput {
  label: string;
  list_master: string; // UUID of the list master
  value?: string;
  display_text?: string;
  order?: number;
  is_active?: boolean;
}

// Validation Types
export interface FieldValidationRule {
  type: 'required' | 'minLength' | 'maxLength' | 'pattern' | 'min' | 'max' | 'email' | 'custom';
  value?: any;
  message?: string;
}

export interface CustomFieldValidation {
  fieldId: string;
  rules: FieldValidationRule[];
}

// Form State Types
export interface CustomFormState {
  sections: CustomSection[];
  fields: Record<string, CustomFieldDefinition[]>;
  systemFields: SystemFieldVisibility[];
  listMasters: ListMaster[];
  loading: boolean;
  error: string | null;
}

export interface CustomFormBuilderState {
  currentSection: CustomSection | null;
  currentField: CustomFieldDefinition | null;
  showSectionDialog: boolean;
  showFieldDialog: boolean;
  draggedField: CustomFieldDefinition | null;
}

// Form Schema Types - for dynamic form rendering
export interface SystemField {
  slug: string;
  label: string | null;
  hint_text: string;
  is_hidden: boolean;
  is_mandatory: boolean;
  system_defined: boolean;
}

export interface SystemSection {
  name: string;
  order: number;
  fields: SystemField[];
}

export interface CustomSectionWithFields {
  id: string;
  name: string;
  order: number;
  fields: CustomFieldWithOptions[];
}

export interface CustomFieldWithOptions {
  id: string;
  section: string;
  content_type: string;
  slug: string;
  label: string;
  hint_text: string;
  field_type: CFFieldType;
  is_hidden: boolean;
  is_mandatory: boolean;
  system_defined: boolean;
  order: number;
  validation_rules: Record<string, any>;
  render_type?: RenderType;
  list_master_id: string | null;
  list_options: ListMasterOption[];
  created_at: string;
  updated_at: string;
}

export interface FormSchema {
  system_sections: SystemSection[];
  custom_sections: CustomSectionWithFields[];
}

export interface FormSchemaRendererProps {
  contentTypeId: string;
  formData: Record<string, any>;
  onChange: (data: Record<string, any>) => void;
  errors?: Record<string, string>;
  onErrorsChange?: (errors: Record<string, string>) => void;
  disabled?: boolean;
  onSystemFieldsLoaded?: (systemFieldsConfig: Record<string, { is_hidden: boolean; is_mandatory: boolean }>) => void;
  // Workflow-related props
  isWorkflowEdit?: boolean;
  modifiable?: string[];
}

export interface FormSchemaRendererHandle {
  validate: () => boolean;
}