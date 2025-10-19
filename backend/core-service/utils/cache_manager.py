"""
Cache Manager
Handles Redis caching for improved performance and reduced API costs.
"""

import logging
import json
import pickle
from typing import Any, Optional, Union
import redis.asyncio as redis
from datetime import timedelta

logger = logging.getLogger(__name__)

class CacheManager:
    """Redis-based cache manager for the voice assistant"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self.redis_client: Optional[redis.Redis] = None
        
        # Cache key prefixes
        self.key_prefixes = {
            "query": "query:",
            "scheme": "scheme:",
            "weather": "weather:",
            "translation": "translation:",
            "general": "general:",
            "user": "user:",
            "session": "session:"
        }
        
        # Default TTL values (in seconds)
        self.default_ttl = {
            "query": 300,      # 5 minutes
            "scheme": 3600,    # 1 hour
            "weather": 900,    # 15 minutes
            "translation": 86400,  # 24 hours
            "general": 1800,   # 30 minutes
            "user": 3600,      # 1 hour
            "session": 1800    # 30 minutes
        }
    
    async def initialize(self):
        """Initialize Redis connection"""
        try:
            # Skip Redis if URL is empty or invalid
            if not self.redis_url or self.redis_url.strip() == "":
                logger.warning("Redis URL not provided, running without cache")
                self.redis_client = None
                return
                
            self.redis_client = redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            
            # Test connection
            await self.redis_client.ping()
            logger.info("Cache manager initialized successfully")
            
        except Exception as e:
            logger.warning(f"Failed to initialize cache manager: {e}. Running without cache.")
            self.redis_client = None
    
    async def close(self):
        """Close Redis connection"""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("Cache manager closed")
    
    async def get(self, key: str, default: Any = None) -> Any:
        """
        Get value from cache
        
        Args:
            key: Cache key
            default: Default value if key not found
            
        Returns:
            Cached value or default
        """
        try:
            if not self.redis_client:
                return default
            
            value = await self.redis_client.get(key)
            
            if value is None:
                return default
            
            # Try to deserialize JSON first, then pickle
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                try:
                    return pickle.loads(value.encode('latin1'))
                except (pickle.PickleError, UnicodeDecodeError):
                    return value  # Return as string if not serialized
                    
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return default
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        ttl: Optional[int] = None,
        cache_type: Optional[str] = None
    ) -> bool:
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds
            cache_type: Type of cache (for default TTL)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.redis_client:
                return False
            
            # Determine TTL
            if ttl is None and cache_type:
                ttl = self.default_ttl.get(cache_type, 300)
            elif ttl is None:
                ttl = 300  # Default 5 minutes
            
            # Serialize value
            serialized_value = self._serialize_value(value)
            
            # Set with TTL
            await self.redis_client.setex(key, ttl, serialized_value)
            return True
            
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """
        Delete key from cache
        
        Args:
            key: Cache key to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.redis_client:
                return False
            
            result = await self.redis_client.delete(key)
            return result > 0
            
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """
        Check if key exists in cache
        
        Args:
            key: Cache key to check
            
        Returns:
            True if key exists, False otherwise
        """
        try:
            if not self.redis_client:
                return False
            
            result = await self.redis_client.exists(key)
            return result > 0
            
        except Exception as e:
            logger.error(f"Cache exists error for key {key}: {e}")
            return False
    
    async def get_ttl(self, key: str) -> int:
        """
        Get TTL for a key
        
        Args:
            key: Cache key
            
        Returns:
            TTL in seconds, -1 if key doesn't exist, -2 if no TTL
        """
        try:
            if not self.redis_client:
                return -1
            
            return await self.redis_client.ttl(key)
            
        except Exception as e:
            logger.error(f"Cache TTL error for key {key}: {e}")
            return -1
    
    async def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """
        Increment a numeric value in cache
        
        Args:
            key: Cache key
            amount: Amount to increment by
            
        Returns:
            New value or None if error
        """
        try:
            if not self.redis_client:
                return None
            
            return await self.redis_client.incrby(key, amount)
            
        except Exception as e:
            logger.error(f"Cache increment error for key {key}: {e}")
            return None
    
    async def get_or_set(
        self, 
        key: str, 
        factory_func, 
        ttl: Optional[int] = None,
        cache_type: Optional[str] = None
    ) -> Any:
        """
        Get value from cache or set it using factory function
        
        Args:
            key: Cache key
            factory_func: Function to generate value if not cached
            ttl: Time to live in seconds
            cache_type: Type of cache (for default TTL)
            
        Returns:
            Cached or generated value
        """
        try:
            # Try to get from cache first
            cached_value = await self.get(key)
            if cached_value is not None:
                return cached_value
            
            # Generate new value
            new_value = await factory_func() if callable(factory_func) else factory_func
            
            # Cache the new value
            await self.set(key, new_value, ttl, cache_type)
            
            return new_value
            
        except Exception as e:
            logger.error(f"Cache get_or_set error for key {key}: {e}")
            # Return factory result even if caching fails
            return await factory_func() if callable(factory_func) else factory_func
    
    async def clear_pattern(self, pattern: str) -> int:
        """
        Clear all keys matching a pattern
        
        Args:
            pattern: Redis pattern (e.g., "user:*")
            
        Returns:
            Number of keys deleted
        """
        try:
            if not self.redis_client:
                return 0
            
            keys = await self.redis_client.keys(pattern)
            if keys:
                return await self.redis_client.delete(*keys)
            return 0
            
        except Exception as e:
            logger.error(f"Cache clear pattern error for {pattern}: {e}")
            return 0
    
    async def get_stats(self) -> dict:
        """
        Get cache statistics
        
        Returns:
            Dictionary with cache stats
        """
        try:
            if not self.redis_client:
                return {"error": "Redis not connected"}
            
            info = await self.redis_client.info()
            
            return {
                "connected_clients": info.get("connected_clients", 0),
                "used_memory": info.get("used_memory_human", "0B"),
                "total_commands_processed": info.get("total_commands_processed", 0),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "uptime_in_seconds": info.get("uptime_in_seconds", 0)
            }
            
        except Exception as e:
            logger.error(f"Cache stats error: {e}")
            return {"error": str(e)}
    
    async def ping(self) -> bool:
        """Test Redis connection"""
        try:
            if not self.redis_client:
                return False
            
            result = await self.redis_client.ping()
            return result == "PONG"
            
        except Exception:
            return False
    
    def _serialize_value(self, value: Any) -> str:
        """Serialize value for storage"""
        try:
            # Try JSON first for simple types
            return json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError):
            # Fall back to pickle for complex types
            return pickle.dumps(value).decode('latin1')
    
    def _get_cache_key(self, prefix: str, *args) -> str:
        """Generate cache key with prefix"""
        return f"{prefix}{':'.join(str(arg) for arg in args)}"
