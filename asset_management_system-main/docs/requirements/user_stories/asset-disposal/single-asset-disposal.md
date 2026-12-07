# Single Asset Disposal User Stories

This document contains user stories for the Single Asset Disposal features in the Asset Management System.

## [F-ADP-05]: Asset Search and Selection

### User Story 1: Search for Assets to Dispose
**As a** user with disposal permissions,  
**I want to** search for assets by code or name,  
**So that** I can find specific assets to dispose of.

**Acceptance Criteria:**
- Given I am on the asset disposal screen
- When I enter an asset code or name in the search field
- Then the system should display matching assets
- And the search should support partial matching
- And the results should be displayed in a clear, organized format
- And already disposed assets should not appear in the results

### User Story 2: Select Asset for Disposal
**As a** user initiating a disposal,  
**I want to** select an asset from search results,  
**So that** I can begin the disposal process for that specific asset.

**Acceptance Criteria:**
- Given I have searched for assets
- When I select an asset from the results
- Then the system should highlight the selected asset
- And the disposal form should be populated with the asset's information
- And I should receive clear visual confirmation of my selection
- And the system should prevent selection of already disposed assets

## [F-ADP-06]: Asset Details Display

### User Story 1: View Asset Information
**As a** user disposing of an asset,  
**I want to** see comprehensive asset details,  
**So that** I can verify I'm disposing of the correct asset.

**Acceptance Criteria:**
- Given I have selected an asset for disposal
- When the disposal form loads
- Then I should see the asset's category, location, and department
- And the information should be automatically populated
- And the details should be current and accurate
- And the information should be presented in a clear, readable format

### User Story 2: Verify Asset Identity
**As a** user disposing of an asset,  
**I want to** view identifying information about the asset,  
**So that** I can confirm it's the exact asset I intend to dispose of.

**Acceptance Criteria:**
- Given I am viewing the asset disposal form
- When I review the asset details
- Then I should see unique identifying information (serial numbers, tags, etc.)
- And I should see visual indicators (if available) to help identify the asset
- And the system should display any special notes or flags about the asset
- And I should be able to access additional asset details if needed

## [F-ADP-07]: Disposal Reason Management

### User Story 1: Select Disposal Reason
**As a** user disposing of an asset,  
**I want to** select a reason for disposal from a standardized list,  
**So that** I can document why the asset is being removed.

**Acceptance Criteria:**
- Given I am completing a disposal form
- When I need to specify a reason
- Then I should see a dropdown list of standard disposal reasons
- And the reasons should be clearly defined and cover common scenarios
- And I should be required to select a reason before proceeding
- And the selected reason should be saved with the disposal record

### User Story 2: Understand Reason Options
**As a** user disposing of an asset,  
**I want to** understand the available disposal reason options,  
**So that** I can select the most appropriate reason.

**Acceptance Criteria:**
- Given I am selecting a disposal reason
- When I view the reason dropdown
- Then each reason should have a clear, descriptive label
- And help text should be available to explain each reason if needed
- And the system should indicate which reasons are appropriate for different scenarios
- And the interface should explain the importance of selecting an accurate reason

## [F-ADP-08]: Financial Information Recording

### User Story 1: Record Sold Value
**As a** user disposing of an asset,  
**I want to** record the sold value of the asset,  
**So that** I can document the financial outcome of the disposal.

**Acceptance Criteria:**
- Given I am completing a disposal form
- When I enter the sold value
- Then the system should accept and validate the input
- And the value should be displayed in the appropriate currency format
- And the system should validate that the value is within reasonable ranges
- And the entered value should be saved with the disposal record

### User Story 2: View Financial Calculations
**As a** user disposing of an asset,  
**I want to** see purchase value, depreciation, and price difference calculations,  
**So that** I can understand the financial impact of the disposal.

**Acceptance Criteria:**
- Given I have entered the sold value
- When the system processes this information
- Then I should see the original purchase value displayed
- And I should see the accumulated depreciation value
- And the system should calculate and display the price difference
- And the calculations should follow standard accounting principles
- And the interface should clearly distinguish between entered and calculated values

## [F-ADP-09]: Disposal Comments

### User Story 1: Add Disposal Comments
**As a** user disposing of an asset,  
**I want to** add comments to the disposal record,  
**So that** I can provide additional context and information.

**Acceptance Criteria:**
- Given I am completing a disposal form
- When I enter text in the comments field
- Then the system should save the comments with the disposal record
- And the comments field should support sufficient text length
- And the entered comments should be displayed in disposal history and reports
- And the interface should clearly indicate the purpose of the comments field

### User Story 2: Format Comment Text
**As a** user adding disposal comments,  
**I want to** format my text appropriately,  
**So that** the information is clear and well-organized.

**Acceptance Criteria:**
- Given I am entering disposal comments
- When I format the text (line breaks, lists, etc.)
- Then the system should preserve my formatting
- And the comments should be displayed with the formatting intact
- And the interface should provide guidance on supported formatting options
- And the system should ensure formatted text displays correctly in all views

## [F-ADP-10]: Disposal Date Specification

### User Story 1: Specify Disposal Date
**As a** user disposing of an asset,  
**I want to** specify the date when the asset was or will be disposed,  
**So that** I can accurately record the timing of the disposal.

**Acceptance Criteria:**
- Given I am completing a disposal form
- When I need to specify the disposal date
- Then I should see a date picker control
- And the date picker should allow selection of current and future dates
- And the selected date should be validated to prevent impossible values
- And the date should be saved in a standardized format with the disposal record

### User Story 2: Use Default Current Date
**As a** user disposing of an asset today,  
**I want to** have the current date pre-selected,  
**So that** I can complete the form more efficiently.

**Acceptance Criteria:**
- Given I am completing a disposal form
- When the date field is displayed
- Then the current date should be pre-selected by default
- And I should still be able to change the date if needed
- And the interface should clearly indicate that the current date is pre-selected
- And the system should validate any date changes I make

## [F-ADP-11]: Supporting Documentation Upload

### User Story 1: Upload Disposal Documents
**As a** user disposing of an asset,  
**I want to** upload supporting documents,  
**So that** I can provide evidence or authorization for the disposal.

**Acceptance Criteria:**
- Given I am completing a disposal form
- When I need to attach supporting documents
- Then I should see an interface for uploading files
- And I should be able to upload multiple documents if needed
- And the system should accept common file formats (PDF, DOC, JPG, etc.)
- And uploaded documents should be securely stored and linked to the disposal record

### User Story 2: Manage Uploaded Documents
**As a** user disposing of an asset,  
**I want to** view and manage my uploaded documents,  
**So that** I can ensure the correct files are attached before submission.

**Acceptance Criteria:**
- Given I have uploaded documents to a disposal request
- When I review the uploaded files
- Then I should see a list of all uploaded documents with file names
- And I should be able to delete documents if needed before submission
- And I should see clear indications of file size limits and supported formats
- And the system should validate that uploads are complete and not corrupted