# Backend Tasks for Master Data Management

## API Endpoints
- Create RESTful API endpoints for each entity (asset categories, countries, sites, locations, departments, companies).
- Define the following endpoints for each entity:
  - `GET /api/{entity}/`: List all items.
  - `POST /api/{entity}/`: Create a new item.
  - `GET /api/{entity}/{id}/`: Retrieve a specific item.
  - `PUT /api/{entity}/{id}/`: Update a specific item.
  - `DELETE /api/{entity}/{id}/`: Delete a specific item.

## Database Changes
- Ensure the database models for each entity are defined in Django.
- Create migrations for any new models or changes to existing models.

## Business Logic
- Implement serializers for each entity to handle data validation and transformation.
- Implement views to handle the CRUD operations using Django REST Framework.

## Dependencies & Assumptions
- Ensure Django REST Framework is installed and configured.
- Assume authentication and authorization are handled globally.

## Prerequisites
- Requires authentication token for API access.