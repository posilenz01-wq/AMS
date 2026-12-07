# Floor Plan Integration User Stories (Updated)

This document contains updated user stories for the Floor Plan Integration epic based on the new functional requirements v0.3, focusing on core functionality for floor plan upload, sub-location marking, and asset visualization.

## Overview

The Floor Plan Integration module enables spatial awareness of asset locations through interactive floor plans with polygon-based sub-location marking and basic asset visualization. This updated scope focuses on essential functionality for the initial release.

## User Story Categories

### [Floor Plan Import and Management](floor-plan-import-management-updated.md)
User stories covering floor plan import capabilities (PDF/JPG only), interactive mapping, and basic metadata management.

### [Sub-Location Management](sub-location-management-updated.md)
User stories covering polygon-based sub-location marking, asset association, and basic asset information display.

### [RFID Integration and Mislocated Assets](rfid-mislocated-assets-updated.md)
User stories covering RFID-based mislocation detection and visual highlighting of mislocated assets.

## Key Stakeholders

- **Facility Managers**: Primary users for floor plan management and sub-location marking
- **Asset Managers**: Users for asset location visualization and mislocation resolution
- **Operations Managers**: Users for monitoring mislocated assets and maintaining location accuracy
- **System Administrators**: Users for RFID integration, access control, and system configuration

## Dependencies

- Asset Management System (existing [`Asset`](../../../../backend/apps/assets/models.py:13) model)
- Location Management System (existing [`Location`](../../../../backend/apps/master/models.py) model)
- RFID Integration System (for mislocation detection)
- User Management and Authentication System

## Implementation Priority

1. **High Priority**: Floor Plan Import (PDF/JPG), Interactive Mapping, Sub-Location Polygon Marking, Asset Association
2. **Medium Priority**: RFID Integration, Mislocated Asset Highlighting, Access Control
3. **Low Priority**: Advanced reporting, analytics (deferred to future releases)

## Scope Changes from Previous Version

### **Removed Features (Not in New Requirements):**
- Multiple file format support (now only PDF/JPG)
- Multi-layer management (explicitly excluded)
- 3D and satellite view modes
- Version control and historical tracking
- Advanced annotations and document management
- Real-time movement tracking and playback
- Multi-floor coordination
- Advanced analytics and custom reporting
- Mobile integration
- API and third-party integrations
- Workflow integration
- Advanced security features

### **Simplified Features:**
- **File Upload**: Restricted to PDF and JPG with specific size/resolution requirements
- **Asset Display**: Basic hover popup with predefined fields only
- **RFID Integration**: Focused on mislocation detection rather than full tracking
- **Layer Management**: Single markup layer only
- **Access Control**: Basic permission-based access aligned with existing AMS permissions

### **New Focus Areas:**
- **Polygon-based Sub-Location Marking**: Drawing polygons to represent sub-locations
- **Hierarchical Polygon Rules**: Parent-child relationships and boundary validation
- **Asset Auto-Association**: Automatic display of assets within their assigned sub-location polygons
- **Mislocation Highlighting**: Visual indicators for assets detected in wrong locations

## Technical Constraints

- **File Formats**: PDF and JPG only
- **File Size**: 100 KB to 5 MB
- **Image Resolution**: Minimum 1200 px (width and height)
- **Layer Support**: Single markup layer (no multi-layer support)
- **View Modes**: 2D view only (no 3D, satellite, or map integration)

## Success Criteria

1. **Core Functionality**: Users can upload floor plans, mark sub-locations with polygons, and view associated assets
2. **Location Accuracy**: System can detect and highlight mislocated assets using RFID integration
3. **User Experience**: Intuitive polygon drawing and asset visualization with basic interaction controls
4. **Data Integrity**: Proper synchronization between AMS location hierarchy and floor plan representations
5. **Performance**: Smooth navigation and interaction with floor plans up to 5 MB in size