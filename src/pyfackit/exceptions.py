"""
Domain-specific exceptions for the 2FA flow.
"""

class OtpError(Exception):
    """Base class of all pyfackit OTP errors."""
    pass


class RateLimitError(OtpError):
    """User requested a new code too soon (violates minimum resend interval)."""
    pass


class InvalidCodeError(OtpError):
    """The submitted code is syntactically fine but incorrect."""
    pass


class ExpiredCodeError(OtpError):
    """The OTP is missing or past TTL (not found / expired / already consumed)."""
    pass


class LockedError(OtpError):
    """The factor (user_id+channel) is temporarily locked due to too many failures."""
    pass


class SendError(OtpError):
    """Sender failed to deliver the OTP (SMTP timeout, auth error, etc.)."""
    pass
