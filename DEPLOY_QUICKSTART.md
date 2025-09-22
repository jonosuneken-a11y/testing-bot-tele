# 🚀 Deploy WhatsApp Bot - Quick Start

Cara cepat untuk deploy WhatsApp bot Anda ke cloud gratis tanpa server/RDP.

## 🎯 Platform Rekomendasi

### 🥇 Railway.app (Paling Mudah)
**Setup: 5 menit | Free: $5 credit**
```bash
# 1. Install Railway CLI
npm install -g @railway/cli

# 2. Login
railway login

# 3. Deploy
railway up
```

### 🥈 Render.com (Production Ready)
**Setup: 10 menit | Free: 750 jam**
```bash
# 1. Install Render CLI
npm install -g @render/cli

# 2. Login
render login

# 3. Deploy
render deploy
```

### 🥉 Heroku (Classic)
**Setup: 15 menit | Free: 550-1000 jam**
```bash
# 1. Install Heroku CLI
# Download dari heroku.com

# 2. Login
heroku login

# 3. Create app
heroku create

# 4. Deploy
git push heroku main
```

## 📋 Langkah-langkah Umum

### 1. Prepare Code
```bash
# Download semua file
git clone <repository-url>
cd whatsapp-bot

# Install dependencies
pip install -r requirements.txt
```

### 2. Setup Environment
```bash
# Copy template
cp .env.example .env

# Edit .env dengan:
BOT_TOKEN=your_telegram_bot_token_here
OTP_GROUP_ID=-1001234567890
```

### 3. Setup Gmail API (Opsional)
```bash
# Jika ingin monitoring otomatis:
base64 -w 0 gmail_credentials.json > gmail_credentials.b64
# Copy output ke environment variables
```

### 4. Deploy
Pilih platform di atas dan ikuti instruksi

## 🔧 Using Deploy Script

Gunakan script `deploy.sh` untuk kemudahan:

```bash
# Make script executable
chmod +x deploy.sh

# Setup environment
./deploy.sh setup

# Deploy ke Railway (recommended)
./deploy.sh railway

# Atau platform lain:
./deploy.sh render    # Render.com
./deploy.sh heroku    # Heroku
./deploy.sh vercel    # Vercel
./deploy.sh github    # Create GitHub repo
```

## 📱 Setelah Deploy

### 1. Test Bot
```bash
# Test di Telegram
/start
/addemail your-email@example.com
# Kirim nomor WhatsApp
```

### 2. Monitoring
- **Railway**: View di dashboard
- **Render**: View di dashboard
- **Heroku**: `heroku logs --tail`
- **Vercel**: View di dashboard

### 3. Keep Alive (Heroku/Vercel)
Setup UptimeRobot untuk ping setiap 5 menit:
1. Sign up ke uptimerobot.com
2. Add monitor: https://your-app-url.com/
3. Set interval: 5 minutes

## ⚡ Quick Commands

### Railway.app
```bash
npm install -g @railway/cli
railway login
railway up
```

### Render.com
```bash
npm install -g @render/cli
render login
render deploy
```

### Heroku
```bash
# Install CLI dari website
heroku login
heroku create
git push heroku main
```

## 🎉 Selesai!

Bot Anda sekarang running di cloud gratis. Anda bisa:
- Gunakan bot dari Telegram
- Monitor logs di dashboard platform
- Scale jika needed
- Add custom domain

**Need help?** Check `DEPLOY_GUIDE.md` for detailed instructions.