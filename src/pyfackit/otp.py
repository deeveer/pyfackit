import secrets
import string

def generate_numeric_code(length: int = 6) -> str:
    if not (4 <= length <= 10):
        raise ValueError("code length should be between 4 and 10")
    digits = string.digits
    return "".join(secrets.choice(digits) for _ in range(length))
