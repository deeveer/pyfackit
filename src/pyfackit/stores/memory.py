from __future__ import annotations
import time
import threading
from typing import Any, Optional

from .base import Store

class MemoryStore(Store):
    """
    In-memory store with TTL and atomic incr.
    適合開發/測試；部署請替換為 Redis/DB 實作。
    """

    def __init__(self) -> None:
        self._data: dict[str, tuple[Any, Optional[float]]] = {}
        self._lock = threading.Lock()

    def _purge_if_expired_unlocked(self, key: str) -> None:
        item = self._data.get(key)
        if not item:
            return
        _, expire_at = item
        if expire_at is not None and expire_at < time.time():
            # expired; clean up
            self._data.pop(key, None)

    def set(self, key: str, value: Any, ttl: int) -> None:
        expire_at = time.time() + ttl if ttl else None
        with self._lock:
            self._data[key] = (value, expire_at)

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            self._purge_if_expired_unlocked(key)
            item = self._data.get(key)
            if not item:
                return None
            value, _ = item
            return value

    def delete(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)

    def incr(self, key: str) -> int:
        with self._lock:
            self._purge_if_expired_unlocked(key)
            if key not in self._data:
                # default value 0 without expiry
                self._data[key] = (0, None)
            value, expire_at = self._data[key]
            try:
                new_val = int(value) + 1
            except Exception:
                # If non-int present, reset to 1 to keep semantics simple
                new_val = 1
            self._data[key] = (new_val, expire_at)
            return new_val
