from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Optional

class Store(ABC):
    """
    Pluggable state backend.
    由它負責保存 OTP、嘗試次數、last_sent、lock_until 等狀態，需支援 TTL。
    """

    @abstractmethod
    def set(self, key: str, value: Any, ttl: int) -> None:
        """Set key with TTL (seconds). 覆寫同名鍵。"""
        ...

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """Get key value or None if not exists/expired."""
        ...

    @abstractmethod
    def delete(self, key: str) -> None:
        """Delete key (no error if missing)."""
        ...

    @abstractmethod
    def incr(self, key: str) -> int:
        """
        Atomically increase integer value by 1 and return the new value.
        若不存在可視作 0 起算。用於追蹤錯誤次數。
        """
        ...
