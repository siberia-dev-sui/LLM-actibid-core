from typing import AsyncGenerator
import redis.asyncio as redis
from qdrant_client import AsyncQdrantClient
from core.config import settings
from loguru import logger

# Global Redis Connection Pool for Dependency Injection
redis_pool = redis.ConnectionPool.from_url(
    settings.redis_url, 
    decode_responses=True,
    max_connections=100
)

async def get_redis_client() -> AsyncGenerator[redis.Redis, None]:
    """Dependency injection for Redis Client."""
    client = redis.Redis(connection_pool=redis_pool)
    try:
        yield client
    except Exception as e:
        logger.error(f"Redis Connection Error: {e}")
        raise
    finally:
        await client.aclose()

async def get_qdrant_client() -> AsyncGenerator[AsyncQdrantClient, None]:
    """Dependency injection for Qdrant (Vector Database)."""
    client = AsyncQdrantClient(url=settings.qdrant_url)
    try:
        yield client
    except Exception as e:
        logger.error(f"Qdrant Connection Error: {e}")
        raise
    finally:
        if hasattr(client, 'close'):
            await client.close()
