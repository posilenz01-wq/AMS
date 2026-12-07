# from django.contrib import admin
# from simple_history.admin import SimpleHistoryAdmin
# from .models import (
#     ClientOrganization,
#     ConnectionConfiguration,
#     ProvisioningStep,
#     ClientAdminUser,
#     AuditLog,
# )


# @admin.register(ClientOrganization)
# class ClientOrganizationAdmin(SimpleHistoryAdmin):
#     list_display = ('name', 'organization_id', 'provisioning_status', 'is_active', 'created_at')
#     list_filter = ('provisioning_status', 'is_active', 'created_at')
#     search_fields = ('name', 'organization_id', 'contact_email')
#     readonly_fields = ('id', 'created_at', 'updated_at', 'created_by', 'updated_by')
#     fieldsets = (
#         (None, {
#             'fields': ('id', 'name', 'description', 'organization_id', 'is_active')
#         }),
#         ('Provisioning Information', {
#             'fields': ('provisioning_status', 'provisioning_started_at', 'provisioning_completed_at')
#         }),
#         ('Contact Information', {
#             'fields': ('contact_name', 'contact_email', 'contact_phone')
#         }),
#         ('Subscription Information', {
#             'fields': ('subscription_plan', 'subscription_start_date', 'subscription_end_date')
#         }),
#         ('Custom Metadata', {
#             'fields': ('custom_metadata',)
#         }),
#         ('Audit Information', {
#             'fields': ('created_at', 'updated_at', 'created_by', 'updated_by')
#         }),
#     )


# @admin.register(ConnectionConfiguration)
# class ConnectionConfigurationAdmin(SimpleHistoryAdmin):
#     list_display = ('client_organization', 'is_active', 'created_at')
#     list_filter = ('is_active', 'created_at')
#     search_fields = ('client_organization__name',)
#     readonly_fields = ('id', 'created_at', 'updated_at', 'created_by', 'updated_by')
#     fieldsets = (
#         (None, {
#             'fields': ('id', 'client_organization', 'is_active')
#         }),
#         ('Connection Details', {
#             'fields': ('database_key_vault_uri', 'storage_key_vault_uri', 'connection_details')
#         }),
#         ('Audit Information', {
#             'fields': ('created_at', 'updated_at', 'created_by', 'updated_by')
#         }),
#     )


# @admin.register(ProvisioningStep)
# class ProvisioningStepAdmin(admin.ModelAdmin):
#     list_display = ('step_name', 'client_organization', 'status', 'step_order', 'started_at', 'completed_at')
#     list_filter = ('status', 'created_at')
#     search_fields = ('step_name', 'client_organization__name')
#     readonly_fields = ('id', 'created_at', 'updated_at')
#     fieldsets = (
#         (None, {
#             'fields': ('id', 'client_organization', 'step_name', 'step_description', 'step_order')
#         }),
#         ('Status Information', {
#             'fields': ('status', 'error_message', 'retry_count')
#         }),
#         ('Timing Information', {
#             'fields': ('started_at', 'completed_at', 'created_at', 'updated_at')
#         }),
#         ('Execution Information', {
#             'fields': ('executed_by',)
#         }),
#     )


# @admin.register(ClientAdminUser)
# class ClientAdminUserAdmin(SimpleHistoryAdmin):
#     list_display = ('user', 'client_organization','is_active', 'created_at')
#     list_filter = ('is_active', 'created_at')
#     search_fields = ('user__email', 'client_organization__name')
#     readonly_fields = ('id', 'created_at', 'updated_at', 'created_by', 'updated_by')
#     fieldsets = (
#         (None, {
#             'fields': ('id', 'client_organization', 'user', 'is_active')
#         }),
#         ('Audit Information', {
#             'fields': ('created_at', 'updated_at', 'created_by', 'updated_by')
#         }),
#     )


# @admin.register(AuditLog)
# class AuditLogAdmin(admin.ModelAdmin):
#     list_display = ('action', 'action_type', 'resource_type', 'user_email', 'timestamp')
#     list_filter = ('action_type', 'resource_type', 'timestamp')
#     search_fields = ('action', 'user_email', 'resource_id', 'client_organization__name')
#     readonly_fields = ('id', 'timestamp')
#     fieldsets = (
#         (None, {
#             'fields': ('id', 'client_organization', 'action', 'action_type')
#         }),
#         ('Resource Information', {
#             'fields': ('resource_type', 'resource_id', 'details')
#         }),
#         ('User Information', {
#             'fields': ('user', 'user_email', 'ip_address')
#         }),
#         ('Timing Information', {
#             'fields': ('timestamp',)
#         }),
#     )