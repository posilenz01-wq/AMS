# Company-Based Multi-Tenancy Implementation Guide

## Overview

This guide explains how to implement company-based multi-tenancy in the Asset Management System. The system uses a combination of:

1. Company Context - Thread-local storage for current company
2. Company Manager - Automatic filtering of querysets
3. Model Modifications - Company field and manager setup
4. Celery Integration - Maintaining company context in background tasks

## 1. Model Implementation

### 1.1 Base Company Field

All models that need company isolation should include the company field and use CompanyManager:

```python
from django.db import models
from apps.core.managers import CompanyManager

class YourModel(models.Model):
    company = models.ForeignKey(
        "company.Company",
        on_delete=models.CASCADE,
        related_name="your_models"
    )
    
    # Other fields...
    
    # Use the CompanyManager
    objects = CompanyManager()
    
    class Meta:
        # Add company to any unique constraints
        unique_together = [('company', 'name')]  # Example
```

### 1.2 Indirect Company Relations

For models that relate to company through another model:

```python
class RelatedModel(models.Model):
    parent = models.ForeignKey(
        'ParentModel',  # ParentModel has company field
        on_delete=models.CASCADE,
        related_name='related_models'
    )
    
    objects = CompanyManager()  # Still use CompanyManager
```

The CompanyManager is smart enough to traverse relationships to find the company link.

## 2. Company Manager Implementation

The CompanyManager automatically filters querysets based on the current company context:

```python
# apps/core/managers.py

class CompanyQuerySet(QuerySet):
    def _filter_by_company(self, queryset):
        company_id = get_current_company_id()
        if not company_id:
            return queryset
            
        # Try direct company field first
        if hasattr(queryset.model, 'company'):
            return queryset.filter(company_id=company_id)
            
        # Try known indirect relations
        for relation in INDIRECT_COMPANY_RELATIONS:
            if hasattr(queryset.model, relation):
                return queryset.filter(**{f"{relation}__company_id": company_id})
                
        return queryset

    def all(self):
        return self._filter_by_company(super().all())

    def filter(self, *args, **kwargs):
        return self._filter_by_company(super().filter(*args, **kwargs))
```

## 3. Company Context Implementation

The company context uses thread-local storage to maintain the current company:

```python
# apps/core/company_context.py

import threading
from contextlib import contextmanager

_company_context = threading.local()

def get_current_company_id():
    return getattr(_company_context, 'company_id', None)

def set_current_company_id(company_id):
    _company_context.company_id = company_id

@contextmanager
def company_context(company_id):
    previous = get_current_company_id()
    try:
        set_current_company_id(company_id)
        yield company_id
    finally:
        set_current_company_id(previous)
```

## 4. Celery Integration

### 4.1 Using in Celery Tasks

```python
# apps/your_app/tasks.py

from apps.core.company_context import company_context

@shared_task
def your_task(company_id, data):  # company_id as a first positional args
    with company_context(company_id):
        # Your task logic here
        # All queries will automatically be company-scoped
        YourModel.objects.create(name="test")  # Company is auto-added
```

### 4.2 Queuing Tasks

When queuing tasks, always include the company_id:

```python
# In your view or service
your_task.delay(company_id=request.company.id, data)
```

## 5. Usage Examples

### 5.1 In Views

```python
class YourModelViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        # CompanyManager automatically filters by current company
        return YourModel.objects.all()
```

### 5.2 In Background Tasks

```python
@shared_task
def process_data(company_id):
    with company_context(company_id):
        # All queries are automatically scoped to company
        items = YourModel.objects.all()  # Only gets items for current company
        for item in items:
            process_item(item)
```

### 5.3 In Management Commands

```python
class Command(BaseCommand):
    def handle(self, *args, **options):
        companies = Company.objects.all()
        for company in companies:
            with company_context(company.id):
                # All queries here are scoped to company
                self.process_company_data()
```

## 6. Performance Considerations

1. Use `select_related` for company fields to minimize queries
2. Add appropriate indexes on company_id fields
3. Consider caching frequently accessed company-specific data
4. Use bulk operations with company context when possible

## 7. Security Considerations

1. Always validate company access in views/APIs
2. Never expose company_id in public APIs
3. Add company to unique constraints where appropriate
4. Audit logs should include company context
5. Backup strategies should consider company isolation

## 8. Common Pitfalls

1. Forgetting to set company context in background tasks
2. Not handling company context in signals
3. Missing company in unique constraints
4. Not considering company in caching strategies
5. Exposing data across companies in APIs

## 9. Best Practices

1. Always use the CompanyManager unless explicitly needing cross-company queries
2. Set up proper indexes on company_id fields
3. Include company validation in form/serializer validation
4. Use transaction.atomic() with company_context when needed
5. Properly test company isolation in all features