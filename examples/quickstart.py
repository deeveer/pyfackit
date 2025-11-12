from pyfackit import OtpService, EmailSmtpSender, MemoryStore, Settings
from pyfackit.exceptions import OtpError

if __name__ == "__main__":
    sender = EmailSmtpSender(
        host="smtp.gmail.com", port=587,
        username="pyfackit@gmail.com", password="none",
        use_tls=True
    )
    store = MemoryStore()
    svc = OtpService(sender, store, Settings())

    user = "test_user"
    email = "test@gmail.com"

    try:
        svc.issue(user, "email", email)
        code = input("輸入收到的驗證碼：")
        ok = svc.verify(user, "email", code)
        print("✅ 驗證成功" if ok else "❌ 驗證失敗")
    except OtpError as e:
        print("Error:", e)
