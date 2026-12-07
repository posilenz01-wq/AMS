# User Story: Industry API Integration

As a frontend developer, I want to integrate the Industry API endpoints with the frontend components so that users can view, create, update, and manage industry data.

## Acceptance Criteria

1. The frontend should be able to fetch a list of industries from the backend API
2. The frontend should be able to fetch a single industry by ID
3. The frontend should be able to create a new industry
4. The frontend should be able to update an existing industry
5. The frontend should handle loading states and error messages appropriately
6. The frontend should implement proper validation for industry data

## Backend Tasks

### API Endpoints (Already Implemented)

The following API endpoints are already implemented in the backend:

- `GET /api/v1/assets/industries/` - Get a list of industries with optional filtering
- `GET /api/v1/assets/industries/{id}/` - Get a single industry by ID
- `POST /api/v1/assets/industries/` - Create a new industry
- `PUT /api/v1/assets/industries/{id}/` - Update an existing industry

### Data Schemas

Industry model schema:
```json
{
  "id": "string (UUID)",
  "name": "string",
  "description": "string (optional)",
  "isActive": "boolean",
  "createdAt": "datetime",
  "updatedAt": "datetime"
}
```

## Frontend Tasks

### Redux Integration

1. Create a new Redux API slice for industries in `frontend/src/store/api/industryApi.ts`:
   - Implement API endpoints using RTK Query
   - Define types for request and response data
   - Implement proper error handling

2. Add the industry API slice to the Redux store in `frontend/src/store/index.ts`

### Service Integration

1. Update the existing industry methods in `frontend/src/services/assetService.ts` to use the new Redux API slice:
   - `getIndustries`
   - `getIndustryById`
   - `createIndustry`
   - `updateIndustry`

### Component Integration

1. Update the following components to use the Redux API slice:
   - `IndustryList.tsx` - Fetch and display industries
   - `IndustryDetail.tsx` - Fetch and display a single industry
   - `IndustryForm.tsx` - Create and update industries
   - `IndustryHistory.tsx` - Display industry history

2. Implement loading states and error handling in all components

### Testing

1. Write unit tests for the industry API slice
2. Write integration tests for the industry components

## Dependencies & Assumptions

### Prerequisites

- Backend API endpoints for industries are already implemented and working
- Frontend components for industries are already created but need to be connected to the API

### Cross-team Dependencies

- None