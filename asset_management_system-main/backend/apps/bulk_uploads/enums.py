"""
Condition-specific configuration for workflow templates.

This module defines the mapping between field types and their corresponding
values, operators, and validation rules.
"""

from dataclasses import dataclass, field
from typing import Optional
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ImproperlyConfigured

class BUFieldType:
    """
    Enum-like class for field types in the bulk upload system.
    """
    DROPDOWN = 'dropdown'
    TEXT = 'text'
    NUMBER = 'number'
    DECIMAL = 'decimal'
    DATE = 'date'
    DATETIME = 'datetime'
    BOOLEAN = 'boolean'


@dataclass
class BulkFieldConfig:
    field_name: str
    field_type: Optional[str] = None
    dropdown_source: Optional[str] = None
    field_source: Optional[str] = None              # for Dependent Dropdowns
    depends_on: Optional[list[str]] = None                # ["country"]
    depends_on_source: Optional[list[str]] = None         # ["country__name"]  For Dependent Dropdowns, the specific value of the parent field that enables this field
    header_label: Optional[str] = None              # explicit override — highest priority
    group: Optional[str] = None
    is_mandatory: bool = False
    editable: bool = True  # False = excluded from bulk update template (identity/system fields)
    # Shown in the template as a note on the header cell and, for Yes/No
    # columns, as the input prompt of the cell dropdown. Use it for values a
    # header alone can't explain (e.g. what a blank cell means).
    help_text: Optional[str] = None

    # Resolved during merge in get_bulk_upload_fields(), not set manually
    _verbose_name: Optional[str] = field(default=None, repr=False)

    def __post_init__(self):
        if self.dropdown_source is None and self.field_type == BUFieldType.DROPDOWN:
            self.dropdown_source = self.field_name

        # depends_on and depends_on_source must always be declared together
        if bool(self.depends_on) != bool(self.depends_on_source):
            raise ImproperlyConfigured(
                f"'{self.field_name}': depends_on and depends_on_source "
                f"must both be set together."
            )

        if self.depends_on and len(self.depends_on) != len(self.depends_on_source):
            raise ImproperlyConfigured(
                f"'{self.field_name}': depends_on and depends_on_source "
                f"must have the same length. "
                f"Got depends_on={self.depends_on}, "
                f"depends_on_source={self.depends_on_source}."
            )

    @property
    def excel_header(self) -> str:
        # Priority: explicit override → Django verbose_name → field_name fallback
        label = self.header_label or self._verbose_name or self.field_name.replace("_", " ")
        prefix = f"{self.group.capitalize()} " if self.group else ""
        return (prefix + label).title()

    @property
    def is_dependent(self) -> bool:
        return bool(self.depends_on)