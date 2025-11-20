from pyfackit import OtpService, EmailSmtpSender, Settings
from pyfackit.stores.redis_store import RedisStore
from pyfackit.exceptions import (
    OtpError,
    RateLimitError,
    ExpiredCodeError,
    LockedError,
    InvalidCodeError,
)

from dotenv import load_dotenv
import os
import time


def build_service() -> OtpService:
    load_dotenv()

    redis_url = os.getenv("REDIS_URL")
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")

    if not redis_url:
        raise RuntimeError("REDIS_URL not set in .env")
    if not smtp_user or not smtp_pass:
        raise RuntimeError("SMTP_USER / SMTP_PASS not set in .env")

    sender = EmailSmtpSender(
        host="smtp.gmail.com",
        port=587,
        username=smtp_user,
        password=smtp_pass,
        use_tls=True,
    )

    # 測試用參數：TTL 縮短，方便等過期
    settings = Settings(
        code_length=6,
        ttl_seconds=20,        # 20 秒就過期，測試方便
        max_attempts=3,        # 錯 3 次就鎖
        min_resend_interval=10,  # 10 秒內不能重發
        lock_minutes=1,        # 被鎖 1 分鐘
    )

    store = RedisStore(url=redis_url)
    svc = OtpService(sender, store, settings)
    return svc


def test_normal_flow(svc: OtpService) -> None:
    print("=== 測試：正常流程 ===")
    user = "normal_user"
    email = input("請輸入測試 Email：").strip()

    try:
        svc.issue(user, "email", email)
        print("已寄出驗證碼，請查收信箱。")
        code = input("輸入收到的驗證碼：").strip()
        ok = svc.verify(user, "email", code)
        print("✅ 驗證成功" if ok else "❌ 驗證失敗（理論上不會走到這裡）")
    except OtpError as e:
        print("❌ 發生錯誤：", type(e).__name__, str(e))


def test_expired_flow(svc: OtpService) -> None:
    print("=== 測試：OTP 過期 (ExpiredCodeError) ===")
    user = "expired_user"
    email = input("請輸入測試 Email：").strip()

    try:
        svc.issue(user, "email", email)
        print("已寄出驗證碼，TTL 大約 20 秒，請 **故意等 25 秒以上** 再輸入。")
        for i in range(25, 0, -5):
            print(f"等待中... {i} 秒後再驗證")
            time.sleep(5)
        code = input("現在輸入你剛收到的驗證碼（已過期）：").strip()
        svc.verify(user, "email", code)
        print("⚠️ 理論上不應該成功，如果成功代表 TTL 有問題")
    except ExpiredCodeError as e:
        print("✅ 預期結果：ExpiredCodeError =", str(e))
    except OtpError as e:
        print("❌ 其他 OTP 錯誤：", type(e).__name__, str(e))


def test_rate_limit(svc: OtpService) -> None:
    print("=== 測試：節流 (RateLimitError) ===")
    user = "ratelimit_user"
    email = input("請輸入測試 Email：").strip()

    try:
        print("第一次發碼...")
        svc.issue(user, "email", email)
        print("第一次發碼成功。現在立刻再次呼叫 issue()，預期會拋 RateLimitError。")

        # 不等待，直接第二次發碼
        svc.issue(user, "email", email)
        print("⚠️ 理論上不應成功，如果成功代表節流有問題")
    except RateLimitError as e:
        print("✅ 預期結果：RateLimitError =", str(e))
    except OtpError as e:
        print("❌ 其他 OTP 錯誤：", type(e).__name__, str(e))


def test_lock_flow(svc: OtpService) -> None:
    print("=== 測試：錯誤次數鎖定 (LockedError) ===")
    user = "lock_user"
    email = input("請輸入測試 Email：").strip()

    try:
        svc.issue(user, "email", email)
        print("已寄出驗證碼。接下來我們會 **故意輸入錯誤驗證碼** 多次。")
        wrong_code = "000000"

        for i in range(1, 5):  # max_attempts = 3，第四次應該會鎖定
            print(f"第 {i} 次輸入錯誤碼 {wrong_code} ...")
            try:
                svc.verify(user, "email", wrong_code)
                print("⚠️ 理論上不應成功")
            except InvalidCodeError as e:
                print("  ↳ InvalidCodeError (錯誤碼)：", str(e))
            except LockedError as e:
                print("  ↳ ✅ 預期結果：LockedError =", str(e))
                break
    except OtpError as e:
        print("❌ 發生錯誤：", type(e).__name__, str(e))


def main() -> None:
    svc = build_service()

    while True:
        print("\n=== pyfackit Redis 測試選單 ===")
        print("1) 正常流程（發碼 + 驗證成功）")
        print("2) 測試 OTP 過期 (ExpiredCodeError)")
        print("3) 測試節流 (RateLimitError)")
        print("4) 測試錯誤次數鎖定 (LockedError)")
        print("0) 離開")
        choice = input("請選擇測試項目：").strip()

        if choice == "1":
            test_normal_flow(svc)
        elif choice == "2":
            test_expired_flow(svc)
        elif choice == "3":
            test_rate_limit(svc)
        elif choice == "4":
            test_lock_flow(svc)
        elif choice == "0":
            print("Bye ~")
            break
        else:
            print("無效選項，請重新輸入。")


if __name__ == "__main__":
    main()
