from __future__ import annotations
import time
import hmac
import hashlib
from typing import Optional, Dict

from .exceptions import (
    RateLimitError,
    InvalidCodeError,
    ExpiredCodeError,
    LockedError,
    SendError,
)
from .senders.base import Sender
from .stores.base import Store
from .settings import Settings
from .otp import generate_numeric_code


def _key(prefix: str, user_id: str, channel: str) -> str:
    """統一 key 命名規則（方便各 Store 後端維護 TTL/前綴清理）"""
    return f"pyfackit:{prefix}:{user_id}:{channel}"


class OtpService:
    """
    OTP 核心服務：發碼（issue）與驗證（verify）。

    可替換 Sender/Store 實作；採安全默值：
    - TTL 5 分鐘
    - 最短重發間隔 60 秒
    - 最多錯誤 5 次即鎖定 10 分鐘
    """

    def __init__(self, sender: Sender, store: Store, settings: Optional[Settings] = None):
        self.sender = sender
        self.store = store
        self.st = settings or Settings()
        # 可額外加入 "pepper"（固定祕鑰）強化雜湊抵抗
        self._pepper = b"pyfackit-secret"

    # ----------------------------- #
    # Internal helpers
    # ----------------------------- #

    def _hash_code(self, code: str) -> str:
        """單向雜湊代碼，避免儲存明碼。"""
        h = hashlib.blake2b(digest_size=32, key=self._pepper)
        h.update(code.encode("utf-8"))
        return h.hexdigest()

    def _verify_hash(self, stored_hash: str, input_code: str) -> bool:
        """安全常數時間比較。"""
        test_hash = self._hash_code(input_code)
        return hmac.compare_digest(stored_hash, test_hash)

    # ----------------------------- #
    # Public API
    # ----------------------------- #

    def issue(self, user_id: str, channel: str, destination: str, template_ctx: Optional[Dict] = None) -> str:
        """
        發送 OTP：
        1. 節流與鎖定檢查
        2. 產生代碼並儲存雜湊
        3. 呼叫 Sender 寄送（失敗則回滾）
        """
        now = time.time()
        lock_key = _key("lock", user_id, channel)
        last_key = _key("last", user_id, channel)
        code_key = _key("code", user_id, channel)
        attempts_key = _key("attempts", user_id, channel)

        # --- 鎖定檢查 ---
        locked_until = self.store.get(lock_key)
        if locked_until and float(locked_until) > now:
            raise LockedError("This factor is temporarily locked due to too many failures.")

        # --- 節流檢查 ---
        last_sent = self.store.get(last_key)
        if last_sent and now - float(last_sent) < self.st.min_resend_interval:
            raise RateLimitError("Too frequent requests. Please wait before requesting again.")

        # --- 產生代碼 ---
        code = generate_numeric_code(self.st.code_length)
        code_hash = self._hash_code(code)

        # --- 儲存雜湊與狀態 ---
        self.store.set(code_key, code_hash, ttl=self.st.ttl_seconds)
        self.store.set(attempts_key, 0, ttl=self.st.ttl_seconds)
        self.store.set(last_key, now, ttl=self.st.ttl_seconds)

        # --- 寄送 ---
        try:
            self.sender.send_code(destination, code, template_ctx=template_ctx)
        except SendError:
            # 回滾（清理剛設定的 code/attempts）
            self.store.delete(code_key)
            self.store.delete(attempts_key)
            raise

        return code_key  # request_id，可擴充成 trace_id / token_id

    def verify(self, user_id: str, channel: str, code: str) -> bool:
        """
        驗證 OTP：
        1. 取出雜湊並常數時間比對
        2. 錯誤次數遞增，超限則鎖定
        3. 成功則刪除代碼（一次性）
        """
        now = time.time()
        code_key = _key("code", user_id, channel)
        attempts_key = _key("attempts", user_id, channel)
        lock_key = _key("lock", user_id, channel)

        stored_hash = self.store.get(code_key)
        if not stored_hash:
            raise ExpiredCodeError("Code not found or expired.")

        if not self._verify_hash(stored_hash, code):
            # 錯誤處理與遞增
            attempts = self.store.incr(attempts_key)
            if attempts >= self.st.max_attempts:
                lock_until = now + (self.st.lock_minutes * 60)
                self.store.set(lock_key, lock_until, ttl=self.st.lock_minutes * 60)
                self.store.delete(code_key)
            raise InvalidCodeError("Invalid verification code.")
        # 驗證成功 → 刪除代碼與嘗試次數
        self.store.delete(code_key)
        self.store.delete(attempts_key)
        return True
