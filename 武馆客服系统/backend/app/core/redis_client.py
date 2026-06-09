import redis
import redis.asyncio as aioredis

REDIS_URL = "redis://localhost:6379/0"

_pool = None


async def get_redis():
    global _pool
    if _pool is None:
        _pool = aioredis.ConnectionPool.from_url(REDIS_URL, max_connections=20)
    return aioredis.Redis(connection_pool=_pool)


def get_sync_redis():
    return redis.Redis.from_url(REDIS_URL, decode_responses=True)
