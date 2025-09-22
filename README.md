# 🤖 WhatsApp Verification Bot with Email Management System

Bot Telegram canggih untuk verifikasi nomor WhatsApp dengan sistem manajemen email per user dan integrasi Gmail API opsional untuk pembacaan OTP otomatis.

## ✨ Fitur Utama

### 📧 **Email Management System**
- **Multiple Email Support**: Setiap user bisa memiliki multiple email
- **Manual Email Addition**: Tambah email dengan command `/addemail <email>`
- **Email Validation**: Validasi format email otomatis
- **Email Selection**: Interface interaktif untuk memilih email saat verifikasi
- **No SMTP Required**: Tidak perlu setup SMTP server

### 🔍 **Gmail API Integration (Opsional)**
- **Automatic OTP Monitoring**: Bot memantau Gmail untuk OTP (5 menit)
- **Multi-format Support**: 6 digit, alphanumeric, custom patterns
- **Manual Fallback**: Opsi manual input jika otomatis gagal
- **OAuth2 Authentication**: Aman dengan token-based authentication

### 📝 **Manual OTP Input**
- **Interactive Interface**: Tombol interaktif untuk input manual
- **Format Validation**: Validasi format OTP sebelum processing
- **Always Available**: Bisa digunakan tanpa Gmail API setup

### 🔄 **Enhanced Verification Flow**
1. User tambah email: `/addemail user@example.com`
2. User kirim nomor WhatsApp
3. User pilih email dari daftar
4. **Jika Gmail API di-setup**: Monitor otomatis (5 menit)
5. **Jika timeout/tidak di-setup**: Opsi manual input
6. Generate pairing & backup code
7. Tampilkan codes langsung di chat Telegram

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup Environment
```bash
cp .env.example .env
# Edit .env dengan bot token Anda
```

### 3. Run Bot
```bash
python bot.py
```

### 4. Add Email (Required)
```bash
/addemail your-email@example.com
```

## 🔑 Setup Requirements

### Telegram Bot
- Token dari [@BotFather](https://t.me/BotFather)
- Bot harus ditambahkan ke grup OTP

### Gmail API (Opsional)
- Google Cloud Console project
- Gmail API enabled
- OAuth2 credentials
- Hanya diperlukan untuk monitoring otomatis

### Environment Variables
- `BOT_TOKEN`: Telegram bot token (required)
- `GMAIL_CREDENTIALS_FILE`: Path ke credentials JSON (optional)
- `OTP_GROUP_ID`: Grup Telegram ID

## 📱 Cara Kerja

### Email Management
```
/addemail user@example.com → Validation → Added to Account → /myemails → Selection Interface
```

### Verification Process
```
Send Number → Select Email → Gmail API Monitoring (Optional) → Manual Input (Always Available) → Generate Codes → Display in Chat
```

## 🛡️ Keamanan

### Email Security
- Email hanya bisa diakses oleh user yang menambahkannya
- Validasi format email otomatis
- Tidak ada pengiriman email otomatis (lebih aman)

### Data Protection
- Pairing code & backup code ditampilkan di chat
- Verifikasi akses email untuk sensitive operations
- Rate limiting dan cooldown system

### Gmail API Security (Jika digunakan)
- OAuth2 authentication
- Token refresh otomatis
- Scope terbatas (read-only + modify)

## 📁 File Structure

```
├── bot.py                    # Main bot script
├── requirements.txt          # Python dependencies
├── .env                     # Environment variables
├── .env.example            # Environment template
├── gmail_credentials.example.json # Gmail API template (optional)
├── whatsapp_bot.db         # SQLite database (auto-generated)
├── gmail_token.json        # Gmail API token (auto-generated, optional)
├── SETUP.md               # Setup guide
└── README.md              # This file
```

## 🔧 Commands

| Command | Description |
|---------|-------------|
| `/start` | Menampilkan panduan penggunaan |
| `/addemail <email>` | Menambah email baru ke akun |
| `/myemails` | Melihat daftar email Anda |
| `/help` | Bantuan lengkap |
| `/cekemail <email>` | Cek jumlah nomor terdaftar |
| `/backup <nomor>` | Minta ulang backup code |

## 🎯 Use Cases

### 1. Individual User
- Tambah satu atau multiple email
- Verifikasi nomor WhatsApp
- Dapatkan pairing code untuk device baru
- Simpan backup code dari chat Telegram

### 2. Business User
- Kelola multiple email untuk berbagai keperluan
- Monitoring OTP otomatis untuk efisiensi
- Import multiple nomor dari file
- Manage hingga 4 nomor per email

### 3. Developer
- Integrasi dengan sistem existing
- Customizable parameters
- Complete logging untuk debugging
- Opsional: Gmail API integration

## 🔧 Configuration

### Required Configuration
```env
BOT_TOKEN=your_telegram_bot_token_here
OTP_GROUP_ID=-1001234567890
```

### Optional Configuration (Gmail API)
```env
GMAIL_CREDENTIALS_FILE=gmail_credentials.json
GMAIL_TOKEN_FILE=gmail_token.json
```

### Bot Configuration
```env
MAX_NUMBERS_PER_EMAIL=4
COOLDOWN_HOURS=24
MAX_PAIRING_ATTEMPTS=3
PAIRING_BLOCK_HOURS=1
```

## 🐛 Troubleshooting

### Common Issues
1. **Bot Not Responding**: Verify bot token dan internet connection
2. **Email Not Added**: Check email format dan gunakan `/myemails`
3. **OTP Not Found**: Gunakan opsi manual input (selalu tersedia)
4. **Gmail API Error**: Hapus `gmail_token.json` untuk re-authentication

### Debug Mode
- Check console logs untuk error details
- Monitor `whatsapp_bot.db` untuk data debugging
- Use `/myemails` untuk verifikasi email setup

## 📈 Performance

### Email Management
- Unlimited emails per user
- Fast validation dan selection
- Memory-based caching untuk performance

### Gmail API Monitoring (Jika digunakan)
- Check interval: 10 detik
- Maximum duration: 5 menit
- Email search scope: 5 menit terakhir
- Supported formats: 6-digit, alphanumeric, custom patterns

### Database Performance
- SQLite untuk lightweight storage
- JSON fields untuk flexible data structure
- Automatic cleanup dan optimization
- Complete activity logging

## 🔮 Perbandingan Sistem

### Sistem Lama (SMTP)
- ✅ Pengiriman email otomatis
- ❌ Perlu setup SMTP server
- ❌ Risiko email masuk spam
- ❌ Tergantung pada layanan email pihak ketiga

### Sistem Baru (Email Management)
- ✅ Tidak perlu SMTP setup
- ✅ Lebih aman (tidak ada pengiriman email)
- ✅ User control penuh atas email
- ✅ Interface interaktif yang mudah digunakan
- ✅ Support multiple email per user
- ✅ Opsional Gmail API untuk monitoring otomatis

## 🚀 Keunggulan Script Ini:

1. **No SMTP Required**: Tidak perlu setup email server
2. **User-Friendly Interface**: Interactive buttons dan clear instructions
3. **Flexible Email Management**: Multiple email per user
4. **Dual OTP Detection**: Otomatis (Gmail API) + Manual
5. **High Security**: OAuth2 (optional), token management, rate limiting
6. **Complete Control**: User manage email sendiri
7. **Scalable**: Support multiple users dan concurrent processing
8. **Offline Friendly**: Bekerja tanpa Gmail API setup

## 📞 Support

For support and questions:
1. Check the troubleshooting section
2. Review the setup guide (SETUP.md)
3. Check console logs for errors
4. Verify all configuration files
5. Use `/help` command in bot

---

**Note**: This bot is for educational and development purposes. Use responsibly and comply with Telegram and WhatsApp terms of service.