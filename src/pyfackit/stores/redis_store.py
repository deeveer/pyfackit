from __future__ import annotations
import os
import redis
from typing import Any, Optional

from .base import Store


class RedisStore(Store):

    def __init__(self, url: Optional[str] = None, prefix: str = "pyfackit"):
        self.url = url or os.getenv("REDIS_URL")
        self.prefix = prefix
        # decode_responses=True 讓回傳自動轉成 str
        self.client = redis.Redis.from_url(self.url, decode_responses=True)

    def _k(self, key: str) -> str:
   
        return f"{self.prefix}:{key}"

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:

        key = self._k(key)
        value_str = str(value)
        if ttl is not None:
            # Redis setex 自動設定過期時間（秒）
            self.client.setex(key, ttl, value_str)
        else:
            self.client.set(key, value_str)

    def get(self, key: str) -> Optional[Any]:
        val = self.client.get(self._k(key))
        return val

    def delete(self, key: str) -> None:
        self.client.delete(self._k(key))

    def incr(self, key: str) -> int:
    
        new_val = self.client.incr(self._k(key))
        return int(new_val)
