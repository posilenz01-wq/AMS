# User Story: Location API Integration

As a frontend developer, I want to integrate the Location API endpoints with the frontend components so that users can view, create, update, and manage location data including location hierarchies.

## Acceptance Criteria

1. The frontend should be able to fetch a list of locations from the backend API with filtering options
2. The frontend should be able to fetch a single location by ID
3. The frontend should be able to create a new location
4. The frontend should be able to update an existing location
5. The frontend should be able to fetch and display the location hierarchy
6. The frontend should be able to fetch assets associated with a location
7. The frontend should handle loading states and error messages appropriately
8. The frontend should implement proper validation for location data
9. The frontend should ensure locations are associated with the correct site and parent location

## Backend Tasks

### API Endpoints (Already Implemented)

The following API endpoints are already implemented in the backend:

- `GET /api/v1/assets/locations/` - Get a list of locations with optional filtering
- `GET /api/v1/assets/locations/{id}/` - Get a single location by ID
- `POST /api/v1/assets/locations/` - Create a new location
- `PUT /api/v1/assets/locations/{id}/` - Update an existing location
- `GET /api/v1/assets/locations/hierarchy/` - Get the location hierarchy
- `GET /api/v1/assets/locations/{id}/assets/` - Get assets associated with a location

### Data Schemas

Location model schema:
```json
{
  "id": "string (UUID)",
  "name": "string",
  "site": "string (UUID)",
  "siteDetail": {
    "id": "string (UUID)",
    "name": "string"
  },
  "locationType": "string",
  "description": "string (optional)",
  "parentLocation": "string (UUID, optional)",
  "parentLocationDetail": {
    "id": "string (UUID)",
    "name": "string",
    "locationType": "string"
  },
  "location_hierarchy": "string (optional)",
  "isActive": "boolean",
  "childCount": "number",
  "assetCount": "number",
  "createdAt": "datetime",
  "updatedAt": "datetime",
  "createdBy": {
    "id": "string (UUID)",
    "name": "string"
  }
}
```

Location input schema:
```json
{
  "name": "string",
  "site": "string (UUID)",
  "locationType": "string",
  "description": "string (optional)",
  "parentLocation": "string (UUID, optional)",
  "isActive": "boolean (optional)"
}
```

Location hierarchy node schema:
```json
{
  "id": "string (UUID)",
  "name": "string",
  "site": "string (UUID)",
  "siteDetail": {
    "id": "string (UUID)",
    "name": "string"
  },
  "locationType": "string",
  "description": "string (optional)",
  "isActive": "boolean",
  "children": "LocationHierarchyNode[]"
}
```

## Frontend Tasks

### Redux Integration

1. Create a new Redux API slice for locations in `frontend/src/store/api/locationApi.ts`:
   - Implement API endpoints using RTK Query
   - Define types for request and response data
   - Implement proper error handling
   - Include filtering by site and parent location
   - Include the location hierarchy endpoint
   - Include the location assets endpoint

2. Add the location API slice to the Redux store in `frontend/src/store/index.ts`

### Service Integration

1. Update the existing location methods in `frontend/src/services/assetService.ts` to use the new Redux API slice:
   - `getLocations`
   - `getLocationById`
   - `createLocation`
   - `updateLocation`
   - `getLocationHierarchy`
   - `getLocationAssets`
   - `getAllLocations`
   - `getLocationsByHierarchy`

### Component Integration

1. Update the following components to use the Redux API slice:
   - `LocationList.tsx` - Fetch and display locations with filtering
   - `LocationDetail.tsx` - Fetch and display a single location
   - `LocationForm.tsx` - Create and update locations
   - `LocationHierarchy.tsx` - Display location hierarchy
   - `LocationHistory.tsx` - Display location history

2. Implement loading states and error handling in all components

3. Ensure location selection dropdowns in other components (like Asset) are using the updated API integration

4. Add site selection dropdown in the location list and form components

5. Add parent location selection dropdown in the location form component that is filtered by the selected site

### Testing

1. Write unit tests for the location API slice
2. Write integration tests for the location components

## Dependencies & Assumptions

### Prerequisites

- Backend API endpoints for locations are already implemented and working
- Frontend components for locations are already created but need to be connected to the API
- Site API integration should be completed before this task

### Cross-team Dependencies

- None