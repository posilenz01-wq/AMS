"""
Service for managing reporting hierarchy approvals.
"""

from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model
from django.core.cache import cache

User = get_user_model()


class ReportingHierarchyService:
    """
    Service for managing reporting hierarchy approvals.
    """
    
    # Cache timeout in seconds (1 hour)
    CACHE_TIMEOUT = 3600
    
    @classmethod
    def get_reporting_chain(cls, user, max_levels=8):
        """
        Get the user's reporting chain up to the specified number of levels.
        
        Args:
            user: The user to get the reporting chain for.
            max_levels: The maximum number of levels to traverse up the chain.
            
        Returns:
            list: A list of users in the reporting chain, starting with the user's
                 direct manager and going up the hierarchy.
        """
        # Check cache first
        cache_key = f"reporting_chain_{user.id}_{max_levels}"
        cached_chain = cache.get(cache_key)
        
        if cached_chain is not None:
            # Convert cached user IDs back to User objects
            return [User.objects.get(id=user_id) for user_id in cached_chain]
        
        # Get the reporting chain
        chain = user.get_reporting_chain(max_levels)
        
        # Cache the chain (store user IDs instead of User objects)
        cache.set(
            cache_key,
            [manager.id for manager in chain],
            cls.CACHE_TIMEOUT
        )
        
        return chain
    
    @classmethod
    def get_manager_at_level(cls, user, level):
        """
        Get the manager at the specified level in the reporting hierarchy.
        
        Args:
            user: The user to get the manager for.
            level: The level in the reporting hierarchy (1-8).
            
        Returns:
            User: The manager at the specified level, or None if not found.
        """
        if level < 1 or level > 8:
            return None
        
        # Check cache first
        cache_key = f"manager_at_level_{user.id}_{level}"
        cached_manager_id = cache.get(cache_key)
        
        if cached_manager_id is not None:
            try:
                return User.objects.get(id=cached_manager_id)
            except User.DoesNotExist:
                # If the cached manager no longer exists, invalidate the cache
                cache.delete(cache_key)
        
        # Get the manager at the specified level
        manager = user.get_manager_at_level(level)
        
        # Cache the manager ID
        if manager:
            cache.set(cache_key, manager.id, cls.CACHE_TIMEOUT)
        
        return manager
    
    @classmethod
    def validate_reporting_chain_depth(cls, user, required_depth):
        """
        Validate that the user's reporting chain has the required depth.
        
        Args:
            user: The user to validate the reporting chain for.
            required_depth: The required depth of the reporting chain.
            
        Returns:
            tuple: (is_valid, error_message)
        """
        chain = cls.get_reporting_chain(user)
        
        if len(chain) < required_depth:
            return False, _(f"User's reporting chain depth ({len(chain)}) is less than the required depth ({required_depth}).")
        
        return True, None
    
    @classmethod
    def get_approver_for_user(cls, user, reporting_level):
        """
        Get the approver for a user based on the reporting level.
        
        Args:
            user: The user to get the approver for.
            reporting_level: The reporting level (1-8).
            
        Returns:
            User: The approver, or None if not found.
        """
        if reporting_level < 1 or reporting_level > 8:
            return None
        
        # Get the manager at the specified level
        approver = cls.get_manager_at_level(user, reporting_level)
        
        # Prevent self-approval
        if approver and approver.id == user.id:
            return None
        
        return approver
    
    @classmethod
    def get_fallback_approver(cls, user, reporting_level):
        """
        Get a fallback approver if the primary approver is not available.
        
        Args:
            user: The user to get the fallback approver for.
            reporting_level: The reporting level (1-8).
            
        Returns:
            User: The fallback approver, or None if not found.
        """
        # Try to get a manager at a higher level
        for level in range(reporting_level + 1, 9):
            approver = cls.get_manager_at_level(user, level)
            if approver and approver.id != user.id:
                return approver
        
        # If no higher level manager is found, try a lower level
        for level in range(reporting_level - 1, 0, -1):
            approver = cls.get_manager_at_level(user, level)
            if approver and approver.id != user.id:
                return approver
        
        return None
    
    @classmethod
    def get_reporting_chain_statistics(cls, user):
        """
        Get statistics about the user's reporting chain.
        
        Args:
            user: The user to get statistics for.
            
        Returns:
            dict: Statistics about the reporting chain.
        """
        chain = cls.get_reporting_chain(user)
        
        return {
            'depth': len(chain),
            'has_direct_manager': len(chain) > 0,
            'managers': [
                {
                    'id': str(manager.id),
                    'name': str(manager),
                    'level': i + 1
                }
                for i, manager in enumerate(chain)
            ]
        }
    
    @classmethod
    def clear_cache_for_user(cls, user):
        """
        Clear the cache for a user's reporting chain.
        
        Args:
            user: The user to clear the cache for.
        """
        # Clear reporting chain cache
        for level in range(1, 9):
            cache_key = f"reporting_chain_{user.id}_{level}"
            cache.delete(cache_key)
            
            # Clear manager at level cache
            cache_key = f"manager_at_level_{user.id}_{level}"
            cache.delete(cache_key)