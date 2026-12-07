# Multi-Tenancy Architecture Documentation

## Table of Contents

1. [Overview](#overview)
2. [Architecture Components](#architecture-components)
3. [Implementation Guides](#implementation-guides)
4. [API Reference](#api-reference)
5. [Operations & Maintenance](#operations--maintenance)
6. [Troubleshooting](#troubleshooting)

---

## Overview

The Asset Management System implements a **database-per-tenant** multi-tenancy architecture with company-level data isolation. Each tenant (client organization) has their own dedicated database while sharing a central admin catalog database for tenant metadata.

### Key Features

- 🏢 **Isolated Tenant Databases**: Each tenant gets a dedicated PostgreSQL database
- 🔄 **Automated Provisioning**: End-to-end infrastructure and database setup
- 🛡️ **Security Isolation**: Complete data separation between tenants
- 📊 **Centralized Management**: Admin portal for tenant oversight
- 🔐 **Auth0 Integration**: Identity management with organization support
- ☁️ **Cloud Infrastructure**: Azure/AWS/GCP infrastructure automation
- 🎛️ **Context Management**: Thread-safe tenant context handling

### Architecture Pattern

```mermaid
graph TB
    subgraph "Admin Database (Catalog)"
        AD[Admin Database]
        CO[Client Organizations]
        AU[Admin Users]
        IP[Infrastructure Providers]
        PS[Provisioning Steps]
    end
    
    subgraph "Tenant Databases"
        T1[Tenant 1 DB]
        T2[Tenant 2 DB]
        T3[Tenant N DB]
    end
    
    subgraph "Application Layer"
        API[REST API]
        CTX[Tenant Context]
        DBR[Database Router]
        MGR[Company Manager]
    end
    
    API --> CTX
    CTX --> DBR
    DBR --> AD
    DBR --> T1
    DBR --> T2
    DBR --> T3
    
    MGR --> T1
    MGR --> T2
    MGR --> T3
```

---

## Architecture Components

### 1. Core Models

#### ClientOrganization (Admin Database)
Central tenant registry storing metadata for each client organization.

**Key Fields:**
- `id` (UUID) - Primary tenant identifier
- `name` - Organization name
- `slug` - URL-safe identifier
- `organization_id` - Auth0 organization ID
- `provisioning_status` - Current provisioning state
- `migration_locked` - Migration lock mechanism

#### AdminUser (Admin Database)
Administrative users who can manage multiple tenants.

**Key Fields:**
- `auth0_user_id` - Auth0 user identifier
- `email` - Unique email address
- `is_superuser` - Super admin privileges

#### InfraProvider (Admin Database)
Infrastructure configuration and cloud resource management.

**Key Fields:**
- `provider` - Cloud provider (Azure/AWS/GCP)
- `identifier` - Cloud identifier (Resource Group/Project)
- `resources` - JSON configuration for databases, storage, etc.

### 2. Context Management

#### Tenant Context (`apps.multi_tenancy.tenant_context`)
Thread-local storage for maintaining current tenant context.

```python
from apps.multi_tenancy.tenant_context import tenant_context

# Usage in views/services
with tenant_context(tenant_id):
    # All database queries are scoped to this tenant
    assets = Asset.objects.all()
```

#### Company Context (`apps.core.company_context`)
Unified context management that works with both tenant and company concepts.

```python
from apps.core.company_context import company_context

# Company and tenant are synonymous in this system
with company_context(company_id):
    # Queries automatically filtered by company
    users = User.objects.all()
```

### 3. Database Routing

#### TenantDatabaseRouter (`apps.multi_tenancy.db_router`)
Intelligent routing of database queries based on app classification.

**App Classifications:**
- **Admin Apps**: Always use admin database (multi_tenancy, users management)
- **Tenant Apps**: Route to tenant-specific database (assets, company, workflows)
- **Shared Apps**: Use admin database (sessions, auth)

### 4. Data Filtering

#### CompanyManager (`apps.core.managers`)
Automatic query filtering based on current company context.

```python
class Asset(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    
    # Use CompanyManager for automatic filtering
    objects = CompanyManager()
```

#### CompanyFilterBackend
REST framework filter that enforces company-level access control.

### 5. Provisioning System

#### Automated Tenant Provisioning
Multi-step process for setting up new tenants:

1. **AP Tenant Creation** - Auth0 organization setup
2. **Database Creation** - Cloud database provisioning
3. **Storage Creation** - Cloud storage setup
4. **Schema Setup** - Initial database schema
5. **Migration** - Apply Django migrations
6. **Tenant Setup** - Configure tenant-specific data
7. **Post-Setup Jobs** - Final configuration tasks

#### Celery Tasks (`apps.multi_tenancy.tasks`)
Background task processing for provisioning operations.

---

## Implementation Guides

### [→ Developer Guide](./developer-guide.md)
Complete guide for implementing multi-tenant features in your code.

### [→ Deployment Guide](./deployment-guide.md)
Infrastructure setup and deployment procedures.

### [→ Admin Guide](./admin-guide.md)
Tenant management and administrative operations.

### [→ Migration Guide](./migration-guide.md)
Database migration strategies and procedures.

---

## API Reference

### [→ Tenant Management API](./api/tenant-management.md)
REST endpoints for tenant CRUD operations.

---

## Operations & Maintenance

Operations guides are covered within the main implementation guides:
- **Monitoring**: See [Deployment Guide - Monitoring Section](./deployment-guide.md#monitoring-and-health-checks)
- **Backup Strategy**: See [Deployment Guide - Backup Section](./deployment-guide.md#backup-and-disaster-recovery) 
- **Security**: See [Deployment Guide - Security Section](./deployment-guide.md#production-considerations)

---

## Quick Start

### 1. Create a New Tenant

```python
# Using the API
POST /api/multi-tenancy/organizations/
{
    "organization": {
        "name": "Acme Corp",
        "slug": "acme-corp",
        "description": "Sample organization"
    },
    "admin": {
        "email": "admin@acme.com",
        "first_name": "John",
        "last_name": "Doe",
        "password": "secure_password"
    }
}
```

### 2. Working with Tenant Context

```python
from apps.multi_tenancy.tenant_context import tenant_context
from apps.assets.models import Asset

# Method 1: Using context manager
with tenant_context('tenant-uuid'):
    assets = Asset.objects.all()  # Only returns assets for this tenant

# Method 2: Using CompanyManager (automatically scoped)
from apps.core.company_context import set_current_company_id

set_current_company_id('company-uuid')
assets = Asset.objects.all()  # Automatically filtered
```

### 3. Celery Task with Tenant Context

```python
from celery import shared_task
from apps.core.company_context import company_context

@shared_task
def process_tenant_data(company_id, data):
    with company_context(company_id):
        # All queries here are tenant-scoped
        Asset.objects.bulk_create(data)
```

---

## Directory Structure

```
backend/
├── apps/
│   ├── multi_tenancy/          # Core multi-tenancy logic
│   │   ├── models.py           # Tenant, Admin, Infrastructure models
│   │   ├── service.py          # Provisioning and tenant services
│   │   ├── tenant_context.py   # Thread-local context management
│   │   ├── db_router.py        # Database routing logic
│   │   ├── tasks.py            # Celery provisioning tasks
│   │   └── management/         # Django management commands
│   ├── core/                   # Shared utilities
│   │   ├── company_context.py  # Company context management
│   │   ├── managers.py         # CompanyManager and QuerySet
│   │   └── permissions/        # Permission systems
│   ├── company/                # Tenant-specific company data
│   ├── users/                  # User management (both admin and tenant)
│   └── assets/                 # Tenant-specific asset management
├── middleware/                 # Custom middleware
│   ├── company_filter.py       # Company filtering middleware
│   └── auth0_management.py     # Auth0 integration
└── settings/                   # Configuration
    ├── tenant_routing.py       # Database routing configuration
    └── base.py                 # Multi-tenancy settings
```

---

## Next Steps

1. 📖 **Read the [Developer Guide](./developer-guide.md)** to understand how to build multi-tenant features
2. 🚀 **Follow the [Deployment Guide](./deployment-guide.md)** to set up your environment
3. 👨‍💼 **Review the [Admin Guide](./admin-guide.md)** for tenant management procedures
4. 🔧 **Check the [API Reference](./api/)** for integration details

---

## Support

- 📚 **Documentation**: Browse the guides in this directory
- 🐛 **Issues**: Report bugs through the issue tracker
- 💡 **Feature Requests**: Suggest improvements
- 📧 **Support**: Contact the development team

---

*Last Updated: October 2025*