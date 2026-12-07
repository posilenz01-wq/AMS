# User Story: Master Data Management

## UI Components
- Create or update UI components for each entity (asset categories, countries, sites, locations, departments, companies).
- Components needed:
  - List view component to display all items.
  - Form component for creating and editing items.
  - Detail view component to display a single item's details.

## API Calls
- Integrate with the backend API endpoints for each entity.
- Implement API calls for:
  - Fetching all items.
  - Creating a new item.
  - Fetching a specific item.
  - Updating a specific item.
  - Deleting a specific item.

## User Flows
- Ensure smooth navigation between list, detail, and form views.
- Implement form validation and error handling.
- Handle loading and error states for API calls.

## Dependencies & Assumptions
- Assume the backend API is available and accessible.
- Use React and Material-UI for building UI components.

## Prerequisites
- Ensure the application is set up with React Router for navigation.
- Redux should be configured for state management.