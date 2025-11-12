import secrets
import string

def generate_numeric_code(length: int = 6) -> str:
    """
    產生高熵的純數字驗證碼；長度建議介於 4~10。
    使用 `secrets` 以確保密碼學上的隨機性。
    """
    if not (4 <= length <= 10):
        raise ValueError("code length should be between 4 and 10")
    digits = string.digits
    return "".join(secrets.choice(digits) for _ in range(length))
