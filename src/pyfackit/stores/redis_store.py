from __future__ import annotations
import os
import redis
from typing import Any, Optional

from .base import Store

class RedisStore(Store):
    """
    Redis-based Store implementation.
    - 自動支援 TTL (setex)
    - INCR 為原子操作（內建 Redis）
    - 適合多使用者/多進程環境
    """

    def __init__(self, url: Optional[str] = None, prefix: str = "pyfackit"):
        self.url = url or os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.prefix = prefix
        # decode_responses=True 讓回傳自動轉成 str
        self.client = redis.Redis.from_url(self.url, decode_responses=True)

    def _k(self, key: str) -> str:
        """統一加上前綴，避免 key 衝突。"""
        return f"{self.prefix}:{key}"

    def set(self, key: str, value: Any, ttl: int) -> None:
        key = self._k(key)
        # Redis setex 自動設定過期時間（秒）
        self.client.setex(key, ttl, str(value))

    def get(self, key: str) -> Optional[Any]:
        val = self.client.get(self._k(key))
        return val

    def delete(self, key: str) -> None:
        self.client.delete(self._k(key))

    def incr(self, key: str) -> int:
        """
        Redis 的 INCR 天生原子操作；
        若 key 不存在會初始化為 0 再加 1。
        """
        new_val = self.client.incr(self._k(key))
        return int(new_val)
