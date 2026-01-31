"""Caching layer for DNS and domain intelligence."""
import json
from typing import Optional, Any
import redis.asyncio as redis
from config import config


class Cache:
    """Redis-based caching for verification results."""
    
    def __init__(self, redis_client: Optional[redis.Redis] = None):
        """
        Initialize cache.
        
        Args:
            redis_client: Redis client instance
        """
        self.redis_client = redis_client
    
    async def get_dns_health(self, domain: str) -> Optional[dict]:
        """Get cached DNS health data."""
        if not self.redis_client:
            return None
        
        key = f"dns_health:{domain.lower()}"
        data = await self.redis_client.get(key)
        
        if data:
            return json.loads(data)
        return None
    
    async def set_dns_health(self, domain: str, data: dict, ttl: int = None):
        """Cache DNS health data."""
        if not self.redis_client:
            return
        
        key = f"dns_health:{domain.lower()}"
        ttl = ttl or config.CACHE_TTL_DNS
        await self.redis_client.setex(key, ttl, json.dumps(data))
    
    async def get_catch_all_status(self, domain: str) -> Optional[bool]:
        """Get cached catch-all status."""
        if not self.redis_client:
            return None
        
        key = f"catchall:{domain.lower()}"
        data = await self.redis_client.get(key)
        
        if data:
            return data.decode('utf-8') == "true"
        return None
    
    async def set_catch_all_status(self, domain: str, status: bool, ttl: int = None):
        """Cache catch-all status."""
        if not self.redis_client:
            return
        
        key = f"catchall:{domain.lower()}"
        ttl = ttl or config.CACHE_TTL_CATCHALL
        await self.redis_client.setex(key, ttl, "true" if status else "false")
    
    async def get_mx_records(self, domain: str) -> Optional[list]:
        """Get cached MX records."""
        if not self.redis_client:
            return None
        
        key = f"mx:{domain.lower()}"
        data = await self.redis_client.get(key)
        
        if data:
            return json.loads(data)
        return None
    
    async def set_mx_records(self, domain: str, records: list, ttl: int = None):
        """Cache MX records."""
        if not self.redis_client:
            return
        
        key = f"mx:{domain.lower()}"
        ttl = ttl or config.CACHE_TTL_MX
        await self.redis_client.setex(key, ttl, json.dumps(records))


# Sync version for backward compatibility
class SyncCache:
    """Synchronous cache wrapper."""
    
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
    
    def get_dns_health(self, domain: str) -> Optional[dict]:
        """Get cached DNS health data (sync)."""
        if not self.redis_client:
            return None
        
        key = f"dns_health:{domain.lower()}"
        data = self.redis_client.get(key)
        
        if data:
            return json.loads(data)
        return None
    
    def set_dns_health(self, domain: str, data: dict, ttl: int = None):
        """Cache DNS health data (sync)."""
        if not self.redis_client:
            return
        
        key = f"dns_health:{domain.lower()}"
        ttl = ttl or config.CACHE_TTL_DNS
        self.redis_client.setex(key, ttl, json.dumps(data))
    
    def get_catch_all_status(self, domain: str) -> Optional[bool]:
        """Get cached catch-all status (sync)."""
        if not self.redis_client:
            return None
        
        key = f"catchall:{domain.lower()}"
        data = self.redis_client.get(key)
        
        if data:
            return data.decode('utf-8') == "true"
        return None
    
    def set_catch_all_status(self, domain: str, status: bool, ttl: int = None):
        """Cache catch-all status (sync)."""
        if not self.redis_client:
            return
        
        key = f"catchall:{domain.lower()}"
        ttl = ttl or config.CACHE_TTL_CATCHALL
        self.redis_client.setex(key, ttl, "true" if status else "false")
