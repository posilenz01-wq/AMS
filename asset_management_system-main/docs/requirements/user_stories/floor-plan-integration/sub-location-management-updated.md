# Sub-Location Management User Stories (Updated - Based on Current Implementation)

This document contains updated user stories for sub-location polygon drawing and asset assignment functionality based on the actual implemented system as of February 2026.

## US-FPI-05: Advanced Polygon Drawing and Sub-Location Mapping

**As a** facility manager,  
**I want to** draw and manage complex polygons on floor plans to mark sub-locations with advanced editing capabilities,  
**So that** I can create detailed spatial organization and support sophisticated asset management workflows.

### Acceptance Criteria

**Given** I have a floor plan associated with a location  
**When** I want to mark sub-locations  
**Then** I should be able to:
- Select sub-locations from the existing AMS location hierarchy
- Draw complex polygons using multiple drawing tools (rectangle, square, circle, freehand)
- Create polygons with multiple vertices and complex shapes
- See real-time visual feedback during polygon creation
- Name, label, and style polygons with custom colors and properties
- Save polygon associations with selected sub-locations

**Given** I am drawing polygons for sub-locations  
**When** I create polygon boundaries  
**Then** the system should enforce these advanced rules:
- Only sub-locations under the current location hierarchy can be marked
- Support nested polygon hierarchies with parent-child relationships
- Validate polygon containment within parent location boundaries
- Prevent overlapping polygons at the same hierarchy level
- Each sub-location can have one polygon per floor plan with version control
- Maintain polygon geometry integrity and spatial relationships

**Given** I have multiple sub-locations in complex hierarchies  
**When** I work with nested structures  
**Then** I should be able to:
- Draw parent location polygons with child polygon containment
- Maintain proper hierarchy relationships automatically
- Validate spatial relationships in real-time
- Handle complex organizational structures with multiple levels
- Support polygon inheritance and property cascading

**Given** I want to modify existing polygons  
**When** I edit sub-location boundaries  
**Then** I should be able to:
- Select polygons with advanced selection tools
- Modify polygon shapes using drag-and-drop handles
- Add, remove, and reposition polygon vertices
- Resize polygons while maintaining geometric constraints
- Delete polygons with impact analysis and confirmation
- Undo/redo polygon operations with comprehensive history
- Validate modifications against hierarchy and spatial rules
- Automatically reposition affected assets within modified boundaries

### Dependencies
- Advanced polygon drawing and editing libraries
- Spatial geometry calculation and validation systems
- Integration with comprehensive AMS location hierarchy
- Real-time asset position tracking and management
- Multi-user collaboration and conflict resolution

### Priority
**High** - Critical for sophisticated spatial organization

---

## US-FPI-06: Intelligent Asset Association and Positioning

**As an** asset manager,  
**I want to** automatically and manually manage asset positions within sub-location polygons with intelligent positioning algorithms,  
**So that** I can maintain accurate asset visualization and support efficient asset management workflows.

### Acceptance Criteria

**Given** I have marked sub-locations with polygons on a floor plan  
**When** assets are assigned to those sub-locations in AMS  
**Then** the system should:
- Automatically display all assets mapped to sub-locations within polygon boundaries
- Use intelligent positioning algorithms to distribute assets evenly
- Show assets with appropriate icons, colors, and visual indicators based on type and status
- Update asset positions in real-time when sub-location assignments change
- Maintain synchronization between AMS location data and floor plan display
- Support asset clustering in high-density areas

**Given** assets are displayed within sub-location polygons  
**When** I view the floor plan  
**Then** I should be able to see:
- All assets clearly marked with distinct visual representations
- Different asset types distinguished by customizable icons and colors
- Asset status indicators (active, inactive, maintenance, mislocated)
- Asset markers appropriately sized and positioned for optimal visibility
- Clear visual separation between assets in different sub-locations
- Asset density indicators and clustering for crowded areas

**Given** I want to reposition asset markers within sub-locations  
**When** I move asset markers  
**Then** I should be able to:
- Drag asset markers to different positions within the same sub-location polygon
- Use snap-to-grid functionality for precise positioning
- Prevent moving assets outside their assigned sub-location boundaries
- Save custom positions with manual positioning flags
- Maintain asset sub-location assignments in AMS
- Batch reposition multiple assets simultaneously
- Apply intelligent auto-positioning algorithms when needed

**Given** assets are not assigned to any marked sub-location  
**When** I view the floor plan  
**Then** the system should:
- Display unassigned assets at a central location marker
- Clearly distinguish between assigned and unassigned assets
- Provide drag-and-drop assignment to appropriate sub-locations
- Show a comprehensive list of unassigned assets with search and filter capabilities
- Support bulk assignment operations for multiple assets
- Provide assignment recommendations based on asset properties

### Dependencies
- Integration with comprehensive AMS asset management system
- Real-time data synchronization and event processing
- Advanced asset positioning and clustering algorithms
- Drag-and-drop functionality with spatial validation
- Performance optimization for large asset datasets

### Priority
**High** - Critical for accurate asset visualization and management

---

## US-FPI-07: Comprehensive Asset Information and Interaction

**As a** facility user,  
**I want to** access detailed asset information and perform management actions directly from floor plan visualizations,  
**So that** I can efficiently manage assets without leaving the spatial context.

### Acceptance Criteria

**Given** I am viewing a floor plan with asset markers  
**When** I hover over an asset marker  
**Then** a comprehensive popup should display showing:
- Asset ID, name, and description
- Asset image/photo (with fallback for missing images)
- Current owner and custodian information
- Location and sub-location details
- Department and cost center assignments
- Asset status and condition information
- Last maintenance date and next scheduled maintenance
- Asset value and depreciation information

**Given** the asset popup is displayed  
**When** I interact with the popup  
**Then** I should be able to:
- View information in a well-formatted, responsive layout
- See the popup positioned intelligently to avoid screen edges
- Access quick action buttons for common operations
- Navigate to detailed asset management screens
- Close the popup by clicking elsewhere or using keyboard shortcuts
- Pin the popup for persistent display while working

**Given** an asset has incomplete or missing information  
**When** I hover over the asset marker  
**Then** the popup should:
- Display all available information fields
- Show appropriate indicators for missing or incomplete data
- Provide links to update missing information
- Maintain consistent formatting regardless of data completeness
- Still provide core identification and location information

**Given** I am viewing assets on mobile or tablet devices  
**When** I interact with asset markers  
**Then** the system should:
- Display touch-friendly popups with appropriate sizing
- Support tap-to-show and tap-elsewhere-to-hide interactions
- Provide swipe gestures for additional information
- Format content appropriately for smaller screens
- Maintain full functionality across device types

**Given** I need to perform asset management actions  
**When** I interact with assets on the floor plan  
**Then** I should be able to:
- Access context menus with relevant actions
- Initiate asset transfers, maintenance requests, or updates
- Create work orders or service requests directly
- Add notes, comments, or observations
- Update asset status or condition information
- Generate reports or export asset information

### Dependencies
- Integration with comprehensive asset management system
- Responsive UI components and popup libraries
- Image storage and display capabilities
- Mobile-optimized interaction patterns
- Real-time data access and update capabilities

### Priority
**High** - Essential for efficient asset information access and management

---

## US-FPI-08: Advanced Sub-Location Management and Data Integrity

**As a** facility manager,  
**I want to** manage sub-location polygons with advanced operations and maintain data integrity across system changes,  
**So that** I can handle complex facility changes and ensure consistent spatial organization.

### Acceptance Criteria

**Given** I need to remove sub-location markers from floor plans  
**When** I delete sub-location polygons  
**Then** the system should:
- Provide detailed impact analysis before deletion
- Show all affected assets and their proposed new positions
- Move affected assets to appropriate parent location markers
- Maintain asset sub-location assignments in AMS (visual removal only)
- Provide comprehensive confirmation dialogs with impact details
- Log all deletion actions with detailed audit trails
- Support bulk deletion operations with batch impact analysis

**Given** sub-locations are modified or deleted in the AMS system  
**When** location changes are synchronized with floor plans  
**Then** the system should:
- Automatically detect and process location hierarchy changes
- Remove corresponding polygons for deleted sub-locations
- Update polygon associations for modified sub-locations
- Reposition affected assets according to new hierarchy rules
- Maintain data consistency between AMS and floor plan systems
- Provide notifications and reports of synchronization activities

**Given** I want to validate and maintain sub-location assignments  
**When** I review floor plan organization  
**Then** I should be able to:
- View comprehensive validation reports for floor plan consistency
- Identify sub-locations that exist in AMS but are not marked on floor plans
- See detailed lists of unmarked sub-locations with assignment recommendations
- Access guided workflows to mark previously unmarked sub-locations
- Validate polygon hierarchy integrity and spatial relationships
- Generate compliance and organization reports

**Given** I manage complex facility changes  
**When** organizational restructuring occurs  
**Then** the system should:
- Support bulk polygon operations for large-scale changes
- Provide change impact analysis and preview capabilities
- Handle complex hierarchy modifications with validation
- Maintain historical data and change tracking
- Support rollback operations for incorrect changes
- Provide migration tools for facility reorganization

### Dependencies
- Integration with comprehensive AMS location management system
- Advanced data synchronization and change detection mechanisms
- Comprehensive audit logging and history tracking systems
- Validation and consistency checking algorithms
- Bulk operation processing and impact analysis capabilities

### Priority
**Medium** - Important for maintaining data integrity and supporting complex facility management

---

## US-FPI-09: RFID Integration and Real-Time Asset Tracking

**As an** asset manager,  
**I want to** integrate RFID data with floor plan polygons for real-time asset tracking and mislocation detection,  
**So that** I can maintain accurate asset positions and quickly identify and resolve location discrepancies.

### Acceptance Criteria

**Given** I have floor plans with defined sub-location polygons  
**When** RFID events are received from the middleware  
**Then** the system should:
- Process RFID events and associate them with floor plan locations
- Update asset positions in real-time based on RFID reader locations
- Detect mislocations by comparing RFID data with expected asset positions
- Highlight mislocated assets with distinct visual indicators
- Track asset movement patterns and generate movement history
- Provide real-time notifications for significant location changes

**Given** assets are detected as mislocated  
**When** mislocation events occur  
**Then** the system should:
- Display mislocated assets with prominent visual indicators (red highlighting, warning icons)
- Provide detailed mislocation information including expected vs. actual location
- Show mislocation duration and frequency statistics
- Generate automated alerts and notifications to relevant personnel
- Support manual verification and correction workflows
- Track mislocation resolution time and effectiveness

**Given** I need to analyze RFID integration data  
**When** I review asset tracking information  
**Then** I should be able to:
- View real-time asset positions overlaid on floor plans
- Access comprehensive movement history and pattern analysis
- Generate reports on asset utilization, movement frequency, and location accuracy
- Identify trends, bottlenecks, and optimization opportunities
- Export RFID data and analytics for external analysis
- Configure RFID integration parameters and thresholds

**Given** RFID readers are positioned throughout the facility  
**When** reader data is processed  
**Then** the system should:
- Map RFID reader locations to floor plan coordinates
- Associate reader coverage areas with sub-location polygons
- Handle multiple readers and overlapping coverage areas
- Process reader data with appropriate filtering and validation
- Support different reader types and configurations
- Maintain reader status and health monitoring

### Dependencies
- Integration with RFID middleware and event processing systems
- Real-time data processing and event streaming capabilities
- Advanced spatial calculation and mislocation detection algorithms
- Notification and alerting infrastructure
- Comprehensive reporting and analytics systems

### Priority
**High** - Critical for real-time asset management and location accuracy

---

## US-FPI-10: Performance Optimization and Scalability

**As a** system administrator,  
**I want to** ensure floor plan systems perform efficiently with large datasets and concurrent users,  
**So that** the system remains responsive and usable as facility complexity and user base grow.

### Acceptance Criteria

**Given** floor plans contain large numbers of assets and polygons  
**When** users interact with the system  
**Then** the system should:
- Maintain responsive performance with thousands of assets per floor plan
- Use efficient rendering techniques including virtualization and clustering
- Implement progressive loading for large datasets
- Cache frequently accessed data for optimal performance
- Support efficient spatial queries and calculations
- Provide performance monitoring and optimization tools

**Given** multiple users are working with floor plans simultaneously  
**When** concurrent access occurs  
**Then** the system should:
- Handle multiple concurrent users without performance degradation
- Implement efficient real-time update mechanisms
- Use optimistic locking and conflict resolution for concurrent edits
- Provide user presence indicators and collaboration features
- Maintain data consistency across concurrent operations
- Scale horizontally to support increased user loads

**Given** the system processes large volumes of RFID and asset data  
**When** real-time updates are required  
**Then** the system should:
- Process high-frequency RFID events efficiently
- Use event streaming and batch processing for optimal performance
- Implement intelligent update strategies to minimize unnecessary operations
- Provide configurable update frequencies and thresholds
- Support data archiving and cleanup for historical information
- Monitor system performance and provide alerting for issues

### Dependencies
- High-performance database systems with spatial indexing
- Efficient caching and data storage strategies
- Real-time event processing and streaming infrastructure
- Performance monitoring and optimization tools
- Scalable architecture supporting horizontal scaling

### Priority
**Medium** - Important for system scalability and user experience

---

## Implementation Notes

### Current System Architecture

The sub-location management system has been implemented with sophisticated capabilities:

1. **Advanced Polygon Management**: 
   - [`FloorPlanPolygon`](backend/apps/floor_plans/models/base.py:1) model with comprehensive spatial data
   - Complex polygon editing with [`FloorPlanEditor`](frontend/src/components/floorPlans/FloorPlanEditor/FloorPlanEditor.tsx:1)
   - Real-time validation and spatial calculations

2. **Asset Integration**:
   - [`FloorPlanAssetPosition`](backend/apps/floor_plans/models/base.py:1) for precise asset positioning
   - Real-time synchronization with asset management system
   - Intelligent positioning algorithms and clustering

3. **RFID Integration**:
   - Comprehensive RFID event processing and mislocation detection
   - Real-time asset tracking with visual indicators
   - Integration with RFID middleware for live data streams

### Technical Capabilities

- **Spatial Calculations**: Advanced geometric algorithms for polygon containment and validation
- **Real-Time Updates**: WebSocket-based real-time collaboration and data synchronization
- **Performance Optimization**: Efficient rendering with virtualization and caching
- **Multi-Tenant Security**: Company-based data isolation and role-based permissions

### Integration Points

- **Asset Management System**: Real-time bidirectional synchronization
- **Location Hierarchy**: Deep integration with organizational structure
- **RFID Middleware**: Event-driven asset tracking and mislocation detection
- **Document Service**: Advanced file processing and storage management

### Future Enhancement Opportunities

- **AI-Powered Asset Positioning**: Machine learning algorithms for optimal asset placement
- **Predictive Analytics**: Asset movement prediction and optimization recommendations
- **Advanced Collaboration**: Video conferencing integration and enhanced real-time collaboration
- **Mobile Optimization**: Native mobile applications for field operations
- **IoT Integration**: Integration with additional sensor types beyond RFID