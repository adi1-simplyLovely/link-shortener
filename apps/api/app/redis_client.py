import redis.asyncio as redis
import logging
from config import settings

logger = logging.getLogger(__name__)

class RedisClient:
    def __init__(self):
        self.redis = None
        self.enabled = True

    async def connect(self):
        """Initialize Redis connection."""
        try:
            self.redis = redis.from_url(
                settings.redis_url, 
                decode_responses=True,
                socket_timeout=1.0,           # Don't wait more than 1s for any operation
                socket_connect_timeout=1.0,   # Don't wait more than 1s to connect
                retry_on_timeout=False,       # Don't retry on timeout
                max_connections=10            # Keep pool small for this demo
            )
            await self.redis.ping()
            logger.info(f"Successfully connected to Redis at {settings.redis_url}")
            self.enabled = True
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}. Caching will be disabled.")
            self.enabled = False

    async def get_url(self, code: str) -> str | None:
        """Fetch URL from cache. Returns None on miss or Redis failure."""
        if not self.enabled or not self.redis:
            return None
        try:
            return await self.redis.get(f"url:{code}")
        except Exception as e:
            logger.error(f"Redis GET failed for code {code}: {e}")
            return None

    async def set_url(self, code: str, url: str, expire: int = 3600):
        """Cache URL for a given code. Fails gracefully on Redis error."""
        if not self.enabled or not self.redis:
            return
        try:
            await self.redis.set(f"url:{code}", url, ex=expire)
        except Exception as e:
            logger.error(f"Redis SET failed for code {code}: {e}")

    async def delete_url(self, code: str):
        """Invalidate cache for a given code."""
        if not self.enabled or not self.redis:
            return
        try:
            await self.redis.delete(f"url:{code}")
        except Exception as e:
            logger.error(f"Redis DELETE failed for code {code}: {e}")

    async def set_negative_cache(self, code: str, expire: int = 60):
        """Cache the absence of a code to prevent DB enumeration attacks."""
        if not self.enabled or not self.redis:
            return
        try:
            await self.redis.set(f"url:{code}", "__NOT_FOUND__", ex=expire)
        except Exception as e:
            logger.error(f"Redis negative cache SET failed for code {code}: {e}")

    async def is_rate_limited(self, ip: str, limit: int = 10, window: int = 60) -> bool:
        """
        Check if an IP is rate limited for redirects.
        Uses a fixed window strategy.
        If Redis is down, returns False (fails open to maintain availability).
        """
        if not self.enabled or not self.redis:
            return False
        
        key = f"rl:redirect:{ip}"
        try:
            current = await self.redis.incr(key)
            if current == 1:
                await self.redis.expire(key, window)
            return current > limit
        except Exception as e:
            logger.error(f"Redis rate limit check failed for {ip}: {e}")
            return False

    async def close(self):
        """Close Redis connection."""
        if self.redis:
            await self.redis.aclose()

redis_client = RedisClient()
