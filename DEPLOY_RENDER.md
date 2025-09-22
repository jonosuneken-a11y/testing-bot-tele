# Render.com Deployment Guide

## 🚀 Deploy ke Render.com (Gratis)

Render.com adalah platform cloud yang menawarkan free tier untuk web services dan background workers.

### 1. Prasyarat
- Akun GitHub
- Akun Render.com (https://render.com/)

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

#### B. Setup Render.com
1. Login ke Render.com dashboard
2. Klik "New +"
3. Pilih "Web Service"
4. Pilih "Build and deploy from a Git repository"
5. Pilih GitHub dan authorize
6. Pilih repository Anda

### 3. Konfigurasi Service

#### A. Basic Configuration
- **Name**: whatsapp-bot
- **Environment**: Python 3
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `python bot.py`
- **Instance Type**: Free (Shared CPU, 512MB RAM)

#### B. Environment Variables
Tambahkan environment variables di Render dashboard:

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

### 4. Setup Persistent Storage

#### A. Create Disk
1. Di service dashboard, klik "Disks"
2. Klik "New Disk"
3. **Name**: whatsapp-data
4. **Mount Path**: `/app/data`
5. **Size**: 1GB (free tier)
6. Klik "Create Disk"

#### B. Update Code for Persistent Storage
Update `bot.py` untuk menggunakan persistent storage:

```python
# Di awal file, tambahkan:
import os

# Update database path
db_path = os.path.join(os.environ.get('DATA_DIR', '/app/data'), 'whatsapp_bot.db')
```

### 5. Upload Gmail Credentials (Jika digunakan)

#### A. Create setup script
Buat file `setup_render.py`:
```python
import os
import base64

def setup_gmail_credentials():
    """Setup Gmail credentials from environment variable"""
    if os.environ.get('GMAIL_CREDENTIALS_BASE64'):
        try:
            # Create data directory if not exists
            os.makedirs('/app/data', exist_ok=True)
            
            # Decode and write credentials
            with open('/app/data/gmail_credentials.json', 'w') as f:
                f.write(base64.b64decode(os.environ['GMAIL_CREDENTIALS_BASE64']).decode())
            
            print("Gmail credentials setup complete")
        except Exception as e:
            print(f"Error setting up Gmail credentials: {e}")

if __name__ == "__main__":
    setup_gmail_credentials()
```

#### B. Update render.yaml
```yaml
services:
  - type: web
    name: whatsapp-bot
    env: python
    buildCommand: |
      pip install -r requirements.txt
      python setup_render.py
    startCommand: python bot.py
    envVars:
      # ... existing env vars ...
      - key: GMAIL_CREDENTIALS_BASE64
        sync: false
      - key: DATA_DIR
        value: /app/data
```

#### C. Encode credentials
```bash
# Encode credentials
base64 -w 0 gmail_credentials.json

# Copy output ke Render environment variables
```

### 6. Health Check

Render otomatis melakukan health check. Untuk custom health check, tambahkan di `render.yaml`:

```yaml
healthCheckPath: /
healthCheckInterval: 30
```

### 7. Deploy

Klik "Create Web Service". Render akan:
- Clone repository
- Install dependencies
- Run setup script
- Start bot
- Provide public URL

### 8. Monitoring

- View logs di Render dashboard
- Monitor metrics (CPU, memory, disk)
- Set up alerts
- View deployment history

### 9. Free Tier Limits

Render.com free tier:
- 750 hours per month
- 512MB RAM
- Shared CPU
- 1GB persistent disk
- Free SSL certificate
- Custom domains

### 10. Auto-restart

Render otomatis restart jika:
- Application crash
- Memory limit exceeded
- Health check fails
- New deployment

### 11. Custom Domain (Opsional)

1. Di service dashboard, klik "Settings"
2. Pada "Custom Domain", tambahkan domain Anda
3. Update DNS records:
   ```
   CNAME your-domain.com -> onrender.com
   ```
4. Render akan provide SSL certificate otomatis

### 12. Background Worker (Alternative)

Jika bot tidak membutuhkan web interface, gunakan Background Worker:

```yaml
services:
  - type: worker
    name: whatsapp-bot-worker
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: python bot.py
    # ... same configuration as web service
```

Background worker memiliki free tier yang sama tapi lebih cocok untuk background processes.

---

**Catatan**: Render.com adalah opsi excellent dengan persistent storage dan monitoring yang baik. Free tier cukup generous untuk WhatsApp bot.