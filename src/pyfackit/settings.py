from dataclasses import dataclass

@dataclass(slots=True)
class Settings:
    """
    Security-oriented defaults. 可以依場景微調；建議保持保守值。
    """
    code_length: int = 6           # 6–8 數字通常足夠；增加過長反而影響可用性
    ttl_seconds: int = 300        # 5 分鐘有效
    max_attempts: int = 5          # 連續錯誤上限
    min_resend_interval: int = 60  # 發碼節流（秒）
    lock_minutes: int = 10         # 觸發鎖定的分鐘數
    subject_prefix: str = "[pyfackit] "  # Email 主旨前綴（給 Sender 用）
