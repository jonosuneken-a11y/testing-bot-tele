# 🤖 WhatsApp Verification Bot - Setup Guide (New System)

## 📋 Prasyarat

Sebelum memulai, pastikan Anda memiliki:
- Python 3.8 atau lebih tinggi
- Akun Telegram untuk membuat bot
- Akun Gmail untuk membaca OTP (opsional, untuk monitoring otomatis)
- Akses ke grup Telegram OTP

## 🔧 Instalasi

### 1. Clone atau Download Repository

```bash
# Jika menggunakan git
git clone <repository-url>
cd whatsapp-verification-bot

# Atau download file-file yang diperlukan
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Konfigurasi Environment

Salin file `.env` dan sesuaikan dengan konfigurasi Anda:

```bash
cp .env.example .env
```

Edit file `.env`:

```env
# Telegram Bot Configuration
BOT_TOKEN=your_telegram_bot_token_here

# Gmail API Configuration (Opsional - untuk monitoring OTP otomatis)
GMAIL_CREDENTIALS_FILE=gmail_credentials.json
GMAIL_TOKEN_FILE=gmail_token.json

# OTP Group Configuration
OTP_GROUP_ID=-1001234567890

# Bot Configuration (Opsional)
MAX_NUMBERS_PER_EMAIL=4
COOLDOWN_HOURS=24
MAX_PAIRING_ATTEMPTS=3
PAIRING_BLOCK_HOURS=1
```

## 🔑 Mendapatkan API Token

### 1. Telegram Bot Token

1. Buka Telegram dan cari [@BotFather](https://t.me/BotFather)
2. Ketik `/newbot` dan ikuti instruksi
3. Berikan nama bot dan username
4. BotFather akan memberikan token, salin dan tempel di `BOT_TOKEN`

### 2. Gmail API Credentials (Opsional)

**Hanya diperlukan jika ingin fitur monitoring OTP otomatis**

#### A. Setup Google Cloud Project

1. Buka [Google Cloud Console](https://console.cloud.google.com/)
2. Buat project baru atau pilih project existing
3. Aktifkan Gmail API:
   - Pilih "APIs & Services" > "Library"
   - Cari "Gmail API" dan klik "Enable"
4. Buat OAuth 2.0 Credentials:
   - Pilih "APIs & Services" > "Credentials"
   - Klik "Create Credentials" > "OAuth client ID"
   - Pilih "Desktop app" sebagai application type
   - Beri nama "WhatsApp Bot"
   - Klik "Create"

#### B. Download Credentials

1. Setelah credentials dibuat, klik "Download JSON"
2. Simpan file sebagai `gmail_credentials.json` di folder bot
3. File ini berisi client ID, client secret, dan konfigurasi OAuth2

#### C. First Time Authentication

1. Jalankan bot pertama kali:
   ```bash
   python bot.py
   ```
2. Bot akan membuka browser untuk OAuth2 authentication
3. Login dengan akun Gmail Anda
4. Berikan izin untuk bot mengakses Gmail
5. Token akan disimpan otomatis di `gmail_token.json`

### 3. Grup Telegram OTP ID

1. Pastikan bot sudah ditambahkan ke grup OTP: https://t.me/+RLHEkgCBOe8xOWM1
2. Untuk mendapatkan grup ID:
   - Forward pesan dari grup ke [@userinfobot](https://t.me/userinfobot)
   - Bot akan memberikan chat ID (biasanya dimulai dengan -100)

## 🚀 Menjalankan Bot

```bash
python bot.py
```

Bot akan mulai berjalan dan Anda bisa mengaksesnya melalui Telegram.

## 📱 Cara Penggunaan

### 1. Memulai Bot

Ketik `/start` di chat dengan bot untuk melihat panduan penggunaan.

### 2. Menambah Email

Sebelum bisa menggunakan bot, Anda harus menambahkan email terlebih dahulu:

```bash
/addemail user@example.com
```

Bot akan memvalidasi format email dan menambahkannya ke akun Anda.

### 3. Melihat Daftar Email

Untuk melihat semua email yang terdaftar:

```bash
/myemails
```

### 4. Verifikasi Nomor WhatsApp

#### A. Proses Otomatis dengan Gmail API (Jika di-setup)

1. Kirim nomor WhatsApp ke bot (dengan atau tanpa +)
   - Contoh: `6281234567890` atau `+6281234567890`
2. Bot akan menampilkan daftar email Anda
3. Pilih email yang akan digunakan
4. Bot akan memulai monitoring Gmail untuk OTP (5 menit)
5. Jika OTP ditemukan otomatis, proses lanjut
6. Pairing code dan backup code akan ditampilkan langsung di chat

#### B. Proses Manual (Tanpa Gmail API)

1. Kirim nomor WhatsApp ke bot
2. Pilih email dari daftar Anda
3. Jika monitoring timeout (5 menit) atau Gmail API tidak di-setup
4. Klik tombol "📝 Masukkan OTP Manual"
5. Ketik OTP yang Anda terima via SMS/email
6. Pairing code dan backup code akan ditampilkan langsung di chat

### 5. Command yang Tersedia

| Command | Description |
|---------|-------------|
| `/start` | Menampilkan panduan penggunaan |
| `/addemail <email>` | Menambah email baru ke akun |
| `/myemails` | Melihat daftar email Anda |
| `/help` | Bantuan lengkap |
| `/cekemail <email>` | Mengecek jumlah nomor terdaftar |
| `/backup <nomor>` | Meminta ulang backup code |

### 6. Import Multiple Nomor

1. Buat file `.txt` dengan satu nomor per baris
2. Upload file ke bot
3. Pilih email untuk memproses semua nomor
4. Bot akan proses satu per satu dengan monitoring Gmail API (jika di-setup)

### 7. Pairing Device Baru

1. Kirim perintah `/pair <nomor_whatsapp>`
2. Masukkan pairing code yang Anda terima
3. Jika benar, device baru akan diaktifkan

## 🔧 Fitur Email Management

### Sistem Email Per User
- Setiap user bisa memiliki multiple email
- Email divalidasi formatnya secara otomatis
- Email digunakan untuk mengelola nomor WhatsApp
- Tidak ada batasan jumlah email per user

### Batasan per Email
- Maksimal 4 nomor WhatsApp per email
- Cooldown 24 jam setelah limit tercapai
- Sistem otomatis memblokir sementara

### Keamanan Email
- Email hanya bisa diakses oleh user yang menambahkannya
- Verifikasi format email otomatis
- Tidak ada pengiriman email otomatis (aman dan private)

## 🔍 Gmail API Integration (Opsional)

### Fitur Monitoring Otomatis
- Bot akan memantau Gmail Anda selama 5 menit
- Mencari email dari WhatsApp berisi OTP
- Mendeteksi berbagai format OTP (6 digit, alphanumeric, dll)
- Proses verifikasi otomatis jika OTP ditemukan

### Format OTP yang Didukung
- 6 digit angka: `123456`
- Format 4-4 digit: `1234-5678`
- Alphanumeric 6 karakter: `A1B2C3`
- Alphanumeric 8 karakter: `A1B2C3D4`

### Manual Fallback
- Jika OTP tidak ditemukan otomatis dalam 5 menit
- User bisa input manual melalui interface interaktif
- Validasi format OTP sebelum processing

## 🔒 Fitur Keamanan

### Keamanan Data
- Pairing code dan backup code ditampilkan langsung di chat
- Tidak ada pengiriman email otomatis (lebih aman)
- Email hanya bisa diakses oleh user yang menambahkannya
- Verifikasi format email dan nomor telepon

### Proteksi Pairing Code
- Maksimal 3 percobaan
- Blokir 1 jam jika gagal 3x
- Verifikasi akses email untuk backup code

### Rate Limiting
- Maksimal 4 nomor per email
- Cooldown 24 jam setelah limit tercapai
- Sistem otomatis memblokir sementara

### Logging
- Semua aktivitas tercatat di database
- Mudah untuk debugging dan monitoring

## 🗄️ Struktur Database

Bot menggunakan SQLite database dengan struktur berikut:

### Table: users
- `email` (PRIMARY KEY) - Email user
- `numbers` (TEXT) - JSON array of phone numbers
- `pairing_codes` (TEXT) - JSON object of pairing codes
- `backup_codes` (TEXT) - JSON object of backup codes
- `last_used` (TEXT) - JSON object of last used timestamps
- `cooldown_until` (TEXT) - Cooldown expiration timestamp

### Table: user_emails
- `id` (PRIMARY KEY) - Record ID
- `user_id` (INTEGER) - Telegram user ID
- `email` (TEXT) - Email address
- `is_verified` (BOOLEAN) - Verification status
- `added_at` (DATETIME) - When email was added
- `last_used` (DATETIME) - Last usage timestamp

### Table: logs
- `id` (PRIMARY KEY) - Log ID
- `user_id` (INTEGER) - Telegram user ID
- `action` (TEXT) - Action performed
- `details` (TEXT) - Action details
- `timestamp` (DATETIME) - Action timestamp

## 🛠️ Troubleshooting

### Bot Tidak Merespon
1. Pastikan bot token benar
2. Cek koneksi internet
3. Restart bot dengan `python bot.py`

### Gmail API Authentication Error (Jika menggunakan)
1. Hapus file `gmail_token.json`
2. Pastikan `gmail_credentials.json` ada dan valid
3. Jalankan ulang bot untuk authentication ulang
4. Pastikan Gmail API sudah di-enable di Google Cloud Console

### OTP Tidak Ditemukan Otomatis
1. Gunakan opsi manual input (selalu tersedia)
2. Pastikan format OTP sesuai dengan yang didukung
3. Cek apakah email OTP masuk ke inbox (bukan spam)

### Email Tidak Bisa Ditambahkan
1. Pastikan format email valid
2. Cek apakah email sudah terdaftar sebelumnya
3. Gunakan `/myemails` untuk melihat daftar email

### Database Error
1. Hapus file `whatsapp_bot.db` untuk reset database
2. Restart bot, database akan dibuat otomatis

### Tidak Bisa Memverifikasi Nomor
1. Pastikan sudah menambah email dengan `/addemail`
2. Cek daftar email dengan `/myemails`
3. Pastikan memilih email yang benar saat verifikasi

## 📝 Catatan Penting

1. **Grup OTP**: Bot HARUS join ke grup https://t.me/+RLHEkgCBOe8xOWM1 untuk membaca OTP
2. **Email Management**: Gunakan `/addemail` untuk menambah email ke akun Anda
3. **Gmail API**: Opsional, bot akan bekerja dengan manual input jika tidak di-setup
4. **Backup Code**: Simpan backup code dengan aman (ditampilkan di chat)
5. **Rate Limit**: Jangan spam bot untuk menghindari pemblokiran
6. **Keamanan**: Pairing code dan backup code ditampilkan di chat, simpan dengan aman

## 🔧 Customization

Anda bisa menyesuaikan beberapa parameter di file `.env`:

- `MAX_NUMBERS_PER_EMAIL` - Maksimal nomor per email (default: 4)
- `COOLDOWN_HOURS` - Durasi cooldown (default: 24 jam)
- `MAX_PAIRING_ATTEMPTS` - Maksimal percobaan pairing (default: 3)
- `PAIRING_BLOCK_HOURS` - Durasi blokir pairing (default: 1 jam)
- `GMAIL_CREDENTIALS_FILE` - Path ke credentials file (default: gmail_credentials.json)
- `GMAIL_TOKEN_FILE` - Path ke token file (default: gmail_token.json)

## 📞 Support

Jika mengalami masalah atau ada pertanyaan:
1. Cek troubleshooting di atas
2. Periksa log error di console
3. Cek file database untuk debugging
4. Pastikan semua konfigurasi environment sudah benar
5. Verifikasi setup Gmail API di Google Cloud Console (jika digunakan)

---

**Disclaimer**: Bot ini dibuat untuk tujuan edukasi dan pengembangan. Gunakan dengan tanggung jawab dan patuhi ketentuan layanan Telegram dan WhatsApp.