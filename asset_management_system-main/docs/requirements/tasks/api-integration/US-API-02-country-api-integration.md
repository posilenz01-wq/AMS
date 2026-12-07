# User Story: Country API Integration

As a frontend developer, I want to integrate the Country API endpoints with the frontend components so that users can view, create, update, and manage country data.

## Acceptance Criteria

1. The frontend should be able to fetch a list of countries from the backend API
2. The frontend should be able to fetch a single country by ID
3. The frontend should be able to create a new country
4. The frontend should be able to update an existing country
5. The frontend should handle loading states and error messages appropriately
6. The frontend should implement proper validation for country data

## Backend Tasks

### API Endpoints (Already Implemented)

The following API endpoints are already implemented in the backend:

- `GET /api/v1/assets/countries/` - Get a list of countries with optional filtering
- `GET /api/v1/assets/countries/{id}/` - Get a single country by ID
- `POST /api/v1/assets/countries/` - Create a new country
- `PUT /api/v1/assets/countries/{id}/` - Update an existing country

### Data Schemas

Country model schema:
```json
{
  "id": "string (UUID)",
  "name": "string",
  "code": "string (3-character country code)",
  "isActive": "boolean",
  "createdAt": "datetime",
  "updatedAt": "datetime"
}
```

## Frontend Tasks

### Redux Integration

1. Create a new Redux API slice for countries in `frontend/src/store/api/countryApi.ts`:
   - Implement API endpoints using RTK Query
   - Define types for request and response data
   - Implement proper error handling

2. Add the country API slice to the Redux store in `frontend/src/store/index.ts`

### Service Integration

1. Update the existing country methods in `frontend/src/services/assetService.ts` to use the new Redux API slice:
   - `getCountries`
   - `getCountryById`
   - `createCountry`
   - `updateCountry`

### Component Integration

1. Update the following components to use the Redux API slice:
   - `CountryList.tsx` - Fetch and display countries
   - `CountryDetail.tsx` - Fetch and display a single country
   - `CountryForm.tsx` - Create and update countries
   - `CountryHistory.tsx` - Display country history

2. Implement loading states and error handling in all components

3. Ensure country selection dropdowns in other components (like State, Site) are using the updated API integration

### Testing

1. Write unit tests for the country API slice
2. Write integration tests for the country components

## Dependencies & Assumptions

### Prerequisites

- Backend API endpoints for countries are already implemented and working
- Frontend components for countries are already created but need to be connected to the API

### Cross-team Dependencies

- None