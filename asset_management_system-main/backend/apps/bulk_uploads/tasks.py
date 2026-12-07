import os
import time
import json
import logging
import tempfile
import zipfile
from collections import defaultdict
from celery import shared_task
# from django.db import transaction # Overided by the multi_tenancy.transaction module
from apps.multi_tenancy import transaction
from mptt.models import MPTTModel

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from json.decoder import JSONDecodeError
from apps.assets.models import Asset
from apps.bulk_uploads.models import BulkUpload
from apps.core.enums import PermissionEntityType, DropdownFields
from apps.company.models import Company
from apps.master.services import LocationService
from apps.assets.categories.services import AssetCategoryService
from django.contrib.auth import get_user_model
from apps.core.company_context import company_context
from apps.workflows.services.dropdown_service import DropdownService
from apps.core.infrastructure.registry import get_management_client
import pandas as pd
from datetime import datetime, date
from apps.documents.models import Document
from datetime import datetime
from django.utils import timezone
from apps.company.services import generate_asset_id_forbu, get_or_create_asset_id_config
from apps.core.permissions.role_access import has_admin_role_access
from apps.users.services.user_service import get_detailed_user_qs_for_request
from apps.multi_tenancy.models import ClientOrganization
from apps.multi_tenancy.service import setup_tenant_database
from apps.multi_tenancy.tenant_context import get_current_tenant_db_alias
from apps.core.storage.manager import get_storage_manager
from django.db.models import Q, UniqueConstraint
from apps.bulk_uploads.enums import BUFieldType, BulkFieldConfig
                
logger = logging.getLogger(__name__)
User = get_user_model()


def to_json_safe(data):
    return json.loads(json.dumps(data, cls=DjangoJSONEncoder))


def _get_valid_user(user_id):
    """
    Returns a valid user for workflow:
    - Returns the user with given ID if exists.
    - Else returns a superuser.
    Raises error if no superuser exists.
    """
    if user_id:
        user = User.objects.filter(id=user_id).first()
        return user if user else None
    return None


def _get_dummy_request(user):
    """
    Returns a dummy request object with .user
    """
    class DummyRequest:
        def __init__(self, user):
            self.user = user
            self.session = {}
            self.META = {}
    return DummyRequest(user)


def _convert_dropdown_values_to_ids(record, dropdown_cache=None, relevant_fields=None, fk_ids=None):
    """
    Converts dropdown field values to their corresponding IDs using cache.
    """
    if dropdown_cache is None:
        dropdown_fields = DropdownFields.get_all_fields()
        for field_name, value in record.items():
            if field_name in dropdown_fields and value:
                field_values = DropdownService.get_dropdown_values(field_name)
                matched_id = None
                for val in field_values:
                    if str(val["name"]) == str(value):
                        matched_id = str(val["id"])
                        break
                record[field_name] = matched_id
                if fk_ids is not None and matched_id:
                    # create array if not exists in a fk_ids
                    if field_name not in fk_ids:
                        fk_ids[field_name] = set()
                    fk_ids[field_name].add(matched_id)

    else:

        # Optmization: Only process relevant fields if provided
        if relevant_fields is not None:
            for field_name in relevant_fields:
                if field_name in record and record[field_name]:
                    # CRITICAL: dict.get() returns None when the display name is absent from
                    # dropdown_cache (typo, unknown value, or RBAC-filtered out).
                    # If we blindly write None back into the record AFTER _strip_blank_fields
                    # has already run, that None bypasses the blank-field guard and lands in
                    # validated_data, silently clearing the existing FK on PATCH operations
                    # (nullable FK columns accept None without raising a validation error).
                    # Guard: only overwrite when resolution succeeds; leave unresolvable
                    # names as their original string so UUIDField raises an explicit error.
                    converted = dropdown_cache[field_name].get(str(record[field_name]))
                    if converted is not None:
                        record[field_name] = converted
                        if fk_ids is not None:
                            if field_name not in fk_ids:
                                fk_ids[field_name] = set()
                            fk_ids[field_name].add(converted)
                    # else: leave original string value; UUIDField will reject it with
                    # "Must be a valid UUID" — an explicit row error instead of silent null
        else:
            # Use cached dropdown values
            for field_name, value in record.items():
                if field_name in dropdown_cache and value:
                    # Same guard as above: only overwrite on successful resolution.
                    converted = dropdown_cache[field_name].get(str(value))
                    if converted is not None:
                        record[field_name] = converted
                        if fk_ids is not None:
                            if field_name not in fk_ids:
                                fk_ids[field_name] = set()
                            fk_ids[field_name].add(converted)
                    # else: leave original string value; UUIDField raises explicit error


def build_constraint_cache(model, payload):
    cache = {}

    constraints = [
        c for c in model._meta.constraints
        if isinstance(c, UniqueConstraint)
    ]

    for constraint in constraints:
        fields = constraint.fields
        name = constraint.name

        # Build unique keys from payload
        keys = {
            tuple(item.get(f) for f in fields)
            for item in payload
            if None not in [item.get(f) for f in fields]
        }

        if not keys:
            continue

        # Build OR query for only these keys
        q = Q()
        for key in keys:
            q |= Q(**dict(zip(fields, key)))

        # Fetch only conflicts
        existing = set(
            model.objects.filter(q)
            .values_list(*fields)
        )

        cache[name] = existing

    return cache



def _parse_file(document: Document, model_class=None, _extra_field_mappings=None, expected_template=None):
    try:
        from pathlib import Path
        filename = Path(document.file_path).name

        logger.info(f"[FILE PARSE] {document.file_path}: downloading directly from storage backend")

        with tempfile.TemporaryDirectory() as temp_dir:
            local_path = os.path.join(temp_dir, filename)
            document.download_to_file(local_path)
            logger.info(f"File has been downloaded in local path: {local_path}")
            return _new_parse_local_file(local_path, model_class, _extra_field_mappings=_extra_field_mappings, expected_template=expected_template)
    except (InvalidFileException, JSONDecodeError, OSError) as e:
        logger.error(f"[FILE PARSE ERROR] {document.file_path}: {e}")
        raise


def _new_parse_local_file(file_path, model_class, _extra_field_mappings=None, expected_template=None):
    """
    File parser for templates generated by services.py.

    Uses model_class.get_bu_field_mappings() to build a header→BulkFieldConfig
    lookup so that each column is coerced according to its declared BUFieldType.
    Pass _extra_field_mappings to inject additional configs (e.g. the lookup
    column added by generate_bulk_update_template) without modifying the model.

    Coercion rules per BUFieldType:
      DATE     → ISO-8601 date string  ("MM/DD/YYYY" string or datetime object)
      DATETIME → ISO-8601 datetime string
      BOOLEAN  → True / False          ("Yes" / "No" produced by the template)
      NUMBER   → int  (falls back to None on conversion failure)
      DECIMAL  → float (falls back to None on conversion failure)
      DROPDOWN → unchanged string (display name; converted to FK id downstream)
      TEXT / None → unchanged

    Trailing None-placeholder columns (a side-effect of column_dimensions
    formatting touching all 1 048 576 rows) are trimmed from the header row.
    CSV / JSON branches keep the same behaviour as _parse_local_file.
    """
    from apps.bulk_uploads.enums import BUFieldType

    # Merge base mappings with any injected extra configs.
    all_configs = dict(model_class.get_bu_field_mappings())
    if _extra_field_mappings:
        all_configs.update(_extra_field_mappings)

    field_map: dict[str, "BulkFieldConfig"] = {
        cfg.excel_header.lower(): cfg
        for cfg in all_configs.values()
    }

    def _coerce(key: str, value):
        """Coerce a single cell value using the declared field type."""
        cfg = field_map.get(key)
        if cfg is None or value is None:
            return value

        ft = cfg.field_type

        if ft == BUFieldType.DATE:
            if isinstance(value, datetime):
                return value.date().isoformat()
            if isinstance(value, date):
                return value.isoformat()
            if isinstance(value, str):
                try:
                    value = value.replace("-", "/")   # Handle Excel's alternate date format
                    return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
                except ValueError:
                    return value   # pass through — serializer will report the error
            return value

        if ft == BUFieldType.DATETIME:
            if isinstance(value, datetime):
                return value.isoformat()
            if isinstance(value, date):
                return datetime(value.year, value.month, value.day).isoformat()
            if isinstance(value, str):
                value = value.replace("-", "/")   # Handle Excel's alternate date format
                for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%Y"):
                    try:
                        return datetime.strptime(value.strip(), fmt).isoformat()
                    except ValueError:
                        pass
            return value

        if ft == BUFieldType.BOOLEAN:
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                # Case-insensitive: pasted values bypass the template's Yes/No
                # dropdown. Anything else is passed through for the serializer
                # to reject with its own row-level message; a whitespace-only
                # cell counts as blank.
                s = value.strip().lower()
                if s == "yes":
                    return True
                if s == "no":
                    return False
                if s == "":
                    return None
            return value

        if ft == BUFieldType.NUMBER:
            try:
                return int(float(value))
            except (ValueError, TypeError):
                return None

        if ft == BUFieldType.DECIMAL:
            try:
                return float(value)
            except (ValueError, TypeError):
                return None

        # TEXT, DROPDOWN, or unrecognised — return as-is
        return value

    if file_path.endswith(".xlsx"):
        # System fields hidden in Custom Forms are not in field_map, but a template
        # downloaded before a field was hidden still has its column, and unmapped
        # columns are passed through by header, so the value would reach the
        # serializer and be saved. Drop them by the header each hidden field would
        # have had: the headers of the mapping with nothing hidden that are not in
        # field_map (covers multi-word and nested Purchase / Financial / Warranty columns).
        hidden_headers = set()
        if hasattr(model_class, "get_hidden_system_field_slugs") and model_class.get_hidden_system_field_slugs():
            unfiltered_configs = model_class.get_bu_field_mappings(hidden_slugs=set())
            hidden_headers = {cfg.excel_header.lower() for cfg in unfiltered_configs.values()} - field_map.keys()

        wb = load_workbook(file_path, read_only=True, data_only=True)
        ws = wb.active

        headers = None
        data = []

        for idx, row in enumerate(ws.iter_rows(values_only=True)):
            if idx == 0:
                raw_headers = [
                    cell.lower() if cell is not None else f"column_{i}"
                    for i, cell in enumerate(row)
                ]
                # Drop trailing None-placeholder headers that openpyxl generates
                # because column_dimensions formatting touches all 1 048 576 rows.
                while raw_headers and raw_headers[-1].startswith("column_"):
                    raw_headers.pop()
                headers = raw_headers
                if expected_template == "create" and headers and headers[0] == "id":
                    raise ValueError(
                        "Wrong template: you uploaded a bulk update template. "
                        "Please download and use the bulk create template."
                    )
                if expected_template == "update" and headers and headers[0] != "id":
                    raise ValueError(
                        "Wrong template: you uploaded a bulk create template. "
                        "Please download and use the bulk update template."
                    )
                continue

            if not any(row):
                continue

            # Slice the row to match the trimmed header count so zip() aligns.
            record = {
                key: _coerce(key, value)
                for key, value in zip(headers, row[:len(headers)])
            }

            # NEW: Group prefixed fields into nested sub-dicts using BulkFieldConfig.group
            nested_record = {}
            for key, value in record.items():
                cfg = field_map.get(key)
                if cfg and cfg.group:
                    # e.g. group="warranty", field_name="start_date"
                    nested_record.setdefault(cfg.group, {})[cfg.field_name] = value
                elif cfg and not cfg.group:
                    nested_record[cfg.field_name] = value 
                elif key not in hidden_headers:
                    nested_record[key] = value

            data.append(nested_record)

        wb.close()
        return data

    elif file_path.endswith(".csv"):
        df = pd.read_csv(file_path, encoding="utf-8")
        df.columns = [col.lower().replace(" ", "_") for col in df.columns]
        df = df.where(pd.notnull(df), None)
        return df.to_dict("records")

    elif file_path.endswith(".json"):
        with open(file_path, encoding="utf-8") as f:
            data = json.load(f)
            return data.get("data", []) if isinstance(data, dict) else data

    else:
        raise ValueError("Unsupported file format.")


@shared_task(bind=True, autoretry_for=(), max_retries=0)
def process_bulk_upload_task(self, company_id, upload_type, document_id, user_id=None, bulk_upload_id=None, batch_size=1000):
    """
    Optimized bulk upload processing for large datasets (1M+ records).
    batch_size: number of records to process per transaction batch.
    """
    from apps.bulk_uploads.views import BU_MODEL_MAP

    started = time.time()
    analytics_data = {}

    with company_context(company_id):
        
        logger.info(f"[CELERY START] upload_type={upload_type}, document_id={document_id}, company_id={company_id}")

        client_org = ClientOrganization.objects.filter(id=company_id).first()
        if not client_org:
            raise ValueError(f"ClientOrganization not found for company_id: {company_id}")

        setup_tenant_database(client_org)

        analytics_data['connection_setup'] = time.time() - started

        bulk_upload = BulkUpload.objects.filter(id=bulk_upload_id).first()
        if not bulk_upload:
            msg = f"BulkUpload with ID {bulk_upload_id} not found."
            logger.error(msg)
            return {"status": "failed", "error": msg}

        document = Document.objects.filter(id=document_id).first()
        if not document:
            msg = f"Document with ID {document_id} not found."
            logger.error(msg)
            return {"status": "failed", "error": msg}

        user = get_detailed_user_qs_for_request(detailed_qs=True).filter(id=user_id).first()

        try:
            analytics_data['objects_fetch'] = time.time() - started

            # Update bulk upload status before processing to reflect that the task has started
            bulk_upload.status = BulkUpload.Status.PROCESSING
            bulk_upload.updated_by = user
            bulk_upload.save(update_fields=["status", "updated_by", "updated_at"])

            model_class = BU_MODEL_MAP.get(upload_type)
            if not model_class:
                return {"status": "failed", "error": f"Unsupported upload_type: {upload_type}"}
            
            serializer_class = model_class.get_bu_serializer_class()

            # Parse file in chunks to avoid memory issues
            records = _parse_file(document, model_class, expected_template="create")

            analytics_data['file_parse'] = time.time() - started

            if not records or len(records) == 0:
                logger.warning(f"[BULK UPLOAD FAILED] No valid data found in file: {document.file_path}")
                bulk_upload.status = BulkUpload.Status.FAILED
                history = bulk_upload.data or {}
                history_entry = {
                    "total_records": 0,
                    "success_count": 0,
                    "failure_count": 0,
                    "errors": [{"row": None, "data": {}, "errors": {"file": ["File contains no valid records."]}}],
                }
                history.setdefault("runs", []).append(history_entry)
                bulk_upload.data = to_json_safe(history)
                bulk_upload.updated_by = user
                bulk_upload.save(update_fields=["status", "data", "updated_by", "updated_at"])
                return {"status": "failed", "error": "File contains no valid records."}

            analytics_data['precheck_data'] = time.time() - started

            valid_serializers, error_records = [], []

            # Pre-fetch dropdown values once to avoid repeated queries
            dropdown_cache = {}
            for field_name in DropdownFields.get_all_fields():
                dropdown_cache[field_name] = {str(v["name"]): str(v["id"]) for v in DropdownService.get_dropdown_values(field_name)}

            # Pre-fetch related objects to avoid N+1 queries during FK validation
            fk_cache = {}
            fk_pids = {x: set() for x in []}    # Add the unique constraint single fields like asset_tag, department code 

            # Handle the nested serializers
            model_bu_fields = model_class.get_bu_field_mappings()
            nested_model_mapping = model_class.get_bu_nested_mappings()
            nested_model_nodes = set(cfg.group for cfg in model_bu_fields.values() if cfg.group)  # Get the list of nested fields from the BulkFieldConfig
                    
            dropdown_fields = DropdownFields.get_all_fields()

            combined_dropdown_fields = set(cfg.field_name for cfg in model_bu_fields.values() if cfg.field_type == BUFieldType.DROPDOWN)  # Get the list of dropdown fields from the BulkFieldConfig

            relevant_dropdown_fields = set(dropdown_fields) & set(combined_dropdown_fields)

            # Pre-fetch label→UUID maps for custom field CHOICES columns.
            # DropdownFields enum only covers standard FK fields, so CF slugs are never
            # in relevant_dropdown_fields — they need their own cache.
            cf_dropdown_cache = {}
            for slug, cfg in model_bu_fields.items():
                if (
                    cfg.field_type == BUFieldType.DROPDOWN
                    and cfg.dropdown_source
                    and cfg.dropdown_source.startswith("custom_fields.")
                ):
                    values = DropdownService.get_dropdown_values(cfg.dropdown_source)
                    cf_dropdown_cache[slug] = {str(v["name"]): str(v["id"]) for v in values}

            analytics_data['precheck_dropdowns'] = time.time() - started

            # get the serializer context with FK cache to avoid N+1 queries
            serializer_context = {
                "request": _get_dummy_request(user),
                "fk_cache": fk_cache
            }
            asset_id_configuration = get_or_create_asset_id_config()

            # Get the User Permissions over resources
            allowed_status_ids = set()
            allowed_location_ids = set()
            allowed_category_ids = set()

            for role_assignment in user.role_assignments.all():
                for status_visibility in role_assignment.role.status_visibility.all():  # Uses prefetched data
                    allowed_status_ids.add(status_visibility.status_id)

                for location_access in role_assignment.role.location_access.all():  # Uses prefetched data
                    allowed_location_ids.add(location_access.location_id)

                for category_access in role_assignment.role.category_access.all():  # Uses prefetched data
                    allowed_category_ids.add(category_access.category_id)
            allowed_status_ids = None if has_admin_role_access(user) else allowed_status_ids
            allowed_location_ids = None if has_admin_role_access(user) else allowed_location_ids
            allowed_category_ids = None if has_admin_role_access(user) else allowed_category_ids
            # got the list of permissions for the user, now we can use these lists to 
            # filter the dropdown values and also to validate the records in the file
            logger.info(f"[PERMISSIONS] User {user.email} \nAllowed Status IDs: {allowed_status_ids}\nAllowed Location IDs: {allowed_location_ids}\nAllowed Category IDs: {allowed_category_ids}")

            analytics_data['precheck_permissions'] = time.time() - started

            for idx, record in enumerate(records):
                record["company"] = company_id
                _convert_dropdown_values_to_ids(record, dropdown_cache, relevant_dropdown_fields, fk_pids)

                # Convert CF CHOICES labels to ListMasterOption UUIDs for all entity types.
                # This must run before entity-specific branches so that every upload type
                # (Asset, Location, Department, etc.) has its custom_fields values resolved
                # to UUIDs before the serializer validates them.
                if cf_dropdown_cache and "custom_fields" in record and isinstance(record["custom_fields"], dict):
                    for cf_slug, cf_value in record["custom_fields"].items():
                        if cf_slug in cf_dropdown_cache and cf_value:
                            record["custom_fields"][cf_slug] = cf_dropdown_cache[cf_slug].get(str(cf_value), cf_value)

                # Asset-specific transformations
                if upload_type == PermissionEntityType.ASSET.value:
                    # Add the unique fields to fk_ids like asset_tag
                    # if record.get("asset_tag"):
                    #     fk_pids['asset_tag'].add(record.get("asset_tag"))

                    for field_name, value in record.items():

                        # Convert the date fields to string format
                        if value and isinstance(value, datetime):
                            record[field_name] = value.strftime("%Y-%m-%d")

                        # Handle the dropdown fields in the nested nodes
                        if isinstance(value, dict):
                            _convert_dropdown_values_to_ids(value, dropdown_cache, relevant_dropdown_fields, fk_pids)
                        
                        # Handle the warranties array which is a special case of nested objects
                        elif isinstance(value, list):
                            for item in value:
                                if isinstance(item, dict):
                                    _convert_dropdown_values_to_ids(item, dropdown_cache, relevant_dropdown_fields, fk_pids)

                # User-specific transformations
                elif upload_type == PermissionEntityType.USER.value:
                    company = Company.objects.get(id=str(company_id))
                    record["org_id"] = str(company.organization_id) if company else None

                elif upload_type == PermissionEntityType.DEPARTMENT.value:
                    # if record.get("department_code"):
                    #     fk_pids['department_code'].add(record.get("department_code"))
                    pass

            analytics_data['precheck_fk_ids'] = time.time() - started

            # Fetch the relevant entries for the cache based on fk_pids
            fk_pids['company'] = {str(company_id)}
            for field_name, id_set in fk_pids.items():
                if not id_set:
                    continue
                cache_values = DropdownService.get_dropdown_values(
                    field_name,
                    ids=list(id_set),
                    full_object=True,
                    allowed_location_ids=allowed_location_ids,
                    allowed_category_ids=allowed_category_ids,
                    allowed_status_ids=allowed_status_ids
                )
                fk_cache[field_name] = {str(v.id): v for v in cache_values}
                logger.info(f"[FK CACHE] Pre-fetched {len(cache_values)} entries for field '{field_name}'")
            # End of FK cache preparation

            # Set the fk_cache in serializer context
            serializer_context["bulk_fk_cache"] = fk_cache
            serializer_context['bulk_constraint_cache'] = build_constraint_cache(model_class, records)
            serializer_context['bulk_mode'] = True   # flag to indicate bulk upload mode for serializers

            # Pre-build CF definitions map once to avoid N+1 DB queries.
            # Without this, validate_custom_fields_payload() calls get_definitions_map()
            # on every serializer.is_valid() — one extra SELECT per row.
            if getattr(model_class, "CUSTOM_FIELD_ENABLED", False):
                from django.contrib.contenttypes.models import ContentType
                from apps.custom_forms.services.cf_payload import get_definitions_map
                _ct = ContentType.objects.get_for_model(model_class)
                serializer_context["bulk_cf_get_definitions_map"] = get_definitions_map(_ct)

            analytics_data['objcaching_complete'] = time.time()- started

            # Validate all records and separate valid/invalid ones
            for idx, record in enumerate(records):

                # Validate serializers
                validation_errors, nested_serializers = {}, {}
                if upload_type == PermissionEntityType.ASSET.value:

                    for nested_field in nested_model_nodes:
                        nested_data = record.get(nested_field)
                        if nested_data:
                            if isinstance(nested_data, dict)  and getattr(model_class, "CUSTOM_FIELD_ENABLED", False) and nested_field == "custom_fields":
                                # We will skip this field, main serializer will handle this custom fields
                                continue
                            elif isinstance(nested_data, dict):
                                nested_model_cls = nested_model_mapping.get(nested_field)
                                nested_serializer_cls = nested_model_cls.get_bu_serializer_class()

                                nested_serializer_instance = nested_serializer_cls(data=nested_data, context=serializer_context)
                                if nested_serializer_instance.is_valid():
                                    nested_serializers[nested_field] = nested_serializer_instance
                                else:
                                    validation_errors[nested_field] = nested_serializer_instance.errors

                            #  to handle the further nested serializers in warranties which is a list of warranty objects
                            elif isinstance(nested_data, list):
                                nested_serializer_instances = []
                                for item in nested_data:
                                    nested_model_cls = nested_model_mapping.get(nested_field)
                                    nested_serializer_cls = nested_model_cls.get_bu_serializer_class()

                                    nested_serializer_instance = nested_serializer_cls(data=item, context=serializer_context)
                                    if nested_serializer_instance.is_valid():
                                        nested_serializer_instances.append(nested_serializer_instance)
                                    else:
                                        validation_errors.setdefault(nested_field, []).append(nested_serializer_instance.errors)
                                if nested_serializer_instances:
                                    nested_serializers[nested_field] = nested_serializer_instances
                                
                serializer = serializer_class(data=record, context=serializer_context)
                if serializer.is_valid() and not validation_errors:
                    serializer.nested_serializers = nested_serializers
                    valid_serializers.append(serializer)
                else:
                    all_errors = serializer.errors.copy()
                    all_errors.update(validation_errors)
                    error_records.append({"row": idx + 2, "data": record, "errors": all_errors}) # +2 to account for header row and 0-indexing

            logger.info(f"[VALIDATION COMPLETE] Valid records: {len(valid_serializers)}, Errors: {len(error_records)}")

            # --------- OPTIMIZED BATCH PROCESSING ----------
            total_records = len(records)
            success_count = 0
            # Rows that passed validation but failed during creation. Kept
            # separate from error_records (validation failures) because the
            # two are collected in different phases, then merged for reporting.
            creation_errors = []

            analytics_data['validation_complete'] = time.time() - started

            # Only create if ALL records are valid
            if error_records:
                logger.warning(f"[BULK UPLOAD ABORTED] {len(error_records)} invalid records found. No records will be created.")
                final_status = BulkUpload.Status.FAILED
            else:
                with transaction.atomic():
                    for i in range(0, len(valid_serializers), batch_size):
                        batch = valid_serializers[i:i + batch_size]

                        if upload_type == PermissionEntityType.ASSET.value:
                            success_count += _bulk_create_assets(batch, user, asset_id_configuration)
                        elif upload_type == PermissionEntityType.USER.value:
                            # `i` doubles as the spreadsheet row offset: creation is
                            # only reached when there are zero validation errors, so
                            # valid_serializers is 1:1 with the uploaded records.
                            created, row_errors = _bulk_create_users(
                                batch, user, company_id, row_offset=i
                            )
                            success_count += created
                            creation_errors.extend(row_errors)
                        else:
                            success_count += _bulk_create_generic(batch, upload_type)

                    # Trigger the required signals needed.
                    if upload_type == PermissionEntityType.LOCATION.value:
                        # This is mandatory to recalculate the location tree after bulk upload as the mptt fields will be incorrect.
                        LocationService.calculate_location_tree()
                    elif upload_type == PermissionEntityType.ASSET_CATEGORY.value:
                        # This is mandatory to recalculate the category tree after bulk upload as the mptt fields will be incorrect.
                        AssetCategoryService.calculate_category_tree()

                if success_count == 0:
                    final_status = BulkUpload.Status.FAILED
                elif success_count == total_records:
                    final_status = BulkUpload.Status.SUCCESS
                else:
                    final_status = BulkUpload.Status.PARTIAL_SUCCESS

            # ----------------------------------------
            analytics_data['creation_done'] = time.time() - started

            # Creation failures are reported alongside validation failures so a
            # row that silently failed to create still shows up in the UI with a
            # reason, and is counted in failure_count.
            all_error_records = error_records + creation_errors

            history = bulk_upload.data or {}
            history_entry = {
                "total_records": total_records,
                "success_count": success_count,
                "failure_count": len(all_error_records),
                "errors": all_error_records,
            }
            history.setdefault("runs", []).append(history_entry)
            bulk_upload.status = final_status
            bulk_upload.data = to_json_safe(history)
            bulk_upload.updated_by = user
            bulk_upload.save(update_fields=["status", "data", "updated_by", "updated_at"])

            analytics_data['total_time'] = time.time() - started
            logger.info(f"[CELERY COMPLETE] BulkUpload {bulk_upload_id} finished ({success_count}/{total_records} successful).")
            return {
                "status": final_status,
                "total_records": total_records,
                "success_count": success_count,
                "failure_count": len(all_error_records),
                "_analytics": analytics_data,
            }
        except Exception as e:
            logger.error(f"[BULK UPLOAD ERROR] {e}", exc_info=True)
            if bulk_upload:
                bulk_upload.status = BulkUpload.Status.FAILED
                history = bulk_upload.data or {}
                history_entry = {
                    "total_records": 0,
                    "success_count": 0,
                    "failure_count": 0,
                    "errors": [{"row": None, "data": {}, "errors": {"system": [str(e)]}}],
                }
                history.setdefault("runs", []).append(history_entry)
                bulk_upload.data = to_json_safe(history)
                bulk_upload.save(update_fields=["status", "data", "updated_at"])
            return {"status": "failed", "error": str(e)}


@shared_task(bind=True, autoretry_for=(), max_retries=0)
def process_entity_bulk_file_upload_task(self, company_id, upload_type, document_id, bulk_upload_id):
    """
    Process bulk upload asynchronously.
    
    This task:
    1. Downloads zip from Azure
    2. Extracts files
    3. Matches files to assets by tag
    4. Uploads matched files to Azure
    5. Creates Document records
    
    Args:
        company_id: ID of the company
        upload_type: Type of entity being uploaded
        document_id: ID of the Document record
        bulk_upload_id: ID of BulkUpload record
    """


    def get_all_files_recursive(directory: str) -> list[tuple[str, str]]:
        """
        Recursively get all files in directory.
        
        Returns:
        List of file paths. (path, relative to directory)

        """
        all_files = []
        for root, dirs, files in os.walk(directory):
            for file in files:
                # Skip hidden files and system files
                if not file.startswith('.'):
                    all_files.append((os.path.join(root, file), os.path.relpath(os.path.join(root, file), directory)))
        return all_files

    with company_context(company_id):
        logger.info(f"[CELERY START] Entity Bulk File Upload: upload_type={upload_type}, document_id={document_id}, company_id={company_id}")        

        client_org = ClientOrganization.objects.filter(id=company_id).first()
        if not client_org:
            raise ValueError(f"ClientOrganization not found for company_id: {company_id}")

        setup_tenant_database(client_org)

        bulk_upload = BulkUpload.objects.filter(id=bulk_upload_id).first()
        if not bulk_upload:
            msg = f"BulkUpload with ID {bulk_upload_id} not found."
            logger.error(msg)
            return {"status": "failed", "error": msg}
        
        # set default schema to data field
        history = {}
        history_entry = {
            "total_records": 0,
            "success_count": 0,
            "failure_count": 0,
            "errors": [
            ],
        }
        history.setdefault("runs", []).append(history_entry)
        bulk_upload.data = to_json_safe(history)
        bulk_upload.status = BulkUpload.Status.PROCESSING
        bulk_upload.save(update_fields=["data", "status", "updated_at"])
        
        document = Document.objects.filter(id=document_id).first()
        if not document:
            msg = f"Document with ID {document_id} not found."
            logger.error(msg)
            bulk_upload.status = BulkUpload.Status.FAILED
            bulk_upload.save(update_fields=["status", "updated_at"])
            return {"status": "failed", "error": msg}

        try:

            user = _get_valid_user(bulk_upload.created_by.id if bulk_upload.created_by else None)

            sm = get_storage_manager(str(company_id))

            from pathlib import Path
            filename = Path(document.file_path).name

            # Download and extract the zip file in tmp directory
            with tempfile.TemporaryDirectory() as temp_dir:
                local_path = os.path.join(temp_dir, filename)
                document.download_to_file(local_path)
                logger.info(f"File has been downloaded in local path: {local_path}")

                extract_path = os.path.join(temp_dir, "extracted")
                with zipfile.ZipFile(local_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_path)
                
                all_files = get_all_files_recursive(extract_path)
                logger.info(f"Total files extracted: {len(all_files)}\n{all_files}")

                # Validate all the files and match with assets
                
                file_stems = []
                candidate_asset_tags = set()
                for file_path, relative_path in all_files:
                    # 1. Skip the file names that are not matching asset tag pattern
                    #   Example: XXXX-12345-Manual.pdf -> asset tag is XXXX-12345-Manual
                    # Get filename without extension
                    filename = os.path.basename(file_path)
                    file_stem = os.path.splitext(filename)[0].strip()  # Remove extension
                    file_stems.append(file_stem)

                    # Build candidate tags from all prefixes to support tags/serials containing '-'
                    parts = [part for part in file_stem.split('-') if part]
                    if not parts:
                        continue
                    for i in range(1, len(parts) + 1):
                        candidate_asset_tags.add('-'.join(parts[:i]))

                logger.info(f"Total unique filename stems extracted: {len(set(file_stems))}")

                candidate_assets = Asset.objects.filter(asset_tag__in=candidate_asset_tags).only("id", "asset_tag", "serial_number")

                def _normalize_serial_number(serial_number):
                    if serial_number is None:
                        return ""
                    normalized = str(serial_number).strip()
                    if not normalized or normalized.lower() in {"none", "null"}:
                        return ""
                    return normalized

                def _get_expected_file_stem(asset):
                    asset_tag = (asset.asset_tag or "").strip()
                    serial_number = _normalize_serial_number(asset.serial_number)
                    return f"{asset_tag}-{serial_number}" if serial_number else asset_tag

                matched_assets_dict = defaultdict(list)
                for asset in candidate_assets:
                    expected_stem = _get_expected_file_stem(asset)
                    if expected_stem:
                        matched_assets_dict[expected_stem].append(asset)

                matched_stems = [stem for stem in set(file_stems) if stem in matched_assets_dict]
                logger.info(f"Total matched files: {len(matched_stems)}")

                # Validate all files first
                validation_errors = []
                validated_files = []

                for idx, t in enumerate(all_files):
                    file_path, relative_path = t
                    filename = os.path.basename(file_path)
                    file_stem = os.path.splitext(filename)[0].strip()

                    try:
                        # Validate file extension, category, and size
                        from apps.documents.service import DocumentService, get_file_extension, get_file_type_category, get_all_allowed_extensions

                        file_extension = get_file_extension(filename)
                        file_type = get_file_type_category(filename)
                        file_size = os.path.getsize(file_path)

                        # Check file extension
                        if file_extension not in get_all_allowed_extensions():
                            raise ValueError(f"File extension {file_extension} is not allowed")

                        # Check file category (only images allowed)
                        allowed_fc = ['image']
                        if file_type not in allowed_fc:
                            raise ValueError(f"File type {file_type} is not allowed. Only images are allowed for this upload")

                        # Check file size
                        max_size_bytes = settings.MAX_UPLOAD_SIZE * 1024 * 1024
                        if file_size > max_size_bytes:
                            raise ValueError(f"File size exceeds GLOBAL {settings.MAX_UPLOAD_SIZE} MB limit")

                        # Check category-specific size limit
                        for category, config in settings.FILE_CATEGORIES.items():
                            if file_extension in config.get('extensions', []):
                                limit_size_mb = config.get('max_size_mb', settings.MAX_UPLOAD_SIZE)
                                limit_size_bytes = limit_size_mb * 1024 * 1024
                                if file_size > limit_size_bytes:
                                    raise ValueError(f"File size exceeds {category} limit of {limit_size_mb} MB")

                        # Validate asset matching
                        matched_assets = matched_assets_dict.get(file_stem, [])
                        if not matched_assets:
                            raise ValueError(
                                f"No matching asset found for file '{filename}'. "
                                "Expected filename format: ASSET-TAG-SERIAL.jpg / .png (when serial number exists) "
                                "or ASSET-TAG.jpg / .png (when serial number is blank/None)."
                            )

                        if len(matched_assets) > 1:
                            raise ValueError(
                                f"Multiple assets matched file '{filename}'. "
                                "Use a unique ASSET-TAG-SERIAL filename that matches exactly one asset."
                            )

                        asset = matched_assets[0]
                        if not asset:
                            raise ValueError(f"No asset found for filename stem: {file_stem}")

                        validated_files.append((idx, file_path, relative_path, asset))

                    except Exception as e:
                        logger.warning(f"Validation error for file {file_path}: {e}")
                        validation_errors.append({
                            "row": idx + 1,
                            "data": {"path": relative_path},
                            "errors": {"path": [str(e)]}
                        })

                # Only upload if ALL files are valid
                success = []
                errors = validation_errors

                if validation_errors:
                    logger.warning(f"[BULK FILE UPLOAD ABORTED] {len(validation_errors)} invalid files found. No files will be uploaded.")
                else:
                    from apps.documents.service import DocumentService

                    uploaded_documents = []
                    upload_failed = False

                    # Perform uploads in a transactional block; on first failure,
                    # roll back any previously uploaded documents and abort.
                    with transaction.atomic():
                        for idx, file_path, relative_path, asset in validated_files:
                            try:
                                document = DocumentService.upload_document_from_path(
                                    sm,
                                    file_path,
                                    user,
                                    raise_exception=True,
                                    allowed_fc=['image'],
                                )
                                logger.info(
                                    f"Uploaded document {document.id} for asset {asset.id} (tag: {asset.asset_tag})"
                                )
                                document.assign_to_object(asset)
                                uploaded_documents.append(document)

                                success.append(
                                    {
                                        "row": idx + 1,
                                        "data": {"path": relative_path},
                                    }
                                )
                            except Exception as e:
                                logger.error(f"Error uploading file {file_path}: {e}")
                                errors.append(
                                    {
                                        "row": idx + 1,
                                        "data": {"path": relative_path},
                                        "errors": {"path": [str(e)]},
                                    }
                                )
                                upload_failed = True

                                # Roll back any documents that were successfully uploaded
                                # before this failure. Deleting the document will also remove
                                # assignments and underlying blobs via the storage backend.
                                for uploaded_doc in uploaded_documents:
                                    try:
                                        doc_id = getattr(uploaded_doc, "id", None)
                                        uploaded_doc.delete()
                                        logger.info(
                                            f"Rolled back uploaded document {doc_id} due to upload failure."
                                        )
                                    except Exception as cleanup_error:
                                        logger.error(
                                            f"Error rolling back document during bulk upload rollback: {cleanup_error}"
                                        )

                                uploaded_documents = []
                                # Ensure we do not report any successes if the upload failed.
                                success.clear()
                                break
                total_records = len(all_files)
                success_count = len(success)
                failure_count = len(errors)
                final_status = (
                    BulkUpload.Status.SUCCESS if success_count == total_records
                    else BulkUpload.Status.PARTIAL_SUCCESS if success_count > 0
                    else BulkUpload.Status.FAILED
                )
                history = {}
                history_entry = {
                    "total_records": total_records,
                    "success_count": success_count,
                    "failure_count": failure_count,
                    "errors": errors,
                    "success": success,
                }
                history.setdefault("runs", []).append(history_entry)
                bulk_upload.status = final_status
                bulk_upload.data = to_json_safe(history)
                bulk_upload.updated_by = user

                bulk_upload.save(update_fields=["status", "data", "updated_by", "updated_at"])

            logger.info(f"[CELERY COMPLETE] Entity Bulk File Upload finished.")
            return {"status": "completed"}
        except Exception as e:
            logger.error(f"Error in processing entity bulk file upload: {e}")
            bulk_upload.status = BulkUpload.Status.FAILED
            bulk_upload.save(update_fields=["status", "updated_at"])
            return {"status": "failed", "error": str(e)}


@shared_task(bind=True, autoretry_for=(), max_retries=0)
def process_asset_image_mapping_upload_task(
    self, company_id, upload_type, mapping_document_id, zip_document_id, bulk_upload_id
):
    """
    Process asset image bulk upload driven by an Excel mapping file.

    Steps:
    1. Download + extract ZIP — root directory only (no sub-folder traversal)
    2. Build image_map {lower_filename: abs_path} from ZIP root files
    3. Download + parse the Excel mapping file (row 1 = instruction note, row 2 = headers)
       Col A: asset display string  |  Col B: image filename in ZIP
    4. Validate every row before any upload (collect all errors first)
    5. Upload each referenced image as an independent Azure blob, assign to asset
       (same filename on multiple rows → multiple separate blobs; no shared references)
    """
    with company_context(company_id):
        logger.info(
            f"[CELERY START] Asset Image Mapping Upload: "
            f"mapping_document_id={mapping_document_id}, "
            f"zip_document_id={zip_document_id}, "
            f"company_id={company_id}"
        )

        client_org = ClientOrganization.objects.filter(id=company_id).first()
        if not client_org:
            raise ValueError(f"ClientOrganization not found for company_id: {company_id}")

        setup_tenant_database(client_org)

        bulk_upload = BulkUpload.objects.filter(id=bulk_upload_id).first()
        if not bulk_upload:
            msg = f"BulkUpload with ID {bulk_upload_id} not found."
            logger.error(msg)
            return {"status": "failed", "error": msg}

        history_entry = {
            "total_records": 0,
            "success_count": 0,
            "failure_count": 0,
            "errors": [],
        }
        bulk_upload.data = to_json_safe({"runs": [history_entry]})
        bulk_upload.status = BulkUpload.Status.PROCESSING
        bulk_upload.save(update_fields=["data", "status", "updated_at"])

        mapping_document = Document.objects.filter(id=mapping_document_id).first()
        zip_document = Document.objects.filter(id=zip_document_id).first()

        if not mapping_document:
            msg = f"Mapping document {mapping_document_id} not found."
            logger.error(msg)
            bulk_upload.status = BulkUpload.Status.FAILED
            bulk_upload.save(update_fields=["status", "updated_at"])
            return {"status": "failed", "error": msg}

        if not zip_document:
            msg = f"ZIP document {zip_document_id} not found."
            logger.error(msg)
            bulk_upload.status = BulkUpload.Status.FAILED
            bulk_upload.save(update_fields=["status", "updated_at"])
            return {"status": "failed", "error": msg}

        try:
            user = _get_valid_user(bulk_upload.created_by.id if bulk_upload.created_by else None)
            sm = get_storage_manager(str(company_id))

            from pathlib import Path
            from apps.documents.service import DocumentService, get_file_extension, get_file_type_category, get_all_allowed_extensions

            with tempfile.TemporaryDirectory() as temp_dir:

                # ── Step 1: Download + extract ZIP (root only) ─────────────────
                zip_filename = Path(zip_document.file_path).name
                zip_local_path = os.path.join(temp_dir, zip_filename)

                zip_document.download_to_file(zip_local_path)
                logger.info(f"ZIP downloaded to {zip_local_path}")

                extract_dir = os.path.join(temp_dir, "extracted")
                with zipfile.ZipFile(zip_local_path, "r") as zf:
                    zf.extractall(extract_dir)

                # Only files in root of the ZIP — no sub-directory traversal
                image_map = {}
                for entry in os.listdir(extract_dir):
                    full_path = os.path.join(extract_dir, entry)
                    if os.path.isfile(full_path) and not entry.startswith("."):
                        image_map[entry.lower()] = full_path
                logger.info(f"ZIP root files: {list(image_map.keys())}")

                # ── Step 2: Download + parse Excel mapping ─────────────────────
                mapping_filename = Path(mapping_document.file_path).name
                mapping_local_path = os.path.join(temp_dir, mapping_filename)

                mapping_document.download_to_file(mapping_local_path)
                logger.info(f"Mapping file downloaded to {mapping_local_path}")

                from apps.bulk_uploads.services import DATA_SHEET_NAME

                wb = load_workbook(mapping_local_path, read_only=True, data_only=True)

                # Always access by sheet name — the workbook may contain an
                # Instructions sheet and a hidden _Lists sheet; using wb.active
                # could land on the wrong sheet if the file was saved differently.
                if DATA_SHEET_NAME not in wb.sheetnames:
                    raise ValueError(
                        f"Expected sheet '{DATA_SHEET_NAME}' not found in the mapping file. "
                        f"Sheets present: {wb.sheetnames}"
                    )
                ws = wb[DATA_SHEET_NAME]

                # Build asset display → UUID lookup from DropdownService
                asset_choices = DropdownService.get_dropdown_values("asset")
                asset_display_to_id = {str(v["name"]): str(v["id"]) for v in asset_choices}

                # Row 1 = headers, data starts at row 2
                data_rows = []
                for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                    asset_display = str(row[0]).strip() if row[0] is not None else ""
                    image_name = str(row[1]).strip() if row[1] is not None else ""
                    if not asset_display and not image_name:
                        continue  # skip completely empty rows
                    data_rows.append((row_idx, asset_display, image_name))
                wb.close()

                logger.info(f"Total data rows in mapping: {len(data_rows)}")

                # ── Step 3: Validation pass ────────────────────────────────────
                validation_errors = []
                validated_rows = []  # (row_idx, asset_obj, file_path, image_name)

                for row_idx, asset_display, image_name in data_rows:
                    row_errors = []

                    # Resolve asset
                    asset_id = asset_display_to_id.get(asset_display)
                    if not asset_id:
                        row_errors.append(f"Asset not found for value: '{asset_display}'")

                    asset = None
                    if asset_id:
                        asset = Asset.objects.filter(id=asset_id).first()
                        if not asset:
                            row_errors.append(f"Asset with ID '{asset_id}' does not exist.")

                    # Resolve image file
                    file_path = image_map.get(image_name.lower()) if image_name else None
                    if not image_name:
                        row_errors.append("Image name is empty.")
                    elif file_path is None:
                        row_errors.append(
                            f"Image '{image_name}' not found in the uploaded ZIP root directory."
                        )

                    if file_path:
                        # Validate file extension, type, and size
                        file_extension = get_file_extension(image_name)
                        file_type = get_file_type_category(image_name)
                        file_size = os.path.getsize(file_path)

                        if file_extension not in get_all_allowed_extensions():
                            row_errors.append(f"File extension '{file_extension}' is not allowed.")

                        if file_type not in ["image"]:
                            row_errors.append(
                                f"File type '{file_type}' is not allowed. Only images are permitted."
                            )

                        max_size_bytes = settings.MAX_UPLOAD_SIZE * 1024 * 1024
                        if file_size > max_size_bytes:
                            row_errors.append(
                                f"File size exceeds global {settings.MAX_UPLOAD_SIZE} MB limit."
                            )

                        for category, config in settings.FILE_CATEGORIES.items():
                            if file_extension in config.get("extensions", []):
                                limit_mb = config.get("max_size_mb", settings.MAX_UPLOAD_SIZE)
                                if file_size > limit_mb * 1024 * 1024:
                                    row_errors.append(
                                        f"File size exceeds {category} limit of {limit_mb} MB."
                                    )

                    if row_errors:
                        validation_errors.append({
                            "row": row_idx,
                            "data": {"asset": asset_display, "image_name": image_name},
                            "errors": {"row": row_errors},
                        })
                    else:
                        validated_rows.append((row_idx, asset, file_path, image_name))

                # ── Step 4: Upload pass ────────────────────────────────────────
                success = []
                errors = list(validation_errors)

                if validation_errors:
                    logger.warning(
                        f"[ASSET IMAGE MAPPING ABORTED] "
                        f"{len(validation_errors)} invalid rows. No files uploaded."
                    )
                else:
                    uploaded_documents = []
                    upload_failed = False

                    with transaction.atomic():
                        for row_idx, asset, file_path, image_name in validated_rows:
                            try:
                                # Each row gets its own independent upload — even if the
                                # same image_name is referenced multiple times.
                                doc = DocumentService.upload_document_from_path(
                                    sm,
                                    file_path,
                                    user,
                                    raise_exception=True,
                                    allowed_fc=["image"],
                                )
                                doc.assign_to_object(asset)
                                uploaded_documents.append(doc)
                                success.append({
                                    "row": row_idx,
                                    "data": {"asset": str(asset.id), "image_name": image_name},
                                })
                                logger.info(
                                    f"Row {row_idx}: uploaded doc {doc.id} → asset {asset.id}"
                                )
                            except Exception as e:
                                logger.error(f"Row {row_idx}: upload error: {e}")
                                errors.append({
                                    "row": row_idx,
                                    "data": {"asset": str(asset.id), "image_name": image_name},
                                    "errors": {"row": [str(e)]},
                                })
                                upload_failed = True

                                for uploaded_doc in uploaded_documents:
                                    try:
                                        doc_id = getattr(uploaded_doc, "id", None)
                                        uploaded_doc.delete()
                                        logger.info(f"Rolled back document {doc_id}.")
                                    except Exception as cleanup_err:
                                        logger.error(f"Rollback error: {cleanup_err}")

                                uploaded_documents = []
                                success.clear()
                                break

                total_records = len(data_rows)
                success_count = len(success)
                failure_count = len(errors)
                final_status = (
                    BulkUpload.Status.SUCCESS if success_count == total_records
                    else BulkUpload.Status.PARTIAL_SUCCESS if success_count > 0
                    else BulkUpload.Status.FAILED
                )

                history_entry = {
                    "total_records": total_records,
                    "success_count": success_count,
                    "failure_count": failure_count,
                    "errors": errors,
                    "success": success,
                }
                bulk_upload.status = final_status
                bulk_upload.data = to_json_safe({"runs": [history_entry]})
                bulk_upload.updated_by = user
                bulk_upload.save(update_fields=["status", "data", "updated_by", "updated_at"])

            logger.info("[CELERY COMPLETE] Asset Image Mapping Upload finished.")
            return {"status": "completed"}

        except Exception as e:
            logger.error(f"Error in process_asset_image_mapping_upload_task: {e}")
            bulk_upload.status = BulkUpload.Status.FAILED
            bulk_upload.save(update_fields=["status", "updated_at"])
            return {"status": "failed", "error": str(e)}


def _bulk_create_assets(batch, user, asset_id_configuration):
    """Optimized bulk asset creation with nested objects
    
    Note: Batch creation process skips the pre_save and post_save signals, so any logic in those signals will not be executed.
    Please ensure that any critical logic in signals is either moved to the serializer's create method or is manually called within this function after bulk creation.
    else, trigger the neccesary workflows manually after bulk creation as needed.
    
    """

    # Prepare all asset objects
    assets_to_create = []
    
    for serializer in batch:
        validated_data = serializer.validated_data.copy()
        validated_data['created_by'] = user
        validated_data['updated_by'] = user

        #  asset_tag creation logic if not provided
        if "asset_tag" not in validated_data or not validated_data["asset_tag"]:
            s_no = validated_data.get("serial_number", None)
            asset_category = validated_data.get("asset_category", None)
            validated_data['asset_tag'] = generate_asset_id_forbu(asset_id_configuration, serial_number=s_no, asset_category=asset_category)

        # Remove nested data before creating asset
        validated_data.pop('warranty_info', None)
        validated_data.pop('purchase_info', None)
        validated_data.pop('financial_info', None)

        # Prepare asset for bulk creation
        asset = Asset(**validated_data)
        assets_to_create.append(asset)

    # Bulk create all assets
    created_assets = Asset.objects.bulk_create(assets_to_create, ignore_conflicts=False)

    nested_model_mapping = Asset.get_bu_nested_mappings()

    nested_data_to_create = {}
    
    for idx, serializer in enumerate(batch):
        asset = created_assets[idx]

        if hasattr(serializer, 'nested_serializers'):
            for key, nested_serializer in serializer.nested_serializers.items():

                model_cls = nested_model_mapping.get(key)

                if key not in nested_data_to_create:
                    nested_data_to_create[key] = []

                nested_data = nested_serializer.validated_data.copy()
                nested_data['asset'] = asset
                nested_data['created_by'] = user
                nested_data_to_create[key].append(model_cls(**nested_data))

    for key, objects in nested_data_to_create.items():
        model_cls = nested_model_mapping.get(key)
        if not model_cls:
            raise ValueError(f"No model mapping found for nested key: {key}")
        
        model_cls.objects.bulk_create(objects, ignore_conflicts=False)

    return len(created_assets)


def _row_data_for_error(validated_data):
    """
    JSON-safe copy of a row's validated data for the stored error report.

    `password` is dropped — the error history is read back by the details
    endpoint and rendered in the UI, so a submitted password must never
    end up in it.
    """
    safe = {k: v for k, v in validated_data.items() if k != 'password'}
    try:
        return to_json_safe(safe)
    except TypeError:
        return {k: str(v) for k, v in safe.items()}


def _creation_error_message(exc):
    """Readable message for a row that failed after validation, during creation."""
    from django.core.exceptions import ValidationError as DjangoValidationError

    if isinstance(exc, DjangoValidationError):
        return "; ".join(exc.messages)

    message = str(exc).strip()
    if not message:
        return f"Could not create this user ({exc.__class__.__name__})."
    return f"Could not create this user: {message}"


def _bulk_create_users(batch, user, company_id, row_offset=0):
    """
    Bulk user creation — two-phase to keep Auth0/Authentik calls outside the DB transaction.

    Phase 1 (runs inside the caller's transaction.atomic):
      Create local User records. Rows with Application Access = No
      (has_app_access=False) become active profile-only users with no IdP
      account, invite or password. Rows with a `password` (orgs whose
      user_creation_mode allows direct creation) are activated immediately;
      the rest are left with invite_status=PENDING_INVITE.

    Phase 2 (via transaction.on_commit — fires after the outer atomic block commits):
      Queue one send_user_invite_task per invited user, or one
      provision_bulk_user_task per directly-created user. If the transaction
      rolls back, on_commit hooks are discarded, so no orphaned IDP accounts
      are created.

    Returns (success_count, error_records). A row that fails to create is
    reported in error_records using the same shape as the validation errors
    the caller collects, so the uploader sees why it was skipped instead of
    the user simply going missing with no error. `row_offset` is the index of
    this batch's first row within the full record list, used to reconstruct
    the spreadsheet row number.
    """
    from apps.users.tasks import send_user_invite_task, provision_bulk_user_task
    from apps.multi_tenancy.enums import UserCreationMode
    from apps.multi_tenancy.helper import get_user_creation_mode

    User = get_user_model()
    company = Company.objects.get(id=str(company_id))
    org_id = str(company.organization_id) if company else None
    # Identity provider management client (Auth0 on cloud, Authentik on on-prem)
    idp_client = get_management_client()
    inviter_email = user.email if user else "admin@ams.com"
    mode = get_user_creation_mode(company)

    success = 0
    error_records = []
    pending_user_ids = []
    direct_create_rows = []  # (user_id, password, role_id)

    for batch_index, serializer in enumerate(batch):
        data = serializer.validated_data
        password = data.get('password')
        email = data.get('email', '?')

        # Switch on the org's mode, not merely whether a password happened to
        # be submitted. Auth0UserInviteSerializer.validate() already enforced
        # mode-vs-password consistency for every row before any row reached
        # this method (bulk upload only creates once ALL records validate —
        # see process_bulk_upload_task), so there's nothing to skip here:
        # invite-only rows never carry a password and direct-only rows always
        # do — except Application Access = No rows, which validate() exempts
        # and which are handled before this switch below.
        is_direct_create = mode == UserCreationMode.DIRECT

        try:
            # Savepoint per row: without it a failed INSERT aborts the caller's
            # outer transaction, so every subsequent row in the batch fails too.
            with transaction.atomic():
                local_user, _ = idp_client._create_local_invite_user(
                    email=data['email'],
                    first_name=data['first_name'],
                    last_name=data['last_name'],
                    org_id=org_id,
                    role_id=data.get('role'),
                    language=data.get('language', 'en'),
                    inviter_user=user,
                    department_id=data.get('department'),
                    location_id=data.get('location'),
                    employee_id=data.get('employee_id', ''),
                    phone_number=data.get('phone_number', ''),
                    reporting_manager_id=data.get('reporting_manager'),
                    position=data.get('position'),
                )

                if not data.get('has_app_access', True):
                    # Profile-only user, mirroring UserWorkflowHandler._create_user_entity's
                    # has_app_access=False branch: no IdP account, no invite, and any
                    # password in the row is ignored. Kept active so the user still
                    # appears in "complete list" pickers (e.g. Asset "Assigned To"),
                    # which filter on is_active=True. invite_status stays None, and
                    # invitation_sent_at is cleared because no invite was sent — a
                    # set value made the user look "pending" to Resend Invitation.
                    local_user.has_app_access = False
                    local_user.is_active = True
                    local_user.invitation_sent_at = None
                    local_user.save(update_fields=['has_app_access', 'is_active', 'invitation_sent_at'])
                    row_direct_create = None
                    row_pending_user_id = None
                elif is_direct_create:
                    local_user.set_password(password)
                    local_user.is_active = True
                    # No invite email is sent for direct creation; INVITE_SENT here
                    # just mirrors the existing convention of using it to mean "no
                    # further invite action is pending" (see UserWorkflowHandler).
                    local_user.invite_status = User.InviteStatus.INVITE_SENT
                    local_user.save(update_fields=['password', 'is_active', 'invite_status'])
                    row_direct_create = (local_user.id, password, data.get('role'))
                    row_pending_user_id = None
                else:
                    row_direct_create = None
                    row_pending_user_id = None
                    # Only (re-)invite users who haven't already been invited or accepted.
                    # Resetting INVITE_SENT to PENDING_INVITE would re-queue an invite for
                    # users whose invite is pending acceptance, or who are already active.
                    should_invite = (
                        not local_user.is_active
                        and local_user.invite_status != User.InviteStatus.INVITE_SENT
                    )
                    if should_invite:
                        local_user.invite_status = User.InviteStatus.PENDING_INVITE
                        local_user.save(update_fields=['invite_status'])
                        row_pending_user_id = local_user.id
                    else:
                        logger.info(
                            f"Skipping re-invite for {local_user.email}: "
                            f"is_active={local_user.is_active}, invite_status={local_user.invite_status}"
                        )
        except Exception as e:
            # Report the row instead of dropping it: a swallowed failure here is
            # invisible to the uploader (the user is simply never created, with
            # no error anywhere in the UI).
            logger.warning(f"User DB creation failed for {email}: {e}", exc_info=True)
            error_records.append({
                "row": row_offset + batch_index + 2,  # +2 for the header row and 0-indexing
                "data": _row_data_for_error(data),
                "errors": {"non_field_errors": [_creation_error_message(e)]},
            })
            continue

        # Only recorded once the row's savepoint has actually committed, so a
        # rolled-back row never queues an IDP call for a user that doesn't exist.
        if row_direct_create:
            direct_create_rows.append(row_direct_create)
        if row_pending_user_id:
            pending_user_ids.append(row_pending_user_id)
        success += 1

    # Queue Auth0/Authentik calls after the transaction commits — lambdas default-capture loop vars.
    # on_commit is Django's own: without `using` it hooks the admin ("default")
    # connection, which is not in a transaction here, so the task was queued at
    # once — before the tenant rows committed, and even if they later rolled back.
    tenant_db = get_current_tenant_db_alias()
    for uid in pending_user_ids:
        transaction.on_commit(lambda uid=uid: send_user_invite_task.delay(
            user_id=str(uid),
            org_id=org_id,
            inviter_email=inviter_email,
            role_name='user',
            company_id=str(company_id),
            client_org_id=str(company_id),
        ), using=tenant_db)

    for uid, password, role_id in direct_create_rows:
        transaction.on_commit(lambda uid=uid, password=password, role_id=role_id: provision_bulk_user_task.delay(
            user_id=str(uid),
            password=password,
            role_id=str(role_id) if role_id else None,
            client_org_id=str(company_id),
        ), using=tenant_db)

    return success, error_records

    # -------------------------------------------------------------------------
    # DEPRECATED: original single-phase implementation (kept for reference).
    # Issues:
    #   - Auth0 invite call inside transaction.atomic() → orphaned invitations
    #     when the transaction rolls back.
    #   - Bulk retry fails: Auth0 returns 409 for already-invited emails even
    #     though the DB was rolled back.
    # -------------------------------------------------------------------------
    # company = Company.objects.get(id=str(company_id))
    # org_id = str(company.organization_id) if company else None
    # auth0_client = get_auth0_management_client()
    # inviter_email = user.email if user else "admin@ams.com"
    #
    # success = 0
    # for serializer in batch:
    #     try:
    #         data = serializer.validated_data
    #         name = f"{data['first_name']} {data['last_name']}"
    #         kwargs = {
    #             'department_id': data.get('department'),
    #             'location_id': data.get('location'),
    #             'employee_id': data.get('employee_id'),
    #             'phone_number': data.get('phone_number', ''),
    #             'language': data.get('language', 'en'),
    #             'reporting_manager_id': data.get('reporting_manager'),
    #             'role_id': data.get('role')
    #         }
    #         auth0_client.invite_user_to_org(
    #             email=data['email'], name=name, org_id=org_id, inviter_email=inviter_email,
    #             role_name='user', first_name=data['first_name'], last_name=data['last_name'], **kwargs
    #         )
    #         success += 1
    #     except Exception as e:
    #         logger.warning(f"User creation failed: {e}")
    #
    # return success


def _bulk_create_generic(batch, upload_type):
    """Generic bulk creation for simple entities"""
    objects_to_create = []

    for serializer in batch:
        model_class = serializer.Meta.model
        validated_data = serializer.validated_data.copy()
        if hasattr(model_class, 'custom_fields') and not validated_data.get('custom_fields'):
            validated_data['custom_fields'] = {}
        obj = model_class(**validated_data)
        objects_to_create.append(obj)

    if objects_to_create:
        model_class = objects_to_create[0].__class__
        
        # Check if model uses MPPT (Modified Preorder Tree Traversal)
        # MPPT models require save() to be called individually to populate tree fields
        if issubclass(model_class, MPTTModel):
            # Save MPPT models individually to ensure tree structure is properly maintained
            for obj in objects_to_create:
                for field in ['tree_id', 'lft', 'rght', 'level']:
                    setattr(obj, field, 0)  # Reset MPPT fields to allow proper population
        # else:
        # Use bulk_create for non-MPPT models for better performance
        model_class.objects.bulk_create(objects_to_create, batch_size=1000)

    return len(objects_to_create)


# ── Bulk Update ────────────────────────────────────────────────────────────────

def _bulk_update_generic(valid_items, user, batch_size=1000):
    """Batch update for non-Asset entities.

    Groups records by their exact set of changed fields, then issues one
    bulk_update() call per group. Each record only updates the fields it
    actually changed — no spurious field writes for unchanged columns.

    bulk_update() skips pre_save/post_save signals — same trade-off as
    bulk_create in the create task. updated_at uses auto_now=True which does
    NOT fire via bulk_update(); it is stamped explicitly here.
    updated_by/updated_at are read_only on all serializers so they never
    appear in validated_data.
    """
    if not valid_items:
        return 0

    from collections import defaultdict

    now = timezone.now()
    model_class = valid_items[0]["serializer"].instance.__class__

    groups = defaultdict(list)
    for item in valid_items:
        serializer = item["serializer"]
        instance = serializer.instance
        for attr, value in serializer.validated_data.items():
            setattr(instance, attr, value)
        instance.updated_by = user
        instance.updated_at = now
        field_key = frozenset(serializer.validated_data.keys()) | {"updated_by", "updated_at"}
        groups[field_key].append(instance)

    total = 0
    for field_key, instances in groups.items():
        for i in range(0, len(instances), batch_size):
            model_class.objects.bulk_update(
                instances[i : i + batch_size],
                fields=list(field_key),
                batch_size=batch_size,
            )
        total += len(instances)

    return total


def _bulk_update_assets(valid_items, user, nested_model_mapping, batch_size=1000):
    """Batch update for Asset entities + nested models.

    Uses the group-by-fields pattern: records with the same changed-field set
    are batched into one bulk_update() call.

    Nested behaviour:
      purchase_info / financial_info — bulk_update if existing, bulk_create if new.
      warranties[*]                  — always bulk_create (existing_nested is always
                                       None; related_name is 'warranties' not
                                       'warranty_info', so the lookup returns None).
    Nested models have no updated_at (only created_at / auto_now_add); no stamping.
    """
    if not valid_items:
        return 0

    from collections import defaultdict

    now = timezone.now()

    asset_groups = defaultdict(list)                          # frozenset(fields) -> [instance]
    nested_update_groups = defaultdict(lambda: defaultdict(list))  # nested_key -> frozenset(fields) -> [instance]
    nested_creates = defaultdict(list)                        # nested_key -> [unsaved instance]

    for item in valid_items:
        serializer = item["serializer"]
        instance = serializer.instance
        for attr, value in serializer.validated_data.items():
            setattr(instance, attr, value)
        instance.updated_by = user
        instance.updated_at = now
        field_key = frozenset(serializer.validated_data.keys()) | {"updated_by", "updated_at"}
        asset_groups[field_key].append(instance)

        for nested_key, (ns, existing_nested, asset_instance) in item["nested_serializers"].items():
            nested_validated = ns.validated_data.copy()
            if existing_nested is not None:
                for attr, value in nested_validated.items():
                    setattr(existing_nested, attr, value)
                n_field_key = frozenset(nested_validated.keys())
                if n_field_key:
                    nested_update_groups[nested_key][n_field_key].append(existing_nested)
            else:
                nested_validated.pop("document_ids", None)
                nested_validated["asset"] = asset_instance
                nested_validated["created_by"] = user
                nested_creates[nested_key].append(
                    nested_model_mapping[nested_key](**nested_validated)
                )

    total = 0
    for field_key, instances in asset_groups.items():
        for i in range(0, len(instances), batch_size):
            Asset.objects.bulk_update(
                instances[i : i + batch_size],
                fields=list(field_key),
                batch_size=batch_size,
            )
        total += len(instances)

    for nested_key, field_groups in nested_update_groups.items():
        model_cls = nested_model_mapping[nested_key]
        for field_key, instances in field_groups.items():
            for i in range(0, len(instances), batch_size):
                model_cls.objects.bulk_update(
                    instances[i : i + batch_size],
                    fields=list(field_key),
                    batch_size=batch_size,
                )

    for nested_key, objects in nested_creates.items():
        if objects:
            nested_model_mapping[nested_key].objects.bulk_create(
                objects, batch_size=batch_size
            )

    return total


def _strip_blank_fields(data: dict) -> dict:
    """
    Recursively removes None / empty-string values so blank update-template cells
    are treated as "don't care" and are not patched onto the existing record.
    """
    result = {}
    for k, v in data.items():
        if isinstance(v, dict):
            cleaned = _strip_blank_fields(v)
            if cleaned:
                result[k] = cleaned
        elif v is not None and v != "":
            result[k] = v
    return result


@shared_task(bind=True, autoretry_for=(), max_retries=0)
def process_bulk_update_task(self, company_id, upload_type, document_id, user_id=None, bulk_upload_id=None):
    """
    Isolated Celery task for Bulk Upload Update.

    Mirrors process_bulk_upload_task but patches existing records instead of
    creating new ones.  All-or-nothing: if any row fails validation the entire
    upload is aborted.

    First column of the uploaded file is the entity lookup (display name from
    DropdownService). Blank cells are skipped (partial-patch semantics per row).
    """
    from apps.bulk_uploads.views import BU_MODEL_MAP
    from apps.bulk_uploads.enums import BUFieldType

    started = time.time()

    with company_context(company_id):
        logger.info(f"[CELERY UPDATE START] upload_type={upload_type}, document_id={document_id}, company_id={company_id}")

        client_org = ClientOrganization.objects.filter(id=company_id).first()
        if not client_org:
            raise ValueError(f"ClientOrganization not found for company_id: {company_id}")

        setup_tenant_database(client_org)

        bulk_upload = BulkUpload.objects.filter(id=bulk_upload_id).first()
        if not bulk_upload:
            msg = f"BulkUpload with ID {bulk_upload_id} not found."
            logger.error(msg)
            return {"status": "failed", "error": msg}

        document = Document.objects.filter(id=document_id).first()
        if not document:
            msg = f"Document with ID {document_id} not found."
            logger.error(msg)
            return {"status": "failed", "error": msg}

        user = get_detailed_user_qs_for_request(detailed_qs=True).filter(id=user_id).first()

        try:
            bulk_upload.status = BulkUpload.Status.PROCESSING
            bulk_upload.updated_by = user
            bulk_upload.save(update_fields=["status", "updated_by", "updated_at"])

            model_class = BU_MODEL_MAP.get(upload_type)
            if not model_class:
                return {"status": "failed", "error": f"Unsupported upload_type: {upload_type}"}

            # Build lookup config (matches the first column of the update template)
            lookup_field_name = f"{upload_type}_lookup"
            lookup_config = BulkFieldConfig(
                field_name=lookup_field_name,
                field_type=BUFieldType.DROPDOWN,
                dropdown_source=upload_type,
                header_label="id",
                is_mandatory=True,
                editable=False,
            )

            # Build update field map (editable subset, same logic as template generation)
            exclusions = set(
                model_class.get_bu_update_field_exclusions()
                if hasattr(model_class, "get_bu_update_field_exclusions")
                else []
            )
            all_mappings = model_class.get_bu_field_mappings()
            update_field_map = {
                k: v for k, v in all_mappings.items()
                if k not in exclusions and v.editable
            }

            # Parse file — inject lookup_config so its column is properly resolved
            records = _parse_file(
                document,
                model_class,
                _extra_field_mappings={lookup_field_name: lookup_config},
                expected_template="update",
            )

            if not records:
                logger.warning(f"[BULK UPDATE FAILED] No valid data in file: {document.file_path}")
                bulk_upload.status = BulkUpload.Status.FAILED
                history = bulk_upload.data or {}
                history.setdefault("runs", []).append({
                    "total_records": 0, "success_count": 0, "failure_count": 0,
                    "errors": [{"row": None, "data": {}, "errors": {"file": ["File contains no valid records."]}}],
                })
                bulk_upload.data = to_json_safe(history)
                bulk_upload.updated_by = user
                bulk_upload.save(update_fields=["status", "data", "updated_by", "updated_at"])
                return {"status": "failed", "error": "File contains no valid records."}

            # Entity lookup cache — DropdownService resolves display name → UUID (RBAC-filtered)
            entity_values = DropdownService.get_dropdown_values(upload_type)
            entity_lookup_cache = {str(v["name"]): str(v["id"]) for v in entity_values}

            # FK dropdown cache (same as create task)
            dropdown_cache = {}
            for field_name in DropdownFields.get_all_fields():
                dropdown_cache[field_name] = {
                    str(v["name"]): str(v["id"])
                    for v in DropdownService.get_dropdown_values(field_name)
                }

            # CF choices cache
            cf_dropdown_cache = {}
            for slug, cfg in all_mappings.items():
                if (
                    cfg.field_type == BUFieldType.DROPDOWN
                    and cfg.dropdown_source
                    and cfg.dropdown_source.startswith("custom_fields.")
                ):
                    values = DropdownService.get_dropdown_values(cfg.dropdown_source)
                    cf_dropdown_cache[slug] = {str(v["name"]): str(v["id"]) for v in values}

            combined_dropdown_fields = set(
                cfg.field_name for cfg in all_mappings.values()
                if cfg.field_type == BUFieldType.DROPDOWN
            )
            relevant_dropdown_fields = set(DropdownFields.get_all_fields()) & combined_dropdown_fields

            serializer_class = model_class.get_bu_serializer_class()
            nested_model_mapping = model_class.get_bu_nested_mappings()

            serializer_context = {
                "request": _get_dummy_request(user),
                "fk_cache": {},
                "user": user,
            }

            if getattr(model_class, "CUSTOM_FIELD_ENABLED", False):
                from django.contrib.contenttypes.models import ContentType
                from apps.custom_forms.services.cf_payload import get_definitions_map
                _ct = ContentType.objects.get_for_model(model_class)
                serializer_context["bulk_cf_get_definitions_map"] = get_definitions_map(_ct)

            # Get the User Permissions over resources (mirrors create task lines 461-480)
            allowed_status_ids = set()
            allowed_location_ids = set()
            allowed_category_ids = set()

            for role_assignment in user.role_assignments.all():
                for status_visibility in role_assignment.role.status_visibility.all():
                    allowed_status_ids.add(status_visibility.status_id)
                for location_access in role_assignment.role.location_access.all():
                    allowed_location_ids.add(location_access.location_id)
                for category_access in role_assignment.role.category_access.all():
                    allowed_category_ids.add(category_access.category_id)

            allowed_status_ids = None if has_admin_role_access(user) else allowed_status_ids
            allowed_location_ids = None if has_admin_role_access(user) else allowed_location_ids
            allowed_category_ids = None if has_admin_role_access(user) else allowed_category_ids
            logger.info(f"[PERMISSIONS] User {user.email} \nAllowed Status IDs: {allowed_status_ids}\nAllowed Location IDs: {allowed_location_ids}\nAllowed Category IDs: {allowed_category_ids}")

            valid_items = []
            error_records = []
            total_records = len(records)

            # ── Duplicate lookup check ─────────────────────────────────────────
            # Collect every row number that shares a lookup value with another row.
            # Done up-front so all duplicates are flagged together before any saves.
            seen_lookup: dict[str, int] = {}   # value → first row_num
            duplicate_rows: set[int] = set()
            for idx, record in enumerate(records):
                row_num = idx + 2
                val = record.get(lookup_field_name)
                if val:
                    val_str = str(val)
                    if val_str in seen_lookup:
                        duplicate_rows.add(row_num)
                        duplicate_rows.add(seen_lookup[val_str])
                    else:
                        seen_lookup[val_str] = row_num

            # ── Pre-scan: build bulk_fk_cache (mirrors create task pattern) ──────
            # One lightweight pass to collect every FK UUID, then batch-fetch
            # instances so BulkCreateModeMixin.validate() can convert UUID → model
            # instance without N+1 queries (bulk_mode=True replaces
            # PrimaryKeyRelatedField with UUIDField; the mixin's validate() does the
            # conversion using this cache).
            fk_pids = {"company": {str(company_id)}}

            for idx, record in enumerate(records):
                row_num = idx + 2
                if row_num in duplicate_rows:
                    continue
                lookup_display = record.get(lookup_field_name)  # GET not pop — leave intact for validation loop
                if not lookup_display or str(lookup_display) not in entity_lookup_cache:
                    continue
                scan_patch = _strip_blank_fields(record)
                _convert_dropdown_values_to_ids(scan_patch, dropdown_cache, relevant_dropdown_fields, fk_pids)
                if upload_type == PermissionEntityType.ASSET.value:
                    for value in scan_patch.values():
                        if isinstance(value, dict):
                            _convert_dropdown_values_to_ids(value, dropdown_cache, relevant_dropdown_fields, fk_pids)
                        elif isinstance(value, list):
                            for item in value:
                                if isinstance(item, dict):
                                    _convert_dropdown_values_to_ids(item, dropdown_cache, relevant_dropdown_fields, fk_pids)

            # Batch-fetch FK instances — 1 query per FK type, same as create task
            bulk_fk_cache = {}
            for field_name, id_set in fk_pids.items():
                if not id_set:
                    continue
                cache_values = DropdownService.get_dropdown_values(
                    field_name,
                    ids=list(id_set),
                    full_object=True,
                    allowed_location_ids=allowed_location_ids,
                    allowed_category_ids=allowed_category_ids,
                    allowed_status_ids=allowed_status_ids,
                )
                bulk_fk_cache[field_name] = {str(v.id): v for v in cache_values}
                logger.info(f"[FK CACHE UPDATE] Pre-fetched {len(cache_values)} entries for field '{field_name}'")

            # Inject into serializer_context — mixin looks for bulk_fk_cache key.
            # RBAC enforcement: bulk_fk_cache only contains instances the user is
            # permitted to reference (filtered above by allowed_*_ids).  Any UUID
            # absent from this cache causes BulkCreateModeMixin.validate() to raise
            # a row-level "Invalid <field> ID" error — same mechanism as create task.
            serializer_context["bulk_fk_cache"] = bulk_fk_cache
            serializer_context["bulk_mode"] = True
            serializer_context['bulk_constraint_cache'] = build_constraint_cache(model_class, records)

            for idx, record in enumerate(records):
                row_num = idx + 2  # +2: header row + 0-index

                # ── 0. Duplicate id check ──────────────────────────────────────
                if row_num in duplicate_rows:
                    lookup_val = record.get(lookup_field_name, "")
                    error_records.append({
                        "row": row_num, "data": record,
                        "errors": {"id": [f"Duplicate entry: '{lookup_val}' appears in multiple rows. Each entity can only be updated once per upload."]}
                    })
                    continue

                # ── 1. Extract and resolve lookup value ────────────────────────
                lookup_display = record.pop(lookup_field_name, None)
                if not lookup_display:
                    error_records.append({
                        "row": row_num, "data": record,
                        "errors": {"lookup": [f"'{lookup_config.excel_header}' column is required."]}
                    })
                    continue

                entity_id = entity_lookup_cache.get(str(lookup_display))
                if not entity_id:
                    error_records.append({
                        "row": row_num, "data": record,
                        "errors": {"lookup": [f"No matching record found for '{lookup_display}'."]}
                    })
                    continue

                instance = model_class.objects.filter(id=entity_id).first()
                if not instance:
                    error_records.append({
                        "row": row_num, "data": record,
                        "errors": {"lookup": [f"Record '{lookup_display}' no longer exists."]}
                    })
                    continue

                # ── 2. Strip blank fields (don't-care cells) ──────────────────
                patch = _strip_blank_fields(record)

                # ── 3. Company context required by most serializers ────────────
                patch["company"] = company_id

                # ── 4. Convert FK dropdown display names → UUIDs ──────────────
                # ORDER MATTERS: _strip_blank_fields ran above (step 2). Any None
                # produced HERE by a failed name lookup would bypass that guard and
                # land in validated_data, silently clearing the existing FK value.
                # _convert_dropdown_values_to_ids now preserves the original string
                # when a name is not found, so unresolvable values surface as explicit
                # "Must be a valid UUID" row errors rather than silent null writes.
                _convert_dropdown_values_to_ids(patch, dropdown_cache, relevant_dropdown_fields, None)

                # CF CHOICES label → UUID
                if cf_dropdown_cache and "custom_fields" in patch and isinstance(patch["custom_fields"], dict):
                    for cf_slug, cf_value in patch["custom_fields"].items():
                        if cf_slug in cf_dropdown_cache and cf_value:
                            patch["custom_fields"][cf_slug] = cf_dropdown_cache[cf_slug].get(str(cf_value), cf_value)

                # ── 5. Asset-specific: nested dropdown conversion + nested validation
                validation_errors = {}
                nested_serializers = {}

                if upload_type == PermissionEntityType.ASSET.value:
                    # Convert dropdowns inside nested dict values
                    for value in patch.values():
                        if isinstance(value, dict):
                            _convert_dropdown_values_to_ids(value, dropdown_cache, relevant_dropdown_fields, None)

                    # Extract and validate each nested object
                    for nested_key, nested_model_cls in nested_model_mapping.items():
                        nested_data = patch.pop(nested_key, None)
                        if not nested_data or not isinstance(nested_data, dict):
                            continue

                        nested_data = _strip_blank_fields(nested_data)
                        if not nested_data:
                            continue

                        # Find existing nested instance if any
                        existing_nested = None
                        if nested_key == "warranties[*]":
                            mgr = getattr(instance, "warranty_info", None)
                        else:
                            mgr = getattr(instance, nested_key, None)

                        if mgr is not None:
                            existing_nested = mgr.first() if hasattr(mgr, "first") else mgr

                        nested_serializer_cls = nested_model_cls.get_bu_serializer_class()
                        nested_ctx = {**serializer_context, "asset": instance}
                        nested_s = nested_serializer_cls(
                            instance=existing_nested,
                            data=nested_data,
                            partial=True,
                            context=nested_ctx,
                        )
                        if nested_s.is_valid():
                            nested_serializers[nested_key] = (nested_s, existing_nested, instance)
                        else:
                            validation_errors[nested_key] = nested_s.errors

                # ── 6. Validate main serializer (partial update) ───────────────
                serializer = serializer_class(
                    instance=instance,
                    data=patch,
                    partial=True,
                    context=serializer_context,
                )
                if serializer.is_valid() and not validation_errors:
                    valid_items.append({
                        "serializer": serializer,
                        "nested_serializers": nested_serializers,
                    })
                else:
                    all_errors = serializer.errors.copy()
                    all_errors.update(validation_errors)
                    error_records.append({"row": row_num, "data": record, "errors": all_errors})

            logger.info(f"[UPDATE VALIDATION] Valid: {len(valid_items)}, Errors: {len(error_records)}")

            success_count = 0

            if error_records:
                logger.warning(f"[BULK UPDATE ABORTED] {len(error_records)} invalid records — nothing saved.")
                final_status = BulkUpload.Status.FAILED
            else:
                with transaction.atomic():
                    if upload_type == PermissionEntityType.ASSET.value:
                        success_count = _bulk_update_assets(
                            valid_items, user, nested_model_mapping
                        )
                    else:
                        success_count = _bulk_update_generic(valid_items, user)

                    # Post-save recalculations (same as create)
                    if upload_type == PermissionEntityType.LOCATION.value:
                        LocationService.calculate_location_tree()
                    elif upload_type == PermissionEntityType.ASSET_CATEGORY.value:
                        AssetCategoryService.calculate_category_tree()

                final_status = (
                    BulkUpload.Status.SUCCESS if success_count == total_records
                    else BulkUpload.Status.PARTIAL_SUCCESS
                )

            history = bulk_upload.data or {}
            history.setdefault("runs", []).append({
                "total_records": total_records,
                "success_count": success_count,
                "failure_count": len(error_records),
                "errors": error_records,
            })
            bulk_upload.status = final_status
            bulk_upload.data = to_json_safe(history)
            bulk_upload.updated_by = user
            bulk_upload.save(update_fields=["status", "data", "updated_by", "updated_at"])

            elapsed = round(time.time() - started, 2)
            logger.info(f"[UPDATE COMPLETE] BulkUpload {bulk_upload_id}: {success_count}/{total_records} in {elapsed}s.")
            return {
                "status": final_status,
                "total_records": total_records,
                "success_count": success_count,
                "failure_count": len(error_records),
            }

        except Exception as e:
            logger.error(f"[BULK UPDATE ERROR] {e}", exc_info=True)
            if bulk_upload:
                bulk_upload.status = BulkUpload.Status.FAILED
                history = bulk_upload.data or {}
                history.setdefault("runs", []).append({
                    "total_records": 0, "success_count": 0, "failure_count": 0,
                    "errors": [{"row": None, "data": {}, "errors": {"system": [str(e)]}}],
                })
                bulk_upload.data = to_json_safe(history)
                bulk_upload.save(update_fields=["status", "data", "updated_at"])
            return {"status": "failed", "error": str(e)}


# ── Multi-Value Update ────────────────────────────────────────────────────────
#
# A third, separate bulk-upload mode for updating MULTI_CHOICES custom-field
# values (Asset/Location only). One Excel cell can only hold one selected
# value, so multiple rows may repeat the same entity id — one selected value
# per row/column cell — and are grouped back together here. Unlike
# process_bulk_update_task (one row = one entity, all-or-nothing, duplicate
# ids rejected), this task treats each id independently: one bad id doesn't
# block the rest of the file, and resolved values are merged into each
# field's existing selection rather than replacing it.

def _group_multi_value_rows(records, lookup_field_name, value_field_names, cf_key="custom_fields"):
    """
    Groups parsed rows by their lookup value.

    Generic on purpose (field names in, not CustomFieldDefinition objects) so
    the same grouping mechanism could back a different kind of one-to-many
    bulk update later without change.

    Returns (groups, orphan_row_nums):
      groups: {lookup_display: {"row_nums": [...], "values": {field_name: [raw_label, ...]}}}
              — every non-blank cell for a column, collected across all rows
              sharing that lookup value, in file order.
      orphan_row_nums: row numbers where the lookup cell itself was blank.
    """
    groups: dict = {}
    orphan_row_nums = []

    for idx, record in enumerate(records):
        row_num = idx + 2  # header row + 0-index
        lookup_display = record.get(lookup_field_name)
        if not lookup_display:
            orphan_row_nums.append(row_num)
            continue

        key = str(lookup_display)
        group = groups.setdefault(
            key, {"row_nums": [], "values": {name: [] for name in value_field_names}}
        )
        group["row_nums"].append(row_num)

        cf_data = record.get(cf_key) or {}
        for name in value_field_names:
            value = cf_data.get(name)
            if value is not None and value != "":
                group["values"][name].append(value)

    return groups, orphan_row_nums


@shared_task(bind=True, autoretry_for=(), max_retries=0)
def process_bulk_multi_value_update_task(self, company_id, upload_type, document_id, user_id=None, bulk_upload_id=None):
    """
    Celery task for the Multi-Value Update bulk upload mode.

    See _group_multi_value_rows for the row-grouping mechanism and the module
    comment above for how this differs from process_bulk_update_task.
    """
    from apps.bulk_uploads.views import MULTI_VALUE_BU_MODEL_MAP
    from apps.bulk_uploads.services import (
        MULTI_VALUE_TEMPLATE_CATEGORY,
        _get_multi_choice_field_defs,
        _build_multi_value_field_configs,
    )
    from django.contrib.contenttypes.models import ContentType
    from apps.custom_forms.services.cf_payload import get_definitions_map, validate_custom_fields_payload
    from rest_framework import serializers as drf_serializers
    from pathlib import Path

    started = time.time()

    with company_context(company_id):
        logger.info(f"[CELERY MULTI-VALUE UPDATE START] upload_type={upload_type}, document_id={document_id}, company_id={company_id}")

        client_org = ClientOrganization.objects.filter(id=company_id).first()
        if not client_org:
            raise ValueError(f"ClientOrganization not found for company_id: {company_id}")

        setup_tenant_database(client_org)

        bulk_upload = BulkUpload.objects.filter(id=bulk_upload_id).first()
        if not bulk_upload:
            msg = f"BulkUpload with ID {bulk_upload_id} not found."
            logger.error(msg)
            return {"status": "failed", "error": msg}

        document = Document.objects.filter(id=document_id).first()
        if not document:
            msg = f"Document with ID {document_id} not found."
            logger.error(msg)
            return {"status": "failed", "error": msg}

        user = get_detailed_user_qs_for_request(detailed_qs=True).filter(id=user_id).first()

        def _fail(message):
            bulk_upload.status = BulkUpload.Status.FAILED
            history = bulk_upload.data or {}
            history.setdefault("runs", []).append({
                "total_records": 0, "success_count": 0, "failure_count": 0,
                "errors": [{"row": None, "data": {}, "errors": {"file": [message]}}],
            })
            bulk_upload.data = to_json_safe(history)
            bulk_upload.updated_by = user
            bulk_upload.save(update_fields=["status", "data", "updated_by", "updated_at"])
            return {"status": "failed", "error": message}

        try:
            bulk_upload.status = BulkUpload.Status.PROCESSING
            bulk_upload.updated_by = user
            bulk_upload.save(update_fields=["status", "updated_by", "updated_at"])

            model_class = MULTI_VALUE_BU_MODEL_MAP.get(upload_type)
            if not model_class:
                return _fail(f"Unsupported upload_type for multi-value update: {upload_type}")

            mc_defs = _get_multi_choice_field_defs(model_class)
            if not mc_defs:
                return _fail(f"No Multiple Choice custom fields are configured for '{upload_type}'.")

            mc_field_configs = _build_multi_value_field_configs(mc_defs)
            lookup_field_name = f"{upload_type}_lookup"
            lookup_config = BulkFieldConfig(
                field_name=lookup_field_name,
                field_type=BUFieldType.DROPDOWN,
                dropdown_source=upload_type,
                header_label="id",
                is_mandatory=True,
                editable=False,
            )

            # Download the file ourselves (rather than via _parse_file) so the
            # local copy is still on disk when we check its embedded template
            # metadata, before handing it to _new_parse_local_file.
            filename = Path(document.file_path).name
            azure_sas_url = document.get_download_url()
            if not azure_sas_url:
                return _fail("Invalid file — could not generate a download URL.")

            with tempfile.TemporaryDirectory() as temp_dir:
                local_path = os.path.join(temp_dir, filename)
                with requests.get(azure_sas_url, stream=True) as r:
                    r.raise_for_status()
                    with open(local_path, "wb") as f:
                        for chunk in r.iter_content(chunk_size=8192):
                            f.write(chunk)

                wb_meta = load_workbook(local_path, read_only=True)
                try:
                    template_category = wb_meta.properties.category
                    template_subject = wb_meta.properties.subject
                finally:
                    wb_meta.close()

                if template_category != MULTI_VALUE_TEMPLATE_CATEGORY or template_subject != upload_type:
                    return _fail(
                        f"This file does not look like a Multi-Value Update template for "
                        f"'{upload_type}'. Please download the correct template and try again."
                    )

                records = _new_parse_local_file(
                    local_path,
                    model_class,
                    _extra_field_mappings={lookup_field_name: lookup_config, **mc_field_configs},
                    expected_template=None,
                )

            if not records:
                return _fail("File contains no valid records.")

            groups, orphan_row_nums = _group_multi_value_rows(
                records, lookup_field_name, list(mc_field_configs.keys())
            )

            if not groups and not orphan_row_nums:
                return _fail("File contains no valid records.")

            entity_lookup_cache = {
                str(v["name"]): str(v["id"])
                for v in DropdownService.get_dropdown_values(upload_type)
            }

            # Batch-fetch every Multi-Choice field's options in a single query —
            # avoids DropdownService.get_dropdown_values() per field, which would
            # otherwise cost 2 queries per field (a redundant CustomFieldDefinition
            # re-fetch by slug, plus the ListMasterOption fetch) for no benefit since
            # mc_defs already has each definition's list_master_id.
            from apps.custom_forms.models import ListMasterOption
            list_master_ids = {defn.list_master_id for defn in mc_defs if defn.list_master_id}
            options_by_list_master: dict = {}
            for opt in ListMasterOption.objects.filter(list_master_id__in=list_master_ids):
                options_by_list_master.setdefault(str(opt.list_master_id), {})[opt.label] = str(opt.id)
            mc_dropdown_cache = {
                defn.slug: options_by_list_master.get(str(defn.list_master_id), {})
                for defn in mc_defs
            }

            content_type = ContentType.objects.get_for_model(model_class)
            definitions_map = get_definitions_map(content_type)

            error_records = []
            success_count = 0

            for row_num in orphan_row_nums:
                error_records.append({
                    "row": [row_num],
                    "data": {},
                    "errors": {"id": [f"'{lookup_config.excel_header}' column is required."]},
                })

            # Batch-fetch every resolved entity in one query — avoids one
            # SELECT per unique id in the file (each id's rows are already
            # grouped into a single unit of work by this point).
            resolved_entity_ids = {
                entity_lookup_cache[ld] for ld in groups if ld in entity_lookup_cache
            }
            instances_by_id = {
                str(obj.id): obj
                for obj in model_class.objects.filter(id__in=resolved_entity_ids)
            }

            for lookup_display, group in groups.items():
                row_nums = group["row_nums"]

                entity_id = entity_lookup_cache.get(lookup_display)
                if not entity_id:
                    error_records.append({
                        "row": row_nums, "data": {"id": lookup_display},
                        "errors": {"id": [f"No matching record found for '{lookup_display}'."]},
                    })
                    continue

                instance = instances_by_id.get(entity_id)
                if not instance:
                    error_records.append({
                        "row": row_nums, "data": {"id": lookup_display},
                        "errors": {"id": [f"Record '{lookup_display}' no longer exists."]},
                    })
                    continue

                touched = {slug: labels for slug, labels in group["values"].items() if labels}
                if not touched:
                    # Every Multi-Choice column was blank across this id's rows — nothing to do.
                    success_count += 1
                    continue

                row_errors = {}
                patch_cf = {}
                for slug, labels in touched.items():
                    cache = mc_dropdown_cache.get(slug, {})
                    resolved, unresolved = [], []
                    for label in labels:
                        option_id = cache.get(str(label))
                        (resolved if option_id else unresolved).append(option_id or label)
                    if unresolved:
                        row_errors[slug] = [f"Unknown option(s): {unresolved}."]
                        continue
                    existing = instance.get_cf_value(slug) or []
                    patch_cf[slug] = list(dict.fromkeys([str(v) for v in existing] + resolved))

                if row_errors:
                    error_records.append({
                        "row": row_nums,
                        "data": {"id": lookup_display, **touched},
                        "errors": row_errors,
                    })
                    continue

                try:
                    cleaned = validate_custom_fields_payload(
                        model_class, patch_cf, enforce_mandatory=False, definitions_map=definitions_map,
                    )
                except drf_serializers.ValidationError as exc:
                    error_records.append({
                        "row": row_nums,
                        "data": {"id": lookup_display, **patch_cf},
                        "errors": {"custom_fields": exc.detail if hasattr(exc, "detail") else str(exc)},
                    })
                    continue

                with transaction.atomic():
                    instance.set_cf_values(cleaned, replace=True)
                    instance.updated_by = user
                    instance.save(update_fields=["custom_fields", "updated_by", "updated_at"])
                success_count += 1

            total_records = len(groups) + len(orphan_row_nums)
            failure_count = len(error_records)

            if failure_count == 0:
                final_status = BulkUpload.Status.SUCCESS
            elif success_count > 0:
                final_status = BulkUpload.Status.PARTIAL_SUCCESS
            else:
                final_status = BulkUpload.Status.FAILED

            history = bulk_upload.data or {}
            history["template_type"] = MULTI_VALUE_TEMPLATE_CATEGORY
            history.setdefault("runs", []).append({
                "total_records": total_records,
                "total_rows": len(records),
                "success_count": success_count,
                "failure_count": failure_count,
                "errors": error_records,
            })
            bulk_upload.status = final_status
            bulk_upload.data = to_json_safe(history)
            bulk_upload.updated_by = user
            bulk_upload.save(update_fields=["status", "data", "updated_by", "updated_at"])

            elapsed = round(time.time() - started, 2)
            logger.info(
                f"[MULTI-VALUE UPDATE COMPLETE] BulkUpload {bulk_upload_id}: "
                f"{success_count}/{total_records} in {elapsed}s."
            )
            return {
                "status": final_status,
                "total_records": total_records,
                "success_count": success_count,
                "failure_count": failure_count,
            }

        except Exception as e:
            logger.error(f"[BULK MULTI-VALUE UPDATE ERROR] {e}", exc_info=True)
            if bulk_upload:
                bulk_upload.status = BulkUpload.Status.FAILED
                history = bulk_upload.data or {}
                history.setdefault("runs", []).append({
                    "total_records": 0, "success_count": 0, "failure_count": 0,
                    "errors": [{"row": None, "data": {}, "errors": {"system": [str(e)]}}],
                })
                bulk_upload.data = to_json_safe(history)
                bulk_upload.save(update_fields=["status", "data", "updated_at"])
            return {"status": "failed", "error": str(e)}
