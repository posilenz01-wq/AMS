# Company-Specific Data Filtering

This feature implements company-specific data filtering throughout the Asset Management System. It ensures that users can only access data that belongs to their company, providing complete data segregation between companies.

## Overview

The implementation consists of several components:

1. **Company Context Management**: A thread-local storage mechanism to maintain the current company context throughout request processing.
2. **Authentication Middleware**: Extracts company_id from Auth0 access tokens and sets it in the request context.
3. **Database Models**: All models inherit from BaseModel, which includes a company_id field.
4. **Query Filtering**: Automatic filtering of querysets by company_id using a custom manager.
5. **Permissions**: Permission classes to enforce company-specific data access.
6. **Data Migration**: Scripts to populate company_id for existing records.

## Setup Instructions

### 1. Apply Migrations

Run the following command to apply the migrations that add company_id to all models:

```bash
python manage.py migrate
```

### 2. Populate Company ID for Existing Records

Run the following command to populate company_id for existing records:

```bash
python manage.py populate_company_id --company-id=<UUID>
```

Replace `<UUID>` with the UUID of the company to assign to existing records. If not provided, a new UUID will be generated.

To perform a dry run without making changes:

```bash
python manage.py populate_company_id --company-id=<UUID> --dry-run
```

### 3. Configure Auth0

Configure Auth0 to include company_id in access tokens. This can be done by:

1. Adding a custom claim to the access token in Auth0 Rules.
2. Setting up a namespace for the claim, e.g., `https://asset-management-system.com/company_id`.

Example Auth0 Rule:

```javascript
function addCompanyIdToTokens(user, context, callback) {
  // Get company_id from user metadata or app metadata
  const companyId = user.app_metadata.company_id;
  
  if (companyId) {
    // Add company_id to the access token
    context.accessToken['https://asset-management-system.com/company_id'] = companyId;
  }
  
  callback(null, user, context);
}
```

## Usage

### Using Company Context in Views

```python
from asset_management_system.apps.core.company_context import get_current_company_id, company_context

# Get the current company ID
company_id = get_current_company_id()

# Use company context in a block of code
with company_context(company_id):
    # All database operations in this block will be filtered by company_id
    queryset = MyModel.objects.all()  # Automatically filtered by company_id
```

### Using Company Permissions in Views

```python
from asset_management_system.apps.core.permissions.company_permissions import SameCompanyPermission

class MyView(APIView):
    permission_classes = [SameCompanyPermission]
    
    def get(self, request):
        # Only users from the same company can access this view
        return Response({"success": True})
```

### Using Company Filter Backend in ViewSets

```python
from asset_management_system.apps.core.permissions.company_permissions import CompanyFilterBackend

class MyViewSet(viewsets.ModelViewSet):
    filter_backends = [CompanyFilterBackend]
    
    def get_queryset(self):
        # Queryset will be automatically filtered by company_id
        return MyModel.objects.all()
```

## Testing

Run the company filtering tests:

```bash
python manage.py test asset_management_system.apps.core.tests.test_company_filtering
```

## Troubleshooting

### Missing Company ID in Token

If company_id is missing from the access token, the middleware will set it to None. This will cause permission checks to fail for company-specific data access.

### Cross-Company Data Access

If a user attempts to access data from a different company, the permission checks will fail with a 403 Forbidden error.

### Performance Issues

If you experience performance issues with the company filtering, ensure that company_id fields are properly indexed in the database.