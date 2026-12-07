from django.contrib import admin
from apps.custom_forms.models import (
    ListMaster,
    ListMasterOption,
    CustomSection,
    CustomFieldDefinition,
    SystemFieldVisibility,
)


class ListMasterOptionInline(admin.TabularInline):
    model = ListMasterOption
    extra = 1
    fields = ("label", "order")
    ordering = ("order",)


@admin.register(ListMaster)
class ListMasterAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "created_at")
    list_filter = ("company",)
    search_fields = ("name",)
    readonly_fields = ("created_at", "updated_at")
    inlines = [ListMasterOptionInline]


@admin.register(ListMasterOption)
class ListMasterOptionAdmin(admin.ModelAdmin):
    list_display = ("label", "list_master", "company", "order")
    list_filter = ("company",)
    search_fields = ("label", "list_master__name")
    readonly_fields = ("created_at",)


@admin.register(CustomSection)
class CustomSectionAdmin(admin.ModelAdmin):
    list_display = ("name", "content_type", "company", "order", "created_at")
    list_filter = ("company", "content_type")
    search_fields = ("name",)
    readonly_fields = ("created_at",)


@admin.register(CustomFieldDefinition)
class CustomFieldDefinitionAdmin(admin.ModelAdmin):
    list_display = ("label", "field_type", "section", "company", "is_mandatory", "order")
    list_filter = ("company", "field_type", "is_mandatory")
    search_fields = ("label",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(SystemFieldVisibility)
class SystemFieldVisibilityAdmin(admin.ModelAdmin):
    list_display = ("slug", "content_type", "company", "is_hidden")
    list_filter = ("company", "content_type", "is_hidden")
    search_fields = ("slug",)
    readonly_fields = ("created_at",)
