from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict, Optional

class Sender(ABC):

    @abstractmethod
    def send_code(self, to: str, code: str, template_ctx: Optional[Dict] = None) -> None:
        ...
