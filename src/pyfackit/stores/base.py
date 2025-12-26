from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Optional

class Store(ABC):


    @abstractmethod
    def set(self, key: str, value: Any, ttl: int) -> None:
        ...

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        ...

    @abstractmethod
    def delete(self, key: str) -> None:
        ...

    @abstractmethod
    def incr(self, key: str) -> int:
        ...
