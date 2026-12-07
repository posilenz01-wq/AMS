"""
Service for retrieving dropdown field values and evaluating dropdown conditions.
"""

from django.utils.translation import gettext_lazy as _
from django.db.models import Q
from django.contrib.auth import get_user_model
from types import SimpleNamespace

from apps.assets.models import (
    Asset
)
from apps.assets.categories.models import AssetCategory
from apps.master.models import Country, Location, AssetStatus, Model, Site, State, AssetCondition
        
from apps.company.models import Department, Company
from apps.users.models import Role

from apps.workflows.enums import ConditionOperator
from apps.assets.manufacturers.models import Manufacturer
from apps.suppliers.models import Supplier
from apps.rfid.models import Reader, Vehicle, ReaderType
from apps.workflows.services.field_service import FieldService

User = get_user_model()


class DropdownService(FieldService):
    """
    Service for retrieving dropdown field values and evaluating dropdown conditions.
    """
    
    @classmethod
    def get_dropdown_fields(cls, entity_type: str):
        """
        Get all dropdown fields for a screen.
        
        Args:
            screen_type: The screen type.
            
        Returns:
            list: A list of dictionaries with name and display_name for each dropdown field.
        """
        # Get all fields for the screen
        fields = cls.get_fields_for_entity_type(entity_type)
        dropdown_fields = fields.get("dropdown", [])
        
        return dropdown_fields
    
    @classmethod
    def get_dropdown_values(cls, field_name, **kwargs):
        """
        Get all possible values for a dropdown field.
        
        Args:
            field_name: The name of the dropdown field.
            
        Returns:
            list: A list of dictionaries with id and name for each dropdown value.
            
        Raises:
            ValueError: If the field is not a valid dropdown field.
        """
        
        # custom_fields.<slug> — resolve slug → ListMaster via CustomFieldDefinition
        if field_name.startswith("custom_fields."):
            slug = field_name.split(".", 1)[1]
            from apps.custom_forms.models import CustomFieldDefinition
            cf = CustomFieldDefinition.objects.filter(slug=slug).first()
            if cf is None or cf.list_master_id is None:
                return []
            return cls._get_list_master_option_values(str(cf.list_master_id), **kwargs)

        *args, name = field_name.split('.')

        method_name = f"get_{name}_values"
        method = getattr(cls, method_name, None)
        
        if not method:
            raise ValueError(f"No method found to retrieve values for field '{field_name}'")
        
        return method(**kwargs)

    @classmethod
    def _get_list_master_option_values(cls, list_master_id: str, **kwargs):
        """
        Return the ordered options for a ListMaster as ``[{id, name}]`` dicts,
        or as a QuerySet of ``ListMasterOption`` instances when ``full_object=True``.

        Args:
            list_master_id: UUID string of the ListMaster record.
            full_object: When True, return a QuerySet of model instances
                filtered by optional ``ids`` kwarg.
            ids: List of option UUIDs to filter by (only used with ``full_object=True``).

        Returns:
            QuerySet or list of dicts with ``id`` (UUID string) and ``name`` (label) keys.
        """
        from apps.custom_forms.models import ListMasterOption
        if kwargs.get("full_object"):
            return ListMasterOption.objects.filter(
                list_master_id=list_master_id,
                id__in=kwargs.get("ids", []),
            ).order_by("order")
        options = (
            ListMasterOption.objects
            .filter(list_master_id=list_master_id)
            .order_by("order")
            .values("id", "label")
        )
        return [{"id": str(opt["id"]), "name": opt["label"]} for opt in options]

    @classmethod
    def get_dependency_values(cls, field_name, **kwargs):
        """
        Get all possible values for a dropdown field.
        
        Args:
            field_name: The name of the dropdown field.
            
        Returns:
            list: A list of dictionaries with id and name for each dropdown value.
            
        Raises:
            ValueError: If the field is not a valid dropdown field.
        """
        
        *args, name = field_name.split('.')

        method_name = f"get_{name}_values"
        method = getattr(cls, method_name, None)

        # For dependent dropdowns
        kwargs['for_dependency'] = True
        
        if not method:
            raise ValueError(f"No method found to retrieve values for field '{field_name}'")
        
        return method(**kwargs)
    
    @classmethod
    def get_company_values(cls, **kwargs):
        """
        Get all possible values for the company dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each company.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            companies = Company.objects.filter(is_active=True, id__in= kwargs.get('ids', []))
            return companies
        else:
            companies = Company.objects.filter(is_active=True).values('id', 'name')
            return [{"id": str(company['id']), "name": company['name']} for company in companies]
    
    @classmethod
    def get_state_values(cls, **kwargs):
        """
        Get all possible values for the state dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each state.
        """
        get_fields = kwargs.get('get_fields')
        if get_fields:
            return list(
                State.objects.filter(is_active=True)
                .select_related('country')
                .values(*get_fields)
                .order_by('country__name', 'name')
            )

        if "full_object" in kwargs and kwargs["full_object"]:
            states = State.objects.filter(is_active=True, id__in=kwargs.get('ids', [])).select_related('country')
            return states
        elif "for_dependency" in kwargs and kwargs["for_dependency"] and kwargs.get('get_fields'):
            states = State.objects.filter(is_active=True).values(*kwargs.get('get_fields', []))
        else:
            states = State.objects.filter(is_active=True).values('id', 'name')
            return [{"id": str(state['id']), "name": state['name']} for state in states]
            
    @classmethod
    def get_country_values(cls, **kwargs):
        """
        Get all possible values for the country dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each country.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            countries = Country.objects.filter(is_active=True, id__in= kwargs.get('ids', []))
            return countries
        else:
            countries = Country.objects.filter(is_active=True).values('id', 'name')
            return [{"id": str(country['id']), "name": country['name']} for country in countries]

    @classmethod
    def _get_active_locations(cls, **kwargs):
        """
        Common function to get active locations.

        Returns:
            list: A list of dictionaries with id and name for each active location.
        """

        allowed_location_ids = kwargs.get('allowed_location_ids', None)
        requested_ids = set(kwargs.get('ids', set()))

        if allowed_location_ids is None:
            # Admin case: only load locations from excel
            location_ids_to_fetch = requested_ids
        else:
            # Custom Role: union of role access and requested ids (if any)
            location_ids_to_fetch = set(allowed_location_ids).union(requested_ids) 

        # # If no IDs specified, fall back to legacy behavior
        # if not location_ids_to_fetch:
        #     location_ids_to_fetch = list(requested_ids)

        if "full_object" in kwargs and kwargs["full_object"]:
            return Location.objects.filter(id__in=list(location_ids_to_fetch)).select_related('site')
        else:
            locations = Location.objects.filter().values('id', 'name', 'location_hierarchy')
            return [{"id": str(loc['id']), "name": loc['location_hierarchy']} for loc in locations]
    
    @classmethod
    def get_location_values(cls, **kwargs):
        """
        Get all possible values for the location dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each location.
        """
        return cls._get_active_locations(**kwargs)

    @classmethod
    def get_parent_location_values(cls, **kwargs):
        """
        Get all possible values for the parent_location dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each parent_location.
        """
        return cls._get_active_locations(**kwargs)
    
    @classmethod
    def get_from_location_values(cls, **kwargs):
        """
        Get all possible values for the from_location dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each from_location.
        """
        return cls._get_active_locations(**kwargs)

    @classmethod
    def get_to_location_values(cls, **kwargs):
        """
        Get all possible values for the to_location dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each to_location.
        """
        return cls._get_active_locations(**kwargs)

    @classmethod
    def get_destination_location_values(cls, **kwargs):
        """
        Get all possible values for the destination_location dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each destination_location.
        """
        return cls._get_active_locations(**kwargs)

    @classmethod
    def get_role_values(cls, **kwargs):
        """
        Get all possible values for the role dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each role.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            roles = Role.objects.filter(is_active=True, id__in= kwargs.get('ids', []))
            return roles
        else:
            roles = Role.objects.filter(is_active=True).values('id', 'name')
            return [{"id": str(role['id']), "name": role['name']} for role in roles]
    
    @classmethod
    def _get_active_departments(cls, **kwargs):
        """
        Common function to get active departments.

        Returns:
            list: A list of dictionaries with id and name for each active department.
        """
        allowed_department_ids = kwargs.get('allowed_department_ids', None)
        requested_ids = set(kwargs.get('ids', set()))

        if allowed_department_ids is None:
            # Admin case: load from excel/all
            department_ids_to_fetch = requested_ids
        else:
            # Custom role: union of role access and any explicitly requested ids
            department_ids_to_fetch = set(allowed_department_ids).union(requested_ids)

        if "full_object" in kwargs and kwargs["full_object"]:
            if department_ids_to_fetch:
                return Department.objects.filter(id__in=list(department_ids_to_fetch))
            return Department.objects.all()
        else:
            if department_ids_to_fetch:
                qs = Department.objects.filter(id__in=list(department_ids_to_fetch)).values('id', 'name')
            else:
                qs = Department.objects.filter().values('id', 'name')
            return [{"id": str(dept['id']), "name": dept['name']} for dept in qs]

    @classmethod
    def get_department_values(cls, **kwargs):
        """
        Get all possible values for the department dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each department.
        """
        return cls._get_active_departments(**kwargs)

    @classmethod
    def get_current_department_values(cls, **kwargs):
        """
        Get all possible values for the current_department dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each current_department.
        """
        return cls._get_active_departments(**kwargs)

    @classmethod
    def get_target_department_values(cls, **kwargs):
        """
        Get all possible values for the target_department dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each target_department.
        """
        return cls._get_active_departments(**kwargs)
    
    @classmethod
    def _get_active_asset_categories(cls, **kwargs):
        """
        Common function to get active asset categories.

        Returns:
            list: A list of dictionaries with id and name for each active asset category.
        """
        allowed_category_ids = kwargs.get('allowed_category_ids', None)
        requested_ids = set(kwargs.get('ids', set()))

        if allowed_category_ids is None:
            # Admin case: only load categories from excel
            category_ids_to_fetch = requested_ids
        else:
            # Custom Role: union of role access and requested ids (if any)
            category_ids_to_fetch = set(allowed_category_ids).union(requested_ids)

        # # If no IDs specified, fall back to legacy behavior
        # if not category_ids_to_fetch:
        #     category_ids_to_fetch = list(requested_ids)


        if "full_object" in kwargs and kwargs["full_object"]:
            categories = AssetCategory.objects.filter(id__in=list(category_ids_to_fetch)).select_related('parent_category')
            return categories
        else:
            categories = AssetCategory.objects.filter().values('id', 'name')
            return [{"id": str(cat['id']), "name": cat['name']} for cat in categories]

    @classmethod
    def get_asset_category_values(cls, **kwargs):
        """
        Get all possible values for the asset_category dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each asset category.
        """
        return cls._get_active_asset_categories(**kwargs)

    @classmethod
    def get_parent_category_values(cls, **kwargs):
        """
        Get all possible values for the parent_category dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each parent_category.
        """
        return cls._get_active_asset_categories(**kwargs)
    
    @classmethod
    def get_asset_status_values(cls, **kwargs):
        """
        Get all possible values for the asset_status dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each asset status.
        """
        allowed_status_ids = kwargs.get('allowed_status_ids', None)
        requested_ids = set(kwargs.get('ids', set()))

        if allowed_status_ids is None:
            # Admin case: only load statuses from excel
            status_ids_to_fetch = requested_ids
        else:
            # Custom Role: union of role access and requested ids (if any)
            status_ids_to_fetch = set(allowed_status_ids).union(requested_ids)

            # # If no IDs specified, fall back to legacy behavior
            # if not status_ids_to_fetch:
            #     status_ids_to_fetch = list(requested_ids)

        if "full_object" in kwargs and kwargs["full_object"]:
            statuses = AssetStatus.objects.filter(id__in=list(status_ids_to_fetch))
            return statuses
        else:
            statuses = AssetStatus.objects.filter().values('id', 'name')
            return [{"id": str(status['id']), "name": status['name']} for status in statuses]
    
    @classmethod
    def get_asset_condition_values(cls, **kwargs):
        """
        Get all possible values for the asset_condition dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each asset condition.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            conditions = AssetCondition.objects.filter(id__in= kwargs.get('ids', []))
            return conditions
        else:
            conditions = AssetCondition.objects.filter().values('id', 'name')
            return [{"id": str(condition['id']), "name": condition['name']} for condition in conditions]



    @classmethod
    def get_site_values(cls, **kwargs):
        """
        Get all possible values for the site dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each site.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            sites = Site.objects.filter(id__in=kwargs.get('ids', [])).select_related('country', 'state')
            return sites
        else:
            sites = Site.objects.filter().values('id', 'name')
            return [{"id": str(site['id']), "name": site['name']} for site in sites]

    @classmethod
    def _get_active_assets(cls, **kwargs):
        """
        Common function to get active assets.

        Returns:
            list: A list of dictionaries with id and name for each active asset.
        """

        asset_query = Asset.objects.filter(is_disposed=False)
        asset_ids = kwargs.get('ids', [])
        allowed_location_ids = kwargs.get('allowed_location_ids', None)
        allowed_category_ids = kwargs.get('allowed_category_ids', None)
        allowed_status_ids = kwargs.get('allowed_status_ids', None)
        if allowed_location_ids is not None:
            asset_query =  asset_query.filter(location_id__in=allowed_location_ids)
        if allowed_category_ids is not None:
            asset_query =  asset_query.filter(asset_category_id__in=allowed_category_ids)
        if allowed_status_ids is not None:
            asset_query =  asset_query.filter(asset_status_id__in=allowed_status_ids)

        if "full_object" in kwargs and kwargs["full_object"]:
            assets = asset_query.filter(id__in=asset_ids).select_related(
                'location', 'asset_category', 'asset_status', 'asset_condition',
                'assigned_to', 'department', 'manufacturer', 'model', 'parent_asset',
            )
            return assets
        else:
            # assets = Asset.objects.filter(asset_status__name__iexact='Activate').values('id', 'asset_name')
            assets = asset_query.values('id', 'asset_name', 'asset_tag', 'serial_number')

            asset_list = []
            for asset in assets:
                display_name = ""
                if asset['asset_tag']:
                    display_name = asset['asset_tag']

                asset_list.append(  {"id": str(asset['id']), "name": display_name})

            return asset_list
    
    @classmethod
    def get_asset_values(cls, **kwargs):
        """
        Get all possible values for the asset dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each asset.
        """
        return cls._get_active_assets(**kwargs)

    @classmethod
    def get_parent_asset_values(cls, **kwargs):
        """
        Get all possible values for the parent_asset dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each parent_asset.
        """
        return cls._get_active_assets(**kwargs)
    
    @classmethod
    def get_model_values(cls, **kwargs):
        """
        Get all possible values for the model dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each model.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            models = Model.objects.filter(id__in=kwargs.get('ids', [])).select_related('manufacturer')
            return models
        else:
            models = Model.objects.filter().values('id', 'name')
            return [{"id": str(model['id']), "name": model['name']} for model in models]
    
    @classmethod
    def get_manufacturer_values(cls, **kwargs):
        """
        Get all possible values for the manufacturer dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each manufacturer.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            manufacturers = Manufacturer.objects.filter(id__in= kwargs.get('ids', []))
            return manufacturers
        else:
            manufacturers = Manufacturer.objects.filter().values('id', 'name')
            return [{"id": str(manufacturer['id']), "name": manufacturer['name']} for manufacturer in manufacturers]

    @classmethod
    def get_reader_values(cls, **kwargs):
        """
        Get all possible values for the reader dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each reader.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            readers = Reader.objects.filter(id__in=kwargs.get('ids', []))
            return readers
        else:
            readers = Reader.objects.filter().values('id', 'name')
            return [{"id": str(reader['id']), "name": reader['name']} for reader in readers]

    @classmethod
    def get_vehicle_values(cls, **kwargs):
        """
        Get all possible values for the vehicle dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each vehicle.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            vehicles = Vehicle.objects.filter(id__in=kwargs.get('ids', []))
            return vehicles
        else:
            vehicles = Vehicle.objects.filter().values('id', 'name')
            return [{"id": str(vehicle['id']), "name": vehicle['name']} for vehicle in vehicles]

    @classmethod
    def get_reader_type_values(cls, **kwargs):
        """
        Get all possible values for the reader_type dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each reader type choice.
        """
        reader_types = []
        if "full_object" in kwargs and kwargs["full_object"]:
            for rt in ReaderType.choices:
                reader_types.append(SimpleNamespace(id=rt[0], name=rt[1]))
        else:
            for rt in ReaderType.choices:
                reader_types.append({"id": rt[0], "name": rt[1]})

        return reader_types


    @classmethod
    def get_disposal_method_values(cls):
        """
        Get all possible values for the disposal_method dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each disposal method.
        """
        # This would typically come from a database table
        # For now, we'll return a static list of common disposal methods
        methods = [
            {"id": "sold", "name": "Sold"},
            {"id": "donated", "name": "Donated"},
            {"id": "recycled", "name": "Recycled"},
            {"id": "discarded", "name": "Discarded"},
            {"id": "returned", "name": "Returned to Vendor"},
        ]
        return methods
    
    @classmethod
    def get_disposal_reason_values(cls):
        """
        Get all possible values for the disposal_reason dropdown field.
        
        Returns:
            list: A list of dictionaries with id and name for each disposal reason.
        """
        # This would typically come from a database table
        # For now, we'll return a static list of common disposal reasons
        reasons = [
            {"id": "obsolete", "name": "Obsolete"},
            {"id": "damaged", "name": "Damaged"},
            {"id": "end_of_life", "name": "End of Life"},
            {"id": "surplus", "name": "Surplus"},
            {"id": "upgrade", "name": "Upgraded to New Model"},
        ]
        return reasons
    
    @classmethod
    def _get_active_users(cls, **kwargs):
        """
        Common function to get active users.

        Returns:
            list: A list of dictionaries with id and name for each active user.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            users = User.objects.filter(is_active=True, id__in=kwargs.get('ids', [])).select_related(
                'reporting_manager'
            )
            return users
        else:
            users = User.objects.filter(is_active=True).values('id', 'first_name', 'last_name', 'email')
            return [{"id": str(user['id']), "name": f"{user['first_name']} {user['last_name']} ({user['email']})", "email": user['email']} for user in users]

    @classmethod
    def get_user_values(cls, **kwargs):
        """
        Get all possible values for user dropdown fields.
        
        Returns:
            list: A list of dictionaries with id and name for each user.
        """
        return cls._get_active_users(**kwargs)

    @classmethod
    def get_assigned_to_values(cls, **kwargs):
        """
        Get all possible values for the assigned_to dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each user.
        """
        return cls._get_active_users(**kwargs)

    @classmethod
    def get_contact_person_values(cls, **kwargs):
        """
        Get all possible values for the contact_person dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each user.
        """
        return cls._get_active_users(**kwargs)

    @classmethod
    def get_current_custodian_values(cls, **kwargs):
        """
        Get all possible values for the current_custodian dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each user.
        """
        return cls._get_active_users(**kwargs)

    @classmethod
    def get_target_custodian_values(cls, **kwargs):
        """
        Get all possible values for the target_custodian dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each user.
        """
        return cls._get_active_users(**kwargs)

    @classmethod
    def get_location_type_values(cls, **kwargs):
        """
        Get all possible values for the location_type dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each location type.
        """

        from apps.master.models import LocationType

        location_types = []
        if "full_object" in kwargs and kwargs["full_object"]:
            # convert the Locationtype TextChoices to a simple list of simple namespace objects with id and name attributes
            for lt in LocationType.choices:
                location_types.append(SimpleNamespace(id=lt[0], name=lt[1]))
        else:
            for lt in LocationType.choices:
                location_types.append({"id": lt[0], "name": lt[1]})

        return location_types

    @classmethod
    def get_reporting_manager_values(cls, **kwargs):
        """
        Get all possible values for the reporting_manager dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each user.
        """
        return cls._get_active_users(**kwargs)

    @classmethod
    def get_supplier_values(cls, **kwargs):
        """
        Get all possible values for supplier dropdown fields (warranty_vendor, amc_vendor).

        Returns:
            list: A list of dictionaries with id and name for each supplier.
        """
        if "full_object" in kwargs and kwargs["full_object"]:
            suppliers = Supplier.objects.filter(id__in= kwargs.get('ids', []))
            return suppliers
        else:
            suppliers = Supplier.objects.filter().values('id', 'name')
            return [{"id": str(supplier['id']), "name": supplier['name']} for supplier in suppliers]

    @classmethod
    def get_vendor_values(cls, **kwargs):
        """
        Get all possible values for the vendor dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each supplier.
        """
        return cls.get_supplier_values(**kwargs)

    @classmethod
    def get_warranty_vendor_values(cls, **kwargs):
        """
        Get all possible values for the warranty_vendor dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each supplier.
        """
        return cls.get_supplier_values(**kwargs)

    @classmethod
    def get_amc_vendor_values(cls, **kwargs ):
        """
        Get all possible values for the amc_vendor dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each supplier.
        """
        return cls.get_supplier_values(**kwargs)
    
    @classmethod
    def get_reason_values(cls, **kwargs):
        """
        Get all possible values for reason dropdown fields based on entity_type

        Returns:
            list: A list of dictionaries with id and name for each reason.
        """
        reasons = []
        if "entity_type" in kwargs and kwargs["entity_type"] == "asset_transfer":
            reasons = cls._get_transfer_reason_values(**kwargs)
        elif "entity_type" in kwargs and kwargs["entity_type"] == "asset_disposal":
            reasons = cls._get_disposal_reason_values(**kwargs)

        return reasons

    @classmethod
    def _get_transfer_reason_values(cls, **kwargs):
        """
        Get all possible values for the Asset Transfer reason dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each reason.
        """
        from apps.assets.transfers.models import TransferReason
        # This would typically come from a database table
        # For now, we'll return a static list of common transfer reasons

        reasons = []
        if "full_object" in kwargs and kwargs["full_object"]:
            for lt in TransferReason.choices:
                reasons.append(SimpleNamespace(id=lt[0], name=lt[1]))
        else:
            for lt in TransferReason.choices:
                reasons.append({"id": lt[0], "name": lt[1]})

        return reasons

    @classmethod
    def _get_disposal_reason_values(cls, **kwargs):
        """
        Get all possible values for the Asset Disposal reason dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each reason.
        """
        from apps.assets.disposals.models import DisposalReason
        # This would typically come from a database table
        # For now, we'll return a static list of common disposal reasons

        reasons = []
        if "full_object" in kwargs and kwargs["full_object"]:
            for lt in DisposalReason.choices:
                reasons.append(SimpleNamespace(id=lt[0], name=lt[1]))
        else:
            for lt in DisposalReason.choices:
                reasons.append({"id": lt[0], "name": lt[1]})

        return reasons

    @classmethod
    def get_status_values(cls, **kwargs):
        """
        Get all possible values for status dropdown fields based on entity_type

        Returns:
            list: A list of dictionaries with id and name for each status.
        """
        statuses = []
        if "entity_type" in kwargs and kwargs["entity_type"] == "asset_transfer":
            statuses = cls._get_transfer_status_values(**kwargs)
        elif "entity_type" in kwargs and kwargs["entity_type"] == "asset_disposal":
            statuses = cls._get_disposal_status_values(**kwargs)

        return statuses

    @classmethod
    def _get_transfer_status_values(cls, **kwargs):
        """
        Get all possible values for the Asset Transfer status dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each status.
        """
        from apps.assets.transfers.models import TransferStatus
        # This would typically come from a database table
        # For now, we'll return a static list of common transfer statuses

        statuses = []
        if "full_object" in kwargs and kwargs["full_object"]:
            for lt in TransferStatus.choices:
                statuses.append(SimpleNamespace(id=lt[0], name=lt[1]))
        else:
            for lt in TransferStatus.choices:
                statuses.append({"id": lt[0], "name": lt[1]})

        return statuses

    @classmethod
    def _get_disposal_status_values(cls, **kwargs):
        """
        Get all possible values for the Asset Disposal status dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each status.
        """
        from apps.assets.disposals.models import DisposalStatus
        # This would typically come from a database table
        # For now, we'll return a static list of common disposal statuses

        statuses = []
        if "full_object" in kwargs and kwargs["full_object"]:
            for lt in DisposalStatus.choices:
                statuses.append(SimpleNamespace(id=lt[0], name=lt[1]))
        else:
            for lt in DisposalStatus.choices:
                statuses.append({"id": lt[0], "name": lt[1]})

        return statuses

    @classmethod
    def get_depreciation_status_values(cls, **kwargs):
        """
        Get all possible values for the depreciation_status dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each depreciation status.
        """

        from apps.assets.financial_info.models import DepreciationStatus

        statuses = []
        if "full_object" in kwargs and kwargs["full_object"]:
            for ds in DepreciationStatus.choices:
                statuses.append(SimpleNamespace(id=ds[0], name=ds[1]))
        else:
            for ds in DepreciationStatus.choices:
                statuses.append({"id": ds[0], "name": ds[1]})

        return statuses

    @classmethod
    def get_asset_tag_values(cls, **kwargs):
        """
        Get all possible values for the asset_tag dropdown field.

        Returns:
            list: A list of dictionaries with id and name for each asset tag.
        """
        # For asset tags, we can return a list of existing asset tags in the system to choose from
        # This would typically be used in a condition where you want to check if an asset's tag matches one of the existing tags

        if "full_object" in kwargs and kwargs["full_object"]:
            assets = Asset.objects.filter(is_disposed=False, asset_tag__in=kwargs.get('ids', []))
            return assets
        else:
            assets = Asset.objects.filter(is_disposed=False
                                          ).exclude(asset_tag__in=[None, '']
                                                    ).exclude(asset_tag__isnull=True
                                                              ).values('asset_tag', 'name')
            return [{"id": str(asset['asset_tag']), "name": asset['name']} for asset in assets]
    
    @classmethod
    def validate_dropdown_value(cls, field_name, value):
        """
        Validate that a value is a valid option for a dropdown field.
        
        Args:
            field_name: The name of the dropdown field.
            value: The value to validate.
            
        Returns:
            bool: True if the value is valid, False otherwise.
        """
        try:
            values = cls.get_dropdown_values(field_name)
            valid_ids = [v['id'] for v in values]
            return value in valid_ids
        except ValueError:
            return False
    
    @classmethod
    def evaluate_condition(cls, condition, data):
        """
        Evaluate a workflow condition against data.
        
        Args:
            condition: The WorkflowCondition instance to evaluate.
            data: The data to evaluate the condition against.
            
        Returns:
            bool: True if the condition is met, False otherwise.
        """
        from apps.workflows.enums import ConditionOperator

        field_value = data.get(condition.field_name)

        # Normalise entity value to a string for comparison
        entity_val = str(field_value) if field_value is not None and field_value != '' else None

        # Handle empty values
        if entity_val is None:
            if condition.operator == ConditionOperator.IS_EMPTY:
                return True
            elif condition.operator == ConditionOperator.IS_NOT_EMPTY:
                return False
            else:
                return False

        # For non-empty values, evaluate based on operator
        if condition.operator == ConditionOperator.IS_EMPTY:
            return False
        elif condition.operator == ConditionOperator.IS_NOT_EMPTY:
            return True
        elif condition.operator == ConditionOperator.EQUALS:
            return entity_val == str(condition.field_value)
        elif condition.operator == ConditionOperator.NOT_EQUALS:
            return entity_val != str(condition.field_value)
        elif condition.operator == ConditionOperator.IN:
            criteria = condition.field_value if isinstance(condition.field_value, list) else [condition.field_value]
            return entity_val in [str(v) for v in criteria]
        elif condition.operator == ConditionOperator.NOT_IN:
            criteria = condition.field_value if isinstance(condition.field_value, list) else [condition.field_value]
            return entity_val not in [str(v) for v in criteria]
        else:
            return False