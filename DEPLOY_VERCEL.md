# Vercel Deployment Guide

## 🚀 Deploy ke Vercel (Gratis)

Vercel adalah platform deployment yang biasanya untuk web applications, tapi bisa digunakan untuk background processes dengan beberapa modifikasi.

### 1. Prasyarat
- Akun GitHub
- Akun Vercel (https://vercel.com/)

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

#### B. Setup Vercel
1. Login ke Vercel dashboard
2. Klik "New Project"
3. Pilih "Import Git Repository"
4. Pilih repository Anda

### 3. Konfigurasi Project

#### A. Basic Configuration
- **Framework Preset**: Other
- **Build Command**: `pip install -r requirements.txt`
- **Output Directory**: `.`
- **Install Command**: `pip install -r requirements.txt`

#### B. Environment Variables
Tambahkan environment variables di Vercel dashboard:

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

### 4. Setup Entry Point

Karena Vercel dirancang untuk web applications, kita perlu modifikasi entry point:

#### A. Update vercel.json
```json
{
  "version": 2,
  "functions": {
    "api/vercel.py": {
      "runtime": "python3.9"
    }
  },
  "routes": [
    {
      "src": "/(.*)",
      "dest": "/api/vercel.py"
    }
  ]
}
```

#### B. Create API directory structure
```bash
mkdir -p api
```

#### C. Create API handler
Buat file `api/vercel.py`:
```python
import json
import os
import sys
import threading
import time
from bot import WhatsAppBot

# Global bot instance
bot_instance = None
bot_thread = None

def start_bot():
    """Start the WhatsApp bot"""
    global bot_instance
    try:
        bot_instance = WhatsAppBot()
        bot_instance.run()
    except Exception as e:
        print(f"Error starting bot: {e}")

def handler(event, context):
    """Vercel serverless function handler"""
    global bot_thread
    
    # Start bot in background if not running
    if bot_thread is None or not bot_thread.is_alive():
        bot_thread = threading.Thread(target=start_bot, daemon=True)
        bot_thread.start()
        time.sleep(2)  # Give bot time to start
    
    # Return health status
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json'
        },
        'body': json.dumps({
            'status': 'running',
            'message': 'WhatsApp bot is running in background'
        })
    }
```

### 5. Upload Gmail Credentials (Jika digunakan)

#### A. Encode credentials
```bash
# Encode gmail_credentials.json
base64 -w 0 gmail_credentials.json > gmail_credentials.b64
```

#### B. Add to Vercel environment
```bash
GMAIL_CREDENTIALS_BASE64=paste_base64_here
```

#### C. Create setup script
Buat file `setup_vercel.py`:
```python
import os
import base64

def setup_gmail_credentials():
    """Setup Gmail credentials from environment variable"""
    if os.environ.get('GMAIL_CREDENTIALS_BASE64'):
        try:
            # Create credentials file
            with open('gmail_credentials.json', 'w') as f:
                f.write(base64.b64decode(os.environ['GMAIL_CREDENTIALS_BASE64']).decode())
            
            print("Gmail credentials setup complete")
        except Exception as e:
            print(f"Error setting up Gmail credentials: {e}")

# Call setup function
setup_gmail_credentials()
```

#### D. Update build command
Di Vercel dashboard, update build command:
```bash
python setup_vercel.py && pip install -r requirements.txt
```

### 6. Deploy

Klik "Deploy" di Vercel dashboard. Vercel akan:
- Build aplikasi
- Install dependencies
- Deploy serverless function
- Provide public URL

### 7. Monitoring

- View logs di Vercel dashboard
- Monitor function invocations
- View deployment history
- Set up alerts

### 8. Free Tier Limits

Vercel free tier:
- Unlimited projects
- 100GB bandwidth per month
- Serverless function execution
- 1GB build storage
- Free SSL certificate
- Custom domains

### 9. Limitations dengan Vercel

#### A. Cold Starts
- Serverless functions memiliki cold start
- Bot mungkin perlu waktu untuk start setelah idle period

#### B. Execution Timeout
- Maximum execution time: 10 menit untuk Hobby plan
- Bot mungkin perlu di-restart jika timeout

#### C. Background Processes
- Vercel tidak dirancang untuk long-running background processes
- Bot mungkin perlu di-trigger secara berkala

### 10. Alternative: Serverless Scheduler

Untuk menjaga bot tetap running, gunakan external scheduler:

#### A. Create ping endpoint
Buat file `api/ping.py`:
```python
def handler(event, context):
    """Simple ping endpoint to keep bot alive"""
    return {
        'statusCode': 200,
        'body': 'pong'
    }
```

#### B. Setup external monitoring
Gunakan gratis services seperti:
- **UptimeRobot**: https://uptimerobot.com/
- **Healthchecks.io**: https://healthchecks.io/
- **Cron-job.org**: https://cron-job.org/

Setup ping setiap 5-10 menit untuk mencegah cold starts.

### 11. Custom Domain (Opsional)

1. Di Vercel dashboard, klik "Settings"
2. Pada "Domains", tambahkan domain Anda
3. Update DNS sesuai instruksi Vercel
4. Vercel akan provide SSL certificate otomatis

### 12. Environment Management

Vercel menyediakan environment management:
- **Production Environment**: Untuk live deployment
- **Preview Deployments**: Untuk testing
- **Environment Variables**: Per environment

---

**Catatan**: Vercel adalah opsi yang baik jika Anda sudah familiar dengan platform ini, tapi ada beberapa limitations untuk long-running background processes. Pertimbangkan Railway atau Render untuk better compatibility.