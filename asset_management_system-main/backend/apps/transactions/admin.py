from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """
    Admin configuration for Transaction model.
    """

    list_display = (
        "id",
        "transaction_type",
        "amount",
        "date",
        "related_asset",
        "status",
        "created_by",
        "created_at",
    )
    list_filter = ("transaction_type", "status", "date", "created_at")
    search_fields = (
        "description",
        "related_asset__asset_name",
        "related_asset__asset_tag",
        "created_by__username",
    )
    readonly_fields = ("created_at", "updated_at", "created_by", "updated_by")
    fieldsets = (
        (None, {"fields": ("transaction_type", "amount", "date", "description")}),
        (_("Asset Information"), {"fields": ("related_asset",)}),
        (_("Status"), {"fields": ("status",)}),
        (
            _("Audit Information"),
            {
                "fields": ("created_at", "updated_at", "created_by", "updated_by"),
                "classes": ("collapse",),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        """
        Override save_model to set created_by and updated_by fields.
        """
        if not change:  # If creating a new object
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)
