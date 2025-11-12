from __future__ import annotations
import smtplib
from email.message import EmailMessage
from typing import Optional, Dict

from .base import Sender
from ..exceptions import SendError

class EmailSmtpSender(Sender):
    """
    Minimal SMTP sender with TLS/STARTTLS.
    - host/port：SMTP 伺服器資訊
    - username/password：建議使用「應用程式密碼」
    - use_tls=True：先連明文再 STARTTLS；若 False 則使用 SSL 直連
    - from_addr：寄件位址（預設 username）
    - subject_prefix：主旨前綴（例如品牌/服務名）
    """

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        use_tls: bool = True,
        from_addr: Optional[str] = None,
        subject_prefix: str = "[pyfackit] ",
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.use_tls = use_tls
        self.from_addr = from_addr or username
        self.subject_prefix = subject_prefix

    def send_code(self, to: str, code: str, template_ctx: Optional[Dict] = None) -> None:
        msg = EmailMessage()
        msg["From"] = self.from_addr
        msg["To"] = to
        msg["Subject"] = f"{self.subject_prefix}Your verification code"

        # 可客製的內文（避免暴露敏感資訊；不含任何登入連結）
        extra = ""
        if template_ctx and template_ctx.get("body_extra"):
            extra = f"\n\n{template_ctx['body_extra']}"
        msg.set_content(f"Your verification code is: {code}\nThis code will expire soon.{extra}")

        try:
            if self.use_tls:
                with smtplib.SMTP(self.host, self.port, timeout=15) as smtp:
                    smtp.starttls()
                    smtp.login(self.username, self.password)
                    smtp.send_message(msg)
            else:
                with smtplib.SMTP_SSL(self.host, self.port, timeout=15) as smtp:
                    smtp.login(self.username, self.password)
                    smtp.send_message(msg)
        except Exception as e:
            raise SendError(str(e)) from e
