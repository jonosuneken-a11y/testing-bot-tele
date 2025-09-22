# Heroku Deployment Guide

## 🚀 Deploy ke Heroku (Gratis)

Heroku adalah platform cloud yang mendukung Python applications dengan free tier yang cukup generous.

### 1. Prasyarat
- Akun GitHub
- Akun Heroku (https://heroku.com/)
- Heroku CLI (opsional, untuk local development)

### 2. Install Heroku CLI (Opsional)

```bash
# macOS
brew install heroku/brew/heroku

# Windows
Download dari https://devcenter.heroku.com/articles/heroku-cli

# Ubuntu/Debian
curl https://cli-assets.heroku.com/install-ubuntu.sh | sh
```

### 3. Setup Repository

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

#### B. Setup Heroku
```bash
# Login ke Heroku
heroku login

# Create Heroku app
heroku create your-app-name

# Atau connect ke existing app
heroku git:remote -a your-app-name
```

### 4. Setup Buildpack

Heroku perlu tahu bahwa ini adalah Python application:

```bash
# Set Python buildpack
heroku buildpacks:set heroku/python
```

### 5. Konfigurasi Environment Variables

#### A. Via Heroku CLI
```bash
# Required variables
heroku config:set BOT_TOKEN=your_telegram_bot_token_here
heroku config:set OTP_GROUP_ID=-1001234567890

# Optional variables
heroku config:set MAX_NUMBERS_PER_EMAIL=4
heroku config:set COOLDOWN_HOURS=24
heroku config:set MAX_PAIRING_ATTEMPTS=3
heroku config:set PAIRING_BLOCK_HOURS=1
heroku config:set GMAIL_CREDENTIALS_FILE=gmail_credentials.json
heroku config:set GMAIL_TOKEN_FILE=gmail_token.json
```

#### B. Via Heroku Dashboard
1. Buka Heroku dashboard
2. Pilih app Anda
3. Klik "Settings"
4. Pada "Config Vars", klik "Reveal Config Vars"
5. Tambahkan variables satu per satu

### 6. Upload Gmail Credentials (Jika digunakan)

#### A. Encode credentials
```bash
# Encode gmail_credentials.json
base64 -w 0 gmail_credentials.json > gmail_credentials.b64
```

#### B. Add to Heroku config
```bash
heroku config:set GMAIL_CREDENTIALS_BASE64=paste_base64_here
```

#### C. Create setup script
Buat file `setup_heroku.py`:
```python
import os
import base64

def setup_gmail_credentials():
    """Setup Gmail credentials from environment variable"""
    if os.environ.get('GMAIL_CREDENTIALS_BASE64'):
        try:
            # Decode and write credentials
            with open('gmail_credentials.json', 'w') as f:
                f.write(base64.b64decode(os.environ['GMAIL_CREDENTIALS_BASE64']).decode())
            
            print("Gmail credentials setup complete")
        except Exception as e:
            print(f"Error setting up Gmail credentials: {e}")

# Call setup function
setup_gmail_credentials()
```

#### D. Update Procfile
Update `Procfile`:
```
web: python setup_heroku.py && python bot.py
```

### 7. Setup Persistent Storage

Heroku memiliki ephemeral filesystem. Gunakan add-on untuk persistent storage:

#### A. Add MongoDB Atlas (Recommended)
```bash
# Add MongoDB Atlas (free tier available)
heroku addons:create mongolab:sandbox

# Atau
heroku addons:create mongodb
```

#### B. Update bot.py untuk MongoDB
```python
# Tambahkan di imports
from pymongo import MongoClient
import os

# Update database initialization
def init_database(self):
    """Initialize MongoDB database"""
    mongo_url = os.environ.get('MONGODB_URI')
    if mongo_url:
        self.client = MongoClient(mongo_url)
        self.db = self.client.whatsapp_bot
    else:
        # Fallback to SQLite for local development
        self.db = None
        self.init_sqlite_db()

def init_sqlite_db(self):
    """Fallback SQLite database for local development"""
    conn = sqlite3.connect(self.db_path)
    # ... existing SQLite initialization
    conn.close()
```

#### C. Update database methods
Contoh untuk `get_user_data`:
```python
def get_user_data(self, email: str) -> Optional[UserData]:
    """Get user data from database"""
    if self.db:
        # MongoDB
        doc = self.db.users.find_one({"email": email})
        if doc:
            return UserData(
                email=doc['email'],
                numbers=doc.get('numbers', []),
                pairing_codes=doc.get('pairing_codes', {}),
                backup_codes=doc.get('backup_codes', {}),
                last_used=doc.get('last_used', {}),
                cooldown_until=doc.get('cooldown_until')
            )
    else:
        # SQLite fallback
        # ... existing SQLite code
    return None
```

### 8. Setup Health Check

Heroku membutuhkan health check untuk dyno health:

#### A. Create health check endpoint
Buat file `health_check.py`:
```python
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import os
import threading
import time

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({"status": "healthy"}).encode())

def start_health_server():
    """Start health check server"""
    port = int(os.environ.get('PORT', 8080))
    server = HTTPServer(('0.0.0.0', port), HealthHandler)
    print(f"Health check server running on port {port}")
    server.serve_forever()

# Start health server in background
health_thread = threading.Thread(target=start_health_server, daemon=True)
health_thread.start()
```

#### B. Update Procfile
```
web: python setup_heroku.py && python health_check.py & python bot.py
```

### 9. Deploy

#### A. Via Git
```bash
# Push to Heroku
git push heroku main

# Atau deploy specific branch
git push heroku your-branch:main
```

#### B. Via GitHub Integration
1. Di Heroku dashboard, pilih app Anda
2. Klik "Deploy"
3. Pada "Deployment method", pilih "GitHub"
4. Connect ke repository Anda
5. Enable automatic deployment

### 10. Monitoring

#### A. View Logs
```bash
# View real-time logs
heroku logs --tail

# View specific dyno logs
heroku logs --dyno web
```

#### B. Heroku Dashboard
- Monitor app health
- View metrics
- Check resource usage
- View activity feed

### 11. Free Tier Limits

Heroku free tier:
- **Free Dynos**: 550-1000 dyno hours per month
- **Database**: 5MB untuk PostgreSQL (bisa upgrade ke add-on)
- **Storage**: Ephemeral filesystem
- **Bandwidth**: 2GB data out per month
- **SSL**: Included
- **Custom domains**: Included

### 12. Keep Bot Alive

Heroku free dynos akan sleep setelah 30 menit inactivity. Gunakan salah satu opsi:

#### A. Uptime Robot (Recommended)
1. Sign up ke https://uptimerobot.com/
2. Add new monitor:
   - Monitor Type: HTTP(s)
   - URL: `https://your-app-name.herokuapp.com/`
   - Monitoring Interval: 5 minutes
3. Uptime Robot akan ping app Anda setiap 5 menit

#### B. Heroku Scheduler
```bash
# Add Heroku Scheduler
heroku addons:create scheduler:standard

# Setup job untuk keep alive
heroku addons:open scheduler
```

Tambahkan job:
- **Name**: keep-alive
- **Frequency**: Every 10 minutes
- **Command**: `curl https://your-app-name.herokuapp.com/`

#### C. External cron services
- **Cron-job.org**: Gratis
- **Healthchecks.io**: Gratis
- **EasyCron**: Gratis

### 13. Custom Domain (Opsional)

#### A. Via Heroku CLI
```bash
# Add custom domain
heroku domains:add your-domain.com

# Atau subdomain
heroku domains:add bot.your-domain.com
```

#### B. Via Dashboard
1. Di app settings, klik "Domains"
2. Tambahkan domain Anda
3. Update DNS records:
   ```
   CNAME your-domain.com -> your-app-name.herokuapp.com
   ```

### 14. Scale Dynos

```bash
# Scale to multiple dynos jika needed
heroku ps:scale web=2

# Scale back to free tier
heroku ps:scale web=1
```

### 15. Backup dan Restore

#### A. Backup Database
```bash
# Jika menggunakan MongoDB Atlas
# Backup via Atlas dashboard

# Jika menggunakan SQLite (tidak recommended untuk production)
heroku run bash
# Di dalam dyno:
tar -czf backup.tar.gz whatsapp_bot.db
# Download file via heroku CLI atau S3
```

#### B. Environment Variables
```bash
# Backup config vars
heroku config > config_vars.txt

# Restore config vars
while read line; do heroku config:set $line; done < config_vars.txt
```

---

**Catatan**: Heroku adalah opsi yang sangat mature dengan banyak add-ons dan good documentation, tapi free dyno sleep bisa menjadi issue untuk background processes.