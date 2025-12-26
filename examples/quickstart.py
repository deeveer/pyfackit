from pyfackit import OtpService, EmailSmtpSender, Settings
from pyfackit.stores.redis_store import RedisStore
from pyfackit.exceptions import OtpError

from dotenv import load_dotenv
import os

load_dotenv() 

redis_url = os.getenv("REDIS_URL")
smtp_user = os.getenv("SMTP_USER")
smtp_pass = os.getenv("SMTP_PASS")


if __name__ == "__main__":
    sender = EmailSmtpSender(
        host="smtp.gmail.com", port=587,
        username=smtp_user, password=smtp_pass,
        use_tls=True
    )
    store = RedisStore(url=redis_url)
    svc = OtpService(sender, store, Settings())

    user = "test_user"
    email = "testuser@gmail.com"

    try:
        svc.issue(user, "email", email)
        code = input("輸入收到的驗證碼：")
        ok = svc.verify(user, "email", code)
        print("✅ 驗證成功" if ok else "❌ 驗證失敗")
    except OtpError as e:
        print("Error:", e)
