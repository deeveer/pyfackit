import time
from dataclasses import dataclass
from typing import Optional, Protocol

import pyotp

from .exceptions import OtpError, InvalidCodeError, LockedError

class BaseStore(Protocol):
    def get(self, key: str) -> Optional[str]:
        ...

    def set(self, key: str, value: str, ttl: Optional[int] = None) -> None:
        ...

    def incr(self, key: str) -> int:
        ...

    def delete(self, key: str) -> None:
        ...

@dataclass
class TotpSettings:

    step_seconds: int = 30
    digits: int = 6
    issuer: str = "pyfackit"
    max_attempts: int = 5
    lock_minutes: int = 1
    allowed_drift_steps: int = 1
    key_prefix: str = "pyfackit"


class TotpService:

    def __init__(self, store: BaseStore, settings: Optional[TotpSettings] = None):
        self.store = store
        self.settings = settings or TotpSettings()

  

    def _secret_key(self, user_id: str) -> str:
        return f"{self.settings.key_prefix}:totp:secret:{user_id}"

    def _attempts_key(self, user_id: str) -> str:
        return f"{self.settings.key_prefix}:totp:attempts:{user_id}"

    def _lock_key(self, user_id: str) -> str:
        return f"{self.settings.key_prefix}:totp:lock:{user_id}"

 

    def is_enabled(self, user_id: str) -> bool:
        return self.store.get(self._secret_key(user_id)) is not None

    def create_secret(self, user_id: str, overwrite: bool = False) -> str:
 
        key = self._secret_key(user_id)
        existing = self.store.get(key)
        if existing and not overwrite:
            return existing

        secret = pyotp.random_base32()
        self.store.set(key, secret)
        self.store.delete(self._attempts_key(user_id))
        self.store.delete(self._lock_key(user_id))
        return secret

    def get_provisioning_uri(
        self,
        user_id: str,
        account_name: str,
        issuer: Optional[str] = None,
    ) -> str:
        secret = self.store.get(self._secret_key(user_id))
        if not secret:
            raise OtpError("TOTP has not been initialized for this user.")

        totp = pyotp.TOTP(
            s=secret,
            digits=self.settings.digits,
            interval=self.settings.step_seconds,
        )
        issuer_name = issuer or self.settings.issuer
        return totp.provisioning_uri(name=account_name, issuer_name=issuer_name)

    def disable(self, user_id: str) -> None:
        self.store.delete(self._secret_key(user_id))
        self.store.delete(self._attempts_key(user_id))
        self.store.delete(self._lock_key(user_id))

    def verify(self, user_id: str, code: str) -> bool:
        
        now = time.time()

        lock_key = self._lock_key(user_id)
        locked_until_raw = self.store.get(lock_key)
        if locked_until_raw is not None:
            try:
                locked_until = float(locked_until_raw)
            except ValueError:
                locked_until = 0.0
            if locked_until > now:
                raise LockedError("Too many failed attempts. Please try again later.")

        secret = self.store.get(self._secret_key(user_id))
        if not secret:
            raise OtpError("TOTP is not enabled or the secret does not exist.")

        totp = pyotp.TOTP(
            s=secret,
            digits=self.settings.digits,
            interval=self.settings.step_seconds,
        )

        code = code.strip()
        if not code:
            raise InvalidCodeError("The verification code must not be empty.")

        is_valid = totp.verify(
            code,
            valid_window=self.settings.allowed_drift_steps,
        )

        if is_valid:
            self.store.delete(self._attempts_key(user_id))
            self.store.delete(self._lock_key(user_id))
            return True

        attempts_key = self._attempts_key(user_id)
        attempts = self.store.incr(attempts_key)

        if self.settings.lock_minutes > 0:
            ttl_seconds = self.settings.lock_minutes * 60
            self.store.set(attempts_key, str(attempts), ttl=ttl_seconds)

        if attempts >= self.settings.max_attempts and self.settings.lock_minutes > 0:
            locked_until = now + self.settings.lock_minutes * 60
            self.store.set(lock_key, str(locked_until), ttl=self.settings.lock_minutes * 60)
            raise LockedError("Too many failed attempts. Please try again later.")

        raise InvalidCodeError("Invalid verification code.")
