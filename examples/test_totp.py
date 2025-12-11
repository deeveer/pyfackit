import os
from dotenv import load_dotenv

from pyfackit import TotpService, TotpSettings
from pyfackit.stores.redis_store import RedisStore
from pyfackit.exceptions import OtpError, InvalidCodeError, LockedError


def main() -> None:
    load_dotenv()

    redis_url = os.getenv("REDIS_URL")
    if not redis_url:
        raise RuntimeError("REDIS_URL not set in .env")

    store = RedisStore(url=redis_url)
    settings = TotpSettings(
        step_seconds=30,
        digits=6,
        issuer="pyfackit-demo",
        max_attempts=5,
        lock_minutes=1,
        allowed_drift_steps=1,
    )
    totp = TotpService(store, settings)

    user_id = input("請輸入 user_id（例如 email）：").strip()
    print(f"使用者: {user_id}")

    if not totp.is_enabled(user_id):
        print("此使用者尚未啟用 TOTP，建立新的 secret...")
        secret = totp.create_secret(user_id)
        print(f"已為使用者建立 secret：{secret}")

    # 產生 provisioning URI（可貼到 QQR 工具生成 QR Code）
    uri = totp.get_provisioning_uri(user_id, account_name=user_id)
    print("\n請將以下 URI 貼到可產生 QR Code 的工具，或直接在 App 中使用：")
    print(uri)
    print("\n在 Google Authenticator / Microsoft Authenticator 中新增帳號後，請輸入目前顯示的 TOTP code。")

    try:
        code = input("請輸入 App 顯示的驗證碼：").strip()
        ok = totp.verify(user_id, code)
        print("✅ 驗證成功" if ok else "❌ 驗證失敗（理論上不會走到這裡）")
    except LockedError as e:
        print("🔒 LockedError:", e)
    except InvalidCodeError as e:
        print("❌ InvalidCodeError:", e)
    except OtpError as e:
        print("❌ OtpError:", e)


if __name__ == "__main__":
    main()
