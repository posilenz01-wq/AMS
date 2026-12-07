# Master Data Management App

This app serves as an API gateway for master data management in the Asset Management System.

## Purpose

The Master Data Management app provides APIs for managing hierarchical data structures that are fundamental to the Asset Management System, such as:

- Asset Categories
- (Future: Departments, Locations, etc.)

## API Endpoints

### Asset Categories

- `GET /api/v1/master/asset-categories/` - List asset categories with filtering and pagination
- `POST /api/v1/master/asset-categories/` - Create a new asset category
- `GET /api/v1/master/asset-categories/{categoryId}/` - Get details of a specific asset category
- `PUT /api/v1/master/asset-categories/{categoryId}/` - Update an asset category
- `DELETE /api/v1/master/asset-categories/{categoryId}/` - Delete an asset category
- `GET /api/v1/master/asset-categories/hierarchy/` - Get the asset category hierarchy for a company

## Implementation Details

This app doesn't define its own models but instead uses models from other apps (primarily the assets app) and provides a consistent API interface for master data management.