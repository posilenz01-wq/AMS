# AI Coding Agent Instructions

## Project Overview
This is an Asset Management System with a multi-service, multi-tenant architecture consisting of Django backend, React frontends (user & admin), RFID edge applications, and supporting middleware services.

## Architecture & Service Boundaries

### Core Services
- **Backend**: Django 4.2+ with REST API, multi-tenant with company-based isolation
- **Frontend**: React/TypeScript with Material-UI (user interface)
- **Admin Frontend**: React/TypeScript (admin interface)
- **RFID Edge App**: Python service for RFID reader integration
- **RFID Middleware**: Bridge service for RFID data processing

### Multi-Tenancy Pattern
All models use `CompanyManager` for automatic tenant filtering:
```python
from apps.core.managers import CompanyManager

class YourModel(models.Model):
    company = models.ForeignKey("company.Company", on_delete=models.CASCADE)
    objects = CompanyManager()  # Automatically filters by current company
```

Company context is maintained via thread-local storage in `apps/core/company_context.py`.

### Key App Structure
```
backend/apps/
├── core/          # Shared utilities, CompanyManager, authentication
├── assets/        # Main asset management (has 8 sub-apps)
├── company/       # Multi-tenant company models
├── users/         # Custom User model with JWT auth
├── rfid/          # RFID reader management and asset scanning
├── workflows/     # Business process automation
├── transactions/  # Financial transaction tracking
├── audits/        # Asset audit functionality
└── master/        # Master data (status, types, etc.)
```

## Development Workflows

### Local Development
```bash
# Backend
docker-compose up backend worker scheduler redis db

# Frontend development servers
cd frontend && npm run dev  # Port 5173
cd admin_frontend && npm run dev
```

### Multi-Environment Settings
- `settings/base.py` - Shared configuration
- `settings/development.py` - Local dev with Docker PostgreSQL + Redis + Celery
- `settings/production.py` - Production with PostgreSQL + Redis + Celery

### Testing
- Backend: `pytest` with company-isolated fixtures
- Frontend: `vitest` for unit tests
- Use `docker-compose -f docker-compose.admin.yml` for integration testing

## Critical Patterns & Conventions

### Backend Development Principles
- **DRY**: Always check for existing patterns, utilities, and components
- **Multi-tenancy**: Use `transaction.atomic()` from `apps.multi_tenancy`, not Django's default
- **Company Context**: Always use `get_current_company_id()` for tenant isolation
- **Document Handling**: Always use `handle_documents_from_request()` utility for file uploads

### API Development Patterns
- **ViewSets**: Extend `viewsets.ModelViewSet` for CRUD operations with existing permission patterns
- **Serializer Mixins**: Use `GalleryDocumentSerializerMixin`, `GenericDocumentSerializerMixin` for documents
- **Permissions**: Use existing classes (`HasAssetPermission`) and role-based access patterns
- **Filtering**: Use `CompanyFilterBackend`, `RoleLocationAccessFilterBackend` backends
- **Error Responses**: Return `Response({'error': str(e)}, status=status.HTTP_X_X_X)`

### Model Patterns
1. **UUID Primary Keys**: All main entities use UUID primary keys
2. **Company Foreign Keys**: Required on all tenant-specific models  
3. **Audit Trail**: Use `simple_history` for change tracking
4. **Document Mixins**: Use `DocumentModelMixin` from `apps.core.storage.mixins`
5. **Storage**: Use `get_storage_manager(tenant_id)` for document operations

### Frontend Development Patterns
- **TypeScript**: Maintain strict typing with interfaces from `types/` directory
- **RTK Query**: Use hooks (`useLazyGetXQuery`, `useXMutation`) for API calls
- **Error Handling**: Implement Snackbar notifications for success/error feedback
- **Material-UI**: Use existing MUI components and styling patterns
- **State Management**: RTK Query for server state, `useState` for local state

### RFID Integration
- RFID readers authenticate via encrypted `auth_key`
- Asset scans stored in `AssetScan` model with reader relationship
- Real-time WebSocket updates via Django Channels
- Edge app publishes to MQTT, middleware processes to backend

### Deployment Architecture
- **CI/CD**: Folder-based triggering (`.github/workflows/main.yml`)
- **Container**: Each service has multiple Dockerfiles (dev/prod)
- **Azure**: AKS deployment with separate environments
- **Monitoring**: Path filter detection prevents unnecessary builds

## File Organization

### Backend URL Patterns
```python
# Main routing in asset_management_system/urls.py
api/v1/assets/     # Asset CRUD operations
api/v1/rfid/       # RFID reader management
api/v1/workflows/  # Business processes
```

### Frontend Structure
```
src/
├── components/    # Reusable UI components
├── pages/         # Page components
├── store/         # Redux store and API slices
├── types/         # TypeScript type definitions
├── utils/         # Utility functions
└── services/      # API service functions
```

### Backend App Structure
```
apps/[app_name]/
├── models.py          # Model definitions
├── serializers.py     # DRF serializers with mixins
├── views.py           # ViewSets and API views
├── urls.py            # URL patterns
├── services/          # Business logic
├── tests/             # Test files
└── migrations/        # Database migrations
```

### Environment Configuration
- Backend: Uses `.env_docker` for Docker, `.env` for local
- Frontend: Vite-based with environment-specific files
- RFID Edge: `config.yaml` with Auth0 device flow

## Integration Points

### Authentication
- Backend: JWT tokens via Django REST Framework
- Frontend: Token storage in localStorage/sessionStorage
- RFID: Auth0 device flow for reader authentication

### Data Flow
1. Development Guidelines

### Backend Development
- **Views**: Follow `AssetDetailView` pattern for action-based endpoints with proper error handling
- **URLs**: Use explicit URL mappings for custom actions alongside `@action` decorators  
- **Imports**: Keep inline imports for services to avoid circular dependencies
- **Logging**: Use `logger = logging.getLogger(__name__)` with structured log messages
- **Middleware**: All file uploads must go through `FileUploadMiddleware` with trusted endpoints

### Frontend Development
- **Components**: Create reusable components like `CustomGrid` for consistent layouts
- **Event Handlers**: Follow naming convention `handleActionName`
- **Navigation**: Use `useNavigate()` hook consistently for routing
- **Loading States**: Always handle loading and error states in UI components
- **Tables**: Use consistent patterns with sorting, filtering, pagination from existing components

### Admin Frontend Consistency
- **Follow same patterns**: Use identical component structure and state management as main frontend
- **Permission Checks**: Implement admin-level permission validation
- **Audit Logging**: Ensure all admin actions are properly logged

### Performance & Security
- **Database**: Use `select_related` and `prefetch_related` to avoid N+1 queries
- **Pagination**: Implement proper pagination for list endpoints
- **Authentication**: Always verify user authentication before sensitive operations
- **Input Validation**: Validate all user inputs on both frontend and backend
- **Caching**: Leverage RTK Query caching appropriately

## Common Tasks

### Adding New Models
1. Add to appropriate app with `company` field
2. Use `CompanyManager()` as default manager
3. Add to appropriate `TENANT_SPECIFIC_APPS` in settings
4. Create migrations with `python manage.py makemigrations`

### Adding API Endpoints
1. Create serializers with company validation using existing mixins
2. Use DRF viewsets with company filtering backends
3. Add URL patterns to app's `urls.py`
4. Update API documentation with proper docstrings

### RFID Functionality
1. Reader models in `apps.rfid.models`
2. Scan processing in middleware service
3. WebSocket handlers in `apps.rfid.consumers`
4. Edge app configuration in `rfid-edge-app/config.yaml`

### Testing Strategy
- **Backend**: Write tests for custom business logic and API endpoints
- **Frontend**: Test user interactions and API integration points
- **E2E**: Maintain end-to-end tests for critical user workflows

Remember: This system prioritizes multi-tenant isolation, real-time RFID data processing, scalable microservice architecture, and strict adherence to established patterns for consistency and maintainability
1. Create serializers with company validation
2. Use DRF viewsets with company filtering
3. Add URL patterns to app's `urls.py`
4. Update API documentation

### RFID Functionality
1. Reader models in `apps.rfid.models`
2. Scan processing in middleware service
3. WebSocket handlers in `apps.rfid.consumers`
4. Edge app configuration in `rfid-edge-app/config.yaml`

## Code Review Checklist
- [ ] Follows existing patterns and conventions
- [ ] Proper error handling implemented
- [ ] TypeScript types are complete and accurate
- [ ] No code duplication (DRY principle followed)
- [ ] Security considerations addressed
- [ ] Performance implications considered
- [ ] Tests added for new functionality
- [ ] Documentation updated where necessary

Remember: This system prioritizes multi-tenant isolation, real-time RFID data processing, and scalable microservice architecture.