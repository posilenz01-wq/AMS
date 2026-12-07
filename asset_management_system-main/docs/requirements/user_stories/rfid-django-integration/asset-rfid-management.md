# Asset RFID Management User Stories

## US-RFID-DJANGO-11: Manual RFID EPC-ID Entry During Asset Creation/Editing

**As an** Asset Manager,  
**I want to** manually enter or edit RFID EPC-ID values during asset creation or editing,  
**So that** I can associate RFID tags with assets even when not using a handheld reader.

**Acceptance Criteria:**
- Given I am creating or editing an asset record in the system
- Then I should see a field to enter the RFID EPC-ID
- And the field should validate the EPC-ID format
- And the system should check for duplicate EPC-IDs
- And I should receive appropriate error messages for invalid entries
- When I save the asset record with a valid EPC-ID
- Then the system should store the association between the asset and the RFID tag
- And the system should maintain a history of EPC-ID changes
- And the system should log the user who made the change
- And the system should timestamp the association

**Dependencies:** None
**Priority:** High - Essential for manual asset-RFID association

## US-RFID-DJANGO-12: RFID-Asset Association Using Handheld Devices

**As a** Field Technician,  
**I want to** select an asset and scan an RFID tag using a handheld device to associate them,  
**So that** I can efficiently link assets to RFID tags in the field.

**Acceptance Criteria:**
- Given I am using a handheld device with the mobile application
- When I select an existing asset from the system
- Then I should be able to initiate an RFID scan
- And when I scan an RFID tag
- Then the system should associate the scanned EPC-ID with the selected asset
- And the system should validate the EPC-ID is not already associated with another asset
- And the system should confirm the successful association
- And the system should update the asset record with the new EPC-ID
- And the system should maintain a history of the association
- And the system should work in offline mode with later synchronization
- And the system should handle conflicts during synchronization

**Dependencies:** US-RFID-DJANGO-11
**Priority:** High - Critical for field operations

## US-RFID-DJANGO-13: Vehicle and RFID Association Management

**As an** Operations Manager,  
**I want to** maintain associations between vehicles and their RFID tags,  
**So that** I can track vehicle movements and associate them with asset transfers.

**Acceptance Criteria:**
- Given I am managing vehicle records in the system
- When I create or edit a vehicle record
- Then I should be able to associate an RFID EPC-ID with the vehicle
- And the system should validate the EPC-ID format
- And the system should check for duplicate EPC-IDs
- When I view a vehicle record
- Then I should see its associated RFID tag information
- And I should see a history of previous tag associations
- When I view an RFID tag record
- Then I should see if it's associated with a vehicle
- And I should be able to search vehicles by their RFID EPC-ID
- And I should be able to generate reports of vehicle-RFID associations

**Dependencies:** US-RFID-DJANGO-11
**Priority:** High - Essential for vehicle tracking

## US-RFID-DJANGO-14: Match Vehicle EPC-ID with Open Asset Transfers

**As a** System Administrator,  
**I want to** automatically match vehicle EPC-IDs detected by fixed RFID readers with open asset transfer requests,  
**So that** asset transfers can be automatically updated when vehicles pass through checkpoints.

**Acceptance Criteria:**
- Given I have configured the system
- When a fixed RFID reader detects a vehicle's EPC-ID
- Then the system should identify the vehicle from the EPC-ID
- And the system should check for any open asset transfer requests associated with that vehicle
- And if an open transfer is found, the system should update its status appropriately
- And the system should record the checkpoint location and timestamp
- And the system should validate the transfer against expected routes
- And the system should flag any unexpected vehicle movements
- And the system should handle multiple transfers associated with the same vehicle
- And the system should provide configurable rules for status updates
- And the system should notify relevant personnel of status changes

**Dependencies:** US-RFID-DJANGO-13, US-RFID-MIDDLEWARE-05
**Priority:** High - Critical for automated transfer tracking