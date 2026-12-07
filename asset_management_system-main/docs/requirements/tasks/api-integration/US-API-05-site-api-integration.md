# User Story: Site API Integration

As a frontend developer, I want to integrate the Site API endpoints with the frontend components so that users can view, create, update, and manage site data.

## Acceptance Criteria

1. The frontend should be able to fetch a list of sites from the backend API with filtering options
2. The frontend should be able to fetch a single site by ID
3. The frontend should be able to create a new site
4. The frontend should be able to update an existing site
5. The frontend should handle loading states and error messages appropriately
6. The frontend should implement proper validation for site data
7. The frontend should ensure sites are associated with the correct company, country, and state

## Backend Tasks

### API Endpoints (Already Implemented)

The following API endpoints are already implemented in the backend:

- `GET /api/v1/assets/sites/` - Get a list of sites with optional filtering
- `GET /api/v1/assets/sites/{id}/` - Get a single site by ID
- `POST /api/v1/assets/sites/` - Create a new site
- `PUT /api/v1/assets/sites/{id}/` - Update an existing site

### Data Schemas

Site model schema:
```json
{
  "id": "string (UUID)",
  "name": "string",
  "company": "string (UUID)",
  "companyDetail": {
    "id": "string (UUID)",
    "name": "string"
  },
  "addressLine1": "string",
  "addressLine2": "string (optional)",
  "city": "string",
  "zipCode": "string",
  "state": "string (UUID)",
  "stateDetail": {
    "id": "string (UUID)",
    "name": "string",
    "code": "string"
  },
  "country": "string (UUID)",
  "countryDetail": {
    "id": "string (UUID)",
    "name": "string",
    "code": "string"
  },
  "isActive": "boolean",
  "locationCount": "number",
  "createdAt": "datetime",
  "updatedAt": "datetime",
  "createdBy": {
    "id": "string (UUID)",
    "name": "string"
  }
}
```

Site input schema:
```json
{
  "name": "string",
  "company": "string (UUID)",
  "addressLine1": "string",
  "addressLine2": "string (optional)",
  "city": "string",
  "zipCode": "string",
  "state": "string (UUID)",
  "country": "string (UUID)",
  "isActive": "boolean (optional)"
}
```

## Frontend Tasks

### Redux Integration

1. Create a new Redux API slice for sites in `frontend/src/store/api/siteApi.ts`:
   - Implement API endpoints using RTK Query
   - Define types for request and response data
   - Implement proper error handling
   - Include filtering by company, country, and state

2. Add the site API slice to the Redux store in `frontend/src/store/index.ts`

### Service Integration

1. Update the existing site methods in `frontend/src/services/assetService.ts` to use the new Redux API slice:
   - `getSites`
   - `getSiteById`
   - `createSite`
   - `updateSite`

### Component Integration

1. Update the following components to use the Redux API slice:
   - `SiteList.tsx` - Fetch and display sites with filtering
   - `SiteDetail.tsx` - Fetch and display a single site
   - `SiteForm.tsx` - Create and update sites
   - `SiteHistory.tsx` - Display site history

2. Implement loading states and error handling in all components

3. Ensure site selection dropdowns in other components (like Location) are using the updated API integration

4. Add company, country, and state selection dropdowns in the site list and form components with proper cascading filters:
   - Country selection should filter available states
   - Company selection should be independent

### Testing

1. Write unit tests for the site API slice
2. Write integration tests for the site components

## Dependencies & Assumptions

### Prerequisites

- Backend API endpoints for sites are already implemented and working
- Frontend components for sites are already created but need to be connected to the API
- Company, Country, and State API integrations should be completed before this task

### Cross-team Dependencies

- None