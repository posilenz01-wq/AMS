# Developer Guide - Multi-Tenancy Implementation

## Table of Contents

1. [Getting Started](#getting-started)
2. [Model Implementation](#model-implementation)
3. [View and API Development](#view-and-api-development)
4. [Background Tasks](#background-tasks)
5. [Testing Multi-Tenant Code](#testing-multi-tenant-code)
6. [Best Practices](#best-practices)
7. [Common Patterns](#common-patterns)

---

## Getting Started

### Prerequisites

- Django 4.2+
- PostgreSQL
- Celery with Redis/RabbitMQ
- Auth0 account
- Azure/AWS/GCP account (for infrastructure)

### Key Concepts

#### Tenant vs Company
In this system, **tenant** and **company** are synonymous:
- **Tenant**: Infrastructure/database perspective
- **Company**: Application/business logic perspective
- Both use the same UUID identifier

#### Database Architecture
- **Admin Database**: Stores tenant metadata, admin users, provisioning state
- **Tenant Databases**: One per tenant, contains business data (assets, users, workflows)

---

## Model Implementation

### 1. Creating Tenant-Scoped Models

All business logic models should be tenant-scoped using the `CompanyManager`:

```python
# ✅ Good - Tenant-scoped model
from django.db import models
from apps.core.managers import CompanyManager

class Asset(models.Model):
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="assets"
    )
    name = models.CharField(max_length=100)
    # ... other fields
    
    # Use CompanyManager for automatic filtering
    objects = CompanyManager()
    
    # Optional: Keep unfiltered manager for admin operations
    all_objects = models.Manager()
    
    class Meta:
        # Include company in unique constraints
        unique_together = [('company', 'name')]
```

### 2. Models with Indirect Company Relations

For models that relate to company through other models:

```python
class AssetDocument(models.Model):
    asset = models.ForeignKey(
        "assets.Asset",  # Asset has company field
        on_delete=models.CASCADE,
        related_name="documents"
    )
    name = models.CharField(max_length=100)
    
    # CompanyManager can traverse relationships
    objects = CompanyManager()
```

### 3. Admin Database Models

Models in the admin database don't use `CompanyManager`:

```python
# apps/multi_tenancy/models.py
class ClientOrganization(models.Model):
    """This lives in the admin database"""
    name = models.CharField(max_length=100)
    # ... other fields
    
    # Use default manager - no company filtering
    objects = models.Manager()
```

---

## View and API Development

### 1. ViewSet Implementation

Most ViewSets work automatically with `CompanyManager`:

```python
from rest_framework import viewsets
from apps.core.permissions.company_permissions import CompanyFilterBackend

class AssetViewSet(viewsets.ModelViewSet):
    queryset = Asset.objects.all()  # Automatically filtered by company
    serializer_class = AssetSerializer
    filter_backends = [CompanyFilterBackend]  # Additional security layer
    
    def perform_create(self, serializer):
        # Company is automatically set by CompanyManager
        serializer.save()
```

### 2. Function-Based Views

For function-based views, use the `@company_required` decorator:

```python
from django.http import JsonResponse
from apps.core.decorators import company_required

@company_required
def asset_stats(request):
    # Context is already set by decorator
    total_assets = Asset.objects.count()
    return JsonResponse({'total': total_assets})
```

### 3. Manual Context Management

When you need explicit control:

```python
from apps.core.company_context import company_context

def process_multiple_tenants(request):
    results = []
    
    for company_id in request.data['company_ids']:
        with company_context(company_id):
            stats = Asset.objects.aggregate(
                total=Count('id'),
                active=Count('id', filter=Q(status='active'))
            )
            results.append({
                'company_id': company_id,
                'stats': stats
            })
    
    return JsonResponse({'results': results})
```

### 4. Admin Views (Cross-Tenant)

For admin operations that work across tenants:

```python
from apps.multi_tenancy.models import ClientOrganization

class TenantManagementView(APIView):
    permission_classes = [IsSuperAdmin]
    
    def get(self, request):
        # This operates on admin database
        tenants = ClientOrganization.objects.all()
        return Response(TenantSerializer(tenants, many=True).data)
```

---

## Background Tasks

### 1. Celery Task with Tenant Context

Always include `company_id` parameter and use context:

```python
from celery import shared_task
from apps.core.company_context import company_context

@shared_task
def process_assets(asset_ids, company_id):
    with company_context(company_id):
        # All queries are now tenant-scoped
        assets = Asset.objects.filter(id__in=asset_ids)
        for asset in assets:
            process_asset(asset)

# Queue the task
process_assets.delay([1, 2, 3], company_id=str(request.company.id))
```

### 2. Task Decorator Pattern

Create reusable decorators for tenant tasks:

```python
from functools import wraps
from apps.core.company_context import company_context

def with_company_context(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        company_id = kwargs.pop('company_id', None)
        if not company_id:
            raise ValueError("company_id is required")
            
        with company_context(company_id):
            return f(*args, **kwargs)
    return wrapper

@shared_task
@with_company_context
def bulk_update_assets(updates, company_id=None):
    # company_id is handled by decorator
    Asset.objects.filter(id__in=updates.keys()).update(**updates)
```

### 3. Multi-Tenant Processing

For operations across all tenants:

```python
@shared_task
def sync_all_tenants():
    from apps.multi_tenancy.models import ClientOrganization
    
    active_tenants = ClientOrganization.objects.filter(is_active=True)
    
    for tenant in active_tenants:
        with company_context(tenant.id):
            try:
                # Tenant-specific processing
                sync_tenant_data()
                logger.info(f"Synced tenant {tenant.name}")
            except Exception as e:
                logger.error(f"Failed to sync tenant {tenant.name}: {e}")
```

---

## Testing Multi-Tenant Code

### 1. Test Setup

```python
from django.test import TestCase
from apps.core.company_context import company_context
from apps.company.models import Company

class AssetTestCase(TestCase):
    def setUp(self):
        self.company1 = Company.objects.create(name="Company 1")
        self.company2 = Company.objects.create(name="Company 2")
        
    def test_tenant_isolation(self):
        # Create assets for company1
        with company_context(self.company1.id):
            Asset.objects.create(name="Asset 1")
            Asset.objects.create(name="Asset 2")
            self.assertEqual(Asset.objects.count(), 2)
        
        # Verify company2 sees no assets
        with company_context(self.company2.id):
            self.assertEqual(Asset.objects.count(), 0)
        
        # Verify isolation when switching back
        with company_context(self.company1.id):
            self.assertEqual(Asset.objects.count(), 2)
```

### 2. API Testing

```python
from rest_framework.test import APITestCase

class AssetAPITestCase(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Test Co")
        self.user = User.objects.create(
            email="test@example.com",
            company=self.company
        )
        
    def test_asset_list_filtered(self):
        # Set company context
        with company_context(self.company.id):
            Asset.objects.create(name="Test Asset")
            
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/assets/')
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
```

### 3. Celery Task Testing

```python
from unittest.mock import patch

class TaskTestCase(TestCase):
    def test_process_assets_task(self):
        company = Company.objects.create(name="Test Company")
        
        with company_context(company.id):
            asset = Asset.objects.create(name="Test Asset")
        
        # Test the task
        result = process_assets.apply(
            args=[[asset.id]],
            kwargs={'company_id': str(company.id)}
        )
        
        self.assertTrue(result.successful())
```

---

## Best Practices

### 1. Always Use Company Context

```python
# ❌ Bad - No tenant context
def process_data(data):
    assets = Asset.objects.all()  # Could return data from wrong tenant!

# ✅ Good - Explicit context
def process_data(data, company_id):
    with company_context(company_id):
        assets = Asset.objects.all()  # Properly scoped
```

### 2. Include Company in Unique Constraints

```python
class Asset(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    serial_number = models.CharField(max_length=50)
    
    class Meta:
        # Prevent duplicate serials within same company
        unique_together = [('company', 'serial_number')]
```

### 3. Handle Context in Signals

```python
from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=Asset)
def handle_asset_creation(sender, instance, created, **kwargs):
    if created:
        # Include company context in background task
        notify_asset_created.delay(
            asset_id=instance.id,
            company_id=str(instance.company_id)
        )
```

### 4. Validate Company Access

```python
class AssetViewSet(viewsets.ModelViewSet):
    def get_object(self):
        obj = super().get_object()
        
        # Additional security: ensure object belongs to current company
        current_company = get_current_company_id()
        if str(obj.company_id) != str(current_company):
            raise PermissionDenied("Access denied")
            
        return obj
```

---

## Common Patterns

### 1. Cross-Tenant Admin Operations

```python
class AdminReportView(APIView):
    permission_classes = [IsSuperAdmin]
    
    def get(self, request):
        report_data = []
        
        # Use admin database for tenant list
        tenants = ClientOrganization.objects.filter(is_active=True)
        
        for tenant in tenants:
            with company_context(tenant.id):
                stats = {
                    'tenant_name': tenant.name,
                    'asset_count': Asset.objects.count(),
                    'user_count': User.objects.count(),
                }
                report_data.append(stats)
        
        return Response(report_data)
```

### 2. Conditional Context Usage

```python
def get_assets(company_id=None, include_all=False):
    if include_all and request.user.is_superuser:
        # Admin can see all assets across tenants
        return Asset.all_objects.all()
    elif company_id:
        # Specific company context
        with company_context(company_id):
            return Asset.objects.all()
    else:
        # Use current context
        return Asset.objects.all()
```

### 3. Bulk Operations Across Tenants

```python
@shared_task
def bulk_operation_all_tenants(operation_data):
    from apps.multi_tenancy.models import ClientOrganization
    
    results = {}
    tenants = ClientOrganization.objects.filter(is_active=True)
    
    for tenant in tenants:
        try:
            with company_context(tenant.id):
                # Perform tenant-specific operation
                result = perform_operation(operation_data)
                results[str(tenant.id)] = {'success': True, 'result': result}
        except Exception as e:
            results[str(tenant.id)] = {'success': False, 'error': str(e)}
    
    return results
```

### 4. API Response with Tenant Context

```python
class AssetListView(APIView):
    def get(self, request):
        company_id = get_current_company_id()
        
        with company_context(company_id):
            assets = Asset.objects.all()
            
        return Response({
            'company_id': company_id,
            'assets': AssetSerializer(assets, many=True).data,
            'meta': {
                'total_count': assets.count(),
                'company_name': Company.objects.get(id=company_id).name
            }
        })
```

---

## Troubleshooting

### Common Issues

1. **Models not filtered by company**
   - Ensure you're using `CompanyManager()`
   - Check that company context is set

2. **Foreign key constraints across companies**
   - Make sure related models also use company filtering
   - Use `select_related` with company fields

3. **Celery tasks accessing wrong data**
   - Always pass `company_id` to tasks
   - Use `company_context()` in task functions

4. **Admin operations failing**
   - Use `all_objects` manager for admin views
   - Don't use company context for admin database models

### Debugging Tips

```python
# Check current context
from apps.core.company_context import get_current_company_id
print(f"Current company: {get_current_company_id()}")

# Verify model manager
print(f"Model manager: {Asset._default_manager.__class__}")

# Check queryset filtering
qs = Asset.objects.all()
print(f"Query: {qs.query}")
```

---

## Migration Considerations

When adding multi-tenancy to existing models:

1. **Add company field**:
   ```python
   # Migration
   operations = [
       migrations.AddField(
           model_name='asset',
           name='company',
           field=models.ForeignKey('company.Company', on_delete=models.CASCADE)
       ),
   ]
   ```

2. **Populate company data**:
   ```python
   # Data migration
   def populate_company_field(apps, schema_editor):
       Asset = apps.get_model('assets', 'Asset')
       Company = apps.get_model('company', 'Company')
       
       default_company = Company.objects.first()
       Asset.objects.update(company=default_company)
   ```

3. **Switch to CompanyManager**:
   ```python
   # In model
   objects = CompanyManager()  # Add this
   ```

---

*For more detailed examples, see the [API Reference](../api/) and [Common Patterns](./common-patterns.md) documentation.*