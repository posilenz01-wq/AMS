"""
UUID Resolution Service

This service provides functionality to recursively traverse JSON payloads and convert UUIDs 
to meaningful names by looking up the corresponding model instances.
"""

import logging
import threading
import uuid
from typing import Dict, Any, List, Union, Optional
from django.apps import apps
from django.core.exceptions import ObjectDoesNotExist

_thread_local = threading.local()

logger = logging.getLogger(__name__)


class UUIDResolver:
    """
    Service class to resolve UUIDs in JSON payloads to meaningful names.
    """
    
    def __init__(self):
        self.field_to_model_mapping = self._build_field_model_mapping()
    
    def _build_field_model_mapping(self) -> Dict[str, Dict[str, Any]]:
        """
        Build a mapping of field names to their corresponding models and display fields.
        This mapping defines which model to query for each UUID field.
        """
        base_mappings = {
            # Asset related fields
            'asset': {
                'model': 'assets.Asset',
                'display_field': 'asset_name',
                'alt_display_fields': ['asset_tag', 'description'],
                'patterns': ['asset', 'asset_id', 'parent_asset', 'parent_asset_id']
            },
            
            # Company related fields
            'company': {
                'model': 'company.Company',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['company', 'company_id', 'parent_company', 'parent_company_id']
            },
            'department': {
                'model': 'company.Department',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['department', 'department_id', 'current_department', 'current_department_id', 'target_department', 'target_department_id'\
                             ]
            },
            
            # Master data fields
            'asset_status': {
                'model': 'master.AssetStatus',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['asset_status', 'asset_status_id']
            },
            'asset_condition': {
                'model': 'master.AssetCondition',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['asset_condition', 'asset_condition_id']
            },
            'country': {
                'model': 'master.Country',
                'display_field': 'name',
                'alt_display_fields': ['code'],
                'patterns': ['country', 'country_id']
            },
            'state': {
                'model': 'master.State',
                'display_field': 'name',
                'alt_display_fields': ['code'],
                'patterns': ['state', 'state_id']
            },
            
            # Category fields
            'asset_category': {
                'model': 'categories.AssetCategory',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['asset_category', 'asset_category_id', \
                             'parent_category', 'parent_category_id']
            },
            
            # Manufacturer fields  
            'manufacturer': {
                'model': 'manufacturers.Manufacturer',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['manufacturer', 'manufacturer_id']
            },
            
            # Model fields
            'model': {
                'model': 'master.Model',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['model', 'model_id']
            },
            
            # User fields
            'user': {
                'model': 'users.User',
                'display_field': 'get_full_name',
                'alt_display_fields': ['email', 'username'],
                'patterns': ['user', 'user_id', 'created_by', 'created_by_id', \
                             'updated_by', 'updated_by_id', 'assigned_to', 'assigned_to_id',\
                                'requested_by', 'requested_by_id', 'approved_by', 'approved_by_id',\
                                    'current_custodian', 'current_custodian_id', 'target_custodian', 'target_custodian_id',\
                                        'checkout_approved_by', 'checkout_approved_by_id', 'checkin_approved_by', 'checkin_approved_by_id',\
                                            'contact_person', 'contact_person_id', 'reporting_manager', 'reporting_manager_id']
            },

            # Role fields
            'role': {
                'model': 'users.Role',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['role', 'role_id']
            },

            # Document fields
            'document': {
                'model': 'documents.Document',
                'display_field': 'filename',
                'alt_display_fields': [],
                'patterns': ['image_ids', 'document_ids']
            },

            # Site fields
            'site': {
                'model': 'master.Site',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['site', 'site_id']
            },
            
            # Location fields
            'location': {
                'model': 'master.Location',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['location', 'location_id', 'parent_location', 'parent_location_id',\
                             'from_location', 'from_location_id', 'to_location', 'to_location_id']
            },
            
            # Supplier fields
            'supplier': {
                'model': 'suppliers.Supplier',
                'display_field': 'name',
                'alt_display_fields': ['contact_email'],
                'patterns': ['supplier', 'supplier_id', 'vendor', 'vendor_id', 'warranty_vendor',\
                             'warranty_vendor_id', 'amc_vendor', 'amc_vendor_id']
            },
            
            # RFID fields
            'rfid_reader': {
                'model': 'rfid.RFIDReader',
                'display_field': 'name',
                'alt_display_fields': ['location', 'description'],
                'patterns': ['rfid_reader', 'rfid_reader_id']
            },
            
            # Workflow fields
            'workflow': {
                'model': 'workflows.Workflow',
                'display_field': 'name',
                'alt_display_fields': ['description'],
                'patterns': ['workflow', 'workflow_id']
            },

            # Need to add more entities like transfers and disposals, workflow transactions, etc. as we identify UUID fields in those models
        }

        # Expand patterns into individual field mappings
        field_mappings = {}
        for base_key, config in base_mappings.items():
            mapping_config = {
                'model': config['model'],
                'display_field': config['display_field'],
                'alt_display_fields': config.get('alt_display_fields', [])
            }
            
            # Create mapping for each pattern
            for pattern in config['patterns']:
                field_mappings[pattern.lower()] = mapping_config
        
        return field_mappings
    
    def _is_valid_uuid(self, value: str) -> bool:
        """
        Check if a string is a valid UUID.
        """
        if not isinstance(value, str):
            return False
        
        try:
            uuid.UUID(value)
            return True
        except (ValueError, TypeError):
            return False
    
    def _get_model_class(self, model_path: str):
        """
        Get the Django model class from a string path like 'app.Model'.
        """
        try:
            app_label, model_name = model_path.split('.')
            return apps.get_model(app_label=app_label, model_name=model_name)
        except (ValueError, LookupError) as e:
            logger.error(f"Failed to get model for path {model_path}: {e}")
            return None
    
    def _get_display_value(self, instance, display_field: str, alt_display_fields: List[str]) -> str:
        """
        Get the display value from a model instance.
        """
        try:
            # First try the primary display field
            if hasattr(instance, display_field):
                attr = getattr(instance, display_field)
                if callable(attr):
                    value = attr()
                else:
                    value = attr
                
                if value and str(value).strip():
                    return str(value)
            
            # Try alternative display fields
            for alt_field in alt_display_fields:
                if hasattr(instance, alt_field):
                    attr = getattr(instance, alt_field)
                    if callable(attr):
                        value = attr()
                    else:
                        value = attr
                    
                    if value and str(value).strip():
                        return str(value)
            
            # Fallback to string representation
            return str(instance)
            
        except Exception as e:
            logger.error(f"Error getting display value for {instance}: {e}")
            return str(instance)
    
    def _get_cf_list_master_id(self, slug: str) -> Optional[str]:
        """
        Return the list_master_id for a CustomFieldDefinition slug.
        Result is cached for the duration of the current resolve_payload call.
        """
        cache = _thread_local.cf_definition_cache
        if slug not in cache:
            from apps.custom_forms.models import CustomFieldDefinition
            cf = CustomFieldDefinition.objects.filter(slug=slug).only('list_master_id').first()
            cache[slug] = (
                str(cf.list_master_id) if cf and cf.list_master_id else None
            )
        return cache[slug]

    def _resolve_custom_fields_section(
        self, data: Dict[str, Any], include_original_uuid: bool = False
    ) -> Dict[str, Any]:
        """
        Resolve the nested ``custom_fields`` dict.
        Each key is a slug; values are either a single UUID string (CHOICES)
        or a list of UUID strings (MULTI_CHOICES).
        """
        from apps.custom_forms.models import ListMasterOption

        resolved = {}
        for slug, value in data.items():
            if isinstance(value, str) and self._is_valid_uuid(value):
                # Single-choice: 1 CF query (cached) + 1 option query
                list_master_id = self._get_cf_list_master_id(slug)
                if list_master_id is None:
                    logger.debug(f"No ListMaster for custom field slug: {slug}")
                    resolved[slug] = value
                    continue
                try:
                    option = ListMasterOption.objects.filter(
                        id=value, list_master_id=list_master_id
                    ).first()
                except Exception as e:
                    logger.error(f"Error resolving ListMasterOption UUID {value} for slug {slug}: {e}")
                    option = None
                if option:
                    resolved[slug] = {'uuid': value, 'name': option.label} if include_original_uuid else option.label
                else:
                    logger.warning(f"ListMasterOption not found for UUID {value} (slug={slug})")
                    resolved[slug] = value

            elif isinstance(value, list):
                # Multi-choice: 1 CF query (cached) + 1 IN query for all UUIDs
                valid_pairs = [
                    (i, v) for i, v in enumerate(value)
                    if isinstance(v, str) and self._is_valid_uuid(v)
                ]
                if not valid_pairs:
                    resolved[slug] = list(value)
                    continue
                list_master_id = self._get_cf_list_master_id(slug)
                if list_master_id is None:
                    logger.debug(f"No ListMaster for custom field slug: {slug}")
                    resolved[slug] = list(value)
                    continue
                try:
                    valid_uuids = [v for _, v in valid_pairs]
                    options = (
                        ListMasterOption.objects
                        .filter(id__in=valid_uuids, list_master_id=list_master_id)
                        .values('id', 'label')
                    )
                    label_map = {str(opt['id']): opt['label'] for opt in options}
                except Exception as e:
                    logger.error(f"Error batch-resolving ListMasterOptions for slug {slug}: {e}")
                    label_map = {}
                result = list(value)
                for i, v in valid_pairs:
                    label = label_map.get(v)
                    if label:
                        result[i] = {'uuid': v, 'name': label} if include_original_uuid else label
                resolved[slug] = result

            else:
                resolved[slug] = value

        return resolved

    def _resolve_uuid(self, field_key: str, uuid_value: str) -> Optional[str]:
        """
        Resolve a single UUID to its meaningful name.
        """
        if not self._is_valid_uuid(uuid_value):
            return None
        
        # Check if we have a mapping for this field
        field_mapping = self.field_to_model_mapping.get(field_key.lower())
        if not field_mapping:
            # Nested/dotted field names (e.g. 'purchase_info.vendor', 'x.document_ids[*]')
            # fall back to their leaf segment, with '[*]' stripped as in
            # FieldService._get_field_label. An exact full-key match always wins.
            # NOTE: this is the shared resolver, so the fallback applies to every
            # caller, not just workflow conditions. The leaf is looked up against its
            # default model regardless of parent, so a leaf whose meaning differs under
            # another parent (e.g. 'rfid_reader.model') resolves against that leaf's
            # mapping ('master.Model'); add an exact mapping for such keys if needed.
            leaf_key = field_key.rsplit('.', 1)[-1].replace('[*]', '')
            if leaf_key != field_key:
                field_mapping = self.field_to_model_mapping.get(leaf_key.lower())
        if not field_mapping:
            logger.debug(f"No mapping found for field: {field_key}")
            return None
        
        model_class = self._get_model_class(field_mapping['model'])
        if not model_class:
            return None
        
        try:
            # Query the instance
            instance = model_class.objects.get(pk=uuid_value)
            
            # Get the meaningful name
            display_value = self._get_display_value(
                instance,
                field_mapping['display_field'],
                field_mapping.get('alt_display_fields', [])
            )
            
            logger.debug(f"Resolved UUID {uuid_value} to '{display_value}' for field {field_key}")
            return display_value
            
        except ObjectDoesNotExist:
            logger.warning(f"Object not found for UUID {uuid_value} in model {field_mapping['model']}")
            return None
        except Exception as e:
            logger.error(f"Error resolving UUID {uuid_value} for field {field_key}: {e}")
            return None
    
    def resolve_payload(self, data: Union[Dict, List, Any], include_original_uuid: bool = False) -> Union[Dict, List, Any]:
        """
        Recursively resolve UUIDs in a JSON payload.
        
        Args:
            data: The JSON data to process
            include_original_uuid: If True, keeps original UUID alongside the resolved name
            
        Returns:
            The processed data with UUIDs resolved to meaningful names
        """
        # Reset per-call thread-local cache so stale results never bleed across requests
        _thread_local.cf_definition_cache = {}
        if isinstance(data, dict):
            return self._resolve_dict(data, include_original_uuid)
        elif isinstance(data, list):
            return self._resolve_list(data, None, include_original_uuid)
        else:
            return data
    
    def _resolve_dict(self, data: Dict[str, Any], include_original_uuid: bool = False) -> Dict[str, Any]:
        """
        Process a dictionary and resolve UUIDs.
        """
        resolved_data = {}
        
        for key, value in data.items():
            if key == 'custom_fields' and isinstance(value, dict):
                resolved_data[key] = self._resolve_custom_fields_section(value, include_original_uuid)
            elif isinstance(value, dict):
                resolved_data[key] = self._resolve_dict(value, include_original_uuid)
            elif isinstance(value, list):
                resolved_data[key] = self._resolve_list(value, key, include_original_uuid)
            elif isinstance(value, str) and self._is_valid_uuid(value):
                # Try to resolve the UUID
                resolved_name = self._resolve_uuid(key, value)
                if resolved_name:
                    if include_original_uuid:
                        resolved_data[key] = {
                            'uuid': value,
                            'name': resolved_name
                        }
                    else:
                        resolved_data[key] = resolved_name
                else:
                    # Keep original value if resolution failed
                    resolved_data[key] = value
            else:
                resolved_data[key] = value
        
        return resolved_data
    
    def _resolve_list(self, data: List[Any], parent_key: str = None, include_original_uuid: bool = False) -> List[Any]:
        """
        Process a list and resolve UUIDs.
        """
        resolved_list = []
        
        for item in data:
            if isinstance(item, dict):
                resolved_list.append(self._resolve_dict(item, include_original_uuid))
            elif isinstance(item, list):
                resolved_list.append(self._resolve_list(item, parent_key, include_original_uuid))
            elif parent_key and isinstance(item, str) and self._is_valid_uuid(item):
                # Handle UUID strings in lists
                if parent_key:
                    resolved_name = self._resolve_uuid(parent_key, item)
                    if resolved_name:
                        if include_original_uuid:
                            resolved_list.append({
                                'uuid': item,
                                'name': resolved_name
                            })
                        else:
                            resolved_list.append(resolved_name)
                    else:
                        # Keep original UUID if resolution failed
                        resolved_list.append(item)
                else:
                    # No context to resolve, keep original
                    resolved_list.append(item)
            else:
                resolved_list.append(item)
        
        return resolved_list
    
    def add_field_mapping(self, field_name: str, model_path: str, display_field: str, 
                         alt_display_fields: Optional[List[str]] = None):
        """
        Add a new field mapping for UUID resolution.
        
        Args:
            field_name: The field name to map
            model_path: Django model path like 'app.Model' 
            display_field: Primary field to use for display value
            alt_display_fields: Alternative fields to try if primary fails
        """
        self.field_to_model_mapping[field_name.lower()] = {
            'model': model_path,
            'display_field': display_field,
            'alt_display_fields': alt_display_fields or []
        }
        
        logger.info(f"Added field mapping: {field_name} -> {model_path}")
    
    def get_supported_fields(self) -> List[str]:
        """
        Get list of supported field names for UUID resolution.
        """
        return list(self.field_to_model_mapping.keys())


# Global instance
uuid_resolver = UUIDResolver()