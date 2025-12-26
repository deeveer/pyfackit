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
    return f"pyfackit:{prefix}:{user_id}:{channel}"


class OtpService:

    def __init__(self, sender: Sender, store: Store, settings: Optional[Settings] = None):
        self.sender = sender
        self.store = store
        self.st = settings or Settings()
        self._pepper = b"pyfackit-secret"


    def _hash_code(self, code: str) -> str:
        h = hashlib.blake2b(digest_size=32, key=self._pepper)
        h.update(code.encode("utf-8"))
        return h.hexdigest()

    def _verify_hash(self, stored_hash: str, input_code: str) -> bool:
        test_hash = self._hash_code(input_code)
        return hmac.compare_digest(stored_hash, test_hash)

    # Public API

    def issue(self, user_id: str, channel: str, destination: str, template_ctx: Optional[Dict] = None) -> str:

        now = time.time()
        lock_key = _key("lock", user_id, channel)
        last_key = _key("last", user_id, channel)
        code_key = _key("code", user_id, channel)
        attempts_key = _key("attempts", user_id, channel)

        # Locked
        locked_until = self.store.get(lock_key)
        if locked_until and float(locked_until) > now:
            raise LockedError("This factor is temporarily locked due to too many failures.")
        
        # too fast
        last_sent = self.store.get(last_key)
        if last_sent and now - float(last_sent) < self.st.min_resend_interval:
            raise RateLimitError("Too frequent requests. Please wait before requesting again.")


        code = generate_numeric_code(self.st.code_length)
        code_hash = self._hash_code(code)

        self.store.set(code_key, code_hash, ttl=self.st.ttl_seconds)
        self.store.set(attempts_key, 0, ttl=self.st.ttl_seconds)
        self.store.set(last_key, now, ttl=self.st.ttl_seconds)

        try:
            self.sender.send_code(destination, code, template_ctx=template_ctx)
        except SendError:
            self.store.delete(code_key)
            self.store.delete(attempts_key)
            raise

        return code_key  # request_id，可擴充成 trace_id / token_id

    def verify(self, user_id: str, channel: str, code: str) -> bool:
        now = time.time()
        code_key = _key("code", user_id, channel)
        attempts_key = _key("attempts", user_id, channel)
        lock_key = _key("lock", user_id, channel)

        stored_hash = self.store.get(code_key)
        if not stored_hash:
            raise ExpiredCodeError("Code not found or expired.")

        if not self._verify_hash(stored_hash, code):
            attempts = self.store.incr(attempts_key)
            if attempts >= self.st.max_attempts:
                lock_until = now + (self.st.lock_minutes * 60)
                self.store.set(lock_key, lock_until, ttl=self.st.lock_minutes * 60)
                self.store.delete(code_key)
            raise InvalidCodeError("Invalid verification code.")
        self.store.delete(code_key)
        self.store.delete(attempts_key)
        return True
