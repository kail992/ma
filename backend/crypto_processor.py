import os
import requests
from datetime import datetime, timedelta
import time
from config import Config
import json


class CryptoProcessor:
    def __init__(self):
        self.api_key = Config.NOWPAYMENTS_API_KEY
        self.base_url = Config.NOWPAYMENTS_API_URL

        print(f"🔧 CryptoProcessor initialized with API key: {self.api_key}")
        print(f"🔧 API URL: {self.base_url}")
        print(f"🔧 Server URL: {Config.SERVER_URL}")

        if not self.api_key:
            print("❌ NowPayments API key not configured in Config")
        else:
            print("✅ NowPayments API key loaded successfully")

    def create_payment(self, user_id, amount, currency='usdt_tron'):
        """Создание платежа в NowPayments"""
        try:
            print(f"🔄 Creating payment in NowPayments: user_id={user_id}, amount={amount}, currency={currency}")

            if not self.api_key:
                print("❌ NowPayments API key not configured")
                return {'success': False, 'error': 'NowPayments API key not configured'}

            # 🔥 ПРОВЕРКА МИНИМАЛЬНОЙ СУММЫ ДЛЯ USDT
            if currency.lower().startswith('usdt') and float(amount) < 12:
                return {
                    'success': False,
                    'error': f'Минимальная сумма для USDT: $12. Вы пытаетесь пополнить на ${amount}'
                }

            # Маппинг валют для пользователя -> NowPayments API коды
            currency_mapping = {
                # USDT сети
                'usdt_tron': 'usdttrc20',
                'usdt_ton': 'usdtton',
                'usdt_bep20': 'usdtbsc',

                # Нативные токены
                'ton': 'ton',
                'trx': 'trx',
                'btc': 'btc'
            }

            # Получаем реальный код валюты для API
            real_currency = currency_mapping.get(currency.lower())
            if not real_currency:
                return {'success': False, 'error': f'Currency {currency} not supported'}

            print(f"💰 Currency mapping: {currency} -> {real_currency}")

            payload = {
                'price_amount': float(amount),
                'price_currency': 'usd',
                'pay_currency': real_currency,
                'ipn_callback_url': f"{Config.SERVER_URL}/api/crypto/ipn",
                'order_id': f'user_{user_id}_{int(time.time())}',
                'order_description': f'Deposit for user {user_id}',
                'success_url': f"{Config.SERVER_URL}/success",
                'cancel_url': f"{Config.SERVER_URL}/cancel"
            }

            print(f"📤 Sending to NowPayments: {payload}")

            response = requests.post(
                f'{self.base_url}/payment',
                json=payload,
                headers={'x-api-key': self.api_key},
                timeout=30
            )

            print(f"📥 NowPayments response status: {response.status_code}")
            print(f"📥 NowPayments response headers: {response.headers}")

            response_text = response.text
            print(f"📥 NowPayments response body: {response_text}")

            if response.status_code == 201:
                data = response.json()
                print(f"✅ NowPayments payment created: {data}")

                # Определяем валюту для отображения пользователю
                display_currency = self.get_display_currency(real_currency)

                return {
                    'success': True,
                    'payment_id': data['payment_id'],
                    'pay_address': data['pay_address'],
                    'pay_amount': data.get('pay_amount'),  # сумма в криптовалюте
                    'pay_currency': display_currency,  # валюта для отображения (BTC, USDT, TON, TRX)
                    'price_amount': float(amount),  # сумма в USD
                    'price_currency': 'USD',  # валюта цены
                    'expiry_utc': data.get('valid_until'),
                    'pay_qr': data.get('payin_extra_id'),
                    'order_id': data.get('order_id'),
                    'status': data.get('payment_status', 'waiting'),
                    'network': data.get('network', ''),
                    'currency': currency
                }
            else:
                error_text = response.text
                print(f"❌ NowPayments API error: {response.status_code} - {error_text}")

                # Пробуем получить JSON ошибки если есть
                try:
                    error_data = response.json()
                    error_message = error_data.get('message', error_text)
                except:
                    error_message = error_text

                return {'success': False, 'error': f'Payment creation failed: {error_message}'}

        except requests.exceptions.RequestException as e:
            print(f"🌐 Network error with NowPayments: {str(e)}")
            return {'success': False, 'error': f'Network error: {str(e)}'}
        except Exception as e:
            print(f"💥 Unexpected error in create_payment: {str(e)}")
            import traceback
            print(f"💥 Traceback: {traceback.format_exc()}")
            return {'success': False, 'error': f'Internal error: {str(e)}'}

    def get_display_currency(self, currency_code):
        """Получение символа валюты для отображения пользователю"""
        currency_display = {
            'btc': 'BTC',
            'usdttrc20': 'USDT',
            'usdtton': 'USDT',
            'usdtbsc': 'USDT',
            'ton': 'TON',
            'trx': 'TRX'
        }
        return currency_display.get(currency_code, currency_code.upper())

    def get_supported_currencies(self):
        """Получение списка поддерживаемых валют с минимальными суммами"""
        return {
            'success': True,
            'currencies': [
                # USDT сети - минимальная сумма $12
                {'code': 'usdt_tron', 'name': 'USDT (TRON)', 'min_amount': 12, 'fee': '0%', 'speed': 'Быстро'},
                {'code': 'usdt_ton', 'name': 'USDT (TON)', 'min_amount': 12, 'fee': '0%', 'speed': 'Очень быстро'},
                {'code': 'usdt_bep20', 'name': 'USDT (BEP-20)', 'min_amount': 12, 'fee': '0%', 'speed': 'Быстро'},

                # Нативные токены - минимальная сумма $10
                {'code': 'ton', 'name': 'TON Coin', 'min_amount': 10, 'fee': '0%', 'speed': 'Очень быстро'},
                {'code': 'trx', 'name': 'TRON (TRX)', 'min_amount': 10, 'fee': '0%', 'speed': 'Быстро'},
                {'code': 'btc', 'name': 'Bitcoin (BTC)', 'min_amount': 10, 'fee': '0%', 'speed': 'Медленно'}
            ]
        }


# Создаем экземпляр процессора
crypto_processor = CryptoProcessor()