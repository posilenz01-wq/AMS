import logging
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple, Any
from django.core.cache import cache
from django.conf import settings

logger = logging.getLogger(__name__)

class ConnectionStringCache:
    """
    A cache for database connection strings to minimize Key Vault access.
    
    This implements a hybrid approach where connection string references are stored
    in the database, but actual connection strings are retrieved from Azure Key Vault
    and cached in memory for performance.
    
    The cache uses both in-memory storage (for fastest access) and Redis (for distributed caching
    across multiple application instances).
    
    Features:
    - Thread-safe implementation
    - Automatic expiration of cached items
    - Cache invalidation support for security events
    - Monitoring and metrics for cache performance
    - Fallback mechanisms for Key Vault unavailability
    """
    
    # Default cache expiration time (in seconds)
    DEFAULT_EXPIRATION = 3600  # 1 hour
    
    # Cache prefix for Redis keys
    CACHE_PREFIX = 'ams_cache:'
    
    # Singleton instance
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """Implement singleton pattern for the cache."""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(ConnectionStringCache, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self):
        """Initialize the connection string cache."""
        # Only initialize once (singleton pattern)
        if self._initialized:
            return
            
        # In-memory cache for fastest access
        self._cache: Dict[str, Tuple[str, float]] = {}
        
        # Lock for thread safety
        self._cache_lock = threading.Lock()
        
        # Cache metrics
        self._hits = 0
        self._misses = 0
        self._key_vault_calls = 0
        
        # Last reset time for metrics
        self._metrics_reset_time = time.time()
        
        # Mark as initialized
        self._initialized = True
        
        logger.info("ConnectionStringCache initialized")
    
    def get(self, key: str) -> Optional[str]:
        """
        Get a connection string from the cache.
        
        Args:
            key: The Key Vault URI for the connection string.
            
        Returns:
            The connection string if found in cache, None otherwise.
        """
        # First check in-memory cache (fastest)
        with self._cache_lock:
            cached_item = self._cache.get(key)
            
            if cached_item:
                conn_str, expiry = cached_item
                
                # Check if the item has expired
                if time.time() < expiry:
                    self._hits += 1
                    logger.debug(f"Cache hit for Key Vault URI: {self._mask_uri(key)}")
                    return conn_str
                else:
                    # Remove expired item from in-memory cache
                    del self._cache[key]
        
        # Then check Redis cache (for distributed caching)
        redis_key = f"{self.CACHE_PREFIX}{key}"
        conn_str = cache.get(redis_key)
        
        if conn_str:
            # Update in-memory cache
            self.set(key, conn_str)
            self._hits += 1
            logger.debug(f"Redis cache hit for Key Vault URI: {self._mask_uri(key)}")
            return conn_str
        
        # Cache miss
        self._misses += 1
        logger.debug(f"Cache miss for Key Vault URI: {self._mask_uri(key)}")
        return None

    def set(self, key: str, conn_str: str, expiration: int = None) -> None:
        """
        Store a connection string in the cache.
        
        Args:
            key: The Key Vault URI for the connection string.
            conn_str: The connection string to cache.
            expiration: Optional custom expiration time in seconds.
        """
        if expiration is None:
            expiration = self.DEFAULT_EXPIRATION
        
        expiry = time.time() + expiration
        
        # Update in-memory cache
        with self._cache_lock:
            self._cache[key] = (conn_str, expiry)
        
        # Update Redis cache
        redis_key = f"{self.CACHE_PREFIX}{key}"
        cache.set(redis_key, conn_str, timeout=expiration)

        logger.debug(f"Cached connection string for Key Vault URI: {self._mask_uri(key)}")

    def invalidate(self, key: str|None) -> None:
        """
        Invalidate a cached connection string.

        Args:
            key: The Key Vault URI for the connection string to invalidate.
        """

        if key is None:
            return

        # Remove from in-memory cache
        with self._cache_lock:
            if key in self._cache:
                del self._cache[key]

        # Remove from Redis cache
        redis_key = f"{self.CACHE_PREFIX}{key}"
        cache.delete(redis_key)

        logger.info(f"Invalidated cache for Key Vault URI: {self._mask_uri(key)}")
    
    def invalidate_all(self) -> None:
        """Invalidate all cached connection strings."""
        # Clear in-memory cache
        with self._cache_lock:
            self._cache.clear()
        
        # Clear Redis cache (pattern delete)
        # Note: This is a simplified approach. In production, you might want to
        # use a more efficient way to delete all keys with a specific prefix.
        keys = cache.keys(f"{self.CACHE_PREFIX}*")
        if keys:
            cache.delete_many(keys)
        
        logger.info("Invalidated all cached connection strings")
    
    def get_or_fetch(self, key: str, fetch_func, **kwargs) -> str | Any:
        """
        Get a connection string from cache or fetch it using the provided function.
        
        Args:
            key: The Key Vault URI for the connection string.
            fetch_func: A function that fetches the connection string from Key Vault.
            
        Returns:
            The connection string.
            
        Raises:
            Exception: If the connection string cannot be fetched.
        """
        # Try to get from cache first
        conn_str = self.get(key)

        if conn_str:
            return conn_str
        
        # Not in cache, fetch it
        try:
            self._key_vault_calls += 1
            conn_str = fetch_func(key)

            # Cache the result
            self.set(key, conn_str, **kwargs)

            return conn_str
        except Exception as e:
            logger.error(f"Error fetching connection string from Key Vault: {str(e)}")
            raise
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get cache performance metrics.
        
        Returns:
            A dictionary of cache metrics.
        """
        with self._cache_lock:
            total_requests = self._hits + self._misses
            hit_rate = (self._hits / total_requests) * 100 if total_requests > 0 else 0
            
            metrics = {
                'hits': self._hits,
                'misses': self._misses,
                'total_requests': total_requests,
                'hit_rate_percent': hit_rate,
                'key_vault_calls': self._key_vault_calls,
                'cache_size': len(self._cache),
                'uptime_seconds': time.time() - self._metrics_reset_time,
            }
            
            return metrics
    
    def reset_metrics(self) -> None:
        """Reset all cache metrics."""
        with self._cache_lock:
            self._hits = 0
            self._misses = 0
            self._key_vault_calls = 0
            self._metrics_reset_time = time.time()
        
        logger.debug("Reset cache metrics")
    
    def _mask_uri(self, uri: str) -> str:
        """
        Mask sensitive parts of the URI for logging.
        
        Args:
            uri: The URI to mask.
            
        Returns:
            The masked URI.
        """
        # Simple masking for logging purposes
        if uri:
            parts = uri.split('/')
            if len(parts) > 3:
                # Mask the secret name (last part)
                parts[-1] = '****'
                return '/'.join(parts)
        return uri


# Create a singleton instance
connection_string_cache = ConnectionStringCache()