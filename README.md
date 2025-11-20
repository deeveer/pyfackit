# pyfackit — 可插拔的二階段驗證 (2FA) 函式庫

pyfackit 是一套以 Python 實作、**框架無關（framework-agnostic）** 的二階段驗證（2FA）函式庫。  
目前內建 **Email OTP（一次性驗證碼）**，並支援模組化擴充架構，可自由替換：

- 寄送通道（Sender）  
- 儲存後端（Store）  
- 安全策略（Settings）

此專案適合應用於教育專題、原型開發（prototype）、中小型系統的二階段驗證需求，  
也能作為研究 MFA（多因素驗證）安全策略的基礎實作。

---

# ✨ 功能特色

- **可插拔設計（Pluggable Architecture）**
  - `OtpService`：核心邏輯（發送・驗證・錯誤次數・鎖定）
  - `Sender`：SMTP Email 寄送，可擴充 SMS、Line Bot、Webhook
  - `Store`：Memory / Redis，可擴充 SQL 或雲端 Key-Value

- **安全機制完整**
  - 雜湊儲存驗證碼  
  - 驗證碼 TTL（有效期限）  
  - 最小重發間隔（Rate Limit）  
  - 錯誤次數上限 + 鎖定（Locked）  
  - HMAC 常數時間比較（避免時間攻擊）

- **簡單整合任何框架**
  - FastAPI / Flask / Django / Node.js 後端皆可使用  
  - 不強制綁定前端框架

- **附示範網站 Demo（FastAPI 一頁式）**
  - Email + 驗證碼輸入  
  - 提示錯誤次數、過期、節流  

---

# 📦 安裝方式

## 1. 建立虛擬環境（建議）

```bash
python -m venv .venv
# Windows PowerShell：
.\.venv\Scripts\Activate.ps1
