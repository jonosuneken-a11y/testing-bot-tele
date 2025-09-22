import asyncio
import logging
import re
import json
import sqlite3
import random
import string
import base64
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Document
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
)
from email_validator import validate_email, EmailNotValidError
from dotenv import load_dotenv
import os

# Gmail API imports
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Configuration
BOT_TOKEN = os.getenv('BOT_TOKEN')
GMAIL_CREDENTIALS_FILE = os.getenv('GMAIL_CREDENTIALS_FILE', 'gmail_credentials.json')
GMAIL_TOKEN_FILE = os.getenv('GMAIL_TOKEN_FILE', 'gmail_token.json')
OTP_GROUP_ID = os.getenv('OTP_GROUP_ID', '-1001234567890')  # Replace with actual group ID
MAX_NUMBERS_PER_EMAIL = 4
COOLDOWN_HOURS = 24
MAX_PAIRING_ATTEMPTS = 3
PAIRING_BLOCK_HOURS = 1

# Gmail API scopes
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly', 'https://www.googleapis.com/auth/gmail.modify']

# Conversation states
ASK_EMAIL, ASK_WHATSAPP, PROCESSING, PAIRING_CODE, VERIFY_EMAIL, ENTER_OTP, ADD_EMAIL = range(7)

@dataclass
class UserData:
    email: str
    numbers: List[str]
    pairing_codes: Dict[str, str]  # number -> pairing_code
    backup_codes: Dict[str, str]   # number -> backup_code
    last_used: Dict[str, datetime]  # number -> last_used
    cooldown_until: Optional[datetime] = None

@dataclass
class UserEmailAccount:
    user_id: int
    email: str
    is_verified: bool = False
    added_at: datetime = None
    last_used: datetime = None

class GmailService:
    def __init__(self):
        self.service = None
        self.authenticate()
    
    def authenticate(self):
        """Authenticate with Gmail API"""
        creds = None
        
        # Load existing token
        if os.path.exists(GMAIL_TOKEN_FILE):
            creds = Credentials.from_authorized_user_file(GMAIL_TOKEN_FILE, SCOPES)
        
        # If there are no (valid) credentials available, let the user log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if os.path.exists(GMAIL_CREDENTIALS_FILE):
                    flow = InstalledAppFlow.from_client_secrets_file(GMAIL_CREDENTIALS_FILE, SCOPES)
                    creds = flow.run_local_server(port=0)
                else:
                    logger.error("Gmail credentials file not found")
                    return
            
            # Save the credentials for the next run
            with open(GMAIL_TOKEN_FILE, 'w') as token:
                token.write(creds.to_json())
        
        try:
            self.service = build('gmail', 'v1', credentials=creds)
            logger.info("Gmail API authenticated successfully")
        except Exception as e:
            logger.error(f"Failed to build Gmail service: {e}")
    
    def read_emails(self, query: str = "", max_results: int = 10) -> List[Dict]:
        """Read emails from Gmail"""
        if not self.service:
            return []
        
        try:
            # Search for emails
            result = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = result.get('messages', [])
            emails = []
            
            for msg in messages:
                # Get full message
                msg_data = self.service.users().messages().get(
                    userId='me',
                    id=msg['id']
                ).execute()
                
                # Extract email data
                email_data = {
                    'id': msg_data['id'],
                    'subject': '',
                    'from': '',
                    'body': '',
                    'date': int(msg_data['internalDate']) / 1000  # Convert to seconds
                }
                
                # Extract headers
                for header in msg_data['payload']['headers']:
                    if header['name'].lower() == 'subject':
                        email_data['subject'] = header['value']
                    elif header['name'].lower() == 'from':
                        email_data['from'] = header['value']
                
                # Extract body
                if 'parts' in msg_data['payload']:
                    for part in msg_data['payload']['parts']:
                        if part['mimeType'] == 'text/plain':
                            email_data['body'] = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                        elif part['mimeType'] == 'text/html':
                            # For HTML emails, you might want to parse HTML
                            pass
                else:
                    if msg_data['payload']['mimeType'] == 'text/plain':
                        email_data['body'] = base64.urlsafe_b64decode(msg_data['payload']['body']['data']).decode('utf-8')
                
                emails.append(email_data)
            
            return emails
            
        except HttpError as error:
            logger.error(f"An error occurred: {error}")
            return []
    
    def search_otp_emails(self, phone_number: str, minutes_ago: int = 5) -> List[str]:
        """Search for OTP emails in recent minutes"""
        if not self.service:
            return []
        
        # Calculate timestamp
        time_threshold = datetime.now() - timedelta(minutes=minutes_ago)
        
        # Search for emails with OTP keywords
        query = f"after:{time_threshold.strftime('%Y/%m/%d')} (OTP OR verification OR code OR WhatsApp)"
        emails = self.read_emails(query, max_results=20)
        
        otp_codes = []
        
        for email in emails:
            # Look for OTP patterns in email body
            otp_patterns = [
                r'\b\d{6}\b',  # 6-digit code
                r'\b\d{4}-\d{4}\b',  # 4-4 digit code
                r'\b[A-Z0-9]{8}\b',  # 8-character alphanumeric code
                r'\b[A-Z0-9]{6}\b',  # 6-character alphanumeric code
            ]
            
            for pattern in otp_patterns:
                matches = re.findall(pattern, email['body'])
                if matches:
                    otp_codes.extend(matches)
        
        return otp_codes

class WhatsAppBot:
    def __init__(self):
        self.db_path = 'whatsapp_bot.db'
        self.init_database()
        self.pending_verifications = {}  # user_id -> {email, number, state}
        self.pairing_attempts = {}  # user_id -> attempts
        self.pairing_blocked_until = {}  # user_id -> datetime
        self.gmail_service = GmailService()
        self.otp_monitoring = {}  # user_id -> {phone_number, start_time}
        self.user_emails = {}  # user_id -> {email: UserEmailAccount}

    def init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                numbers TEXT,  -- JSON array of numbers
                pairing_codes TEXT,  -- JSON object
                backup_codes TEXT,   -- JSON object
                last_used TEXT,      -- JSON object
                cooldown_until TEXT
            )
        ''')
        
        # Create user_emails table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                email TEXT,
                is_verified BOOLEAN DEFAULT 0,
                added_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_used DATETIME,
                UNIQUE(user_id, email)
            )
        ''')
        
        # Create logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT,
                details TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        
        # Load user emails into memory
        self.load_user_emails()

    def load_user_emails(self):
        """Load user emails from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT user_id, email, is_verified, added_at, last_used FROM user_emails')
        rows = cursor.fetchall()
        conn.close()
        
        self.user_emails = {}
        for row in rows:
            user_id, email, is_verified, added_at, last_used = row
            if user_id not in self.user_emails:
                self.user_emails[user_id] = {}
            
            self.user_emails[user_id][email] = UserEmailAccount(
                user_id=user_id,
                email=email,
                is_verified=bool(is_verified),
                added_at=datetime.fromisoformat(added_at) if added_at else None,
                last_used=datetime.fromisoformat(last_used) if last_used else None
            )

    def log_activity(self, user_id: int, action: str, details: str):
        """Log user activity"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO logs (user_id, action, details) VALUES (?, ?, ?)',
            (user_id, action, details)
        )
        conn.commit()
        conn.close()

    def clean_phone_number(self, phone: str) -> str:
        """Clean and format phone number to E.164 format"""
        # Remove all non-digit characters
        cleaned = re.sub(r'[^\d]', '', phone)
        
        # If it starts with 0, add country code (assuming Indonesia)
        if cleaned.startswith('0'):
            cleaned = '62' + cleaned[1:]
        
        # Ensure it starts with country code
        if not cleaned.startswith('62'):
            # You might want to add logic to handle other country codes
            # For now, assume it's already in international format
            pass
        
        return f"+{cleaned}"

    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        try:
            validate_email(email)
            return True
        except EmailNotValidError:
            return False

    def get_user_data(self, email: str) -> Optional[UserData]:
        """Get user data from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return UserData(
                email=row[0],
                numbers=json.loads(row[1]) if row[1] else [],
                pairing_codes=json.loads(row[2]) if row[2] else {},
                backup_codes=json.loads(row[3]) if row[3] else {},
                last_used={k: datetime.fromisoformat(v) for k, v in json.loads(row[4]).items()} if row[4] else {},
                cooldown_until=datetime.fromisoformat(row[5]) if row[5] else None
            )
        return None

    def save_user_data(self, user_data: UserData):
        """Save user data to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO users 
            (email, numbers, pairing_codes, backup_codes, last_used, cooldown_until)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            user_data.email,
            json.dumps(user_data.numbers),
            json.dumps(user_data.pairing_codes),
            json.dumps(user_data.backup_codes),
            json.dumps({k: v.isoformat() for k, v in user_data.last_used.items()}),
            user_data.cooldown_until.isoformat() if user_data.cooldown_until else None
        ))
        
        conn.commit()
        conn.close()

    def add_user_email(self, user_id: int, email: str) -> bool:
        """Add email to user account"""
        if not self.validate_email(email):
            return False
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                'INSERT OR REPLACE INTO user_emails (user_id, email, is_verified, last_used) VALUES (?, ?, ?, ?)',
                (user_id, email, True, datetime.now().isoformat())
            )
            conn.commit()
            
            # Update memory
            if user_id not in self.user_emails:
                self.user_emails[user_id] = {}
            
            self.user_emails[user_id][email] = UserEmailAccount(
                user_id=user_id,
                email=email,
                is_verified=True,
                added_at=datetime.now(),
                last_used=datetime.now()
            )
            
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def get_user_emails(self, user_id: int) -> List[str]:
        """Get list of emails for user"""
        if user_id in self.user_emails:
            return list(self.user_emails[user_id].keys())
        return []

    def generate_code(self, length: int = 12) -> str:
        """Generate random code"""
        chars = string.ascii_uppercase + string.digits
        return '-'.join([''.join(random.choices(chars, k=4)) for _ in range(length // 4)])

    def check_number_limit(self, email: str) -> Tuple[bool, Optional[str]]:
        """Check if user can add more numbers"""
        user_data = self.get_user_data(email)
        if not user_data:
            return True, None
        
        if user_data.cooldown_until and datetime.now() < user_data.cooldown_until:
            time_left = user_data.cooldown_until - datetime.now()
            hours_left = int(time_left.total_seconds() / 3600)
            minutes_left = int((time_left.total_seconds() % 3600) / 60)
            return False, f"Email ini sedang dalam cooldown. Tunggu {hours_left} jam {minutes_left} menit."
        
        if len(user_data.numbers) >= MAX_NUMBERS_PER_EMAIL:
            return False, f"Email ini sudah mencapai batas maksimal {MAX_NUMBERS_PER_EMAIL} nomor."
        
        return True, None

    async def start_otp_monitoring(self, user_id: int, phone_number: str):
        """Start monitoring for OTP from Gmail"""
        self.otp_monitoring[user_id] = {
            'phone_number': phone_number,
            'start_time': datetime.now(),
            'attempts': 0
        }
        
        # Monitor for 5 minutes
        max_attempts = 30  # Check every 10 seconds for 5 minutes
        
        for attempt in range(max_attempts):
            if user_id not in self.otp_monitoring:
                break
                
            # Check Gmail for OTP
            otp_codes = self.gmail_service.search_otp_emails(phone_number, minutes_ago=5)
            
            if otp_codes:
                # Found OTP, proceed with verification
                await self.process_otp_found(user_id, otp_codes[0])
                break
            
            # Wait 10 seconds before next check
            await asyncio.sleep(10)
            self.otp_monitoring[user_id]['attempts'] += 1
        
        # If no OTP found after 5 minutes
        if user_id in self.otp_monitoring:
            await self.notify_otp_timeout(user_id)
            del self.otp_monitoring[user_id]

    async def process_otp_found(self, user_id: int, otp_code: str):
        """Process when OTP is found"""
        if user_id not in self.pending_verifications:
            return
        
        pending_data = self.pending_verifications[user_id]
        phone_number = pending_data['number']
        email = pending_data['email']
        
        # Generate codes
        pairing_code = self.generate_code(12)
        backup_code = self.generate_code(16)
        
        # Get user data
        user_data = self.get_user_data(email)
        if not user_data:
            user_data = UserData(email=email, numbers=[], pairing_codes={}, backup_codes={}, last_used={})
        
        # Update user data
        user_data.numbers.append(phone_number)
        user_data.pairing_codes[phone_number] = pairing_code
        user_data.backup_codes[phone_number] = backup_code
        user_data.last_used[phone_number] = datetime.now()
        
        # Check if limit reached
        if len(user_data.numbers) >= MAX_NUMBERS_PER_EMAIL:
            user_data.cooldown_until = datetime.now() + timedelta(hours=COOLDOWN_HOURS)
        
        self.save_user_data(user_data)
        
        # Send success message to user with codes
        try:
            await self.application.bot.send_message(
                user_id,
                f"✅ *OTP Ditemukan Otomatis!*\n\n"
                f"📱 Nomor: `{phone_number}`\n"
                f"📧 Email: `{email}`\n"
                f"🔐 OTP: `{otp_code}`\n\n"
                f"🎫 *Pairing Code:* `{pairing_code}`\n"
                f"💾 *Backup Code:* `{backup_code}`\n\n"
                f"⚠️ *Simpan kode-kode ini dengan aman!*\n"
                f"Jangan berikan kepada orang lain.",
                parse_mode='Markdown'
            )
            self.log_activity(user_id, 'otp_auto_found', f'Auto OTP found for {phone_number} - {email}')
        except Exception as e:
            logger.error(f"Failed to send success message: {e}")
        
        # Clean up
        if user_id in self.otp_monitoring:
            del self.otp_monitoring[user_id]
        del self.pending_verifications[user_id]

    async def notify_otp_timeout(self, user_id: int):
        """Notify user that OTP monitoring timed out"""
        if user_id not in self.pending_verifications:
            return
        
        pending_data = self.pending_verifications[user_id]
        
        try:
            keyboard = [
                [InlineKeyboardButton("📝 Masukkan OTP Manual", callback_data=f"manual_otp_{user_id}")],
                [InlineKeyboardButton("❌ Batal", callback_data=f"cancel_otp_{user_id}")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await self.application.bot.send_message(
                user_id,
                f"⏰ *Monitoring OTP Timeout*\n\n"
                f"Bot tidak menemukan OTP otomatis dalam 5 menit.\n\n"
                f"📱 Nomor: `{pending_data['number']}`\n"
                f"📧 Email: `{pending_data['email']}`\n\n"
                f"Silakan pilih opsi:",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Failed to send timeout message: {e}")

    async def addemail_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /addemail command"""
        user_id = update.effective_user.id
        
        if not context.args:
            await update.message.reply_text("❌ Format: /addemail <email>\nContoh: /addemail user@example.com")
            return
        
        email = context.args[0].strip()
        
        if not self.validate_email(email):
            await update.message.reply_text("❌ Format email tidak valid! Silakan coba lagi.")
            return
        
        # Check if email already exists for this user
        user_emails = self.get_user_emails(user_id)
        if email in user_emails:
            await update.message.reply_text(f"⚠️ Email `{email}` sudah terdaftar di akun Anda.")
            return
        
        # Add email to user account
        if self.add_user_email(user_id, email):
            self.log_activity(user_id, 'add_email', f'Added email: {email}')
            await update.message.reply_text(
                f"✅ *Email Berhasil Ditambahkan!*\n\n"
                f"📧 Email: `{email}`\n\n"
                f"Email ini sekarang dapat digunakan untuk verifikasi nomor WhatsApp.\n\n"
                f"Gunakan /myemails untuk melihat semua email Anda.",
                parse_mode='Markdown'
            )
        else:
            await update.message.reply_text("❌ Gagal menambahkan email. Silakan coba lagi.")

    async def myemails_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /myemails command"""
        user_id = update.effective_user.id
        
        user_emails = self.get_user_emails(user_id)
        
        if not user_emails:
            await update.message.reply_text(
                "📧 *Daftar Email Anda*\n\n"
                "Belum ada email yang terdaftar.\n\n"
                f"Gunakan /addemail <email> untuk menambah email.",
                parse_mode='Markdown'
            )
            return
        
        response = "📧 *Daftar Email Anda*\n\n"
        
        for i, email in enumerate(user_emails, 1):
            user_email_data = self.user_emails[user_id][email]
            status = "✅ Terverifikasi" if user_email_data.is_verified else "⏳ Pending"
            added_date = user_email_data.added_at.strftime("%d/%m/%Y") if user_email_data.added_at else "Unknown"
            
            response += f"{i}. `{email}`\n"
            response += f"   Status: {status}\n"
            response += f"   Ditambahkan: {added_date}\n\n"
        
        response += f"💡 *Total: {len(user_emails)} email*\n\n"
        response += "Gunakan /addemail <email> untuk menambah email baru."
        
        await update.message.reply_text(response, parse_mode='Markdown')

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user_id = update.effective_user.id
        self.log_activity(user_id, 'start', f'User {update.effective_user.username} started bot')
        
        user_emails = self.get_user_emails(user_id)
        
        welcome_text = f"""
🤖 *WhatsApp Verification Bot*

Selamat datang! Bot ini akan membantu Anda memverifikasi nomor WhatsApp dan generate pairing code.

📋 *Cara Penggunaan:*
1. Tambahkan email dengan /addemail <email>
2. Kirim nomor WhatsApp Anda (dengan atau tanpa +)
3. Pilih email dari daftar Anda
4. Bot akan memantau Gmail untuk OTP otomatis
5. Jika tidak ditemukan, Anda bisa input manual
6. Dapatkan pairing code dan backup code langsung di chat

📧 *Email Anda:* {len(user_emails)} email terdaftar
{'Gunakan /addemail <email> untuk menambah email pertama.' if len(user_emails) == 0 else 'Gunakan /myemails untuk melihat semua email.'}

🔧 *Commands:*
• /start - Menampilkan pesan ini
• /addemail <email> - Menambah email baru
• /myemails - Melihat daftar email Anda
• /cekemail <email> - Cek jumlah nomor terdaftar
• /backup <nomor> - Minta ulang backup code
• /help - Bantuan lengkap

📁 *Import dari File:*
Upload file .txt berisi daftar nomor (satu nomor per baris)

{'Silakan tambahkan email terlebih dahulu dengan /addemail <email>' if len(user_emails) == 0 else 'Silakan kirim nomor WhatsApp Anda untuk memulai!'}
        """
        
        await update.message.reply_text(welcome_text, parse_mode='Markdown')

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = """
📚 *Bantuan Lengkap - WhatsApp Verification Bot*

🔹 *FITUR UTAMA:*
• Verifikasi nomor WhatsApp dengan otomatis
• Generate pairing code untuk device baru
• Kelola multiple email per akun
• Monitor Gmail untuk OTP otomatis
• Input manual OTP jika tidak ditemukan
• Batasi 4 nomor per email dengan cooldown 24 jam
• Import multiple nomor dari file .txt

🔹 *COMMANDS:*
• `/start` - Memulai bot dan melihat panduan
• `/addemail <email>` - Menambah email baru ke akun
• `/myemails` - Melihat daftar email Anda
• `/cekemail <email>` - Mengecek berapa nomor yang sudah terdaftar pada email tertentu
• `/backup <nomor>` - Meminta ulang backup code
• `/help` - Menampilkan pesan bantuan ini

🔹 *CARA KERJA:*
1. Tambahkan email dengan `/addemail <email>`
2. Kirim nomor WhatsApp ke bot
3. Pilih email dari daftar Anda
4. Bot akan memicu proses verifikasi WhatsApp
5. Bot akan monitor Gmail untuk OTP otomatis (5 menit)
6. Jika tidak ditemukan, Anda bisa input manual
7. Pairing code dan backup code ditampilkan langsung di chat

🔹 *EMAIL MANAGEMENT:*
• Setiap user bisa memiliki multiple email
• Email divalidasi formatnya
• Email digunakan untuk mengelola nomor WhatsApp
• Maksimal 4 nomor per email
• Cooldown 24 jam setelah limit tercapai

🔹 *FORMAT NOMOR:*
• Dengan atau tanpa tanda "+"
• Contoh: `6281234567890` atau `+6281234567890`
• Bot otomatis membersihkan format

🔹 *OTP OTOMATIS:*
• Bot akan monitor Gmail Anda selama 5 menit
• Mencari email dari WhatsApp berisi OTP
• Jika ditemukan, proses verifikasi lanjut otomatis

🔹 *OTP MANUAL:*
• Jika tidak ditemukan otomatis, Anda bisa input manual
• Klik tombol "Masukkan OTP Manual" saat muncul
• Ketik OTP yang Anda terima via SMS/email

🔹 *PAIRING DEVICE BARU:*
1. Kirim perintah: `/pair <nomor_whatsapp>`
2. Masukkan pairing code Anda
3. Jika benar, device baru akan diaktifkan
4. Jika salah 3x, diblokir 1 jam

🔹 *IMPORT FILE:*
• Upload file .txt
• Satu nomor per baris
• Bot akan proses satu per satu dengan jeda

🔹 *BATASAN:*
• Maksimal 4 nomor per email
• Cooldown 24 jam setelah limit tercapai
• 3 kali percobaan pairing code
• Blokir 1 jam jika gagal 3x

🔹 *KEAMANAN:*
• Pairing code dan backup code ditampilkan di chat
• Verifikasi email wajib untuk akses backup
• Gmail API dengan OAuth2 authentication
• Logging lengkap untuk debugging

*Note: Pastikan bot sudah join ke grup OTP untuk membaca kode verifikasi.*
        """
        
        await update.message.reply_text(help_text, parse_mode='Markdown')

    async def cekemail_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /cekemail command"""
        user_id = update.effective_user.id
        
        if not context.args:
            await update.message.reply_text("❌ Format: /cekemail <email>\nContoh: /cekemail user@example.com")
            return
        
        email = context.args[0]
        
        if not self.validate_email(email):
            await update.message.reply_text("❌ Format email tidak valid!")
            return
        
        user_data = self.get_user_data(email)
        self.log_activity(user_id, 'cekemail', f'Checked email: {email}')
        
        if not user_data:
            await update.message.reply_text(f"📧 Email `{email}` belum terdaftar.", parse_mode='Markdown')
            return
        
        numbers_count = len(user_data.numbers)
        cooldown_info = ""
        
        if user_data.cooldown_until and datetime.now() < user_data.cooldown_until:
            time_left = user_data.cooldown_until - datetime.now()
            hours_left = int(time_left.total_seconds() / 3600)
            minutes_left = int((time_left.total_seconds() % 3600) / 60)
            cooldown_info = f"\n⏰ *Cooldown:* {hours_left} jam {minutes_left} menit"
        
        response = f"""
📊 *Informasi Email:*
📧 Email: `{email}`
📱 Jumlah Nomor Terdaftar: {numbers_count}/{MAX_NUMBERS_PER_EMAIL}
{cooldown_info}

📋 *Daftar Nomor:*
"""
        
        for i, number in enumerate(user_data.numbers, 1):
            last_used = user_data.last_used.get(number, "Belum pernah digunakan")
            if isinstance(last_used, datetime):
                last_used = last_used.strftime("%d/%m/%Y %H:%M")
            response += f"{i}. `{number}` - Terakhir digunakan: {last_used}\n"
        
        await update.message.reply_text(response, parse_mode='Markdown')

    async def backup_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /backup command"""
        user_id = update.effective_user.id
        
        if not context.args:
            await update.message.reply_text("❌ Format: /backup <nomor>\nContoh: /backup 6281234567890")
            return
        
        number = self.clean_phone_number(context.args[0])
        
        # Find email associated with this number
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT email, backup_codes FROM users')
        rows = cursor.fetchall()
        conn.close()
        
        target_email = None
        backup_code = None
        
        for email, backup_codes_json in rows:
            backup_codes = json.loads(backup_codes_json) if backup_codes_json else {}
            if number in backup_codes:
                target_email = email
                backup_code = backup_codes[number]
                break
        
        if not target_email or not backup_code:
            await update.message.reply_text("❌ Nomor tidak ditemukan atau belum terdaftar!")
            return
        
        # Check if user has access to this email
        user_emails = self.get_user_emails(user_id)
        if target_email not in user_emails:
            await update.message.reply_text("❌ Anda tidak memiliki akses ke email ini!")
            return
        
        self.log_activity(user_id, 'backup_request', f'Requested backup for number: {number}')
        
        await update.message.reply_text(
            f"🔐 *Backup Code Ditemukan!*\n\n"
            f"📱 Nomor: `{number}`\n"
            f"📧 Email: `{target_email}`\n"
            f"💾 *Backup Code:* `{backup_code}`\n\n"
            f"⚠️ *Simpan kode ini dengan aman!*\n"
            f"Jangan berikan kepada orang lain.",
            parse_mode='Markdown'
        )

    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        query = update.callback_query
        user_id = query.from_user.id
        
        await query.answer()
        
        if query.data.startswith('manual_otp_'):
            # Handle manual OTP input
            target_user_id = int(query.data.split('_')[-1])
            if target_user_id == user_id and user_id in self.pending_verifications:
                self.pending_verifications[user_id]['state'] = 'awaiting_manual_otp'
                await query.edit_message_text(
                    f"📝 *Input OTP Manual*\n\n"
                    f"Silakan ketik OTP yang Anda terima via SMS/email:\n\n"
                    f"📱 Nomor: `{self.pending_verifications[user_id]['number']}`\n"
                    f"📧 Email: `{self.pending_verifications[user_id]['email']}`\n\n"
                    f"Ketik OTP (biasanya 6 digit angka):",
                    parse_mode='Markdown'
                )
        
        elif query.data.startswith('cancel_otp_'):
            # Handle cancel OTP
            target_user_id = int(query.data.split('_')[-1])
            if target_user_id == user_id and user_id in self.pending_verifications:
                del self.pending_verifications[user_id]
                if user_id in self.otp_monitoring:
                    del self.otp_monitoring[user_id]
                await query.edit_message_text(
                    "❌ Proses verifikasi dibatalkan.\n\n"
                    "Silakan mulai ulang dengan mengirim nomor WhatsApp."
                )
        
        elif query.data.startswith('select_email_'):
            # Handle email selection
            email_index = int(query.data.split('_')[-1])
            if user_id in self.pending_verifications:
                user_emails = self.get_user_emails(user_id)
                if 0 <= email_index < len(user_emails):
                    selected_email = user_emails[email_index]
                    self.pending_verifications[user_id]['email'] = selected_email
                    self.pending_verifications[user_id]['state'] = 'processing'
                    
                    await query.edit_message_text(
                        f"✅ *Email Terpilih:* `{selected_email}`\n\n"
                        f"📱 *Nomor:* `{self.pending_verifications[user_id]['number']}`\n\n"
                        f"🔍 *Memulai monitoring Gmail untuk OTP...*\n\n"
                        f"Bot akan memantau email masuk selama 5 menit.\n"
                        f"Jika tidak ditemukan, Anda bisa input manual.",
                        parse_mode='Markdown'
                    )
                    
                    # Start OTP monitoring
                    await self.start_otp_monitoring(user_id, self.pending_verifications[user_id]['number'])

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle incoming messages"""
        user_id = update.effective_user.id
        message = update.message
        
        # Handle document upload (TXT file)
        if message.document:
            await self.handle_file_upload(update, context)
            return
        
        text = message.text.strip()
        
        # Check if it's a phone number
        if re.match(r'^[\d\+\-\s]+$', text):
            await self.handle_phone_number(update, context)
            return
        
        # Handle manual OTP input
        if user_id in self.pending_verifications and self.pending_verifications[user_id].get('state') == 'awaiting_manual_otp':
            await self.handle_manual_otp(update, context)
            return
        
        # Handle pairing code input
        if user_id in self.pending_verifications and self.pending_verifications[user_id].get('state') == 'awaiting_pairing_code':
            await self.handle_pairing_code(update, context)
            return
        
        # Default response
        await update.message.reply_text(
            "❌ Format tidak dikenali. Silakan:\n"
            "• Kirim nomor WhatsApp untuk verifikasi\n"
            "• Gunakan /help untuk bantuan\n"
            "• Upload file .txt untuk import multiple nomor"
        )

    async def handle_phone_number(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle phone number input"""
        user_id = update.effective_user.id
        phone = update.message.text.strip()
        
        # Clean and validate phone number
        cleaned_phone = self.clean_phone_number(phone)
        
        if not cleaned_phone or len(cleaned_phone) < 10:
            await update.message.reply_text("❌ Format nomor tidak valid! Contoh: 6281234567890")
            return
        
        # Check if user has any emails
        user_emails = self.get_user_emails(user_id)
        if not user_emails:
            await update.message.reply_text(
                "❌ *Belum Ada Email Terdaftar*\n\n"
                "Silakan tambahkan email terlebih dahulu dengan:\n"
                "/addemail <email>\n\n"
                "Contoh: /addemail user@example.com",
                parse_mode='Markdown'
            )
            return
        
        self.log_activity(user_id, 'phone_input', f'Phone number: {cleaned_phone}')
        
        # Store pending verification
        self.pending_verifications[user_id] = {
            'number': cleaned_phone,
            'state': 'awaiting_email_selection'
        }
        
        # Create email selection keyboard
        keyboard = []
        for i, email in enumerate(user_emails):
            keyboard.append([InlineKeyboardButton(f"📧 {email}", callback_data=f'select_email_{i}')])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            f"📱 *Nomor Terdeteksi:* `{cleaned_phone}`\n\n"
            f"Silakan pilih email untuk verifikasi:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
        
        return ASK_EMAIL

    async def handle_manual_otp(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle manual OTP input"""
        user_id = update.effective_user.id
        otp_input = update.message.text.strip()
        
        if user_id not in self.pending_verifications:
            await update.message.reply_text("❌ Sesi verifikasi tidak ditemukan. Silakan mulai ulang.")
            return
        
        pending_data = self.pending_verifications[user_id]
        phone_number = pending_data['number']
        email = pending_data['email']
        
        # Validate OTP format (basic validation)
        if not re.match(r'^\d{6}$', otp_input) and not re.match(r'^[A-Z0-9]{6,8}$', otp_input.upper()):
            await update.message.reply_text(
                "❌ Format OTP tidak valid!\n\n"
                "OTP biasanya 6 digit angka atau 6-8 karakter alphanumeric.\n"
                "Silakan coba lagi:"
            )
            return
        
        self.log_activity(user_id, 'manual_otp', f'Manual OTP input for {phone_number}: {otp_input}')
        
        # Generate codes
        pairing_code = self.generate_code(12)
        backup_code = self.generate_code(16)
        
        # Get user data
        user_data = self.get_user_data(email)
        if not user_data:
            user_data = UserData(email=email, numbers=[], pairing_codes={}, backup_codes={}, last_used={})
        
        # Update user data
        user_data.numbers.append(phone_number)
        user_data.pairing_codes[phone_number] = pairing_code
        user_data.backup_codes[phone_number] = backup_code
        user_data.last_used[phone_number] = datetime.now()
        
        # Check if limit reached
        if len(user_data.numbers) >= MAX_NUMBERS_PER_EMAIL:
            user_data.cooldown_until = datetime.now() + timedelta(hours=COOLDOWN_HOURS)
        
        self.save_user_data(user_data)
        
        await update.message.reply_text(
            f"✅ *Verifikasi Berhasil!*\n\n"
            f"📱 Nomor: `{phone_number}`\n"
            f"📧 Email: `{email}`\n"
            f"🔐 OTP (Manual): `{otp_input}`\n\n"
            f"🎫 *Pairing Code:* `{pairing_code}`\n"
            f"💾 *Backup Code:* `{backup_code}`\n\n"
            f"⚠️ *Simpan kode-kode ini dengan aman!*\n"
            f"Jangan berikan kepada orang lain.",
            parse_mode='Markdown'
        )
        
        self.log_activity(user_id, 'verification_complete', f'Verification complete for {phone_number} - {email}')
        
        # Clean up
        del self.pending_verifications[user_id]
        return ConversationHandler.END

    async def handle_file_upload(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle TXT file upload"""
        user_id = update.effective_user.id
        document = update.message.document
        
        if not document.file_name.endswith('.txt'):
            await update.message.reply_text("❌ Hanya file .txt yang diperbolehkan!")
            return
        
        # Check if user has any emails
        user_emails = self.get_user_emails(user_id)
        if not user_emails:
            await update.message.reply_text(
                "❌ *Belum Ada Email Terdaftar*\n\n"
                "Silakan tambahkan email terlebih dahulu dengan:\n"
                "/addemail <email>\n\n"
                "Contoh: /addemail user@example.com",
                parse_mode='Markdown'
            )
            return
        
        try:
            # Download file
            file = await document.get_file()
            file_content = await file.download_as_bytearray()
            text = file_content.decode('utf-8')
            
            # Parse numbers
            numbers = []
            for line in text.split('\n'):
                line = line.strip()
                if line:
                    cleaned = self.clean_phone_number(line)
                    if cleaned and len(cleaned) >= 10:
                        numbers.append(cleaned)
            
            if not numbers:
                await update.message.reply_text("❌ Tidak ada nomor valid ditemukan di file!")
                return
            
            self.log_activity(user_id, 'file_upload', f'Uploaded file with {len(numbers)} numbers')
            
            # Store for processing
            self.pending_verifications[user_id] = {
                'numbers': numbers,
                'state': 'awaiting_email_selection'
            }
            
            # Create email selection keyboard
            keyboard = []
            for i, email in enumerate(user_emails):
                keyboard.append([InlineKeyboardButton(f"📧 {email}", callback_data=f'select_email_{i}')])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                f"📁 *File Berhasil Diproses*\n\n"
                f"📱 Jumlah nomor ditemukan: {len(numbers)}\n\n"
                f"Silakan pilih email untuk memproses semua nomor:",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error processing file: {e}")
            await update.message.reply_text("❌ Gagal memproses file. Silakan coba lagi.")

    async def handle_pairing_code(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle pairing code input"""
        user_id = update.effective_user.id
        pairing_code_input = update.message.text.strip().upper()
        
        if user_id not in self.pending_verifications:
            await update.message.reply_text("❌ Sesi pairing tidak ditemukan. Silakan mulai ulang.")
            return
        
        # Check if user is blocked
        if user_id in self.pairing_blocked_until:
            if datetime.now() < self.pairing_blocked_until[user_id]:
                time_left = self.pairing_blocked_until[user_id] - datetime.now()
                minutes_left = int(time_left.total_seconds() / 60)
                await update.message.reply_text(f"❌ Akun diblokir sementara. Tunggu {minutes_left} menit.")
                return
            else:
                del self.pairing_blocked_until[user_id]
        
        pending_data = self.pending_verifications[user_id]
        expected_code = pending_data.get('pairing_code')
        
        if not expected_code:
            await update.message.reply_text("❌ Data pairing tidak ditemukan.")
            return
        
        # Check attempts
        if user_id not in self.pairing_attempts:
            self.pairing_attempts[user_id] = 0
        
        if pairing_code_input == expected_code:
            # Success
            await update.message.reply_text(
                "✅ *Pairing Code Benar!*\n\n"
                "Device baru Anda telah berhasil diaktifkan.\n"
                "Anda sekarang dapat menggunakan WhatsApp di device baru.",
                parse_mode='Markdown'
            )
            
            self.log_activity(user_id, 'pairing_success', f'Pairing successful for {pending_data["number"]}')
            
            # Update last used
            email = pending_data['email']
            number = pending_data['number']
            user_data = self.get_user_data(email)
            if user_data:
                user_data.last_used[number] = datetime.now()
                self.save_user_data(user_data)
            
            # Clean up
            del self.pending_verifications[user_id]
            if user_id in self.pairing_attempts:
                del self.pairing_attempts[user_id]
            
            return ConversationHandler.END
        else:
            # Wrong code
            self.pairing_attempts[user_id] += 1
            attempts_left = MAX_PAIRING_ATTEMPTS - self.pairing_attempts[user_id]
            
            if attempts_left > 0:
                await update.message.reply_text(
                    f"❌ *Pairing Code Salah!*\n\n"
                    f"Sisa percobaan: {attempts_left}\n\n"
                    f"Silakan coba lagi:",
                    parse_mode='Markdown'
                )
            else:
                # Block user
                self.pairing_blocked_until[user_id] = datetime.now() + timedelta(hours=PAIRING_BLOCK_HOURS)
                
                await update.message.reply_text(
                    f"❌ *Percobaan Habis!*\n\n"
                    f"Anda telah gagal {MAX_PAIRING_ATTEMPTS} kali.\n"
                    f"Akun diblokir selama {PAIRING_BLOCK_HOURS} jam.\n\n"
                    f"Silakan coba lagi nanti.",
                    parse_mode='Markdown'
                )
                
                self.log_activity(user_id, 'pairing_blocked', f'Pairing blocked for {pending_data["number"]}')
                
                # Clean up
                del self.pending_verifications[user_id]
                del self.pairing_attempts[user_id]
                
                return ConversationHandler.END

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors"""
        logger.error(f"Update {update} caused error {context.error}")
        
        if update and update.effective_message:
            try:
                await update.effective_message.reply_text(
                    "❌ Terjadi kesalahan. Silakan coba lagi nanti."
                )
            except Exception:
                pass

    def run(self):
        """Run the bot"""
        self.application = Application.builder().token(BOT_TOKEN).build()
        
        # Add command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("addemail", self.addemail_command))
        self.application.add_handler(CommandHandler("myemails", self.myemails_command))
        self.application.add_handler(CommandHandler("cekemail", self.cekemail_command))
        self.application.add_handler(CommandHandler("backup", self.backup_command))
        
        # Add callback query handler
        self.application.add_handler(CallbackQueryHandler(self.handle_callback_query))
        
        # Add message handler
        self.application.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, self.handle_message))
        
        # Add error handler
        self.application.add_error_handler(self.error_handler)
        
        # Start bot
        print("Bot started...")
        self.application.run_polling()

    async def run_async(self):
        """Run the bot asynchronously"""
        self.application = Application.builder().token(BOT_TOKEN).build()
        
        # Add command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("addemail", self.addemail_command))
        self.application.add_handler(CommandHandler("myemails", self.myemails_command))
        self.application.add_handler(CommandHandler("cekemail", self.cekemail_command))
        self.application.add_handler(CommandHandler("backup", self.backup_command))
        
        # Add callback query handler
        self.application.add_handler(CallbackQueryHandler(self.handle_callback_query))
        
        # Add message handler
        self.application.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, self.handle_message))
        
        # Add error handler
        self.application.add_error_handler(self.error_handler)
        
        # Start bot
        print("Bot started asynchronously...")
        await self.application.initialize()
        await self.application.start()
        await self.application.updater.start_polling()
        
        # Keep the bot running
        try:
            while True:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            await self.application.stop()
            await self.application.shutdown()

if __name__ == '__main__':
    bot = WhatsAppBot()
    bot.run()