import logging
from apps.multi_tenancy import transaction
from apps.master.models import Location, LocationType
from apps.core.services.delete_service import DeleteService

logger = logging.getLogger(__name__)



class LocationService:

    @staticmethod
    def render_location_hierarchy(location) -> str:
        """
        1. Calculate the MPTT for the location hierarchy
        2. Based on the levels, we will render the location hierarchy and update all descendants
            level 0 -> BUILDING [location_hierarchy = "BUILDING NAME"] 
            level 1 -> FLOOR [location_hierarchy = "BUILDING NAME > FLOOR NAME"]
            level 2 -> ROOM [location_hierarchy = "BUILDING NAME > FLOOR NAME > ROOM NAME"]
        """
        try:
            if not isinstance(location, Location):
                location = Location.objects.get(id=location, is_deleted=False)

            # Build the prefix hierarchy from ancestors (excluding self)
            ancestors = location.get_ancestors(include_self=False)
            ancestor_prefix = [ancestor.name for ancestor in ancestors]

            # Get the location itself and all its descendants in tree order
            # This avoids per-row get_ancestors() calls — O(1) stack traversal instead
            locations_to_update = list(
                Location.objects.filter(
                    tree_id=location.tree_id,
                    lft__gte=location.lft,
                    rght__lte=location.rght,
                    is_deleted=False,
                ).order_by('lft').only('id', 'name', 'level', 'location_hierarchy')
            )

            stack = ancestor_prefix  # seed the stack with ancestor names
            root_level = location.level  # normalize stack depth relative to this node

            for loc in locations_to_update:
                # Trim stack to the current node's depth relative to the subtree root
                relative_level = loc.level - root_level
                stack = stack[:len(ancestor_prefix) + relative_level]
                stack.append(loc.name)
                loc.location_hierarchy = " > ".join(stack)

            Location.objects.bulk_update(locations_to_update, ['location_hierarchy'], batch_size=500)

            # The first item in the list is always the root location itself
            hierarchy_string = locations_to_update[0].location_hierarchy if locations_to_update else ""

            logger.info(f"Successfully updated location hierarchy for location '{location.name}'")
            return hierarchy_string

        except Location.DoesNotExist:
            logger.error(f"Location with ID {location} not found")
            raise ValueError(f"Location with ID {location} not found")
        except Exception as e:
            logger.error(f"Error rendering location hierarchy for location {location}: {str(e)}")
            raise

    @staticmethod
    def calculate_location_tree(raise_exception=False) -> None:
        """
        Rebuild the MPTT tree structure for all locations and update hierarchy strings.
        Based on the levels, we will render the location childs one-by-one
            level 0 -> BUILDING [location_hierarchy = "BUILDING NAME"] 
            level 1 -> FLOOR [location_hierarchy = "BUILDING NAME > FLOOR NAME"]
            level 2 -> ROOM [location_hierarchy = "BUILDING NAME > FLOOR NAME > ROOM NAME"]
        """
        try:
            logger.info("Starting location tree calculation")
            
            with transaction.atomic():
                # Rebuild the MPTT tree structure
                Location.objects.rebuild()
                
                # Update hierarchy strings for all locations
                locations:list[Location] = list(Location.objects.filter(
                        is_deleted=False
                        ).order_by(
                            'tree_id', 
                            'lft'
                            ).only('id', 'name', 'level', 'location_hierarchy')
                
                )  # Order by tree structure for efficient hierarchy building
                
                stack = []  # will track the current path in the hierarchy as we traverse the tree

                for location in locations:
                    
                    # Adjust stack to current level
                    stack = stack[:location.level]

                    # Add current location to stack
                    stack.append(location.name)

                    # build hierarchy string
                    location.location_hierarchy = " > ".join(stack)
                    
                Location.objects.bulk_update(locations, ['location_hierarchy'], batch_size=500)

                # Invalidate cache for all updated locations
                # PLACEHOLDER: Add cache invalidation logic here if caching is implemented for locations
                
                logger.info(f"Successfully updated hierarchy for {len(locations)} locations")
            
        except Exception as e:
            logger.error(f"Error calculating location tree: {str(e)}")
            if raise_exception:
                raise

    @staticmethod
    def locations_match(expected_location, detected_location, exact_match=False, max_levels_up=None) -> bool:
        """
        Whether a location detected by a scan/reader should count as a match
        for an asset's (or a transfer/disposal/maintenance request's)
        expected/designated location.

        Location creation is hierarchical (site > building > floor > zone >
        room > sub-location) and a tracking reader isn't necessarily placed
        at the exact level an asset is mapped to - e.g. an asset mapped to
        "Building 1 > Floor 2 > Blue Zone" but scanned at a "Building 1"
        entry reader should still count as matched, since Building 1 is an
        ancestor of the asset's location. By default this matches whenever
        `detected_location` is `expected_location` itself, or any ancestor
        of it up to the root - not just an exact match.

        Args:
            expected_location: the asset's/request's designated Location
                instance (not a bare id - callers already have this loaded,
                e.g. asset.location). None never matches.
            detected_location: the reader's/scan's Location instance (not a
                bare id, e.g. reader.location). None never matches.
            exact_match: if True, only an identical location counts -
                hierarchy is ignored entirely, no ancestor climbing.
            max_levels_up: if given, caps how many levels above
                `expected_location` still count as a match (0 behaves like
                exact_match, just via the hierarchy path). None (default)
                climbs all the way to the root.

        Returns:
            bool

        Requiring instances (rather than accepting ids too) keeps this a
        pure in-memory comparison against the MPTT tree fields (tree_id/
        lft/rght/level) already present on the instance - no query at all.
        (Exception: if a caller fetched either side via .only()/.defer()
        excluding those fields, accessing them here triggers Django's normal
        deferred-field lazy-load - don't do that.)
        """
        if not expected_location or not detected_location:
            return False

        if expected_location.id == detected_location.id:
            return True

        if exact_match:
            return False

        if not detected_location.is_ancestor_of(expected_location, include_self=False):
            return False

        if max_levels_up is None:
            return True

        return (expected_location.level - detected_location.level) <= max_levels_up

    @staticmethod
    def adjust_location_type_inconsistency(raise_exception=False) -> None:
        """
        Adjust location type inconsistency for existing tenants.
        This is a one-time operation to fix any existing data issues.

        1. get all the location whose location types are not as per LocationType.choices [exact]
        2. Try to find the relevant location type else set it to BUILDING (default)
            So Mostly the inconsistency will be "Building" or "bUILDING" pr "buildings" etc intead of "BUILDING"
        3. Update the location type for those locations
        """

        try:
            logger.info("Starting location type inconsistency adjustment")

            with transaction.atomic():

                # create lowercase mapping dictionary
                type_mapping = {loc_type.lower(): loc_type for loc_type in LocationType.values}
            
                # Get all locations with inconsistent location types
                inconsistent_locations = list(Location.objects.filter(
                    is_deleted=False
                ).exclude(
                    location_type__in=LocationType.values
                ).only('id', 'location_type')
                )
                
                for location in inconsistent_locations:

                    if location.location_type:
                        normalized = location.location_type.strip().lower()
                        location.location_type = type_mapping.get(normalized, LocationType.BUILDING)
                    
                    else:
                        location.location_type = LocationType.BUILDING
                
                if inconsistent_locations:
                    Location.objects.bulk_update(inconsistent_locations, ['location_type'], batch_size=500)

                logger.info(f"Successfully adjusted location type inconsistency for {len(inconsistent_locations)} locations")
            
        except Exception as e:
            logger.error(f"Error adjusting location type inconsistency: {str(e)}")
            if raise_exception:
                raise

class ActiveStatusService:

    @staticmethod
    def adjust_is_active_inconsistency(raise_exception=False) -> None:
        """
        Adjust is_active field inconsistency for existing tenants.
        Get all records with is_active=False and soft delete them.
        """
        from apps.master.models import Site, Location, AssetStatus, AssetCondition, Model, ActivityType
        from apps.company.models import Department
        from apps.suppliers.models import Supplier
        from apps.assets.categories.models import AssetCategory
        from apps.assets.manufacturers.models import Manufacturer
        from apps.assets.models import Asset
        from apps.workflows.models import WorkflowTemplate
        from apps.schedule.models import UserGroup

        entities = [
            Site, Location, AssetStatus, AssetCategory, AssetCondition,
            Department, Supplier, Manufacturer, Model, Asset, WorkflowTemplate,
            ActivityType, UserGroup,
        ]

        try:
            logger.info("Starting is_active field inconsistency adjustment")

            with transaction.atomic():
                total_adjusted = 0

                for entity in entities:
                    if not hasattr(entity, 'is_active'):
                        logger.warning(f"Skipping {entity.__name__} - does not have is_active field")
                        continue

                    inactive_records = entity.objects.filter(is_active=False, is_deleted=False)
                    count = inactive_records.count()

                    if count > 0:
                        for record in inactive_records:
                            DeleteService.soft_delete(record)

                        total_adjusted += count
                        logger.info(f"Soft deleted {count} {entity.__name__} records with is_active=False")

                logger.info(f"Successfully adjusted is_active inconsistency for {total_adjusted} total records")

        except Exception as e:
            logger.error(f"Error adjusting is_active inconsistency: {str(e)}")
            if raise_exception:
                raise
        



