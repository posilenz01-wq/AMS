from django.contrib import admin
from apps.audits.models import (
    AuditRequest, DetailedAuditConfig, SpecificAssetAuditConfig, AuditAsset,
    AuditStatusHistory
)


@admin.register(AuditRequest)
class AuditRequestAdmin(admin.ModelAdmin):
    """
    Admin configuration for the AuditRequest model.
    """
    list_display = ('name', 'audit_type', 'audit_scope', 'status', 'start_date', 'end_date', 'created_by', 'assigned_auditor')
    list_filter = ('audit_type', 'audit_scope', 'status', 'start_date', 'end_date')
    search_fields = ('name',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('name', 'audit_type', 'audit_scope', 'status')
        }),
        ('Dates', {
            'fields': ('start_date', 'end_date', 'created_at', 'updated_at')
        }),
        ('Users', {
            'fields': ('created_by', 'assigned_auditor', 're_verifier')
        }),
        ('Configuration', {
            'fields': ('visible_fields',)
        }),
    )


@admin.register(DetailedAuditConfig)
class DetailedAuditConfigAdmin(admin.ModelAdmin):
    """
    Admin configuration for the DetailedAuditConfig model.
    """
    list_display = ('id', 'audit_request')
    list_filter = ('audit_request__audit_type', 'audit_request__status')
    search_fields = ('audit_request__name',)
    
    fieldsets = (
        (None, {
            'fields': ('audit_request',)
        }),
        ('Filters', {
            'fields': ('categories', 'locations', 'departments', 'statuses', 'conditions')
        }),
    )
    
    def get_queryset(self, request):
        """
        Prefetch related audit_request to optimize admin list view.
        """
        return super().get_queryset(request).select_related('audit_request')


@admin.register(SpecificAssetAuditConfig)
class SpecificAssetAuditConfigAdmin(admin.ModelAdmin):
    """
    Admin configuration for the SpecificAssetAuditConfig model.
    """
    list_display = ('id', 'audit_request', 'get_assets_count')
    list_filter = ('audit_request__audit_type', 'audit_request__status')
    search_fields = ('audit_request__name',)
    
    fieldsets = (
        (None, {
            'fields': ('audit_request',)
        }),
    )
    
    def get_assets_count(self, obj):
        """
        Return the number of assets in the audit configuration.
        """
        return obj.assets.count()
    get_assets_count.short_description = 'Assets Count'
    
    def get_queryset(self, request):
        """
        Prefetch related audit_request to optimize admin list view.
        """
        return super().get_queryset(request).select_related('audit_request')


@admin.register(AuditAsset)
class AuditAssetAdmin(admin.ModelAdmin):
    """
    Admin configuration for the AuditAsset model.
    """
    list_display = ('id', 'audit_request', 'asset', 'status', 'verified_by', 'verified_at', 'is_extra_asset')
    list_filter = ('status', 'is_extra_asset', 'verified_at', 'audit_request__name')
    search_fields = ('audit_request__name', 'asset__name', 'remarks')
    
    fieldsets = (
        (None, {
            'fields': ('audit_request', 'asset')
        }),
        ('Verification', {
            'fields': ('status', 'verified_by', 'verified_at', 'remarks')
        }),
        ('Extra Asset', {
            'fields': ('is_extra_asset',)
        }),
    )
    
    def get_queryset(self, request):
        """
        Prefetch related audit_request and asset to optimize admin list view.
        """
        return super().get_queryset(request).select_related('audit_request', 'asset', 'verified_by')


@admin.register(AuditStatusHistory)
class AuditStatusHistoryAdmin(admin.ModelAdmin):
    """
    Admin configuration for the AuditStatusHistory model.
    """
    list_display = ('id', 'audit_request', 'status', 'changed_by', 'changed_at')
    list_filter = ('status', 'changed_at', 'audit_request__name')
    search_fields = ('audit_request__name', 'comments')
    
    fieldsets = (
        (None, {
            'fields': ('audit_request', 'status')
        }),
        ('Change Information', {
            'fields': ('changed_by', 'changed_at', 'comments')
        }),
    )
    
    readonly_fields = ('changed_at',)
    
    def get_queryset(self, request):
        """
        Prefetch related audit_request and changed_by to optimize admin list view.
        """
        return super().get_queryset(request).select_related('audit_request', 'changed_by')