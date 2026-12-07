# excel_template.py
import logging
import io
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.defined_name import DefinedName
from django.http import HttpResponse

from apps.bulk_uploads.enums import BulkFieldConfig, BUFieldType
from apps.workflows.services.dropdown_service import DropdownService
from django.core.exceptions import ImproperlyConfigured

logger = logging.getLogger(__name__)

# ── Constants ─────────────────────────────────────────────────────────────────

HEADER_FONT         = Font(bold=True)
HEADER_ALIGNMENT    = Alignment(wrap_text=True, vertical="center", horizontal="center")
DROPDOWN_FILL       = PatternFill(start_color="FFF2F2F2", end_color="FFF2F2F2", fill_type="solid")
REQUIRED_HEADER_FILL = PatternFill(start_color="FFFFCCCC", end_color="FFFFCCCC", fill_type="solid")
BLANK_SENTINEL_NAME = "BlankItem"
LISTS_SHEET_NAME    = "_Lists"
MAX_DATA_ROW        = 1048576      # Excel's last row — used for full-column validation ranges

# Number formats applied at column level (no row iteration needed)
FMT_DATE     = "DD/MM/YYYY"
FMT_DATETIME = "DD/MM/YYYY HH:MM"
FMT_NUMBER   = "#,##0"
FMT_DECIMAL  = "#,##0.00"


# ── Public Entry Point ────────────────────────────────────────────────────────

def _user_password_field() -> list:
    """
    Password column for the user bulk-upload template — included only for
    organizations whose user_creation_mode allows direct creation (see
    apps.multi_tenancy.helper.get_user_creation_mode). Uploaded rows with this
    column populated are created active immediately instead of invited (see
    bulk_uploads/tasks.py::_bulk_create_users). Not part of
    User.get_bu_field_mappings() itself since org-mode-awareness only applies
    to this one model, not the whole shared bulk-upload field-mapping contract.
    """
    from apps.core.company_context import get_current_company_id
    from apps.company.models import Company
    from apps.multi_tenancy.enums import UserCreationMode
    from apps.multi_tenancy.helper import get_user_creation_mode

    company_id = get_current_company_id()
    company = Company.objects.filter(id=company_id).first() if company_id else None
    mode = get_user_creation_mode(company)

    if mode == UserCreationMode.INVITE:
        return []

    return [BulkFieldConfig(
        field_name="password",
        field_type=BUFieldType.TEXT,
        is_mandatory=(mode == UserCreationMode.DIRECT),
    )]


def generate_bulk_upload_template(
    model_class,
    entity_type: str,
    request=None,
) -> HttpResponse:
    fields = list(model_class.get_bu_field_mappings().values())
    # Special-cased here rather than via User.get_bu_field_exclusions() because
    # whether "password" belongs on the template depends on the requesting
    # org's user_creation_mode (see _user_password_field()) — that's org/request
    # context get_bu_field_mappings() doesn't have, and no other bulk-upload
    # model needs org-aware fields, so it's not worth threading org context
    # through the shared get_bu_field_mappings()/get_bu_field_exclusions()
    # contract used by every other model.
    if entity_type == "user":
        fields = fields + _user_password_field()

    wb      = _build_workbook(entity_type)
    ws      = wb.active
    list_ws = _build_list_sheet(wb)

    headers = [f.excel_header for f in fields]
    ws.append(headers)
    col_map: dict[str, int] = {h: i for i, h in enumerate(headers, 1)}

    _style_headers(ws, headers)
    _apply_text_formats(ws, fields, col_map)
    _apply_date_formats(ws, fields, col_map)
    _apply_datetime_formats(ws, fields, col_map)
    _apply_number_formats(ws, fields, col_map)
    _apply_decimal_formats(ws, fields, col_map)
    _apply_boolean_dropdowns(ws, fields, col_map)
    _setup_dropdowns(wb, ws, list_ws, fields, col_map, entity_type, request=request)
    _finalize_sheet(ws, headers)
    _apply_required_header_fills(ws, fields, col_map)
    _apply_header_notes(ws, fields, col_map)

    return _build_response(wb, entity_type)


# ── Bulk Update Template ──────────────────────────────────────────────────────

def generate_bulk_update_template(
    model_class,
    entity_type: str,
    request=None,
) -> HttpResponse:
    """
    Generates the bulk **update** Excel template.

    First column: entity lookup dropdown (DropdownService-backed, RBAC-filtered).
    Remaining columns: editable fields only (respects get_bu_update_field_exclusions()).
    Multi-choice CFs are already absent from get_bu_field_mappings() and are not included.
    Blank cells in the uploaded file are treated as "don't care" by the update task.
    """
    from apps.bulk_uploads.enums import BUFieldType

    exclusions = set(
        model_class.get_bu_update_field_exclusions()
        if hasattr(model_class, "get_bu_update_field_exclusions")
        else []
    )

    all_mappings = model_class.get_bu_field_mappings()
    update_mappings = {
        k: v for k, v in all_mappings.items()
        if k not in exclusions and v.editable
    }

    lookup_config = BulkFieldConfig(
        field_name=f"{entity_type}_lookup",
        field_type=BUFieldType.DROPDOWN,
        dropdown_source=entity_type,
        header_label="id",
        is_mandatory=True,
        editable=False,
    )

    fields = [lookup_config] + list(update_mappings.values())

    wb      = _build_workbook_update(entity_type)
    ws      = wb.active
    list_ws = _build_list_sheet(wb)

    headers = [f.excel_header for f in fields]
    ws.append(headers)
    col_map: dict[str, int] = {h: i for i, h in enumerate(headers, 1)}

    _style_headers(ws, headers)
    _apply_text_formats(ws, fields, col_map)
    _apply_date_formats(ws, fields, col_map)
    _apply_datetime_formats(ws, fields, col_map)
    _apply_number_formats(ws, fields, col_map)
    _apply_decimal_formats(ws, fields, col_map)
    _apply_boolean_dropdowns(ws, fields, col_map)
    _setup_dropdowns(wb, ws, list_ws, fields, col_map, entity_type, request=request)
    _finalize_sheet(ws, headers)
    # No mandatory highlights — only lookup col is mandatory; remaining are optional patch fields
    _apply_required_header_fills(ws, [lookup_config], col_map)
    _apply_header_notes(ws, fields, col_map)

    return _build_response(wb, entity_type, suffix="_update")


def _build_workbook_update(entity_type: str) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = f"{entity_type.capitalize()} Update Template"
    return wb



# ── Header Styling ────────────────────────────────────────────────────────────

# ── Workbook Setup ────────────────────────────────────────────────────────────

def _build_workbook(entity_type: str) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = f"{entity_type.capitalize()} Template"
    return wb


def _build_list_sheet(wb: Workbook):
    """Hidden sheet that backs all dropdown named ranges."""
    list_ws = wb.create_sheet(title=LISTS_SHEET_NAME, index=0)
    list_ws.sheet_state = "hidden"

    # Column A / Row 1 is the blank sentinel — dropdowns with no choices point here
    list_ws["A1"] = " "
    if BLANK_SENTINEL_NAME not in wb.defined_names:
        wb.defined_names[BLANK_SENTINEL_NAME] = DefinedName(
            BLANK_SENTINEL_NAME, attr_text=f"'{LISTS_SHEET_NAME}'!$A$1"
        )

    return list_ws


# ── Header Styling ────────────────────────────────────────────────────────────

def _style_headers(ws, headers: list[str]) -> None:
    for col, _ in enumerate(headers, 1):
        cell = ws[f"{get_column_letter(col)}1"]
        cell.font      = HEADER_FONT
        cell.alignment = HEADER_ALIGNMENT

def _apply_text_formats(ws, fields: list[BulkFieldConfig], col_map: dict[str, int]) -> None:
    for f in fields:
        if f.field_type == BUFieldType.TEXT:
            ws.column_dimensions[get_column_letter(col_map[f.excel_header])].number_format = "@"

def _apply_date_formats(ws, fields: list[BulkFieldConfig], col_map: dict[str, int]) -> None:
    for f in fields:
        if f.field_type == BUFieldType.DATE:
            ws.column_dimensions[get_column_letter(col_map[f.excel_header])].number_format = FMT_DATE


def _apply_datetime_formats(ws, fields: list[BulkFieldConfig], col_map: dict[str, int]) -> None:
    for f in fields:
        if f.field_type == BUFieldType.DATETIME:
            ws.column_dimensions[get_column_letter(col_map[f.excel_header])].number_format = FMT_DATETIME


def _apply_number_formats(ws, fields: list[BulkFieldConfig], col_map: dict[str, int]) -> None:
    for f in fields:
        if f.field_type == BUFieldType.NUMBER:
            ws.column_dimensions[get_column_letter(col_map[f.excel_header])].number_format = FMT_NUMBER


def _apply_decimal_formats(ws, fields: list[BulkFieldConfig], col_map: dict[str, int]) -> None:
    for f in fields:
        if f.field_type == BUFieldType.DECIMAL:
            ws.column_dimensions[get_column_letter(col_map[f.excel_header])].number_format = FMT_DECIMAL


def _apply_boolean_dropdowns(ws, fields: list[BulkFieldConfig], col_map: dict[str, int]) -> None:
    """Adds an inline Yes/No validation for every BOOLEAN column."""
    for f in fields:
        if f.field_type == BUFieldType.BOOLEAN:
            col_letter = get_column_letter(col_map[f.excel_header])
            ws[f"{col_letter}1"].fill = DROPDOWN_FILL
            # Inline list — no named range needed; quotes are part of the formula value
            _attach_validation(
                ws, col_letter, '"Yes,No"',
                prompt=f.help_text,
                prompt_title=f.excel_header,
            )


def _apply_header_notes(ws, fields: list[BulkFieldConfig], col_map: dict[str, int]) -> None:
    """Attach each field's help_text as a note (comment) on its header cell."""
    for f in fields:
        if f.help_text and f.excel_header in col_map:
            cell = ws[f"{get_column_letter(col_map[f.excel_header])}1"]
            note = Comment(f.help_text, "AMS")
            note.width, note.height = 320, 140
            cell.comment = note


def _finalize_sheet(ws, headers: list[str]) -> None:
    for col in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = 20
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"


def _apply_required_header_fills(
    ws,
    fields: list[BulkFieldConfig],
    col_map: dict[str, int],
) -> None:
    """Apply REQUIRED_HEADER_FILL to header cells of mandatory columns.
    Called last so it overwrites DROPDOWN_FILL on required dropdown columns."""
    for f in fields:
        if f.is_mandatory:
            col_letter = get_column_letter(col_map[f.excel_header])
            ws[f"{col_letter}1"].fill = REQUIRED_HEADER_FILL


# ── Dropdown Setup ────────────────────────────────────────────────────────────

def _resolve_dependency_chain(
    field_name: str,
    annotations: dict[str, BulkFieldConfig],
    _visited: set[str] = None,
) -> list[str]:
    """
    Recursively resolves the full ordered parent chain for a field.

    Example:
        city  → depends_on=["state"]
        state → depends_on=["country"]
        country → no dependency

        _resolve_dependency_chain("city") → ["country", "state"]
        _resolve_dependency_chain("state") → ["country"]

    Returns ordered list from ROOT → immediate parent.
    """
    if _visited is None:
        _visited = set()

    if field_name in _visited:
        raise ImproperlyConfigured(
            f"Circular dependency detected involving field '{field_name}'."
        )
    _visited.add(field_name)

    ann = annotations.get(field_name)
    if not ann or not ann.depends_on:
        return []

    chain = []
    for parent in ann.depends_on:
        # Recurse into parent's own chain first
        parent_chain = _resolve_dependency_chain(parent, annotations, _visited.copy())
        chain.extend(parent_chain)
        if parent not in chain:
            chain.append(parent)

    return chain


def _add_simple_dropdown(
    wb, ws, list_ws,
    f: BulkFieldConfig,
    col_letter: str,
    choices: list[str],
    entity_type: str,
    list_col: int,
) -> int:
    """Writes choices to _Lists, creates a named range, attaches DataValidation."""
    if choices:
        # Sanitise the group key — values like "warranties[*]" contain chars that
        # are illegal in Excel named-range names (only ASCII letters/digits/_ allowed).
        group_safe = "".join(
            c if (c.isascii() and c.isalnum()) else "_"
            for c in (f.group or entity_type)
        )
        range_name = f"list_{group_safe}_{f.field_name}"
        list_col   = _write_named_range(wb, list_ws, range_name, choices, list_col)
        formula    = range_name          # No leading '=' — OOXML formula1 is stored without it
    else:
        formula = BLANK_SENTINEL_NAME   # No leading '='

    _attach_validation(ws, col_letter, formula)
    return list_col


def _attach_validation(
    ws,
    col_letter: str,
    formula: str,
    error: str = "Please select a value from the dropdown list.",
    error_title: str = "Invalid Entry",
    prompt: str | None = None,
    prompt_title: str | None = None,
) -> None:
    dv = DataValidation(
        type="list",
        formula1=formula,
        allow_blank=True,
        showDropDown=False,
        showErrorMessage=True,
        errorStyle="stop",
        error=error,
        errorTitle=error_title,
    )
    if prompt:
        # Excel caps the input message at 255 chars and its title at 32.
        dv.showInputMessage = True
        dv.prompt = prompt[:255]
        dv.promptTitle = (prompt_title or "")[:32] or None
    dv.add(f"{col_letter}2:{col_letter}{MAX_DATA_ROW}")
    logger.debug(f"Attaching DataValidation with formula '{formula}' to column {col_letter}")
    ws.add_data_validation(dv)


# ── Dropdown Data Fetching ────────────────────────────────────────────────────

def _prefetch_dropdown_data(fields: list[BulkFieldConfig], request=None) -> dict[str, list[str]]:
    """
    Resolves all dropdown sources in one pass.
    Returns {dropdown_source: [choice_strings]}.
    """
    resolved = {}
    for f in fields:
        if f.field_type != BUFieldType.DROPDOWN:
            continue
        if not f.dropdown_source or f.dropdown_source in resolved or f.depends_on:      # bpa
            continue
        resolved[f.dropdown_source] = _fetch_choices(f, request=request)
    return resolved


# Maps the last segment of a dropdown_source to its RBAC dimension.
# Tuple: (kwarg_name, role_access_attr, id_attr_on_access_record)
_RBAC_DIMENSION_MAP: dict[str, tuple[str, str, str]] = {
    # Department
    "department":         ("allowed_department_ids", "department_access", "department_id"),
    "current_department": ("allowed_department_ids", "department_access", "department_id"),
    "target_department":  ("allowed_department_ids", "department_access", "department_id"),
    # Location
    "location":           ("allowed_location_ids", "location_access", "location_id"),
    "from_location":      ("allowed_location_ids", "location_access", "location_id"),
    "to_location":        ("allowed_location_ids", "location_access", "location_id"),
    "destination_location": ("allowed_location_ids", "location_access", "location_id"),
    "parent_location":    ("allowed_location_ids", "location_access", "location_id"),
    # Category
    "asset_category":     ("allowed_category_ids", "category_access", "category_id"),
    "category":           ("allowed_category_ids", "category_access", "category_id"),
    # Status
    "asset_status":       ("allowed_status_ids", "status_visibility", "status_id"),
    "status":             ("allowed_status_ids", "status_visibility", "status_id"),
}


def _get_rbac_kwargs(dropdown_source: str, request) -> dict:
    """
    Returns the appropriate RBAC filter kwarg for a dropdown source.

    Extracts the last segment of dropdown_source (e.g. "Asset.location" → "location")
    and looks it up in _RBAC_DIMENSION_MAP. Returns {} for admins, unauthenticated
    users, or sources that have no RBAC dimension.
    """
    if not request or not request.user or not request.user.is_authenticated:
        return {}

    from apps.core.permissions.role_access import has_admin_role_access
    if has_admin_role_access(request.user):
        return {}

    name = dropdown_source.rsplit(".", 1)[-1]
    dimension = _RBAC_DIMENSION_MAP.get(name)
    if not dimension:
        return {}

    kwarg_name, role_access_attr, id_attr = dimension
    allowed_ids = set()
    for ra in request.user.role_assignments.all():
        for access in getattr(ra.role, role_access_attr).all():
            allowed_ids.add(str(getattr(access, id_attr)))

    return {kwarg_name: list(allowed_ids)}


def _fetch_choices(f: BulkFieldConfig, request=None) -> list[str]:
    """Single place that maps dropdown_source → list of display strings."""
    if f.dropdown_source == "assigned_to_email":
        return [
            str(v["email"])
            for v in DropdownService.get_dropdown_values("assigned_to")
        ]

    # _lookup fields are entity-identity selectors in the update template first column.
    # The user must see ALL records to identify which one to update — no RBAC restriction.
    extra_kwargs = {}
    if f.dropdown_source and not f.field_name.endswith("_lookup"):
        extra_kwargs = _get_rbac_kwargs(f.dropdown_source, request)

    return [
        str(v["name"])
        for v in DropdownService.get_dropdown_values(f.dropdown_source, **extra_kwargs)
    ]


def _build_dependent_map(
    f: BulkFieldConfig,
    full_chain: list[str],
    annotations: dict[str, BulkFieldConfig],
) -> dict:
    """
    Builds dependency_fields from BulkFieldConfig sources and
    calls DropdownService once.

    For state:
        depends_on_source = ["country__name"]
        field_source      = "name"
        dependency_fields = ["country__name", "name"]

    For city:
        depends_on_source = ["country__name", "state__name"]
        field_source      = "name"
        dependency_fields = ["country__name", "state__name", "name"]

    For a choices field:
        depends_on_source = ["category__code"]
        field_source      = "label"
        dependency_fields = ["category__code", "label"]
    """
    # Build dependency_fields:
    # all parent sources in chain order + this field's own display source
    dependency_fields = list(f.depends_on_source) + [f.field_source]

    # Single query — service owns the join
    raw: list[dict] = DropdownService.get_dependency_values(
        f.field_name,
        get_fields=dependency_fields,
    )

    # Reshape flat dicts → ordered tuples matching dependency_fields order
    # {"country__name": "India", "name": "Tamil Nadu"} → ("India", "Tamil Nadu")
    rows = [
        tuple(record[field] for field in dependency_fields)
        for record in raw
    ]

    return {
        "rows":  rows,
        "depth": len(full_chain),
    }


def _setup_dropdowns(
    wb, ws, list_ws,
    fields: list[BulkFieldConfig],
    col_map: dict[str, int],
    entity_type: str,
    request=None,
) -> None:
    annotations: dict[str, BulkFieldConfig] = {f.field_name: f for f in fields}
    resolved    = _prefetch_dropdown_data(fields, request=request)
    list_col    = 2

    for f in fields:
        if f.field_type != BUFieldType.DROPDOWN:
            continue

        col        = col_map[f.excel_header]
        col_letter = get_column_letter(col)
        ws[f"{col_letter}1"].fill = DROPDOWN_FILL

        if f.is_dependent:
            full_chain = _resolve_dependency_chain(f.field_name, annotations)
            registry   = _build_dependent_map(f, full_chain, annotations)
            list_col   = _add_dependent_dropdown(
                wb, ws, list_ws, f, fields,
                col_map, col_letter, registry, full_chain, list_col,
            )
        else:
            choices  = resolved.get(f.dropdown_source, [])
            list_col = _add_simple_dropdown(
                wb, ws, list_ws, f, col_letter, choices, entity_type, list_col,
            )


def _add_dependent_dropdown(
    wb, ws, list_ws,
    f: BulkFieldConfig,
    fields: list[BulkFieldConfig],
    col_map: dict[str, int],
    col_letter: str,
    registry: dict,
    full_chain: list[str],
    list_col: int,
) -> int:
    """
    Writes N+1 column lookup table into _Lists, then attaches an
    OFFSET/MATCH/COUNTIF DataValidation.
    """
    parent_range_names, key_range_name, child_anchor_addr, list_col = \
        _write_dependent_lookup_table(wb, list_ws, f, registry, list_col)

    if not parent_range_names:
        return list_col

    depth = registry["depth"]

    # full_chain is root→immediate_parent
    # Reverse so index 0 = immediate parent, matching p0/p1/... range naming
    ordered_parents = list(reversed(full_chain))

    parent_letters = []
    for parent_name in ordered_parents:
        parent_field = next(x for x in fields if x.field_name == parent_name)
        parent_letter = get_column_letter(col_map[parent_field.excel_header])
        parent_letters.append(parent_letter)

    # Build scalar key used in MATCH and COUNTIF
    if depth == 1:
        match_key = f"{parent_letters[0]}2"
    else:
        match_key = "&CHAR(1)&".join(f"{pl}2" for pl in parent_letters)

    formula = (
        f"OFFSET({child_anchor_addr},"
        f"MATCH({match_key},{key_range_name},0)-1,"
        f"0,"
        f"COUNTIF({key_range_name},{match_key}),"
        f"1)"
    )

    _attach_validation(
        ws, col_letter, formula,
        error=f"Please select {', '.join(reversed(ordered_parents))} first.",
        error_title="Invalid Selection",
    )

    return list_col

def _write_dependent_lookup_table(
    wb: Workbook,
    list_ws,
    f: BulkFieldConfig,
    registry: dict,
    list_col: int,
):
    """
    Writes the lookup table into _Lists and registers named ranges.

    _Lists layout for state (depth=1) — no key column needed:
        col B (dep_state_p0)   col C (dep_state_child)
        India                  Andhra Pradesh
        India                  Karnataka
        United States          California

    _Lists layout for city (depth=2) — extra key column appended:
        col B (dep_city_p0)  col C (dep_city_p1)  col D (dep_city_child)  col E (dep_city_key)
        India                Karnataka            Bengaluru                India\\x01Karnataka
        India                Karnataka            Mysuru                   India\\x01Karnataka
        India                Tamil Nadu           Chennai                  India\\x01Tamil Nadu

    Named ranges registered
    -----------------------
    dep_{field}_p0 … dep_{field}_p{depth-1}   — one per parent column
    dep_{field}_child                         — the child values column
    dep_{field}_child_anchor                  — single top cell of child column for OFFSET base
    dep_{field}_key (depth≥2 only)            — CHAR(1)-joined key column
                     (depth=1: key_range_name = dep_{field}_p0)

    Returns
    -------
    parent_range_names, child_range_name, key_range_name, next_list_col
    """
    rows = registry["rows"]
    depth = registry["depth"]
    # ADD THIS LINE:
    rows = sorted(rows, key=lambda r: tuple("" if v is None else str(v) for v in r[:depth]))

    total_cols = depth + 1   # parent cols + child col
    total_rows = len(rows)

    if total_rows == 0:
        return [], BLANK_SENTINEL_NAME, BLANK_SENTINEL_NAME, list_col

    # Column letters for parent + child columns
    # This is a raw absolute cell address string (e.g. '_Lists'!$C$1) passed directly 
    # into the formula. Everything else in this codebase uses named ranges for 
    # maintainability and robustness. The dep_state_child_anchor named range was 
    # registered specifically for this purpose but then ignored in favour of this 
    # raw string.
    col_letters = [get_column_letter(list_col + i) for i in range(total_cols)]

    # ADD THIS:
    child_anchor_addr = f"'{LISTS_SHEET_NAME}'!${col_letters[-1]}$1"

    # Write every row (parent values + child value)
    for row_idx, row_tuple in enumerate(rows, 1):
        for col_offset, value in enumerate(row_tuple):
            list_ws[f"{col_letters[col_offset]}{row_idx}"] = value

    # Register one named range per parent column
    parent_range_names = []
    for i in range(depth):
        name = f"dep_{f.field_name}_p{i}"
        formula = (
            f"'{LISTS_SHEET_NAME}'!"
            f"${col_letters[i]}$1"
            f":${col_letters[i]}${total_rows}"
        )
        if name not in wb.defined_names:
            wb.defined_names[name] = DefinedName(name, attr_text=formula)
        parent_range_names.append(name)

    # Register child column named range
    child_range_name = f"dep_{f.field_name}_child"
    child_formula = (
        f"'{LISTS_SHEET_NAME}'!"
        f"${col_letters[-1]}$1"
        f":${col_letters[-1]}${total_rows}"
    )
    if child_range_name not in wb.defined_names:
        wb.defined_names[child_range_name] = DefinedName(
            child_range_name,
            attr_text=child_formula,
        )

    # Register child anchor named range (single cell for OFFSET base)
    child_anchor_name = f"dep_{f.field_name}_child_anchor"
    child_anchor_formula = (
        f"'{LISTS_SHEET_NAME}'!"
        f"${col_letters[-1]}$1"
    )
    if child_anchor_name not in wb.defined_names:
        wb.defined_names[child_anchor_name] = DefinedName(
            child_anchor_name,
            attr_text=child_anchor_formula,
        )

    if depth == 1:
        # Parent column itself is the lookup key
        key_range_name = parent_range_names[0]
        next_list_col = list_col + total_cols
    else:
        # Write a key column: CHAR(1)-joined parent values
        # Python uses chr(1); Excel rebuilds the same value using CHAR(1)
        separator = chr(1)
        key_col_letter = get_column_letter(list_col + total_cols)

        for row_idx, row_tuple in enumerate(rows, 1):
            key = separator.join("" if v is None else str(v) for v in row_tuple[:depth])
            list_ws[f"{key_col_letter}{row_idx}"] = key

        key_range_name = f"dep_{f.field_name}_key"
        key_formula = (
            f"'{LISTS_SHEET_NAME}'!"
            f"${key_col_letter}$1"
            f":${key_col_letter}${total_rows}"
        )
        if key_range_name not in wb.defined_names:
            wb.defined_names[key_range_name] = DefinedName(
                key_range_name,
                attr_text=key_formula,
            )

        next_list_col = list_col + total_cols + 1  # +1 for key column

    return parent_range_names, key_range_name, child_anchor_addr, next_list_col

# ── _Lists Sheet Helpers ──────────────────────────────────────────────────────

def _write_named_range(
    wb: Workbook,
    list_ws,
    name: str,
    values: list[str],
    list_col: int,
) -> int:
    """Writes values into the next free column of _Lists and registers a named range."""
    col_letter = get_column_letter(list_col)

    for row_idx, value in enumerate(values, 1):
        list_ws[f"{col_letter}{row_idx}"] = str(value)

    formula = f"'{LISTS_SHEET_NAME}'!${col_letter}$1:${col_letter}${len(values)}"
    if name not in wb.defined_names:
        # Dict-style assignment is the stable API in openpyxl 3.1+
        wb.defined_names[name] = DefinedName(name, attr_text=formula)

    return list_col + 1


# ── HTTP Response ─────────────────────────────────────────────────────────────

def _build_response(wb: Workbook, entity_type: str, suffix: str = "") -> HttpResponse:
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    response = HttpResponse(
        output.read(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = (
        f"attachment; filename={entity_type}_bulk_upload_template{suffix}.xlsx"
    )
    return response


# ── Asset Image Mapping Template ─────────────────────────────────────────────

DATA_SHEET_NAME = "Asset Image Mapping"


def generate_asset_image_mapping_template() -> HttpResponse:
    """
    Generates a standalone 2-column Excel template for the asset image bulk upload.

    Sheets
    ------
    _Lists              : Hidden — backs dropdown named ranges (created by _build_list_sheet)
    Instructions        : Visible — guidance for the user; never read by the task
    Asset Image Mapping : Visible, active — the data sheet the task reads

    Data sheet layout
    -----------------
    Row 1  : Column headers — "id" | "image_name"
    Row 2+ : Data rows; column A has an asset dropdown, column B is free text.

    This function is intentionally isolated and does NOT call
    generate_bulk_upload_template() or generate_bulk_update_template().
    """
    HEADERS = ["id", "image_name"]

    wb = Workbook()
    ws = wb.active
    ws.title = DATA_SHEET_NAME

    list_ws = _build_list_sheet(wb)

    # ── Instructions sheet ────────────────────────────────────────────────────
    instr_ws = wb.create_sheet(title="Instructions")
    _write_instructions_sheet(instr_ws)

    # Move Instructions sheet so it appears before the data sheet in the tab bar.
    # _Lists is at index 0 (hidden), data sheet is at index 1, so insert at index 1.
    wb.move_sheet("Instructions", offset=-(len(wb.sheetnames) - 2))

    # Ensure the data sheet is active (selected) when the file opens
    for sheet in wb.worksheets:
        sheet.sheet_view.tabSelected = False
    ws.sheet_view.tabSelected = True

    # ── Data sheet — headers (row 1) ──────────────────────────────────────────
    ws.append(HEADERS)
    for col_idx, _ in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGNMENT
        cell.fill = REQUIRED_HEADER_FILL

    # ── Asset dropdown for column A (data rows start at row 2) ───────────────
    asset_choices = [
        str(v["name"])
        for v in DropdownService.get_dropdown_values("asset")
    ]
    if asset_choices:
        range_name = "list_asset_image_id"
        _write_named_range(wb, list_ws, range_name, asset_choices, 2)
        formula = range_name
    else:
        formula = BLANK_SENTINEL_NAME

    dv = DataValidation(
        type="list",
        formula1=formula,
        allow_blank=True,
        showDropDown=False,
        showErrorMessage=True,
        errorStyle="stop",
        error="Please select an asset from the dropdown list.",
        errorTitle="Invalid Entry",
    )
    dv.add(f"A2:A{MAX_DATA_ROW}")
    ws.add_data_validation(dv)
    ws["A1"].fill = DROPDOWN_FILL

    # Column widths, row height, freeze panes
    ws.column_dimensions["A"].width = 45
    ws.column_dimensions["B"].width = 30
    ws.row_dimensions[1].height = 25
    ws.freeze_panes = "A2"

    return _build_response(wb, "asset_images", suffix="_mapping")


def _write_instructions_sheet(ws) -> None:
    """Populate the Instructions sheet with user guidance."""
    TITLE_FONT  = Font(bold=True, size=13)
    HEADING_FONT = Font(bold=True, size=11)
    BODY_FONT   = Font(size=10)
    TITLE_FILL  = PatternFill(start_color="FF0B907B", end_color="FF0B907B", fill_type="solid")
    WHITE_FONT  = Font(bold=True, size=13, color="FFFFFFFF")

    steps = [
        ("Step 1 — Prepare Images",
         "Place all image files in the root of a single ZIP file. Do not use sub-folders."),
        ("Step 2 — Download this template",
         "Use the 'Download Mapping Template' button on the bulk upload screen."),
        ("Step 3 — Fill the 'Asset Image Mapping' sheet",
         "For each image you want to upload:\n"
         "  • id         : Select the target asset from the dropdown in column A.\n"
         "  • image_name : Enter the exact filename of the image in your ZIP (e.g. photo1.jpg)."),
        ("Step 4 — Same image, multiple assets",
         "You can repeat the same image_name on multiple rows. "
         "Each row creates an independent copy in storage — deleting one will not affect the others."),
        ("Step 5 — Upload",
         "On the bulk upload page, upload the ZIP file (Step 1) and this filled Excel file together."),
    ]

    # Title banner
    ws["A1"] = "Asset Image Bulk Upload — Instructions"
    ws["A1"].font  = WHITE_FONT
    ws["A1"].fill  = TITLE_FILL
    ws["A1"].alignment = Alignment(vertical="center", horizontal="left")
    ws.merge_cells("A1:B1")
    ws.row_dimensions[1].height = 30

    row = 3
    for title, body in steps:
        ws.cell(row=row,     column=1).value = title
        ws.cell(row=row,     column=1).font  = HEADING_FONT
        ws.cell(row=row + 1, column=1).value = body
        ws.cell(row=row + 1, column=1).font  = BODY_FONT
        ws.cell(row=row + 1, column=1).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[row + 1].height = 45
        row += 3

    ws.column_dimensions["A"].width = 80
    ws.column_dimensions["B"].width = 20


# ── Multi-Value Update Template ──────────────────────────────────────────────
#
# Generates a third, separate template (alongside create/update) for updating
# MULTI_CHOICES custom-field values. A single Excel cell can only hold one
# dropdown-selected value, so "select N values for a field" is represented by
# repeating the same entity id across multiple rows — one value per row/column
# cell. See process_bulk_multi_value_update_task (tasks.py) for how rows
# sharing an id are grouped and merged into each field's existing selection.

MULTI_VALUE_TEMPLATE_CATEGORY = "multi_value_update"


def _get_multi_choice_field_defs(model_class):
    """Returns the MULTI_CHOICES CustomFieldDefinition records for model_class."""
    from django.contrib.contenttypes.models import ContentType
    from apps.custom_forms.models import CustomFieldDefinition, CFFieldType

    content_type = ContentType.objects.get_for_model(model_class)
    return list(
        CustomFieldDefinition.objects.filter(
            content_type=content_type,
            field_type=CFFieldType.MULTI_CHOICES,
            is_hidden=False,
        )
    )


def _build_multi_value_field_configs(defs) -> dict:
    """One single-select dropdown BulkFieldConfig per Multi-Choice field definition."""
    return {
        defn.slug: BulkFieldConfig(
            field_name=defn.slug,
            field_type=BUFieldType.DROPDOWN,
            dropdown_source=f"custom_fields.{defn.slug}",
            header_label=defn.label,
            group="custom_fields",
            editable=True,
        )
        for defn in defs
    }


def _build_workbook_multi_value(entity_type: str) -> Workbook:
    wb = Workbook()
    ws = wb.active
    # Excel sheet names are hard-capped at 31 characters (OOXML spec) — a
    # longer title doesn't raise in openpyxl, just warns, but Excel itself
    # rejects the sheet name on open and "repairs" the file, which is why
    # the multi-value template (the longest of the three template titles)
    # showed up as corrupted while the create/update ones didn't.
    ws.title = f"{entity_type.capitalize()} Multi-Value Update"[:31]
    # Self-identifying metadata so the upload task can confirm the file it
    # receives is actually this template before attempting to parse it.
    wb.properties.category = MULTI_VALUE_TEMPLATE_CATEGORY
    wb.properties.subject = entity_type
    return wb


def generate_multi_value_update_template(
    model_class,
    entity_type: str,
    request=None,
    mc_defs=None,
) -> HttpResponse:
    """
    Generates the Multi-Value Update Excel template.

    First column: entity lookup dropdown (same mechanism as the bulk update
    template's synthetic lookup column).
    Remaining columns: one single-select dropdown per Multi-Choice custom field.
    Repeat the same id across multiple rows to select more than one value per
    column — the processing task merges the resolved values into that field's
    existing selection rather than replacing it.

    Pass mc_defs (already fetched by the caller, e.g. to check emptiness
    first) to skip re-querying them here.
    """
    if mc_defs is None:
        mc_defs = _get_multi_choice_field_defs(model_class)

    lookup_config = BulkFieldConfig(
        field_name=f"{entity_type}_lookup",
        field_type=BUFieldType.DROPDOWN,
        dropdown_source=entity_type,
        header_label="id",
        is_mandatory=True,
        editable=False,
    )

    fields = [lookup_config] + list(_build_multi_value_field_configs(mc_defs).values())

    wb      = _build_workbook_multi_value(entity_type)
    ws      = wb.active
    list_ws = _build_list_sheet(wb)

    headers = [f.excel_header for f in fields]
    ws.append(headers)
    col_map: dict[str, int] = {h: i for i, h in enumerate(headers, 1)}

    _style_headers(ws, headers)
    _setup_dropdowns(wb, ws, list_ws, fields, col_map, entity_type, request=request)
    _finalize_sheet(ws, headers)
    _apply_required_header_fills(ws, [lookup_config], col_map)

    return _build_response(wb, entity_type, suffix="_multi_value_update")


## What Each Section Does
"""
generate_bulk_upload_template()
    │
    ├── _build_workbook()              → wb initialised (no style registration needed)
    ├── _build_list_sheet()            → hidden _Lists sheet + BlankItem sentinel named range
    │
    │   [model_class.get_bu_field_mappings() → list[BulkFieldConfig]]
    │   [col_map built from excel_header → column index]
    │
    ├── _style_headers()               → bold, centered, wrap-text on row 1
    ├── _apply_date_formats()          → column_dimensions.number_format = FMT_DATE     (whole column, BUFieldType.DATE)
    ├── _apply_datetime_formats()      → column_dimensions.number_format = FMT_DATETIME  (whole column, BUFieldType.DATETIME)
    ├── _apply_number_formats()        → column_dimensions.number_format = FMT_NUMBER    (whole column, BUFieldType.NUMBER)
    ├── _apply_decimal_formats()       → column_dimensions.number_format = FMT_DECIMAL   (whole column, BUFieldType.DECIMAL)
    ├── _apply_boolean_dropdowns()     → inline "Yes,No" DataValidation on BUFieldType.BOOLEAN columns
    │
    ├── _setup_dropdowns()
    │       │
    │       ├── _prefetch_dropdown_data()            → {dropdown_source: [choices]} in one pass
    │       │       └── _fetch_choices()             → dispatches to DropdownService per source
    │       │
    │       ├── [per simple DROPDOWN field]
    │       │       └── _add_simple_dropdown()       → list_<group>_<field> named range
    │       │                                           + DataValidation formula1=range_name
    │       │
    │       └── [per is_dependent DROPDOWN field]
    │               ├── _resolve_dependency_chain()  → [root … immediate_parent] ordered list
    │               │                                   raises ImproperlyConfigured on cycles
    │               ├── _build_dependent_map()       → DropdownService.get_dependency_values()
    │               │                                   returns {rows: [(p0,p1,…,child)], depth: N}
    │               ├── _write_dependent_lookup_table()
    │               │       → writes N+1 col flat table into _Lists
    │               │       → dep_<field>_p0 … dep_<field>_pN-1  (one named range per parent col)
    │               │       → dep_<field>_table                   (full table anchor for OFFSET)
    │               └── _add_dependent_dropdown()
    │                       → IFERROR(OFFSET(table, MATCH(1, prod_of_parent_matches, 0)-1,
    │                                        depth, COUNTIFS(all_parent_cols), 1),
    │                                 BlankItem)
    │                         works for any chain depth without CSE
    │
    └── _finalize_sheet()              → col widths=20, row 1 height=30, freeze A2
"""