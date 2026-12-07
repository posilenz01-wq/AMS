import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

User = get_user_model()


class TransactionType(models.Model):
    """
    Model for transaction types.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"), blank=True, null=True)
    is_active = models.BooleanField(_("Active"), default=True)

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_transaction_types",
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_transaction_types",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = _("Transaction Type")
        verbose_name_plural = _("Transaction Types")
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return str(self.name)


class Transaction(models.Model):
    """
    Model for asset transactions.
    """

    # Transaction status choices
    STATUS_PENDING = "pending"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (STATUS_PENDING, _("Pending")),
        (STATUS_COMPLETED, _("Completed")),
        (STATUS_CANCELLED, _("Cancelled")),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transaction_type = models.ForeignKey(
        TransactionType,
        on_delete=models.PROTECT,
        related_name="transactions",
        verbose_name=_("Transaction Type"),
    )
    amount = models.DecimalField(_("Amount"), max_digits=15, decimal_places=2)
    date = models.DateTimeField(_("Transaction Date"))
    description = models.TextField(_("Description"), blank=True, null=True)
    related_asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.CASCADE,
        related_name="transactions",
        verbose_name=_("Related Asset"),
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )

    # Timestamps
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="created_transactions",
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        related_name="updated_transactions",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = _("Transaction")
        verbose_name_plural = _("Transactions")
        ordering = ["-date"]
        indexes = [
            models.Index(fields=["transaction_type"], name="idx_transaction_type"),
            models.Index(fields=["related_asset"], name="idx_transaction_asset"),
            models.Index(fields=["date"], name="idx_transaction_date"),
            models.Index(fields=["status"], name="idx_transaction_status"),
            models.Index(fields=["created_by"], name="idx_transaction_created_by"),
        ]

    def __str__(self):
        return f"{self.transaction_type} - {self.related_asset} - {self.amount}"

    def clean(self):
        """
        Custom validation for the Transaction model.
        """
        # Validate amount is non-negative
        if self.amount < 0:
            raise ValidationError(
                {"amount": _("Transaction amount cannot be negative.")}
            )

        # Additional validation can be added here
        super().clean()

    def save(self, *args, **kwargs):
        """
        Override save method to perform validation before saving.
        """
        self.clean()
        super().save(*args, **kwargs)
