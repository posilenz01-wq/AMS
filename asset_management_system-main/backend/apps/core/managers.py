"""
Custom model managers for the Asset Management System.

Usage Examples:

1. For models that need soft-delete only:
   
   class MyModel(SoftDeleteMixin, models.Model):
       name = models.CharField(max_length=100)
       objects = DeleteManager()
   
   # Usage:
   MyModel.objects.all()              # Excludes deleted items
   MyModel.objects.all_with_deleted() # Includes deleted items
   MyModel.objects.deleted_only()     # Only deleted items
   
2. For models that need both company filtering and soft-delete:
   
   class MyModel(SoftDeleteMixin, models.Model):
       company = models.ForeignKey("company.Company", on_delete=models.CASCADE)
       name = models.CharField(max_length=100)
       objects = CompanyManager()
   
   # Usage:
   MyModel.objects.all()              # Current company, excludes deleted
   MyModel.objects.all_with_deleted() # Current company, includes deleted
   MyModel.objects.deleted_only()     # Current company, only deleted
   
3. Instance methods:
   
   instance = MyModel.objects.get(id=1)
   instance.delete()      # Soft delete (sets is_deleted=True)
   instance.restore()     # Restore (sets is_deleted=False)
   instance.hard_delete() # Permanent delete from database
   
4. QuerySet methods:
   
   MyModel.objects.filter(name='test').delete()  # Soft delete matching records
   MyModel.objects.filter(name='test').restore() # Restore matching records
   MyModel.objects.filter(name='test').hard_delete() # Hard delete matching records
"""

from django.db import models
from django.db.models.query import QuerySet
from django.core.exceptions import FieldDoesNotExist
from .company_context import get_current_company_id
from mptt.managers import TreeManager

# List of known indirect relations to company, extend as needed
INDIRECT_COMPANY_RELATIONS = [
        "asset", "parent_asset", "site", "tag", "manufacturer","department",
        "user_group", "cost_template", "checklist_template", "workflow_template",
        "workflow_transaction", "template", "audit_request", "bulk_upload",
        "transfer_request", "asset_disposal_request"
    ]

_field_cache = {}

class DeleteQuerySet(QuerySet):
    """
    QuerySet that automatically filters out soft-deleted records.
    """

    def _has_field(self, field_name):
        """Check if the model has a specific field."""
        model_key = (self.model, field_name)
        if model_key not in _field_cache:
            try:
                self.model._meta.get_field(field_name)
                _field_cache[model_key] = True
            except FieldDoesNotExist:
                _field_cache[model_key] = False
        return _field_cache[model_key]

    def _filter_or_exclude(self, negate, args, kwargs):
        """
        Core filtering method - all filter() and exclude() calls go through here.
        This is where we inject the soft-delete filter.
        """
        has_is_deleted = any(k == 'is_deleted' or k.startswith('is_deleted__') for k in kwargs)
        if self._has_field('is_deleted') and not has_is_deleted:
            kwargs['is_deleted'] = False
        
        return super()._filter_or_exclude(negate, args, kwargs)

    def all(self):
        """Override all() to apply soft-delete filter."""
        # Trigger the filter by calling filter() which uses _filter_or_exclude
        return self.filter()

    def all_with_deleted(self):
        """Return all records including soft-deleted ones."""
        return super().all()

    def deleted_only(self):
        """Return only soft-deleted records."""
        if self._has_field('is_deleted'):
            return super().filter(is_deleted=True)
        return self.none()

    def delete(self):
        """Soft delete by setting is_deleted=True."""
        if self._has_field('is_deleted'):
            count = self.count()
            self.update(is_deleted=True)
            return (count, {self.model._meta.label: count})
        return super().delete()

    def _model_has_company_id(self):
        return any(f.name == "company" for f in self.model._meta.get_fields()) 
    def hard_delete(self):
        """Permanently delete records from database."""
        return super().delete()

    def restore(self):
        """Restore soft-deleted records."""
        if self._has_field('is_deleted'):
            count = self.update(is_deleted=False)
            return count
        return 0


class CompanyQuerySet(DeleteQuerySet):
    """
    QuerySet that filters by company_id and soft-delete status.
    """

    def _get_company_filter_kwargs(self):
        """
        Determine the company filter based on model structure.
        Returns None if no company filtering should be applied.
        """
        # company_id = get_current_company_id()
        # if not company_id:
        #     return None

        # # Case 1: Direct company field
        # if self._has_field('company'):
        #     return {'company_id': company_id}

        # # Case 2: Indirect relation via known fields
        # for field_name in INDIRECT_COMPANY_RELATIONS:
        #     if self._has_field(field_name):
        #         try:
        #             field = self.model._meta.get_field(field_name)
        #             if field.is_relation:
        #                 return {f"{field_name}__company_id": company_id}
        #         except FieldDoesNotExist:
        #             continue

        return None

    def _filter_or_exclude(self, negate, args, kwargs):
        """
        Core filtering method - injects both company and soft-delete filters.
        """
        # Add company filter if applicable
        company_filter = self._get_company_filter_kwargs()
        if company_filter:
            for key, value in company_filter.items():
                if key not in kwargs:
                    kwargs[key] = value

        # Call parent to add soft-delete filter
        return super()._filter_or_exclude(negate, args, kwargs)

    def create(self, **kwargs):
        """Auto-inject company_id on create."""
        if self._has_field('company'):
            company_id = get_current_company_id()
            if company_id and 'company_id' not in kwargs and 'company' not in kwargs:
                kwargs['company_id'] = company_id
        return super().create(**kwargs)

    def get_or_create(self, defaults=None, **kwargs):
        """Auto-inject company_id on get_or_create."""
        if self._has_field('company'):
            company_id = get_current_company_id()
            if company_id and 'company_id' not in kwargs and 'company' not in kwargs:
                kwargs['company_id'] = company_id
                if defaults and 'company_id' not in defaults and 'company' not in defaults:
                    defaults['company_id'] = company_id
        return super().get_or_create(defaults=defaults, **kwargs)

    def update_or_create(self, defaults=None, **kwargs):
        """Auto-inject company_id on update_or_create."""
        if self._has_field('company'):
            company_id = get_current_company_id()
            if company_id and 'company_id' not in kwargs and 'company' not in kwargs:
                kwargs['company_id'] = company_id
                if defaults and 'company_id' not in defaults and 'company' not in defaults:
                    defaults['company_id'] = company_id
        return super().update_or_create(defaults=defaults, **kwargs)


class DeleteManager(models.Manager):
    """Manager for soft-delete functionality."""
    
    def get_queryset(self):
        return DeleteQuerySet(self.model, using=self._db)

    def all(self):
        """Return queryset with soft-deleted records excluded.

        Manager.all() bypasses QuerySet.all(), so we must explicitly call
        filter() here to trigger _filter_or_exclude and inject is_deleted=False.
        Without this, Model.objects.all() returns ALL records including deleted.
        """
        return self.get_queryset().filter()

    def all_with_deleted(self):
        return self.get_queryset().all_with_deleted()

    def deleted_only(self):
        return self.get_queryset().deleted_only()

    def hard_delete(self):
        return self.get_queryset().hard_delete()

class CompanyManager(DeleteManager):
    """Manager for company-scoped soft-delete functionality."""
    
    def get_queryset(self):
        return CompanyQuerySet(self.model, using=self._db)


class CompanyTreeManager(CompanyManager, TreeManager):
    """Manager for company-scoped soft-delete functionality with tree structure."""
    
    def get_queryset(self):
        return CompanyQuerySet(self.model, using=self._db)