# Asset Management System Backend


## 📌 Project Overview

The Asset Management System is a comprehensive Django-based backend application designed to manage organizational assets. It provides a RESTful API for asset tracking, maintenance scheduling, user management, and reporting. The system is built with Django 4.2+ and Django REST Framework, using PostgreSQL for data storage, Redis for caching, and Celery for background tasks

## Technology Stack

- **Django 4.2+**: High-level Python web framework.
- **Django REST Framework**: Toolkit for building Web APIs
- **PostgreSQL**: Robust relational database
- **Redis**: Caching and real-time data processing
- **Celery**: Distributed task queue
- **Django Channels**: WebSockets support
- **JWT Authentication**: Token-based authentication

## 🧩 Modules/Apps

The project consists of the following modules:

### 1. Users App
- Custom user model with UUID primary keys
- Role-based authentication and authorization
- User profiles and notification preferences
- JWT authentication

### 2. Assets App
- Asset creation, tracking, and management
- Asset categorization and hierarchical organization
- Asset status and condition tracking
- Document and image management for assets
- Tag-based asset organization
- Location and department tracking

### 3. Transactions App
- Financial transaction tracking for assets
- Transaction types and categories
- Transaction status management (pending, completed, cancelled)

### 4. Maintenance App
- Maintenance scheduling and tracking
- Maintenance history for assets

### 5. Notifications App
- Real-time notifications for asset events
- User notification preferences

### 6. Reporting App
- Asset reports and analytics
- Custom report generation

### 7. RFID App
- RFID integration for asset tracking
- WebSocket support for real-time updates

### 8. Core App
- Shared utilities and middleware
- API documentation with Swagger/OpenAPI
- Custom permissions and exception handling

## 🔍 APIs Available

The system exposes the following API endpoints:

- `/api/v1/users/` - User management endpoints
- `/api/v1/users/auth/` - Authentication endpoints
- `/api/v1/assets/` - Asset management endpoints
- `/api/v1/transactions/` - Transaction management endpoints
- `/api/v1/maintenance/` - Maintenance management endpoints
- `/api/v1/notifications/` - Notification management endpoints
- `/api/v1/reporting/` - Reporting endpoints
- `/api/v1/rfid/` - RFID integration endpoints

API documentation is available at `/docs/` when the server is running.

## 🧱 Database Models

### Users Models
- `User` - Custom user model with UUID primary key
- `UserRole` - Role model for user permissions
- `UserProfile` - Additional profile information for users
- `NotificationPreference` - User notification preferences

### Assets Models
- `Asset` - Core asset model with detailed information
- `AssetCategory` - Hierarchical categorization of assets
- `AssetStatus` - Status tracking for assets
- `AssetCondition` - Condition tracking for assets
- `Manufacturer` - Asset manufacturers
- `Model` - Equipment models
- `Location` - Hierarchical location tracking
- `Department` - Organizational departments
- `Company` - Companies in the system
- `Industry` - Industry categorization
- `Country` - Country information
- `State` - State/province information
- `Site` - Site locations
- `Tag` - Flexible asset tagging
- `AssetDocument` - Document management for assets
- `AssetImage` - Image management for assets
- `AssetWarranty` - Warranty information
- `AssetInsurance` - Insurance information
- `AssetDepreciation` - Depreciation tracking
- `AssetTransferHistory` - Asset movement history
- `AssetRepairHistory` - Repair history
- `AssetMaintenanceHistory` - Maintenance history

### Transactions Models
- `Transaction` - Financial transactions
- `TransactionType` - Types of transactions
- `Supplier` - Supplier information
- `BillOfQuantities` - Bill of quantities for assets

## 📦 Installation & Setup

### Prerequisites
- Python 3.10+
- PostgreSQL
- Redis

### Setup Steps

1. Clone the repository:
```bash
git clone <repository-url>
cd asset-management-system/backend
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
```
Edit the `.env` file with your database credentials and other settings.

5. Run migrations:
```bash
python manage.py migrate
```

6. Create a superuser:
```bash
python manage.py createsuperuser
```

7. Run the development server:
```bash
python manage.py runserver
```

The API will be available at http://localhost:8000/

## 🚦 Testing

### Running Tests

The project uses pytest for testing. To run the tests:

```bash
pytest
```

To run tests with coverage:

```bash
coverage run -m pytest
coverage report
coverage html
```

The HTML coverage report will be available at `htmlcov/index.html`.

### Test Structure

Tests are organized by app and functionality:

- `apps/users/tests/` - Tests for user functionality
- `apps/assets/tests/` - Tests for asset functionality
- `apps/transactions/tests/` - Tests for transaction functionality

Each test file focuses on a specific feature or model, following the pattern:
- `test_<feature>.py`

### Test Fixtures

Common test fixtures are defined in `conftest.py` at the project root:
- `api_client` - An unauthenticated API client
- `admin_user` - An admin user for testing
- `authenticated_client` - An authenticated API client with admin privileges
- `regular_user` - A regular user for testing
- `authenticated_regular_client` - An authenticated API client with regular user privileges

### Test Categories

Tests are categorized using pytest markers:
- `@pytest.mark.slow` - Slow tests
- `@pytest.mark.integration` - Integration tests
- `@pytest.mark.unit` - Unit tests

To run only unit tests:
```bash
pytest -m "unit"
```

This will start the following services:
- Django web server
- Celery worker
- Celery beat scheduler
- PostgreSQL database
- Redis

### 2. Create a superuser in Docker

```bash
docker-compose exec web python manage.py createsuperuser
```

## API Documentation

API documentation is available at http://localhost:8000/docs/ when the server is running. The documentation is protected by authentication.

### Authentication for API Documentation

#### Option 1: JWT Authentication

1. **Obtain a JWT Token**

   Send a POST request to the login endpoint with your credentials:

   ```bash
   curl -X POST http://localhost:8000/api/v1/users/auth/login/ \
     -H "Content-Type: application/json" \
     -d '{"username": "your_username", "password": "your_password"}'
   ```

   The response will contain an access token and a refresh token:
   ```json
   {
     "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
     "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
   }
   ```

2. **Use the Token to Access the Documentation**

   Include the access token in the Authorization header:

   ```bash
   curl -X GET http://localhost:8000/docs/ \
     -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
   ```

   Using a browser:
   - Install a browser extension like "ModHeader" for Chrome or Firefox
   - Add a header with:
     - Name: `Authorization`
     - Value: `Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...`
   - Navigate to `http://localhost:8000/docs/`

3. **Refresh the Token When It Expires**

   JWT tokens expire after 30 minutes by default. To get a new access token:

   ```bash
   curl -X POST http://localhost:8000/api/v1/users/auth/refresh-token/ \
     -H "Content-Type: application/json" \
     -d '{"refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."}'
   ```

#### Option 2: Session Authentication (Development Only)

For development purposes, you can use Django's session authentication:

1. Log in to the Django admin interface at `http://localhost:8000/admin/` with your admin credentials
2. After logging in, you can access the documentation at `http://localhost:8000/docs/` without additional authentication

## Testing

Run the tests with:

```bash
python manage.py test
```

Or with pytest:

```bash
pytest
```

## Project Structure

```
backend/
├── asset_management/      # Django project root
│   ├── settings/          # Settings configuration
│   │   ├── base.py        # Base settings
│   │   ├── development.py # Development settings
│   │   └── production.py  # Production settings
│   ├── urls.py            # Main URL routing
│   ├── asgi.py            # ASGI configuration
│   └── wsgi.py            # WSGI configuration
├── apps/                  # Django applications
│   ├── assets/            # Asset management app
│   ├── users/             # User management app
│   ├── maintenance/       # Maintenance management app
│   ├── reporting/         # Reporting app
│   └── notifications/     # Notifications app
├── core/                  # Core functionality
│   ├── middleware/        # Custom middleware
│   ├── permissions/       # Custom permissions
│   └── utils/             # Utility functions
├── rfid/                  # RFID integration
├── celery_app.py          # Celery configuration
├── manage.py              # Django management script
├── requirements.txt       # Python dependencies
└── Dockerfile             # Docker configuration
```

## License

[MIT License](LICENSE)
Minor update - version 1.0.2
.