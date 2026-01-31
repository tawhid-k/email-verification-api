"""Rate limiting and IP reputation tracking."""
import time
from typing import Optional, Tuple
import redis.asyncio as redis
from config import config


class RateLimiter:
    """Rate limiting per domain, MX host, and IP."""
    
    def __init__(self, redis_client: Optional[redis.Redis] = None):
        """
        Initialize rate limiter.
        
        Args:
            redis_client: Redis client instance
        """
        self.redis_client = redis_client
        self.window = config.RATE_LIMIT_WINDOW
    
    async def check_domain_limit(self, domain: str) -> Tuple[bool, int]:
        """
        Check if domain is within rate limit.
        
        Returns:
            Tuple of (allowed, remaining_requests)
        """
        if not self.redis_client:
            return True, config.RATE_LIMIT_PER_DOMAIN
        
        key = f"rate_limit:domain:{domain.lower()}"
        current = await self.redis_client.incr(key)
        
        if current == 1:
            await self.redis_client.expire(key, self.window)
        
        limit = config.RATE_LIMIT_PER_DOMAIN
        allowed = current <= limit
        
        return allowed, max(0, limit - current)
    
    async def check_mx_limit(self, mx_host: str) -> Tuple[bool, int]:
        """
        Check if MX host is within rate limit.
        
        Returns:
            Tuple of (allowed, remaining_requests)
        """
        if not self.redis_client:
            return True, config.RATE_LIMIT_PER_DOMAIN
        
        key = f"rate_limit:mx:{mx_host.lower()}"
        current = await self.redis_client.incr(key)
        
        if current == 1:
            await self.redis_client.expire(key, self.window)
        
        limit = config.RATE_LIMIT_PER_DOMAIN
        allowed = current <= limit
        
        return allowed, max(0, limit - current)
    
    async def check_ip_limit(self, ip: str) -> Tuple[bool, int]:
        """
        Check if IP is within rate limit.
        
        Returns:
            Tuple of (allowed, remaining_requests)
        """
        if not self.redis_client:
            return True, config.RATE_LIMIT_PER_IP
        
        key = f"rate_limit:ip:{ip}"
        current = await self.redis_client.incr(key)
        
        if current == 1:
            await self.redis_client.expire(key, self.window)
        
        limit = config.RATE_LIMIT_PER_IP
        allowed = current <= limit
        
        return allowed, max(0, limit - current)
    
    async def mark_domain_rate_limited(self, domain: str, ttl: int = 3600):
        """Mark domain as rate limited."""
        if self.redis_client:
            key = f"rate_limited:domain:{domain.lower()}"
            await self.redis_client.setex(key, ttl, "1")
    
    async def is_domain_rate_limited(self, domain: str) -> bool:
        """Check if domain is currently rate limited."""
        if not self.redis_client:
            return False
        
        key = f"rate_limited:domain:{domain.lower()}"
        result = await self.redis_client.exists(key)
        return result > 0


# For backward compatibility with sync code
class SyncRateLimiter:
    """Synchronous rate limiter wrapper."""
    
    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        self.window = config.RATE_LIMIT_WINDOW
    
    def check_domain_limit(self, domain: str) -> Tuple[bool, int]:
        """Sync version of domain limit check."""
        if not self.redis_client:
            return True, config.RATE_LIMIT_PER_DOMAIN
        
        import redis
        key = f"rate_limit:domain:{domain.lower()}"
        current = self.redis_client.incr(key)
        
        if current == 1:
            self.redis_client.expire(key, self.window)
        
        limit = config.RATE_LIMIT_PER_DOMAIN
        allowed = current <= limit
        
        return allowed, max(0, limit - current)
