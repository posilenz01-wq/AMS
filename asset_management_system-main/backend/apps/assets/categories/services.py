import logging
from apps.multi_tenancy import transaction
from apps.assets.categories.models import AssetCategory 

logger = logging.getLogger(__name__)



class AssetCategoryService:

    @staticmethod
    def calculate_category_tree(raise_exception=False) -> None:
        """
        Rebuild the MPTT tree structure for all categories and update hierarchy strings.
        Based on the levels, we will render the category childs one-by-one
        """
        try:
            logger.info("Starting category tree calculation")
            
            with transaction.atomic():
                # Rebuild the MPTT tree structure
                AssetCategory.objects.rebuild()
                
                # Update hierarchy strings for all categories
                categories:list[AssetCategory] = list(AssetCategory.objects.filter(
                        is_deleted=False
                        ).order_by(
                            'tree_id', 
                            'lft'
                            ).only('id', 'name', 'level', 'category_hierarchy')
                
                )  # Order by tree structure for efficient hierarchy building
                
                stack = []  # will track the current path in the hierarchy as we traverse the tree

                for category in categories:
                    
                    # Adjust stack to current level
                    stack = stack[:category.level]

                    # Add current category to stack
                    stack.append(category.name)

                    # build hierarchy string
                    category.category_hierarchy = " > ".join(stack)
                    
                AssetCategory.objects.bulk_update(categories, ['category_hierarchy'], batch_size=500)

                # Invalidate cache for all updated categories
                # PLACEHOLDER: Add cache invalidation logic here if caching is implemented for categories
                
                logger.info(f"Successfully updated hierarchy for {len(categories)} categories")
            
        except Exception as e:
            logger.error(f"Error calculating category tree: {str(e)}")
            if raise_exception:
                raise