# US-WFM-036: Merge Workflow Templates Tasks

## Overview
This task involves merging the general workflow template functionality with the location-specific workflow template. Currently, these are implemented as separate systems, but since location workflow is just an instance of workflow template creation, we'll consolidate them into a single, more flexible system that can handle different entity types through presets and configuration.

## Backend Tasks

1. Refactor Workflow Template Model
   - Update `WorkflowTemplate` model to include entity type support:
     - Add `entity_type` field (CharField) - Type of entity this template applies to (e.g., "Location", "Asset", "User")
     - Add `is_system_template` (BooleanField) - Flag for system-provided templates
     - Add `version` (CharField) - Template version for tracking updates
   - Migrate existing location workflow templates to use the updated model
   - Update validation to ensure uniqueness based on name and entity type

2. Implement Unified Preset System API
   - Create `WorkflowTemplatePreset` model:
     - name (CharField) - Name of the preset
     - description (TextField) - Description of the preset
     - entity_type (CharField) - Entity type this preset applies to
     - preset_type (CharField) - Type of preset (e.g., "condition", "approval")
     - configuration (JSONField) - Preset configuration data
     - is_active (BooleanField) - Flag to enable/disable preset
     - created_by (ForeignKey) - User who created the preset
     - created_at (DateTimeField) - Creation timestamp
     - updated_at (DateTimeField) - Last update timestamp
   - Implement single unified API endpoint with query parameters:
     - GET /api/workflow-templates/presets/ - List all presets with filtering options:
       - Query params: entity_type, preset_type, is_active, search
     - POST /api/workflow-templates/presets/ - Create new preset
     - GET /api/workflow-templates/presets/{id}/ - Get preset details
     - PUT /api/workflow-templates/presets/{id}/ - Update preset
     - DELETE /api/workflow-templates/presets/{id}/ - Delete preset
     - POST /api/workflow-templates/presets/{id}/apply/ - Apply preset to a template
   - Create preset service layer for business logic:
     - Implement PresetService with methods for CRUD operations
     - Add validation for preset configuration based on preset_type
     - Create methods for applying presets to templates

3. Develop Entity-Specific Condition Support
   - Refactor condition builder to support entity-specific fields
   - Create service to fetch available fields based on entity type
   - Implement field mapping for different entity types
   - Update API endpoint to use query parameters:
     - GET /api/workflow-templates/fields/ - Get fields with entity_type parameter
     - GET /api/workflow-templates/operators/ - Get operators with field_type parameter

4. Implement Entity-Specific Approval Levels
   - Update approval level configuration to support entity-specific roles
   - Create predefined approval flows for different entity types
   - Implement service for applying approval level presets
   - Update API to use the unified preset endpoint with preset_type="approval"

5. Create Template Association and Migration Service
   - Implement service to associate presets with templates
   - Create methods for applying multiple presets to a template
   - Develop template versioning system for tracking changes
   - Implement service to migrate existing location workflow templates
   - Create data migration script for converting location templates
   - Add validation to ensure data integrity during migration
   - Implement logging for migration process

6. Update Template Documentation System
   - Refactor documentation system to support entity-specific templates
   - Create versioned documentation for each entity type
   - Update API endpoints to use query parameters:
     - GET /api/workflow-templates/documentation/ - Get documentation with entity_type parameter

## Frontend Tasks

1. Update Template Creation Interface
   - Modify workflow template creation form to include entity type selection
   - Add entity type filter to template list view
   - Update template preview to show entity-specific information
   - Implement entity type icons and visual indicators
   - Create services for interacting with the unified preset API

2. Implement Preset Management Interface
   - Create comprehensive preset management dashboard:
     - List view with filtering by entity_type and preset_type
     - Detail view for viewing preset configuration
     - Form for creating and editing presets
   - Implement preset preview functionality
   - Add preset application with customization options
   - Create preset association interface for templates
   - Implement preset versioning and history tracking UI

3. Develop Preset Selection and Application UI
   - Create interface for browsing and selecting presets by category
   - Implement drag-and-drop functionality for applying presets to templates
   - Add customization panel for modifying preset parameters before application
   - Create visual indicators for applied presets within templates
   - Implement preset stacking and ordering functionality

4. Update Condition Builder Interface
   - Refactor condition builder to load fields based on entity type
   - Implement entity-specific field grouping and categorization
   - Add tooltips and help text for entity-specific fields
   - Create visual indicators for field types
   - Implement preset-based condition templates

5. Enhance Approval Level Configuration
   - Update approval level interface to support entity-specific roles
   - Implement preset approval flows for different entity types
   - Add visual workflow diagram for approval process
   - Create role suggestion based on entity type
   - Implement approval level preset application
   - Ensure user role selection dropdown displays consistent with the role assignment dropdown in workflow creation

6. Create Template Migration Interface
   - Implement interface for migrating existing location templates
   - Add validation and preview before migration
   - Create migration status and progress indicators
   - Implement error handling and recovery options
   - Add template comparison view for before/after migration

7. Update Documentation View
   - Refactor documentation view to support entity-specific content
   - Implement tabbed interface for different entity types
   - Add search functionality for documentation
   - Create printable documentation with entity-specific examples
   - Add preset documentation with usage examples

## Testing

1. Backend Unit Tests
   - Test updated workflow template model
   - Test unified preset API endpoints with different parameters
   - Test preset application functionality
   - Test entity-specific condition building
   - Test approval level configuration
   - Test template migration service
   - Test preset association and versioning

2. Frontend Unit Tests
   - Test entity type selection interface
   - Test preset management components
   - Test preset application and customization
   - Test entity-specific condition builder
   - Test approval level configuration
   - Test template migration interface
   - Test documentation display

3. Integration Tests
   - Test end-to-end workflow creation with entity types
   - Test preset creation, application, and customization
   - Test workflow execution for different entity types
   - Test migration of existing templates
   - Test preset versioning and history tracking

## Documentation

1. Update System Documentation
   - Update workflow template documentation to include entity type support
   - Document preset system and available presets
   - Create migration guide for existing templates
   - Update API documentation for unified preset endpoint
   - Document query parameter options for filtering

2. Create User Guides
   - Update user guide for workflow template creation
   - Create guide for preset management and application
   - Document entity-specific configuration options
   - Provide examples for common workflow scenarios
   - Create tutorials for migrating from location-specific to unified templates

## Dependencies
   - Requires existing workflow template functionality (US-WFM-001)
   - Depends on condition builder system (US-WFM-006 through US-WFM-011)
   - Requires approval configuration system (US-WFM-012 through US-WFM-019)
   - Depends on entity-specific data models (Location, Asset, User, etc.)