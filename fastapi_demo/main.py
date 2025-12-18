from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from dotenv import load_dotenv
import os

from pyfackit import OtpService, EmailSmtpSender, Settings
from pyfackit.stores.redis_store import RedisStore
from pyfackit.exceptions import (
    OtpError,
    RateLimitError,
    ExpiredCodeError,
    LockedError,
    InvalidCodeError,
)

from pyfackit import TotpService, TotpSettings
import base64
import qrcode
from io import BytesIO


# ─────────────────────────────
# 環境與服務初始化
# ─────────────────────────────

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL")
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")

if not REDIS_URL:
    raise RuntimeError("REDIS_URL not set in .env")
if not SMTP_USER or not SMTP_PASS:
    raise RuntimeError("SMTP_USER / SMTP_PASS not set in .env")

sender = EmailSmtpSender(
    host="smtp.gmail.com",
    port=587,
    username=SMTP_USER,
    password=SMTP_PASS,
    use_tls=True,
)

store = RedisStore(url=REDIS_URL)

settings = Settings(
    code_length=6,
    ttl_seconds=300,         # 5 分鐘有效
    max_attempts=5,
    min_resend_interval=10, # 3 秒內不能重發
    lock_minutes=1,
)

otp_service = OtpService(sender, store, settings)

totp_settings = TotpSettings(
    issuer="pyfackit-demo",
    step_seconds=30,
    digits=6,
    max_attempts=5,
    lock_minutes=1,
    allowed_drift_steps=0,
)
totp_service = TotpService(store, totp_settings)



app = FastAPI()
templates = Jinja2Templates(
    directory=os.path.join(os.path.dirname(__file__), "templates")
)


@app.post("/api/totp/setup")
async def totp_setup(payload: dict):
    user_id = payload.get("user_id")
    if not user_id:
        return {"success": False, "message": "缺少 user_id"}

    secret = totp_service.create_secret(user_id, overwrite=False)

    uri = totp_service.get_provisioning_uri(user_id, account_name=user_id)

    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buffer = BytesIO()
    img.save(buffer, format="PNG")
    qr_b64 = base64.b64encode(buffer.getvalue()).decode()

    return {
        "success": True,
        "secret": secret,
        "otpauth_uri": uri,
        "qr_base64": qr_b64,
    }

# ─────────────────────────────
# 單一 HTML 頁面
# ─────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """單一頁面：發送 + 驗證 都在這裡完成"""
    return templates.TemplateResponse("index.html", {"request": request})

# ─────────────────────────────
# API：送驗證碼
# ─────────────────────────────

@app.post("/api/send")
async def api_send(email: str = Form(...)):
    user_id = email.strip()
    channel = "email"

    try:
        otp_service.issue(user_id=user_id, channel=channel, destination=email)
        return {"ok": True, "message": "驗證碼已寄出，請檢查信箱。"}
    except RateLimitError as e:
        return JSONResponse(
            status_code=429,
            content={
                "ok": False,
                "error": "發送太頻繁，請稍後再試。",
                "detail": str(e),
            },
        )
    except LockedError as e:
        return JSONResponse(
            status_code=423,
            content={
                "ok": False,
                "error": "此帳號已暫時鎖定，請稍後再試。",
                "detail": str(e),
            },
        )
    except OtpError as e:
        return JSONResponse(
            status_code=400,
            content={"ok": False, "error": "發送失敗", "detail": str(e)},
        )

# ─────────────────────────────
# API：驗證驗證碼
# ─────────────────────────────

@app.post("/api/verify")
async def api_verify(email: str = Form(...), code: str = Form(...)):
    user_id = email.strip()
    channel = "email"
    code = code.strip()

    try:
        ok = otp_service.verify(user_id=user_id, channel=channel, code=code)
        return {"ok": ok, "message": "驗證成功" if ok else "驗證失敗"}
    except ExpiredCodeError as e:
        return JSONResponse(
            status_code=400,
            content={
                "ok": False,
                "error": "驗證碼已過期或不存在，請重新取得。",
                "detail": str(e),
            },
        )
    except InvalidCodeError as e:
        return JSONResponse(
            status_code=400,
            content={"ok": False, "error": "驗證碼錯誤。", "detail": str(e)},
        )
    except LockedError as e:
        return JSONResponse(
            status_code=423,
            content={
                "ok": False,
                "error": "此帳號已暫時鎖定，請稍後再試。",
                "detail": str(e),
            },
        )
    except OtpError as e:
        return JSONResponse(
            status_code=400,
            content={"ok": False, "error": "驗證失敗。", "detail": str(e)},
        )

@app.post("/api/totp/verify")
async def totp_verify(payload: dict):
    user_id = payload.get("user_id")
    code = payload.get("code")

    if not user_id or not code:
        return {"success": False, "message": "缺少必要欄位"}

    try:
        ok = totp_service.verify(user_id, code)
        return {"success": True}
    except LockedError:
        return {"success": False, "message": "已超出錯誤次數，請稍後再試"}
    except InvalidCodeError:
        return {"success": False, "message": "驗證碼錯誤"}
    except Exception as e:
        return {"success": False, "message": str(e)}


# 開發啟動：
# uvicorn fastapi_demo.main:app --reload --port 8000
