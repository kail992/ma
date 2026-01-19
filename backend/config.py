import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Безопасность
    SECRET_KEY = os.getenv('SECRET_KEY', 'change-this-in-production')
    DATABASE_URL = os.getenv('DATABASE_URL', 'carshare.db')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

    DEBUG = False
    TESTING = False

    BOT_USERNAME = "carsheriodbot"  # например: "CarShareDeliBot"
    BOT_LINK = f"https://t.me/{BOT_USERNAME}"

    # Настройки реферальной системы
    REFERRAL_ENABLED = True
    MIN_WITHDRAWAL_REFERRAL = 1.0  # Минимальная сумма для вывода реферальных средств

    NOWPAYMENTS_API_KEY = "C54GBJB-K1K4VFJ-GP9BX0P-SET0QZ0"
    NOWPAYMENTS_API_URL = "https://api.nowpayments.io/v1"

    # Telegram Bot
    BOT_TOKEN = os.getenv('BOT_TOKEN', '')
    BOT_USERNAME = os.getenv('BOT_USERNAME', '')
    ADMIN_USER_ID = int(os.getenv('ADMIN_USER_ID', 0))

    # Server
    SERVER_URL = os.getenv('SERVER_URL', 'https://carsharedeli.ru')

    # Настройки комиссий
    WITHDRAWAL_FEE = 0.03
    SALE_FEE = 0.05

    # Настройки крипто-платежей
    CRYPTO_CONFIG = {
        'usdt_trc20': {'network': 'TRON', 'min_amount': 10.0},
        'usdt_ton': {'network': 'TON', 'min_amount': 10.0},
        'usdt_bep20': {'network': 'BSC', 'min_amount': 10.0},
        'trx': {'network': 'TRON', 'min_amount': 10.0},
        'ton': {'network': 'TON', 'min_amount': 10.0}
    }