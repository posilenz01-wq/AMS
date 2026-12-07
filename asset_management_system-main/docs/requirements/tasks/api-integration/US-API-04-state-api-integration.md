# User Story: State API Integration

As a frontend developer, I want to integrate the State API endpoints with the frontend components so that users can view, create, update, and manage state/province data.

## Acceptance Criteria

1. The frontend should be able to fetch a list of states from the backend API with filtering by country
2. The frontend should be able to fetch a single state by ID
3. The frontend should be able to create a new state
4. The frontend should be able to update an existing state
5. The frontend should handle loading states and error messages appropriately
6. The frontend should implement proper validation for state data
7. The frontend should ensure states are associated with the correct country

## Backend Tasks

### API Endpoints (Already Implemented)

The following API endpoints are already implemented in the backend:

- `GET /api/v1/assets/states/` - Get a list of states with optional filtering by country
- `GET /api/v1/assets/states/{id}/` - Get a single state by ID
- `POST /api/v1/assets/states/` - Create a new state
- `PUT /api/v1/assets/states/{id}/` - Update an existing state

### Data Schemas

State model schema:
```json
{
  "id": "string (UUID)",
  "name": "string",
  "code": "string",
  "country": "string (UUID)",
  "countryDetail": {
    "id": "string (UUID)",
    "name": "string",
    "code": "string"
  },
  "isActive": "boolean",
  "createdAt": "datetime",
  "updatedAt": "datetime"
}
```

## Frontend Tasks

### Redux Integration

1. Create a new Redux API slice for states in `frontend/src/store/api/stateApi.ts`:
   - Implement API endpoints using RTK Query
   - Define types for request and response data
   - Implement proper error handling
   - Include filtering by country ID

2. Add the state API slice to the Redux store in `frontend/src/store/index.ts`

### Service Integration

1. Update the existing state methods in `frontend/src/services/assetService.ts` to use the new Redux API slice:
   - `getStates`
   - `getStateById`
   - `createState`
   - `updateState`

### Component Integration

1. Update the following components to use the Redux API slice:
   - `StateList.tsx` - Fetch and display states with country filtering
   - `StateDetail.tsx` - Fetch and display a single state
   - `StateForm.tsx` - Create and update states
   - `StateHistory.tsx` - Display state history

2. Implement loading states and error handling in all components

3. Ensure state selection dropdowns in other components (like Site) are using the updated API integration and are filtered by the selected country

4. Add country selection dropdown in the state list and form components to filter states by country

### Testing

1. Write unit tests for the state API slice
2. Write integration tests for the state components

## Dependencies & Assumptions

### Prerequisites

- Backend API endpoints for states are already implemented and working
- Frontend components for states are already created but need to be connected to the API
- Country API integration should be completed before this task

### Cross-team Dependencies

- None