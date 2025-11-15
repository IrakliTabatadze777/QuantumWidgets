from fastapi import HTTPException, status
from redis import asyncio as redis_async

from .settings import settings


redis_client = redis_async.Redis.from_url(settings.REDIS_URL, decode_responses=True)


class RateLimiter:
    REGULAR_LIMIT = 5
    REGULAR_WINDOW = 60

    PRIORITY_LIMIT = 2
    PRIORITY_WINDOW = 3600

    def __init__(self, client: redis_async.Redis):
        self.client = client

    async def _increment_with_window(self, key: str, window_seconds: int) -> int:
        pipe = self.client.pipeline()
        pipe.incr(key, amount=1)
        pipe.expire(key, window_seconds, nx=True)
        count, _ = await pipe.execute()
        return int(count)

    async def enforce(self, user_id: str, is_priority: bool) -> None:
        if is_priority:
            count = await self._increment_with_window(
                f'priority:{user_id}',
                self.PRIORITY_WINDOW,
            )
            if count > self.PRIORITY_LIMIT:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail='Hourly priority request limit exceeded',
                )
            return

        count = await self._increment_with_window(
            f'regular:{user_id}',
            self.REGULAR_WINDOW,
        )
        if count > self.REGULAR_LIMIT:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail='Per-minute request limit exceeded',
            )


rate_limiter = RateLimiter(redis_client)

