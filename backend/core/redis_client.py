"""Redis client initialization"""
import redis.asyncio as redis
from backend.core.config import settings

_redis = None

async def init_redis():
    global _redis
    try:
        _redis = redis.from_url(settings.REDIS_URL)
        await _redis.ping()
    except Exception:
        _redis = None

def get_redis():
    return _redis
