# Deployment Guide - Multi-Tenancy System

## Table of Contents

1. [Infrastructure Requirements](#infrastructure-requirements)
2. [Environment Setup](#environment-setup)
3. [Database Configuration](#database-configuration)
4. [Auth0 Configuration](#auth0-configuration)
5. [Deployment Steps](#deployment-steps)
6. [Production Considerations](#production-considerations)
7. [Monitoring and Health Checks](#monitoring-and-health-checks)

---

## Infrastructure Requirements

### Minimum Requirements

#### Admin Database (PostgreSQL)
- **CPU**: 2 vCPUs
- **RAM**: 4 GB
- **Storage**: 100 GB SSD
- **Connections**: 200 concurrent connections
- **Backup**: Daily automated backups

#### Application Servers
- **CPU**: 4 vCPUs per instance
- **RAM**: 8 GB per instance
- **Instances**: 2+ (for high availability)
- **Load Balancer**: Application Gateway/ALB

#### Background Workers (Celery)
- **CPU**: 2 vCPUs per worker
- **RAM**: 4 GB per worker
- **Workers**: 3+ instances
- **Queue**: Redis/RabbitMQ cluster

#### Cloud Infrastructure
- **Azure**: Resource Groups, Key Vault, PostgreSQL Flexible Server
- **AWS**: VPC, RDS, Secrets Manager, EC2
- **Storage**: Blob Storage/S3 for tenant data

### Scaling Considerations

| Component | Scale Factor | Notes |
|-----------|-------------|--------|
| Admin Database | 1 instance | Single source of truth |
| Tenant Databases | 1 per tenant | Isolated per organization |
| App Servers | 2+ instances | Horizontal scaling |
| Celery Workers | 1 per 10 tenants | Provisioning workload |
| Redis/Queue | Cluster mode | High availability |

---

## Environment Setup

### 1. Base Environment Variables

Create `.env` file with core settings:

```bash
# Django Settings
DEBUG=False
SECRET_KEY=your-super-secret-key-here
ALLOWED_HOSTS=api.yourapp.com,admin.yourapp.com

# Database - Admin DB
ADMIN_DATABASE_URL=postgresql://user:pass@admin-db.example.com:5432/admin_db

# Redis/Celery
CELERY_BROKER_URL=redis://redis-cluster.example.com:6379/0
CELERY_RESULT_BACKEND=redis://redis-cluster.example.com:6379/1

# Auth0 Configuration
AUTH0_DOMAIN=your-tenant.us.auth0.com
AUTH0_CLIENT_ID=your-client-id
AUTH0_CLIENT_SECRET=your-client-secret
AUTH0_AUDIENCE=https://your-api-audience
AUTH0_MANAGEMENT_CLIENT_ID=mgmt-client-id
AUTH0_MANAGEMENT_CLIENT_SECRET=mgmt-client-secret

# Infrastructure Provider Settings
INFRA_PROVIDER=azure  # or onpremise
AZURE_SUBSCRIPTION_ID=your-subscription-id
AZURE_TENANT_ID=your-azure-tenant-id
AZURE_KEY_VAULT_URL=https://your-keyvault.vault.azure.net/

# Application Settings
ENVIRONMENT=production
LOG_LEVEL=INFO
SENTRY_DSN=your-sentry-dsn
```

### 2. Multi-Tenancy Specific Settings

Add to Django settings:

```python
# settings/production.py

# Multi-Tenancy Configuration
ADMIN_SPECIFIC_APPS = [
    'apps.multi_tenancy',
    'apps.users.management',
    'django.contrib.sessions',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.messages',
]

TENANT_SPECIFIC_APPS = [
    'apps.assets',
    'apps.company', 
    'apps.users',
    'apps.workflows',
    'apps.transactions',
    'apps.audits',
    'apps.documents',
    'apps.reporting',
]

SHARED_APPS = [
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
]

# Database Router
DATABASE_ROUTERS = [
    'apps.multi_tenancy.db_router.TenantDatabaseRouter',
]

# Middleware Configuration  
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'middleware.auth0.Auth0Middleware',  # Auth0 authentication
    'middleware.company_filter.CompanyFilterMiddleware',  # Company context
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Celery Configuration
CELERY_TASK_ROUTES = {
    'apps.multi_tenancy.tasks.*': {'queue': 'provisioning'},
    'apps.*.tasks.*': {'queue': 'default'},
}

CELERY_TASK_DEFAULT_QUEUE = 'default'
CELERY_WORKER_CONCURRENCY = 4
CELERY_TASK_SOFT_TIME_LIMIT = 300  # 5 minutes
CELERY_TASK_TIME_LIMIT = 600      # 10 minutes
```

---

## Database Configuration

### 1. Admin Database Setup

```sql
# Step 1: Apply admin database migrations
python manage.py ams_migrate
```

### 2. Database Migration Strategy

```bash
# Step 1: Apply admin database migrations
python manage.py ams_migrate

# Step 2: Create superuser for admin access  
python manage.py createsuperuser

# Step 3: For existing tenants, run tenant migrations
python manage.py ams_migrate_tenants

# Step 4: Sync permissions across all tenants
python manage.py ams_permission_sync
```

### 3. Tenant Database Naming Convention

```python
# Tenant database naming pattern
TENANT_DB_PREFIX = "tenant_"

# Example tenant database names:
# tenant_32564-45444-454545-454454-45454 (using id(uuid))
```

---

## Auth0 Configuration

### 1. Create Auth0 Application

1. **Regular Web Application**:
   ```json
   {
     "name": "Asset Management System",
     "type": "regular_web",
     "allowed_callback_urls": [
       "https://app.yourapp.com/callback",
       "http://localhost:3000/callback"
     ],
     "allowed_logout_urls": [
       "https://app.yourapp.com/",
       "http://localhost:3000/"
     ],
     "allowed_origins": [
       "https://app.yourapp.com",
       "http://localhost:3000"
     ]
   }
   ```

2. **Machine to Machine Application** (for backend):
   ```json
   {
     "name": "Asset Management API",
     "type": "machine_to_machine",
     "scopes": [
       "read:organizations",
       "create:organizations", 
       "update:organizations",
       "delete:organizations",
       "read:users",
       "create:users",
       "update:users",
       "delete:users"
     ]
   }
   ```

### 2. Configure Organizations Feature

Enable Auth0 Organizations in your tenant:

```javascript
// Auth0 Management API call
const organizations = await management.organizations.create({
  name: "Acme Corporation",
  display_name: "Acme Corporation",
  branding: {
    logo_url: "https://acme.com/logo.png",
    colors: {
      primary: "#0066cc",
      page_background: "#ffffff"
    }
  },
  metadata: {
    tenant_id: "550e8400-e29b-41d4-a716-446655440000",
    subscription_plan: "enterprise"
  }
});
```

### 3. Custom Claims Configuration

Add custom claims in Auth0 Rules:

```javascript
function addCustomClaims(user, context, callback) {
  const namespace = 'https://yourapp.com/';
  
  // Add organization information
  if (context.organization) {
    context.idToken[namespace + 'org_id'] = context.organization.id;
    context.idToken[namespace + 'org_name'] = context.organization.name;
    context.accessToken[namespace + 'org_id'] = context.organization.id;
  }
  
  // Add user roles and permissions
  const assignedRoles = (context.authorization || {}).roles || [];
  context.idToken[namespace + 'roles'] = assignedRoles;
  context.accessToken[namespace + 'roles'] = assignedRoles;
  
  callback(null, user, context);
}
```

---

## Deployment Steps

### 1. Pre-Deployment Checklist

- [ ] Infrastructure provisioned (databases, servers, networking)
- [ ] Environment variables configured
- [ ] Auth0 applications created and configured  
- [ ] SSL certificates obtained and installed
- [ ] Monitoring and logging setup
- [ ] Backup strategies implemented

### 2. Application Deployment

#### Using Docker (Recommended)

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Collect static files
RUN python manage.py collectstatic --noinput

# Run migrations
CMD ["python", "manage.py", "ams_migrate"]
```

---

## Production Considerations

### 1. Security

#### Network Security
```bash
# Firewall rules - only allow necessary ports
# PostgreSQL (5432) - only from app servers
# Redis (6379) - only from app servers  
# HTTP/HTTPS (80/443) - from load balancer
# SSH (22) - from management networks only
```

#### Application Security
```python
# settings/production.py

# Security Headers
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# SSL/TLS
SECURE_SSL_REDIRECT = False  # Ingress handles TLS termination — never redirect in Django
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# CORS Configuration
CORS_ALLOWED_ORIGINS = [
    "https://app.yourapp.com",
    "https://admin.yourapp.com",
]

CORS_ALLOW_CREDENTIALS = True
```

### 2. Performance Optimization

#### Database Connection Pooling
```python
# settings/production.py

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'OPTIONS': {
            'MAX_CONNS': 20,
            'MIN_CONNS': 5,
            'OPTIONS': {
                'MAX_CONNS': 20,
            }
        },
        # ... other settings
    }
}

# Connection pooling with pgbouncer
DATABASE_URL = "postgresql://user:pass@pgbouncer:6432/admin_db"
```

#### Caching Strategy
```python
# Redis caching for tenant database connections
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://redis-cluster:6379/2',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    },
    'tenant_connections': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache', 
        'LOCATION': 'redis://redis-cluster:6379/3',
        'TIMEOUT': 3600,  # Cache tenant DB configs for 1 hour
    }
}
```

### 3. Monitoring Configuration

#### Health Check Endpoint
```python
# apps/core/views.py

from django.http import JsonResponse
from django.db import connection
from django.core.cache import cache

def health_check(request):
    checks = {
        'database': False,
        'cache': False,
        'celery': False
    }
    
    try:
        # Database check
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        checks['database'] = True
    except:
        pass
    
    try:
        # Cache check
        cache.set('health_check', 'ok', 30)
        checks['cache'] = cache.get('health_check') == 'ok'
    except:
        pass
    
    try:
        # Celery check
        from celery import current_app
        inspect = current_app.control.inspect()
        stats = inspect.stats()
        checks['celery'] = bool(stats)
    except:
        pass
    
    all_healthy = all(checks.values())
    status_code = 200 if all_healthy else 503
    
    return JsonResponse({
        'status': 'healthy' if all_healthy else 'unhealthy',
        'checks': checks,
        'timestamp': timezone.now().isoformat()
    }, status=status_code)
```

#### Logging Configuration
```python
# settings/production.py

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'json': {
            'format': '{"level": "%(levelname)s", "time": "%(asctime)s", "module": "%(module)s", "message": "%(message)s"}',
        },
    },
    'handlers': {
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'json',
        },
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': '/var/log/ams/error.log',
            'formatter': 'verbose',
        },
        'sentry': {
            'level': 'ERROR',
            'class': 'sentry_sdk.integrations.logging.SentryHandler',
        },
    },
    'root': {
        'handlers': ['console', 'file', 'sentry'],
        'level': 'INFO',
    },
    'loggers': {
        'apps.multi_tenancy': {
            'handlers': ['console', 'file'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'celery': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
```

---

## Monitoring and Health Checks

### 1. Application Metrics

#### Custom Metrics
```python
# apps/core/metrics.py

from django.core.management.base import BaseCommand
from apps.multi_tenancy.models import ClientOrganization
import time

class MetricsCollector:
    @staticmethod
    def collect_tenant_metrics():
        return {
            'total_tenants': ClientOrganization.objects.count(),
            'active_tenants': ClientOrganization.objects.filter(is_active=True).count(),
            'provisioning_in_progress': ClientOrganization.objects.filter(
                provisioning_status='in_progress'
            ).count(),
            'failed_provisioning': ClientOrganization.objects.filter(
                provisioning_status='failed'
            ).count(),
        }
    
    @staticmethod
    def collect_database_metrics():
        # Collect metrics from each tenant database
        metrics = {}
        active_tenants = ClientOrganization.objects.filter(is_active=True)
        
        for tenant in active_tenants:
            try:
                with tenant_context(tenant.id):
                    from apps.assets.models import Asset
                    metrics[str(tenant.id)] = {
                        'assets_count': Asset.objects.count(),
                        'active_users': User.objects.filter(is_active=True).count(),
                    }
            except Exception as e:
                metrics[str(tenant.id)] = {'error': str(e)}
        
        return metrics
```

---

## Backup and Disaster Recovery

### 1. Admin Database Backup
```bash
#!/bin/bash
# backup-admin-db.sh

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="/backups/admin"

# Create backup
pg_dump -h admin-db.example.com -U admin_user -d admin_db > \
    "${BACKUP_PATH}/admin_db_${TIMESTAMP}.sql"

# Compress backup
gzip "${BACKUP_PATH}/admin_db_${TIMESTAMP}.sql"

# Upload to cloud storage
aws s3 cp "${BACKUP_PATH}/admin_db_${TIMESTAMP}.sql.gz" \
    s3://ams-backups/admin/

# Cleanup old backups (keep 30 days)
find "${BACKUP_PATH}" -name "*.sql.gz" -mtime +30 -delete
```

### 2. Tenant Database Backup
```python
# Management command for tenant backups
class Command(BaseCommand):
    def handle(self, *args, **options):
        active_tenants = ClientOrganization.objects.filter(is_active=True)
        
        for tenant in active_tenants:
            try:
                self.backup_tenant_database(tenant)
                logger.info(f"Backed up tenant {tenant.name}")
            except Exception as e:
                logger.error(f"Backup failed for {tenant.name}: {e}")
    
    def backup_tenant_database(self, tenant):
        db_config = get_tenant_database_config(tenant)
        timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
        
        backup_file = f"tenant_{tenant.id}_{timestamp}.sql"
        
        # Create backup
        subprocess.run([
            'pg_dump',
            f'--host={db_config["HOST"]}',
            f'--username={db_config["USER"]}',
            f'--dbname={db_config["NAME"]}',
            f'--file={backup_file}'
        ], check=True)
        
        # Upload to cloud storage
        upload_backup_to_cloud(backup_file, tenant.id)
```

---

This deployment guide provides a comprehensive foundation for deploying the multi-tenant Asset Management System. Adjust the configurations based on your specific infrastructure requirements and organizational policies.