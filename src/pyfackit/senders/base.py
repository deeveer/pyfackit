from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict, Optional

class Sender(ABC):
    """
    Pluggable transport interface.
    只關心「把 code 傳到 destination」，不關心產碼或狀態。
    """

    @abstractmethod
    def send_code(self, to: str, code: str, template_ctx: Optional[Dict] = None) -> None:
        """
        寄送驗證碼到目的地（Email/SMS/Push/Webhook…）。

        :param to: 目的地（如 email address）
        :param code: 驗證碼（由核心生成）
        :param template_ctx: 額外模板變數（如品牌名稱、到期時間字串等）
        :raises SendError: 傳送失敗應拋出（例如 SMTP 認證失敗/逾時）
        """
        ...
