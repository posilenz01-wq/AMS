"""
Core models for the Asset Management System.
"""

import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from apps.core.managers import CompanyManager


def validate_phone_number(value):
    """
    Standalone validator for phone number fields.
    Enforces E.164 format with mandatory country code.
    Can also be used independently on any CharField.
    """
    import phonenumbers

    if not value:
        return

    value = value.strip()

    if not value.startswith("+"):
        raise ValidationError(
            _("Phone number must include country code (e.g. +91)."),
            code="invalid_phone_no_country_code",
        )

    try:
        parsed = phonenumbers.parse(value, None)
        if not phonenumbers.is_valid_number(parsed):
            raise ValidationError(
                _("Enter a valid phone number."),
                code="invalid_phone_number",
            )
    except phonenumbers.NumberParseException:
        raise ValidationError(
            _("Enter a valid phone number format."),
            code="invalid_phone_format",
        )


"""
Examples:


phone_country_code = serializers.CharField(
        source="get_phone_country_code",
        read_only=True
    )
phone_national_number = serializers.CharField(
    source="get_phone_national_number",
    read_only=True
)

phone_data = serializers.JSONField(source="get_phone_data", read_only=True)
"""

class PhoneNumberField(models.CharField):
    description = "Phone number with mandatory country code"

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("max_length", 20)
        # Prepend the built-in validator; user-supplied validators are preserved.
        user_validators = list(kwargs.pop("validators", []))
        kwargs["validators"] = [validate_phone_number] + user_validators
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        # max_length=20 is always set in __init__, omit it to keep migrations clean.
        if kwargs.get("max_length") == 20:
            del kwargs["max_length"]
        # validate_phone_number is always added implicitly; strip it so migrations
        # don't record it as an explicit user-supplied validator.
        validators = kwargs.get("validators", [])
        kwargs["validators"] = [v for v in validators if v is not validate_phone_number]
        if not kwargs["validators"]:
            del kwargs["validators"]
        return name, path, args, kwargs

    def to_python(self, value):
        # Validation is handled by validate_phone_number (wired via __init__).
        # This method is responsible only for normalizing to E.164.
        import phonenumbers

        if not value:
            return value
        try:
            return self._normalize(value)
        except (phonenumbers.NumberParseException, Exception):
            # Return as-is; validate_phone_number will raise the proper error.
            return value
        
    def _normalize(self, value):
        """Pure normalization, no validation side effects."""
        import phonenumbers

        value = value.strip()
        parsed = phonenumbers.parse(value, None)
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)

    def get_prep_value(self, value):
        if not value:
            return None  # if is empty or None, store as NULL in DB
        return self._normalize(value)
    
    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)

        # get_<field>_country_code()
        def get_dial_code(instance):
            import phonenumbers

            value = getattr(instance, name)
            if not value:
                return None
            try:
                parsed = phonenumbers.parse(value, "IN")
                return f"+{parsed.country_code}"
            except phonenumbers.NumberParseException:
                return None

        # get_<field>_national_number()
        def get_national_number(instance):
            import phonenumbers

            value = getattr(instance, name)
            if not value:
                return None
            try:
                parsed = phonenumbers.parse(value, "IN")
                return str(parsed.national_number)
            except phonenumbers.NumberParseException:
                return None

        def get_phone_data(instance):
            import phonenumbers

            value = getattr(instance, name)
            if not value:
                return None

            parsed = phonenumbers.parse(value, "IN")

            return {
                "dial_code": f"+{parsed.country_code}" if parsed.country_code is not None else None,
                "national_number": str(parsed.national_number) if parsed.national_number is not None else None,
            }

        setattr(cls, f"get_{name}_dial_code", get_dial_code)
        setattr(cls, f"get_{name}_national_number", get_national_number)
        setattr(cls, f"get_{name}_data", get_phone_data)



class BaseModel(models.Model):
    """
    Base model for all models in the system.
    Provides common fields like UUID primary key, timestamps, and company_id.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
    created_by = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        related_name="%(class)s_created",
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        related_name="%(class)s_updated",
        blank=True,
        null=True,
    )

    objects = CompanyManager()

    class Meta:
        abstract = True