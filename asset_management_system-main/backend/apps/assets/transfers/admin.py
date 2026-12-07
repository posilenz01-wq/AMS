"""
Admin configuration for asset transfers.
"""
from django.contrib import admin
from apps.assets.transfers.models import (
    AssetTransferRequest,
    AssetTransferRequestDetail,
    AssetTransferHistory,
)


@admin.register(AssetTransferRequest)
class AssetTransferRequestAdmin(admin.ModelAdmin):
    """
    Admin configuration for AssetTransferRequest model.
    """
    list_display = ('id', 'reason', 'to_location', 'status', 'created_at', 'created_by')
    list_filter = ('status', 'reason', 'created_at')
    search_fields = ('id', 'comments')
    readonly_fields = ('created_at', 'completed_at')
    date_hierarchy = 'created_at'
    raw_id_fields = ('to_location', 'target_custodian', 'target_department', 'created_by', 'vehicle')


@admin.register(AssetTransferRequestDetail)
class AssetTransferRequestDetailAdmin(admin.ModelAdmin):
    """
    Admin configuration for AssetTransferRequestDetail model.
    """
    list_display = ('id', 'transfer_request', 'asset', 'from_location')
    list_filter = ('from_location',)
    search_fields = ('asset__asset_tag', 'asset__asset_name')
    raw_id_fields = ('transfer_request', 'asset', 'from_location', 'current_custodian', 'current_department')


@admin.register(AssetTransferHistory)
class AssetTransferHistoryAdmin(admin.ModelAdmin):
    """
    Admin configuration for AssetTransferHistory model.
    """
    list_display = ('id', 'asset', 'transfer_date', 'from_location', 'to_location', 'status')
    list_filter = ('status', 'reason', 'transfer_date')
    search_fields = ('asset__asset_tag', 'asset__asset_name', 'comments')
    date_hierarchy = 'transfer_date'
    raw_id_fields = ('asset', 'from_location', 'to_location', 'assigned_to', 'department', 'created_by')
