import secrets
import string
from datetime import datetime


class CryptoManager:
    def __init__(self):
        self.supported_currencies = ['USDT_TON', 'USDT_TRC20', 'BTC', 'ETH']

    def generate_deposit_address(self, user_id, currency):
        """Генерация уникального адреса для депозита"""
        if currency not in self.supported_currencies:
            return None

        # Для демо-версии генерируем псевдо-адреса
        # В реальной системе здесь будет интеграция с крипто-кошельками

        if currency == 'USDT_TON':
            # Генерация TON адреса (формат: EQC...)
            prefix = "EQC"
            random_part = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(48))
            return f"{prefix}{random_part}"

        elif currency == 'USDT_TRC20':
            # Генерация TRON адреса (формат: T...)
            prefix = "T"
            random_part = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(33))
            return f"{prefix}{random_part}"

        elif currency == 'BTC':
            # Генерация BTC адреса (формат: bc1... или 1...)
            prefix = "bc1"
            random_part = ''.join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(39))
            return f"{prefix}{random_part}"

        elif currency == 'ETH':
            # Генерация ETH адреса (формат: 0x...)
            prefix = "0x"
            random_part = ''.join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(40))
            return f"{prefix}{random_part}"

    def validate_withdrawal_address(self, currency, address):
        """Валидация адреса для вывода"""
        if currency not in self.supported_currencies:
            return False

        # Базовая валидация формата адреса
        if currency == 'USDT_TON':
            return address.startswith('EQC') and len(address) == 48

        elif currency == 'USDT_TRC20':
            return address.startswith('T') and len(address) == 34

        elif currency == 'BTC':
            return (address.startswith('1') or address.startswith('3') or address.startswith('bc1'))

        elif currency == 'ETH':
            return address.startswith('0x') and len(address) == 42

        return False

    def get_currency_info(self, currency):
        """Информация о валюте"""
        info = {
            'USDT_TON': {
                'name': 'USDT (TON)',
                'network': 'TON',
                'min_deposit': 10.0,
                'min_withdrawal': 10.0,
                'withdrawal_fee': 1.0
            },
            'USDT_TRC20': {
                'name': 'USDT (TRC20)',
                'network': 'TRON',
                'min_deposit': 10.0,
                'min_withdrawal': 10.0,
                'withdrawal_fee': 1.0
            },
            'BTC': {
                'name': 'Bitcoin',
                'network': 'Bitcoin',
                'min_deposit': 0.001,
                'min_withdrawal': 0.002,
                'withdrawal_fee': 0.0005
            },
            'ETH': {
                'name': 'Ethereum',
                'network': 'Ethereum',
                'min_deposit': 0.01,
                'min_withdrawal': 0.02,
                'withdrawal_fee': 0.005
            }
        }
        return info.get(currency)

    def calculate_withdrawal_fee(self, currency, amount):
        """Расчет комиссии на вывод"""
        currency_info = self.get_currency_info(currency)
        if currency_info:
            return min(currency_info['withdrawal_fee'], amount * 0.1)  # Максимум 10%
        return amount * 0.03  # 3% по умолчанию