# Railway.app Deployment Guide

## 🚀 Deploy ke Railway.app (Gratis)

Railway.app adalah platform PaaS yang menawarkan free tier untuk hosting aplikasi.

### 1. Prasyarat
- Akun GitHub
- Akun Railway.app (https://railway.app/)

### 2. Setup Repository

#### A. Push ke GitHub
```bash
# Initialize git repository
git init
git add .
git commit -m "Initial commit: WhatsApp Bot"

# Create GitHub repository dan tambahkan remote
git remote add origin https://github.com/username/whatsapp-bot.git
git push -u origin main
```

#### B. Setup Railway.app
1. Login ke Railway.app
2. Klik "New Project"
3. Pilih "Deploy from GitHub repo"
4. Pilih repository Anda
5. Railway akan otomatis detect `railway.json`

### 3. Konfigurasi Environment Variables

Di Railway dashboard, tambahkan environment variables:

```bash
# Required
BOT_TOKEN=your_telegram_bot_token_here
OTP_GROUP_ID=-1001234567890

# Optional (Gmail API)
GMAIL_CREDENTIALS_FILE=gmail_credentials.json
GMAIL_TOKEN_FILE=gmail_token.json

# Bot Configuration (optional)
MAX_NUMBERS_PER_EMAIL=4
COOLDOWN_HOURS=24
MAX_PAIRING_ATTEMPTS=3
PAIRING_BLOCK_HOURS=1
```

### 4. Upload Gmail Credentials (Jika digunakan)

Jika Anda ingin menggunakan Gmail API:

#### A. Convert credentials ke base64
```bash
# Encode gmail_credentials.json
base64 -w 0 gmail_credentials.json > gmail_credentials.b64

# Copy output
cat gmail_credentials.b64
```

#### B. Tambah sebagai environment variable
```bash
GMAIL_CREDENTIALS_BASE64=paste_base64_here
```

#### C. Tambah script untuk decode
Buat file `setup_gmail.py`:
```python
import os
import base64

# Decode Gmail credentials
if os.environ.get('GMAIL_CREDENTIALS_BASE64'):
    with open('gmail_credentials.json', 'w') as f:
        f.write(base64.b64decode(os.environ['GMAIL_CREDENTIALS_BASE64']).decode())
```

Update `railway.json`:
```json
{
  "build": {
    "builder": "NIXPACKS",
    "buildCommand": "python setup_gmail.py && pip install -r requirements.txt"
  }
}
```

### 5. Deploy

Klik "Deploy" di Railway dashboard. Railway akan:
- Build aplikasi
- Install dependencies
- Start bot
- Provide public URL

### 6. Monitoring

- View logs di Railway dashboard
- Monitor health status
- Set up alerts jika diperlukan

### 7. Free Tier Limits

Railway.app free tier:
- $5/month credit
- 500 hours build time
- 1GB RAM
- Shared CPU
- 1GB storage

### 8. Custom Domain (Opsional)

1. Setup custom domain di Railway dashboard
2. Update DNS records
3. Railway akan provide SSL certificate otomatis

### 9. Auto-restart

Railway otomatis restart container jika:
- Application crash
- Health check fails
- New deployment

---

**Catatan**: Railway.app adalah opsi yang sangat baik untuk free hosting dengan kemudahan setup dan monitoring yang baik.