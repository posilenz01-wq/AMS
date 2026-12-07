# User Story: Company API Integration

As a frontend developer, I want to integrate the Company API endpoints with the frontend components so that users can view, create, update, and manage company data including company hierarchies.

## Acceptance Criteria

1. The frontend should be able to fetch a list of companies from the backend API with filtering options
2. The frontend should be able to fetch a single company by ID
3. The frontend should be able to create a new company
4. The frontend should be able to update an existing company
5. The frontend should be able to fetch and display the company hierarchy
6. The frontend should handle loading states and error messages appropriately
7. The frontend should implement proper validation for company data

## Backend Tasks

### API Endpoints (Already Implemented)

The following API endpoints are already implemented in the backend:

- `GET /api/v1/assets/companies/` - Get a list of companies with optional filtering
- `GET /api/v1/assets/companies/{id}/` - Get a single company by ID
- `POST /api/v1/assets/companies/` - Create a new company
- `PUT /api/v1/assets/companies/{id}/` - Update an existing company
- `GET /api/v1/assets/companies/hierarchy/` - Get the company hierarchy

### Data Schemas

Company model schema:
```json
{
  "id": "string (UUID)",
  "name": "string",
  "description": "string (optional)",
  "industry": "string (UUID, optional)",
  "industryDetail": {
    "id": "string (UUID)",
    "name": "string"
  },
  "parentCompany": "string (UUID, optional)",
  "parentCompanyDetail": {
    "id": "string (UUID)",
    "name": "string"
  },
  "isActive": "boolean",
  "childCount": "number",
  "createdAt": "datetime",
  "updatedAt": "datetime"
}
```

Company hierarchy node schema:
```json
{
  "id": "string (UUID)",
  "name": "string",
  "description": "string (optional)",
  "industry": {
    "id": "string (UUID)",
    "name": "string"
  },
  "isActive": "boolean",
  "children": "CompanyHierarchyNode[]"
}
```

## Frontend Tasks

### Redux Integration

1. Create a new Redux API slice for companies in `frontend/src/store/api/companyApi.ts`:
   - Implement API endpoints using RTK Query
   - Define types for request and response data
   - Implement proper error handling
   - Include the company hierarchy endpoint

2. Add the company API slice to the Redux store in `frontend/src/store/index.ts`

### Service Integration

1. Update the existing company methods in `frontend/src/services/assetService.ts` to use the new Redux API slice:
   - `getCompanies`
   - `getCompanyById`
   - `createCompany`
   - `updateCompany`
   - `getCompanyHierarchy`

### Component Integration

1. Update the following components to use the Redux API slice:
   - `CompanyList.tsx` - Fetch and display companies with filtering
   - `CompanyDetail.tsx` - Fetch and display a single company
   - `CompanyForm.tsx` - Create and update companies
   - `CompanyHistory.tsx` - Display company history
   - `CompanyHierarchy.tsx` - Display company hierarchy

2. Implement loading states and error handling in all components

3. Ensure company selection dropdowns in other components (like Department, Site) are using the updated API integration

### Testing

1. Write unit tests for the company API slice
2. Write integration tests for the company components

## Dependencies & Assumptions

### Prerequisites

- Backend API endpoints for companies are already implemented and working
- Frontend components for companies are already created but need to be connected to the API
- Industry API integration should be completed before or alongside this task

### Cross-team Dependencies

- None