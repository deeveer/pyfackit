from dataclasses import dataclass

@dataclass(slots=True)
class Settings:
    """
    Security-oriented defaults. 可以依場景微調；建議保持保守值。
    """
    code_length: int = 6           
    ttl_seconds: int = 300        
    max_attempts: int = 5         
    min_resend_interval: int = 30  
    lock_minutes: int = 10         
    subject_prefix: str = "[pyfackit] "  
