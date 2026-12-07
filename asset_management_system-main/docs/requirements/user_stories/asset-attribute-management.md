# F-AIM-03: Asset Attribute Management User Stories

This document contains user stories for the Asset Attribute Management feature, organized by user persona and functionality area.

## Core Asset Attribute Management

### Asset Manager User Stories

#### US-AAM-01: View Asset Attributes
**As an** Asset Manager,  
**I want to** view all attributes for a specific asset,  
**So that** I can have complete visibility into the asset's details.

**Acceptance Criteria:**
- Given I am logged into the system
- When I navigate to an asset's details page
- Then I should see all core and custom attributes of the asset
- And the attributes should be organized in logical sections (Basic Information, Location & Identification, etc.)
- And read-only fields should be visually distinct from editable fields

#### US-AAM-02: Edit Asset Attributes
**As an** Asset Manager,  
**I want to** edit an asset's attributes,  
**So that** I can keep asset information accurate and up-to-date.

**Acceptance Criteria:**
- Given I am viewing an asset's details
- When I click the "Edit Attributes" button
- Then I should see an editable form with the asset's current attribute values
- And when I make changes and click "Save"
- Then the system should validate my input
- And save the changes if validation passes
- And display a success message

#### US-AAM-03: Manage Asset Location Information
**As an** Asset Manager,  
**I want to** update an asset's location and functional location/tag number,  
**So that** I can accurately track where assets are physically located.

**Acceptance Criteria:**
- Given I am editing an asset
- When I select a location from the hierarchical dropdown
- Then the system should update the asset's location
- And when I enter a functional location/tag number
- Then the system should validate and save this information
- And the asset's location history should be updated

#### US-AAM-04: Manage Asset Identification
**As an** Asset Manager,  
**I want to** assign and update RFID tags and barcodes for assets,  
**So that** assets can be easily identified and tracked.

**Acceptance Criteria:**
- Given I am editing an asset
- When I enter an RFID tag or barcode
- Then the system should validate for uniqueness
- And provide immediate feedback if the identifier is already in use
- And save the identifier if validation passes

#### US-AAM-05: Update Manufacturer Information
**As an** Asset Manager,  
**I want to** update an asset's manufacturer, model, and serial number,  
**So that** I can maintain accurate technical information about the asset.

**Acceptance Criteria:**
- Given I am editing an asset
- When I select a manufacturer from the dropdown
- And enter model and serial numbers
- Then the system should validate the serial number for uniqueness
- And save the manufacturer information

#### US-AAM-06: Manage Asset Assignment
**As an** Asset Manager,  
**I want to** assign assets to departments and users,  
**So that** I can track asset ownership and responsibility.

**Acceptance Criteria:**
- Given I am editing an asset
- When I select a department from the dropdown
- And select a user from the user selector
- Then the system should update the asset's assignment
- And record the assignment change in the asset history

#### US-AAM-07: Update Financial Information
**As an** Asset Manager,  
**I want to** update an asset's financial information (acquisition date, cost, current value, expected lifetime),  
**So that** I can maintain accurate financial records for reporting and depreciation.

**Acceptance Criteria:**
- Given I am editing an asset
- When I update financial information fields
- Then the system should validate numeric inputs
- And save the financial information
- And update any dependent calculations (like depreciation)

### Maintenance Technician User Stories

#### US-AAM-08: View Technical Asset Attributes
**As a** Maintenance Technician,  
**I want to** view technical attributes of an asset,  
**So that** I have the necessary information to perform maintenance activities.

**Acceptance Criteria:**
- Given I am logged into the system
- When I access an asset's details
- Then I should see all technical specifications
- And manufacturer information
- And model and serial numbers
- And any maintenance-related custom fields

#### US-AAM-09: Update Asset Condition
**As a** Maintenance Technician,  
**I want to** update an asset's condition after maintenance,  
**So that** the asset's status is accurately reflected in the system.

**Acceptance Criteria:**
- Given I am viewing an asset's details
- When I select a new condition from the dropdown (in use, not in use, damaged, etc.)
- And save the changes
- Then the system should update the asset's condition
- And record the change in the asset history

### Auditor User Stories

#### US-AAM-10: View Complete Asset Information
**As an** Auditor,  
**I want to** view all attributes of assets,  
**So that** I can verify asset information during audits.

**Acceptance Criteria:**
- Given I am logged into the system
- When I access an asset's details
- Then I should see all core and custom attributes
- And financial information
- And assignment history
- And location history

### Department Manager User Stories

#### US-AAM-11: View Department Assets
**As a** Department Manager,  
**I want to** view all assets assigned to my department,  
**So that** I can manage and track departmental assets.

**Acceptance Criteria:**
- Given I am logged into the system
- When I navigate to the department assets view
- Then I should see a list of all assets assigned to my department
- And I should be able to view detailed attributes of each asset
- And I should see assignment information for each asset

## Custom Fields Management

### Admin User Stories

#### US-AAM-12: Create Custom Field Definition
**As an** Admin,  
**I want to** create new custom field definitions for assets,  
**So that** I can capture additional asset information based on business needs.

**Acceptance Criteria:**
- Given I am logged into the system with admin privileges
- When I navigate to the custom field definitions page
- And click "Add Custom Field"
- Then I should see a form to define a new custom field
- And I should be able to specify name, description, field type, and validation rules
- And when I save the definition
- Then the new field should appear on asset forms

#### US-AAM-13: Edit Custom Field Definition
**As an** Admin,  
**I want to** edit existing custom field definitions,  
**So that** I can modify field properties as business needs change.

**Acceptance Criteria:**
- Given I am on the custom field definitions page
- When I select a field to edit
- Then I should see a form with the field's current properties
- And when I make changes and save
- Then the system should update the field definition
- And existing data should be preserved where possible

#### US-AAM-14: Delete Custom Field Definition
**As an** Admin,  
**I want to** delete custom field definitions that are no longer needed,  
**So that** I can maintain a clean and relevant set of asset attributes.

**Acceptance Criteria:**
- Given I am on the custom field definitions page
- When I select a field to delete
- Then the system should prompt for confirmation
- And when I confirm
- Then the field should be removed from asset forms
- And the system should handle existing data appropriately (archive or delete)

### Asset Manager User Stories

#### US-AAM-15: Enter Custom Field Values
**As an** Asset Manager,  
**I want to** enter values for custom fields when editing an asset,  
**So that** I can capture all relevant information about the asset.

**Acceptance Criteria:**
- Given I am editing an asset
- When I scroll to the Custom Attributes section
- Then I should see all applicable custom fields
- And appropriate input controls based on field types
- And validation based on field definition rules
- And when I enter values and save
- Then the custom field values should be saved with the asset

## Bulk Update Operations

### Asset Manager User Stories

#### US-AAM-16: Bulk Update Asset Attributes
**As an** Asset Manager,  
**I want to** update attributes for multiple assets at once,  
**So that** I can efficiently manage large numbers of assets.

**Acceptance Criteria:**
- Given I am viewing the asset list
- When I select multiple assets
- And click "Bulk Update"
- Then I should see a dialog to select attributes to update
- And when I select attributes and enter new values
- And click "Apply"
- Then the system should update all selected assets
- And display progress and results of the operation

#### US-AAM-17: View Bulk Update Results
**As an** Asset Manager,  
**I want to** see the results of a bulk update operation,  
**So that** I can verify all assets were updated correctly.

**Acceptance Criteria:**
- Given I have initiated a bulk update
- When the operation completes
- Then I should see a summary of results
- And details of any errors or validation issues
- And an option to export the results

## Search and Filtering

### All Users

#### US-AAM-18: Search Assets by Attributes
**As a** System User,  
**I want to** search for assets based on their attributes,  
**So that** I can quickly find assets that match specific criteria.

**Acceptance Criteria:**
- Given I am on the asset list page
- When I enter search criteria for specific attributes
- Then the system should display assets matching those criteria
- And the results should load efficiently even with large datasets

#### US-AAM-19: Use Advanced Filtering
**As a** System User,  
**I want to** apply advanced filters to asset searches,  
**So that** I can create complex queries to find specific assets.

**Acceptance Criteria:**
- Given I am on the asset list page
- When I click "Advanced Filter"
- Then I should see options to create complex filter conditions
- And I should be able to filter by any core or custom attribute
- And combine conditions with AND/OR operators
- And save my filters for future use

#### US-AAM-20: Save and Reuse Searches
**As a** System User,  
**I want to** save search criteria for future use,  
**So that** I can quickly access commonly used searches.

**Acceptance Criteria:**
- Given I have created a search with specific criteria
- When I click "Save Search"
- Then I should be able to name and save the search
- And access saved searches from a dropdown
- And the system should remember my most recent searches

## Integration with Other Modules

### Asset Manager User Stories

#### US-AAM-21: View Asset Lifecycle Information
**As an** Asset Manager,  
**I want to** see lifecycle events related to an asset alongside its attributes,  
**So that** I have a complete view of the asset's history.

**Acceptance Criteria:**
- Given I am viewing an asset's details
- When I navigate to the lifecycle section
- Then I should see all lifecycle events for the asset
- And the events should be linked to relevant attribute changes

**Dependencies:**
- Asset Lifecycle Management module

#### US-AAM-22: Access Asset Attributes on Mobile
**As an** Asset Manager,  
**I want to** view and update asset attributes on a mobile device,  
**So that** I can manage assets while in the field.

**Acceptance Criteria:**
- Given I am logged into the mobile application
- When I access an asset's details
- Then I should see all relevant attributes
- And be able to update them with a mobile-optimized interface
- And changes should synchronize with the main system

**Dependencies:**
- Mobile Application module

#### US-AAM-23: Export Asset Attribute Data
**As an** Asset Manager,  
**I want to** export asset attribute data to various formats (CSV, Excel),  
**So that** I can use the data in external systems or reports.

**Acceptance Criteria:**
- Given I am viewing the asset list or search results
- When I click "Export"
- Then I should be able to select which attributes to include
- And choose the export format
- And download the resulting file

**Dependencies:**
- Import/Export System

#### US-AAM-24: Import Asset Attribute Data
**As an** Asset Manager,  
**I want to** import asset attribute data from external files,  
**So that** I can efficiently update multiple assets from external sources.

**Acceptance Criteria:**
- Given I am on the asset management page
- When I click "Import"
- Then I should be able to upload a file in a supported format
- And map columns to asset attributes
- And validate the data before importing
- And see a summary of the import results

**Dependencies:**
- Import/Export System