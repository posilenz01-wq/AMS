# Tenant Local Setup - AMS


This document provides step-by-step instructions to set up and manage the **AMS multi-tenant system** in your local development environment using **Docker** and custom Django management commands.

---

## 🐳 Docker Setup

Please ensure you have Docker and Docker Compose installed on your machine.

Remove all AMS related containers, images if any exist from previous setups to avoid conflicts.

There is a docker-compose file named `docker-compose.admin.yml` in the backend directory that orchestrates the services required for the AMS Admin and Tenant applications.

### Stop all AMS services
```bash
docker-compose -f docker-compose.admin.yml down
```

### Start all AMS services
```bash
docker-compose -f docker-compose.admin.yml up
```

## ⚙️ Django Management Commands

The project uses custom management commands to handle migrations and setup for Admin DB and Tenant DBs.

### 🔹 Generate Migrations (Admin & Tenant)
```bash
docker-compose -f docker-compose.admin.yml run backend python manage.py ams_makemigrations
```

1. Runs migrations for Admin DB by default.
2. Use --tenant <uuid> to generate migrations for a specific tenant.

### 🔹 Show Migrations

Show Admin DB migrations

```bash
docker-compose -f docker-compose.admin.yml run backend python manage.py ams_showmigrations
```

Show Tenant DB migrations

```bash
docker-compose -f docker-compose.admin.yml run backend python manage.py ams_showmigrations --tenant "<uuid>"
```

### 🔹 Apply Migrations

Migrate Admin DB

```bash
docker-compose -f docker-compose.admin.yml run backend python manage.py ams_migrate
```

Migrate Tenant DB

```bash
docker-compose -f docker-compose.admin.yml run backend python manage.py ams_migrate --tenant "<uuid>"
```

1. Apply specific app migration:
    ```bash
    docker-compose -f docker-compose.admin.yml run backend python manage.py ams_migrate app_name --tenant "<uuid>"
    ```
2. Rollback to specific migration:
    ```bash
    docker-compose -f docker-compose.admin.yml run backend python manage.py ams_migrate app_name migration_name --tenant "<uuid>"
    ```
3. Fake migration (mark migration as applied without running SQL):
    ```bash
    docker-compose -f docker-compose.admin.yml run backend python manage.py ams_migrate app_name migration_name --tenant "<uuid>" --fake
    ```

## 👤 Super Admin Setup

Create a SuperAdmin user in the Admin DB. The command fetches-or-creates the matching
identity provider user (Auth0 or Authentik) by email automatically — no provider id needed:

```bash
docker-compose -f docker-compose.admin.yml run backend python manage.py create_superadmin --email "admin@example.com" --password "Admin@1234"
```

## 🏗️ Tenant Provisioning

Provision a tenant locally (Example: NR Tenant):

```bash
docker-compose -f docker-compose.admin.yml run backend python ./scripts/nr_tenant_provisioning_local.py
```

## 📝 Migration Notes

    1. Admin DB: Used for system-wide configuration, superadmins, and tenant metadata.
    2. Tenant DBs: Each tenant has its own database (tenant_<uuid>).
    3. Migrations can be applied per tenant or for all tenants depending on your workflow.
    4. The custom commands ams_makemigrations, ams_showmigrations, and ams_migrate ensure the correct DB is targeted.

## To Access Tenant Application

Navigate to the Tenant Application/Login.
```bash
http://localhost:3000
```

## To Access Admin Application
Navigate to the Admin Portal/Login.
```bash
http://localhost:3001
```
