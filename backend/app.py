import logging
from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
import os
from datetime import datetime, timedelta
from crypto_processor import CryptoProcessor
import requests
import json
import logging
from logging.handlers import RotatingFileHandler
import os
import sqlite3
from flask import Flask, request, jsonify, send_from_directory, send_file, abort

# Создаем папку для логов
log_dir = '/var/log/carshare'
os.makedirs(log_dir, exist_ok=True)


crypto_processor = CryptoProcessor()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Создаем приложение Flask
app = Flask(__name__)
CORS(app, origins=['https://carsharedeli.ru', 'http://localhost:3000'], supports_credentials=True)

# ОТКЛЮЧАЕМ КЭШИРОВАНИЕ СТАТИКИ
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
app.config['TEMPLATES_AUTO_RELOAD'] = True

# Отключаем кэш для статических файлов
@app.after_request
def add_header(response):
    # Для всех статических файлов (.js, .css, .html)
    if request.path.endswith(('.js', '.css', '.html')):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response

# Включаем CORS только для продакшена
CORS(app, resources={
    r"/api/*": {
        "origins": [
            "https://carsharedeli.ru",
            "https://web.telegram.org"
        ],
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type"]
    }
})

# Импортируем ВСЕ компоненты ПОСЛЕ создания app
from config import Config
from database import Database
from crypto import CryptoManager
from admin import AdminManager

app.config.from_object(Config)

# Инициализируем компоненты
db = Database()
crypto_manager = CryptoManager()
admin_manager = AdminManager()


def initialize_database():
    try:
        db.add_demo_cars()
        print("✅ Database initialized")
    except Exception as e:
        print(f"⚠️ Database initialization skipped: {e}")

# И вызывайте это один раз при запуске
initialize_database()
# Webhook для Telegram бота
@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        data = request.get_json()
        logging.info(f"Webhook received: {data}")

        # Обработка сообщений от пользователей
        if 'message' in data:
            message = data['message']
            chat_id = message['chat']['id']
            text = message.get('text', '')

            if text.startswith('/start'):
                welcome_text = "🚗 Добро пожаловать в CarShare!"
                logging.info(f"Would send to {chat_id}: {welcome_text}")

            elif text.startswith('/catalog'):
                logging.info(f"Would send catalog to {chat_id}")

        return jsonify({'status': 'ok'})

    except Exception as e:
        logging.error(f"Webhook error: {e}")
        return jsonify({'status': 'error'}), 500

# Serve frontend files
# Определяем путь к frontend папке
FRONTEND_PATH = os.path.join(os.path.dirname(__file__), '..', 'frontend')

# Serve frontend files
#@app.route('/')
#def serve_frontend():
#    return send_from_directory(FRONTEND_PATH, 'index.html')

# УДАЛИ эту функцию - изображения тоже через Nginx
#@app.route('/images/<path:filename>')
#def serve_images(filename):
#     return send_from_directory(os.path.join(FRONTEND_PATH, 'images'), filename)

# API Routes (остаются без изменений)
@app.route('/api/cars')
def get_cars():
    category = request.args.get('category', 'all')
    cars = db.get_cars(category)
    
    # Преобразуем данные для фронтенда
    cars_data = []
    for car in cars:
        car_dict = {
            'id': car['id'],
            'name': car['name'],
            'image': car['image'],
            'category': car['category'],
            'price': car['price'],
            'yield_rate': car.get('yield_rate', 1),  # Убедитесь что это поле есть
            'year': car['year'],
            'mileage': car['mileage'],
            'description': car['description'],
            'total_shares': car['total_shares'],
            'available_shares': car['available_shares'],
            'investment_days': car.get('investment_days', 30)  # И это тоже
        }
        cars_data.append(car_dict)
    
    return jsonify({'cars': cars_data})


@app.route('/api/user/simple-income', methods=['POST'])
def simple_daily_income():
    """Упрощенное начисление дохода по запросу"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')

        if not user_id:
            return jsonify({'error': 'User ID required'}), 400

        success = db.simple_daily_income(user_id)

        if success:
            return jsonify({'success': True, 'message': 'Daily income calculated'})
        else:
            return jsonify({'success': False, 'message': 'Income calculation failed'})

    except Exception as e:
        logging.error(f"Error calculating income: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/crypto/debug-currencies', methods=['GET'])
def debug_currencies():
    """Отладочный эндпоинт для проверки валют"""
    try:
        result = crypto_processor.check_available_currencies()
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/crypto/create-payment', methods=['POST'])
def create_crypto_payment():
    """Создание криптоплатежа с округлением для удобства"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        amount = data.get('amount')
        currency = data.get('currency', 'usdt_tron').lower()

        print(f"🔄 Creating crypto payment: user_id={user_id}, amount={amount}, currency={currency}")

        # Валидация
        if not user_id or not amount:
            print("❌ Validation failed: user_id or amount missing")
            return jsonify({'error': 'User ID and amount required'}), 400

        try:
            amount = float(amount)
            # 🔥 ДОПОЛНИТЕЛЬНАЯ ПРОВЕРКА МИНИМАЛЬНОЙ СУММЫ ДЛЯ USDT
            if currency.startswith('usdt') and amount < 12:
                return jsonify({
                    'error': f'Минимальная сумма для USDT: $12. Вы пытаетесь пополнить на ${amount}'
                }), 400

            if amount < 10:  # общая минимальная сумма для других валют
                return jsonify({'error': 'Minimum amount is $10'}), 400
        except (TypeError, ValueError):
            return jsonify({'error': 'Invalid amount format'}), 400

        # Маппинг старых кодов валют на новые (для обратной совместимости)
        currency_mapping = {
            'usdt': 'usdt_tron',
            'btc': 'btc',
            'eth': 'eth',
            'ton': 'ton'
        }

        # Если пришел старый код, преобразуем в новый
        mapped_currency = currency_mapping.get(currency, currency)
        print(f"💰 Currency mapping: {currency} -> {mapped_currency}")

        # Проверяем поддерживаемые валюты (новые коды)
        supported_currencies = ['usdt_tron', 'usdt_ton', 'usdt_bep20', 'ton', 'trx', 'btc']
        if mapped_currency not in supported_currencies:
            return jsonify({
                'error': f'Currency {currency} not supported. Use: USDT (TRON), USDT (TON), USDT (BEP-20), TON, TRX, BTC'
            }), 400

        # 🔥 ОКРУГЛЯЕМ сумму для удобства пользователей
        # NowPayments принимает отклонение ±0.1%, поэтому округляем до 2 знаков
        rounded_amount = round(amount, 2)
        print(f"💱 Amount rounding: {amount} → {rounded_amount} (NowPayments допускает ±0.1%)")

        # Создаем платеж в NowPayments с ОКРУГЛЕННОЙ суммой
        result = crypto_processor.create_payment(user_id, rounded_amount, mapped_currency)
        print(f"📦 NowPayments result: {result}")

        if result.get('success'):
            # Сохраняем в базу с оригинальным кодом валюты (как пришел от пользователя)
            payment_data = db.create_crypto_payment(
                user_id,
                result['payment_id'],
                rounded_amount,  # Сохраняем округленную сумму
                currency,  # Сохраняем оригинальный код
                result['pay_address']
            )

            # 🔥 ОКРУГЛЯЕМ сумму в криптовалюте для отображения
            pay_amount = result.get('pay_amount', rounded_amount)
            
            # Определяем точность округления для разных валют
            display_precision = 6  # по умолчанию
            if mapped_currency.startswith('usdt'):
                display_precision = 2  # USDT: показываем 4 знака
            elif mapped_currency == 'btc':
                display_precision = 6  # BTC: показываем 6 знаков
            elif mapped_currency in ['ton', 'trx']:
                display_precision = 4  # TON, TRX: показываем 4 знака
            
            # Округляем для отображения
            rounded_crypto_amount = round(float(pay_amount), display_precision)

            response_data = {
                'success': True,
                'payment_id': result['payment_id'],
                'address': result['pay_address'],
                'amount': rounded_crypto_amount,  # 🔥 Округленная сумма в крипте
                'original_amount': pay_amount,  # Оригинальная точная сумма
                'currency': currency,  # оригинальный код валюты
                'pay_currency': result.get('pay_currency', 'USDT'),  # символ для отображения (BTC, USDT, TON, TRX)
                'price_amount': rounded_amount,  # 🔥 Округленная сумма в USD
                'original_price_amount': amount,  # Оригинальная сумма в USD
                'price_currency': result.get('price_currency', 'USD'),  # валюта цены
                'expires': result.get('expiry_utc'),
                'note': f'Отправьте примерно {rounded_crypto_amount} {result.get("pay_currency", "USDT")} на этот адрес (±0.1% допустимо)',
                'network': result.get('network', ''),
                'tolerance_note': '✅ NowPayments принимает отклонение до ±0.1%'
            }

            # Добавляем QR код если есть
            if result.get('pay_qr'):
                response_data['qr_code'] = result['pay_qr']

            print(f"✅ Payment created successfully: {response_data['payment_id']}")
            print(f"   Display amount: {rounded_crypto_amount} {response_data['pay_currency']}")
            print(f"   Tolerance: ±0.1% accepted")
            return jsonify(response_data)

        else:
            error_msg = result.get('error', 'Unknown error from payment processor')
            print(f"❌ Payment creation failed: {error_msg}")
            return jsonify({'error': error_msg}), 400

    except Exception as e:
        print(f"💥 Server error in create_crypto_payment: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


def get_currency_display_name(currency_code):
    """Получение читаемого названия валюты"""
    display_names = {
        'usdt': 'USDT (TRON)',
        'usdt_tron': 'USDT (TRON)',
        'usdt_ton': 'USDT (TON)',
        'usdt_bep20': 'USDT (BEP-20)',
        'ton': 'TON',
        'trx': 'TRX',
        'btc': 'BTC',
        'eth': 'ETH'
    }
    return display_names.get(currency_code, currency_code.upper())


# Добавим в app.py новые маршруты:

@app.route('/api/referral/link', methods=['GET'])
def get_referral_link():
    """Получение реферальной ссылки"""
    telegram_id = request.args.get('telegram_id')
    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    user = db.get_user(int(telegram_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    link = db.get_referral_link(user['id'])
    return jsonify({'link': link})


@app.route('/api/referral/stats', methods=['GET'])
def get_referral_stats():
    """Получение статистики по рефералам"""
    telegram_id = request.args.get('telegram_id')
    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    user = db.get_user(int(telegram_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    stats = db.get_referral_stats(user['id'])
    return jsonify({'stats': stats})


@app.route('/api/referral/register', methods=['POST'])
def register_referral():
    """Регистрация реферала"""
    data = request.get_json()
    referrer_code = data.get('referrer_code')
    referred_id = data.get('referred_id')

    if not referrer_code or not referred_id:
        return jsonify({'error': 'Referrer code and referred ID required'}), 400

    # Находим ID реферера по коду
    conn = db.get_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT id FROM users WHERE referral_code = ?', (referrer_code,))
    result = cursor.fetchone()

    if not result:
        conn.close()
        return jsonify({'error': 'Invalid referral code'}), 400

    referrer_id = result[0]

    # Добавляем реферала
    success, message = db.add_referral(referrer_id, referred_id)

    if success:
        return jsonify({'success': True, 'message': message})
    else:
        return jsonify({'error': message}), 400


# Обновим метод создания пользователя для поддержки рефералов
@app.route('/api/user/create', methods=['POST'])
def create_user():
    data = request.json
    telegram_id = data.get('telegram_id')
    username = data.get('username')
    first_name = data.get('first_name')
    last_name = data.get('last_name')
    referral_code = data.get('referral_code')  # Добавляем поддержку реферального кода

    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    # Создаем/получаем пользователя
    user = db.get_or_create_user(telegram_id, username, first_name, last_name)

    # Если есть реферальный код, регистрируем реферала
    if referral_code:
        # Убираем префикс 'ref_' если есть
        if referral_code.startswith('ref_'):
            referral_code = referral_code[4:]

        # Находим реферера по коду
        conn = db.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT id FROM users WHERE referral_code = ?', (referral_code,))
        result = cursor.fetchone()

        if result:
            referrer_id = result[0]

            # Проверяем, не пытается ли пользователь стать сам себе рефералом
            if referrer_id != user['id']:
                # Добавляем реферала
                try:
                    cursor.execute('''
                                   INSERT
                                   OR IGNORE INTO referrals (referrer_id, referred_id, created_at)
                        VALUES (?, ?, CURRENT_TIMESTAMP)
                                   ''', (referrer_id, user['id']))
                    conn.commit()
                    print(f"✅ Реферал зарегистрирован: referrer_id={referrer_id}, referred_id={user['id']}")
                except sqlite3.IntegrityError:
                    print(f"⚠️ Реферал уже существует: referred_id={user['id']}")
                except Exception as e:
                    print(f"❌ Ошибка добавления реферала: {e}")

        conn.close()

    return jsonify({'user': user})


# Добавим метод в Database для регистрации по коду
def add_referral_by_code(self, referral_code, referred_id):
    """Регистрация реферала по коду"""
    conn = self.get_connection()
    cursor = conn.cursor()

    # Находим реферера по коду
    cursor.execute('SELECT id FROM users WHERE referral_code = ?', (referral_code,))
    result = cursor.fetchone()

    if not result:
        conn.close()
        return False, "Invalid referral code"

    referrer_id = result[0]

    # Добавляем реферала
    return self.add_referral(referrer_id, referred_id)


# Обновим метод покупки автомобиля для начисления реферального дохода
@app.route('/api/crypto/currencies', methods=['GET'])
def get_crypto_currencies():
    """Получение списка поддерживаемых криптовалют"""
    currencies = [
        {'code': 'btc', 'name': 'Bitcoin', 'min_amount': 10},
        {'code': 'eth', 'name': 'Ethereum', 'min_amount': 10},
        {'code': 'usdt', 'name': 'Tether (USDT)', 'min_amount': 10},
        {'code': 'ton', 'name': 'TON Coin', 'min_amount': 10},
        {'code': 'usdttron', 'name': 'USDT (TRON)', 'min_amount': 10}
    ]
    return jsonify({'currencies': currencies})


# Добавьте в app.py или routes.py
@app.route('/api/withdrawal/create', methods=['POST'])
def create_withdrawal():
    """Создание заявки на вывод с уведомлением администратору и списанием баланса"""
    try:
        data = request.get_json()
        telegram_id = data.get('telegram_id')
        username = data.get('username', 'без username')
        first_name = data.get('first_name', 'без имени')
        amount = data.get('amount')
        net_amount = data.get('net_amount')
        fee = data.get('fee', 1.00)
        address = data.get('address')
        old_balance = data.get('old_balance')  # Присылаем с фронтенда

        if not all([telegram_id, amount, address]):
            return jsonify({'error': 'Missing required fields'}), 400

        # Создаем заявку и списываем баланс в БАЗЕ ДАННЫХ
        withdrawal_id, new_balance = db.create_withdrawal_request(
            telegram_id=telegram_id,
            amount=amount,
            net_amount=net_amount,
            fee=fee,
            address=address,
            status='pending'
        )

        # Отправляем уведомление администратору
        send_withdrawal_notification_to_admin(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            amount=amount,
            net_amount=net_amount,
            fee=fee,
            address=address,
            withdrawal_id=withdrawal_id,
            old_balance=old_balance,
            new_balance=new_balance
        )

        return jsonify({
            'success': True,
            'message': 'Заявка на вывод создана',
            'withdrawal_id': withdrawal_id,
            'new_balance': new_balance  # Возвращаем новый баланс
        })

    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logging.error(f"Error creating withdrawal: {e}")
        return jsonify({'error': str(e)}), 500

def send_withdrawal_notification_to_admin(telegram_id, username, first_name, amount, 
                                         net_amount, fee, address, withdrawal_id,
                                         old_balance, new_balance):
    """Отправка уведомления администратору о выводе средств"""
    try:
        admin_chat_id = 7709387528  # ID администратора
        
        # Экранируем специальные символы для Markdown
        safe_username = username.replace('_', r'\_').replace('*', r'\*').replace('`', r'\`').replace('[', r'\[')
        safe_first_name = first_name.replace('_', r'\_').replace('*', r'\*').replace('`', r'\`').replace('[', r'\[')
        safe_address = address.replace('_', r'\_').replace('*', r'\*').replace('`', r'\`').replace('[', r'\[')
        
        # Формируем сообщение с правильным форматированием
        message = f"""⚠️ *НОВАЯ ЗАЯВКА НА ВЫВОД #{withdrawal_id}*

👤 *Пользователь:*
• ID: `{telegram_id}`
• Username: @{safe_username if username != 'без username' else 'не указан'}
• Имя: {safe_first_name}

💰 *Финансы:*
• Сумма: *${amount:.2f}*
• Комиссия: ${fee:.2f}
• К выплате: *${net_amount:.2f}*
• Баланс до: ${old_balance:.2f}
• Баланс после: ${new_balance:.2f}

🏦 *Реквизиты:*
• Адрес: `{safe_address}`
• Сеть: TON \\(USDT\\)

⏰ *Время:* {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}

🔗 *Статус:* Ожидает обработки
"""

        # Отправляем через бота
        bot_token = Config.BOT_TOKEN
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        
        payload = {
            'chat_id': admin_chat_id,
            'text': message,
            'parse_mode': 'MarkdownV2',  # Используем MarkdownV2 вместо Markdown
            'reply_markup': {
                'inline_keyboard': [[
                    {
                        'text': '✅ Подтвердить выплату',
                        'callback_data': f'approve_withdrawal_{withdrawal_id}'
                    },
                    {
                        'text': '❌ Отклонить',
                        'callback_data': f'reject_withdrawal_{withdrawal_id}'
                    }
                ]]
            }
        }

        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            logging.info(f"Уведомление администратору отправлено. ID заявки: {withdrawal_id}")
        else:
            # Пробуем отправить без форматирования если MarkdownV2 не работает
            logging.warning(f"MarkdownV2 не сработал, пробуем без форматирования...")
            payload['parse_mode'] = 'HTML'
            payload['text'] = f"""<b>НОВАЯ ЗАЯВКА НА ВЫВОД #{withdrawal_id}</b>

<b>👤 Пользователь:</b>
• ID: <code>{telegram_id}</code>
• Username: @{username if username != 'без username' else 'не указан'}
• Имя: {first_name}

<b>💰 Финансы:</b>
• Сумма: <b>${amount:.2f}</b>
• Комиссия: ${fee:.2f}
• К выплате: <b>${net_amount:.2f}</b>
• Баланс до: ${old_balance:.2f}
• Баланс после: ${new_balance:.2f}

<b>🏦 Реквизиты:</b>
• Адрес: <code>{address}</code>
• Сеть: TON (USDT)

<b>⏰ Время:</b> {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}

<b>🔗 Статус:</b> Ожидает обработки
"""
            
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                logging.info(f"Уведомление отправлено в HTML формате")
            else:
                logging.error(f"Ошибка отправки уведомления: {response.text}")
            
        return response.status_code == 200
        
    except Exception as e:
        logging.error(f"Error sending admin notification: {e}")
        return False

def send_telegram_notification(bot_token, chat_id, message):
    """Отправка уведомления в Telegram"""
    try:
        import requests
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            'chat_id': chat_id,
            'text': message,
            'parse_mode': 'Markdown'
        }
        
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print(f"✅ Уведомление отправлено администратору {chat_id}")
            return True
        else:
            print(f"❌ Ошибка отправки: {response.status_code}")
            return False
    except Exception as e:
        print(f"Error sending Telegram notification: {e}")
        return False

@app.route('/api/debug/referral/<telegram_id>', methods=['GET'])
def debug_referral(telegram_id):
    """Отладочный endpoint для проверки рефералов"""
    try:
        user = db.get_user(int(telegram_id))
        if not user:
            return jsonify({'error': 'User not found'}), 404

        conn = db.get_connection()
        cursor = conn.cursor()

        # Проверяем реферальные данные
        cursor.execute('SELECT referral_code, referral_link FROM users WHERE id = ?', (user['id'],))
        user_ref_data = cursor.fetchone()

        cursor.execute('SELECT COUNT(*) FROM referrals WHERE referrer_id = ?', (user['id'],))
        referrals_count = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM referrals WHERE referred_id = ?', (user['id'],))
        referred_count = cursor.fetchone()[0]

        conn.close()

        return jsonify({
            'user_id': user['id'],
            'referral_code': user_ref_data[0] if user_ref_data else None,
            'referral_link': user_ref_data[1] if user_ref_data else None,
            'referrals_count': referrals_count,
            'referred_count': referred_count,
            'is_referred': referred_count > 0
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Добавьте этот endpoint в app.py
@app.route('/api/bot/register', methods=['POST'])
def bot_register_user():
    """Регистрация пользователя из Telegram бота"""
    try:
        data = request.get_json()
        telegram_id = data.get('telegram_id')
        username = data.get('username')
        first_name = data.get('first_name')
        last_name = data.get('last_name')
        referral_code = data.get('referral_code')  # Код из /start ref_XXXX

        if not telegram_id:
            return jsonify({'error': 'Telegram ID required'}), 400

        print(f"🤖 Регистрация пользователя из бота: {telegram_id}, код: {referral_code}")

        # Создаем/получаем пользователя
        user = db.get_or_create_user(telegram_id, username, first_name, last_name)

        # Обработка реферального кода
        if referral_code and referral_code.startswith('ref_'):
            # Убираем префикс 'ref_'
            clean_code = referral_code[4:]

            # Находим реферера по коду
            conn = db.get_connection()
            cursor = conn.cursor()

            cursor.execute('SELECT id FROM users WHERE referral_code = ?', (clean_code,))
            result = cursor.fetchone()

            if result:
                referrer_id = result[0]

                # Проверяем, не пытается ли пользователь стать сам себе рефералом
                if referrer_id != user['id']:
                    # Добавляем реферала
                    try:
                        cursor.execute('''
                                       INSERT
                                       OR IGNORE INTO referrals (referrer_id, referred_id, created_at)
                            VALUES (?, ?, CURRENT_TIMESTAMP)
                                       ''', (referrer_id, user['id']))
                        conn.commit()
                        print(f"✅ Реферал зарегистрирован из бота: referrer_id={referrer_id}, referred_id={user['id']}")
                    except sqlite3.IntegrityError:
                        print(f"⚠️ Реферал уже существует: referred_id={user['id']}")
                    except Exception as e:
                        print(f"❌ Ошибка добавления реферала из бота: {e}")

            conn.close()

        return jsonify({
            'success': True,
            'user': user,
            'message': 'User registered successfully'
        })

    except Exception as e:
        print(f"❌ Ошибка регистрации из бота: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/debug/user/<telegram_id>', methods=['GET'])
def debug_user(telegram_id):
    """Отладочный endpoint для проверки пользователя"""
    try:
        user = db.get_user(int(telegram_id))
        if not user:
            return jsonify({'error': 'User not found'}), 404

        conn = db.get_connection()
        cursor = conn.cursor()

        # Полная информация о пользователе
        cursor.execute('''
                       SELECT u.*,
                              (SELECT COUNT(*) FROM referrals WHERE referrer_id = u.id)                 as referrals_count,
                              (SELECT COUNT(*) FROM referrals WHERE referred_id = u.id)                 as referred_count,
                              (SELECT referral_code
                               FROM users
                               WHERE id = (SELECT referrer_id FROM referrals WHERE referred_id = u.id)) as referrer_code
                       FROM users u
                       WHERE u.id = ?
                       ''', (user['id'],))

        user_data = cursor.fetchone()

        # Информация о рефералах
        cursor.execute('''
                       SELECT r.*, u.username, u.first_name, u.last_name
                       FROM referrals r
                                LEFT JOIN users u ON r.referred_id = u.id
                       WHERE r.referrer_id = ?
                       ''', (user['id'],))

        referrals = cursor.fetchall()

        cursor.execute('''
                       SELECT r.*, u.username, u.first_name, u.last_name
                       FROM referrals r
                                LEFT JOIN users u ON r.referrer_id = u.id
                       WHERE r.referred_id = ?
                       ''', (user['id'],))

        referrer_info = cursor.fetchone()

        conn.close()

        # Форматируем ответ
        result = {
            'user': {
                'id': user['id'],
                'telegram_id': user['telegram_id'],
                'username': user['username'],
                'referral_code': user.get('referral_code'),
                'referral_link': user.get('referral_link'),
                'balance': user['balance']
            },
            'stats': {
                'referrals_count': user_data[8] if user_data else 0,
                'referred_count': user_data[9] if user_data else 0,
                'referrer_code': user_data[10] if user_data else None
            },
            'referrals': [],
            'referrer': None
        }

        # Добавляем рефералов
        for ref in referrals:
            result['referrals'].append({
                'referred_id': ref[2],
                'username': ref[6],
                'first_name': ref[7],
                'last_name': ref[8],
                'has_purchased': bool(ref[4]),
                'created_at': ref[3]
            })

        # Добавляем информацию о реферере
        if referrer_info:
            result['referrer'] = {
                'referrer_id': referrer_info[1],
                'username': referrer_info[6],
                'first_name': referrer_info[7],
                'last_name': referrer_info[8]
            }

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/crypto/ipn', methods=['POST'])
def crypto_ipn():
    """Instant Payment Notification от NowPayments"""
    try:
        data = request.get_json()
        print(f"📨 NowPayments IPN received: {json.dumps(data, indent=2)}")
        
        payment_id = data.get('payment_id')
        status = data.get('payment_status')
        invoice_id = data.get('invoice_id')
        order_id = data.get('order_id')
        pay_amount = data.get('pay_amount')
        pay_currency = data.get('pay_currency')
        actually_paid = data.get('actually_paid')
        order_description = data.get('order_description')
        purchase_id = data.get('purchase_id')
        created_at = data.get('created_at')
        updated_at = data.get('updated_at')
        outcome_amount = data.get('outcome_amount')
        outcome_currency = data.get('outcome_currency')
        
        # Логируем все данные
        logging.info(f"NowPayments IPN: payment_id={payment_id}, status={status}")
        logging.info(f"Amount: {actually_paid} {pay_currency} -> {outcome_amount} {outcome_currency}")
        
        if status == 'finished':
            # Находим платеж в базе по payment_id
            conn = db.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM crypto_payments WHERE payment_id = ?', (payment_id,))
            payment = cursor.fetchone()
            
            if payment:
                payment_id_db = payment[0]
                user_id = payment[1]
                amount = payment[3]
                currency = payment[4]
                
                print(f"✅ Found payment in DB: user_id={user_id}, amount={amount}, currency={currency}")
                
                # Обновляем статус платежа
                cursor.execute('''
                    UPDATE crypto_payments 
                    SET status = 'completed', 
                        tx_hash = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE payment_id = ?
                ''', (f'np_{payment_id}', payment_id))
                
                # Зачисляем средства на баланс
                cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?', (amount, user_id))
                
                # Создаем транзакцию
                cursor.execute('''
                    INSERT INTO transactions (user_id, type, amount, description, status)
                    VALUES (?, 'deposit', ?, ?, 'completed')
                ''', (user_id, amount, f'Пополнение {currency.upper()} через криптовалюту'))
                
                conn.commit()
                conn.close()
                
                # Отправляем уведомление пользователю
                user = db.get_user_by_id(user_id)
                if user and user.get('telegram_id'):
                    message = f"✅ Пополнение на ${amount:.2f} успешно зачислено!\n\n" \
                              f"📝 ID транзакции: {payment_id}"
                    send_telegram_notification(user['telegram_id'], message)
                
                logging.info(f"✅ Payment {payment_id} completed. User {user_id} received ${amount}")
                print(f"✅ Funds credited to user {user_id}: ${amount}")
                
                return jsonify({'status': 'ok', 'message': 'Payment processed'})
            else:
                print(f"❌ Payment {payment_id} not found in database")
                logging.error(f"Payment {payment_id} not found in DB")
                conn.close()
                return jsonify({'status': 'error', 'message': 'Payment not found'}), 404
        
        elif status == 'confirmed':
            print(f"⏳ Payment {payment_id} confirmed, waiting for completion")
            logging.info(f"Payment {payment_id} confirmed")
            return jsonify({'status': 'ok', 'message': 'Payment confirmed'})
            
        elif status == 'failed':
            print(f"❌ Payment {payment_id} failed")
            logging.error(f"Payment {payment_id} failed")
            
            # Обновляем статус в базе
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE crypto_payments 
                SET status = 'failed', 
                    updated_at = CURRENT_TIMESTAMP
                WHERE payment_id = ?
            ''', (payment_id,))
            conn.commit()
            conn.close()
            
            return jsonify({'status': 'ok', 'message': 'Payment failed status updated'})
            
        else:
            print(f"ℹ️ Payment {payment_id} status: {status}")
            logging.info(f"Payment {payment_id} status: {status}")
            return jsonify({'status': 'ok', 'message': f'Status {status} received'})
            
    except Exception as e:
        logging.error(f"❌ IPN processing error: {str(e)}")
        print(f"💥 IPN error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/crypto/webhook', methods=['POST'])
def crypto_webhook():
    """Webhook для получения уведомлений о платежах"""
    try:
        data = request.get_json()
        print(f"📨 WEBHOOK received: {json.dumps(data, indent=2)}")

        payment_id = data.get('payment_id')
        status = data.get('payment_status')
        invoice_id = data.get('invoice_id')
        order_id = data.get('order_id')
        pay_amount = data.get('pay_amount')
        pay_currency = data.get('pay_currency')
        actually_paid = data.get('actually_paid')
        outcome_amount = data.get('outcome_amount')
        outcome_currency = data.get('outcome_currency')
        
        # Логируем ВСЕ данные для отладки
        logging.info(f"🔔 WEBHOOK DATA:")
        logging.info(f"  payment_id: {payment_id}")
        logging.info(f"  status: {status}")
        logging.info(f"  actually_paid: {actually_paid} {pay_currency}")
        logging.info(f"  outcome_amount: {outcome_amount} {outcome_currency}")
        
        if not payment_id:
            logging.error("❌ No payment_id in webhook data")
            return jsonify({'status': 'error', 'message': 'No payment_id'}), 400

        if status == 'finished':
            logging.info(f"✅ Processing FINISHED payment: {payment_id}")
            
            # Находим платеж в базе по payment_id
            conn = db.get_connection()
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM crypto_payments WHERE payment_id = ?', (payment_id,))
            payment = cursor.fetchone()
            
            if payment:
                payment_id_db = payment[0]
                user_id = payment[1]
                expected_amount = payment[3]
                currency = payment[4]
                
                logging.info(f"✅ Found payment in DB: user_id={user_id}, expected=${expected_amount}")
                
                # Используем actually_paid от NowPayments (фактически отправленная сумма)
                paid_amount = float(actually_paid) if actually_paid else expected_amount
                
                # Обновляем статус платежа
                cursor.execute('''
                    UPDATE crypto_payments 
                    SET status = 'completed', 
                        tx_hash = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE payment_id = ?
                ''', (f'np_{payment_id}', payment_id))
                
                # Зачисляем средства на баланс (фактически отправленную сумму в USD)
                # Конвертируем если нужно
                if pay_currency.lower() != 'usd':
                    # Если сумма в крипте, используем outcome_amount (сумма в USD после конвертации)
                    credit_amount = float(outcome_amount) if outcome_amount else expected_amount
                else:
                    credit_amount = paid_amount
                
                cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?', 
                             (credit_amount, user_id))
                
                # Создаем транзакцию
                cursor.execute('''
                    INSERT INTO transactions (user_id, type, amount, description, status)
                    VALUES (?, 'deposit', ?, ?, 'completed')
                ''', (user_id, credit_amount, 
                      f'Пополнение {pay_currency.upper()} через NowPayments (ID: {payment_id})'))
                
                conn.commit()
                
                # Получаем новый баланс
                cursor.execute('SELECT balance FROM users WHERE id = ?', (user_id,))
                new_balance = cursor.fetchone()[0]
                
                conn.close()
                
                # Отправляем уведомление пользователю
                user = db.get_user_by_id(user_id)
                if user and user.get('telegram_id'):
                    message = f"""✅ Пополнение успешно зачислено!

💵 Сумма: ${credit_amount:.2f}
💳 Новый баланс: ${new_balance:.2f}
🆔 Транзакция: {payment_id}
🕐 Время: {datetime.now().strftime('%d.%m.%Y %H:%M')}

Спасибо за использование CarShare!"""
                    
                    try:
                        send_telegram_notification(user['telegram_id'], message)
                        logging.info(f"📨 Notification sent to user {user_id}")
                    except Exception as e:
                        logging.error(f"❌ Failed to send notification: {e}")
                
                logging.info(f"✅ Payment {payment_id} completed. User {user_id} received ${credit_amount:.2f}")
                print(f"✅ WEBHOOK SUCCESS: Funds credited to user {user_id}: ${credit_amount:.2f}")
                
                return jsonify({'status': 'ok', 'message': 'Payment processed successfully'})
            else:
                logging.error(f"❌ Payment {payment_id} not found in database")
                conn.close()
                return jsonify({'status': 'error', 'message': 'Payment not found'}), 404
        
        elif status == 'confirmed':
            logging.info(f"⏳ Payment {payment_id} confirmed")
            return jsonify({'status': 'ok', 'message': 'Payment confirmed'})
            
        elif status == 'failed':
            logging.error(f"❌ Payment {payment_id} failed")
            
            # Обновляем статус в базе
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE crypto_payments 
                SET status = 'failed', 
                    updated_at = CURRENT_TIMESTAMP
                WHERE payment_id = ?
            ''', (payment_id,))
            conn.commit()
            conn.close()
            
            return jsonify({'status': 'ok', 'message': 'Payment failed status updated'})
            
        else:
            logging.info(f"ℹ️ Payment {payment_id} status: {status}")
            return jsonify({'status': 'ok', 'message': f'Status {status} received'})
            
    except Exception as e:
        logging.error(f"❌ WEBHOOK processing error: {str(e)}")
        print(f"💥 WEBHOOK error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/crypto/check-payment/<payment_id>', methods=['GET'])
def check_payment_status(payment_id):
    """Проверка статуса платежа"""
    try:
        # Проверяем в NowPayments
        status = crypto_processor.get_payment_status(payment_id)

        if status and status.get('payment_status') == 'finished':
            # Обновляем статус в базе
            payment = db.get_payment_by_id(payment_id)
            if payment and payment['status'] != 'completed':
                db.update_balance(payment['user_id'], payment['amount'])
                db.update_payment_status(payment_id, 'completed')

        return jsonify({'status': status})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/user/available-income', methods=['GET'])
def get_available_income():
    """Получение суммы доступной прибыли"""
    telegram_id = request.args.get('telegram_id')
    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    try:
        user = db.get_user(int(telegram_id))
        if not user:
            return jsonify({'error': 'User not found'}), 404

        # Деактивируем просроченные автомобили перед расчетом дохода
        db.deactivate_expired_cars()

        total_income, income_details = db.get_available_income(user['id'])

        # Добавим отладочную информацию
        print(f"📊 Available income for user {user['id']}: ${total_income:.2f}")
        if income_details:
            for detail in income_details:
                # Используем правильные ключи из базы данных
                car_name = detail.get('car_name', 'Unknown Car')
                income = detail.get('income', 0)
                days_calculated = detail.get('days_calculated', 0)
                yield_rate = detail.get('yield_rate', 0)
                
                if days_calculated:
                    print(f"   - {car_name}: ${income:.2f} за {days_calculated} дней ({yield_rate}% в день)")
                else:
                    print(f"   - {car_name}: ${income:.2f}")

        # ЗАПИСЫВАЕМ УВЕДОМЛЕНИЕ ТОЛЬКО ЕСЛИ ЕСТЬ НОВЫЙ ДОХОД
        ##if total_income > 0:
        ##    db.record_income_notification(user['id'], total_income, income_details)

        # ВАЖНО: ВОЗВРАЩАЕМ корректный JSON ответ
        return jsonify({
            'available_income': total_income,
            'has_income': total_income > 0,  # Добавляем поле has_income
            'income_details': income_details
        })

    except Exception as e:
        logging.error(f"Error in get_available_income: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/user/financial-transactions', methods=['GET'])
def get_financial_transactions():
    """Получение финансовых транзакций для кошелька с пагинацией"""
    telegram_id = request.args.get('telegram_id')
    limit = int(request.args.get('limit', 10))
    offset = int(request.args.get('offset', 0))

    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    user = db.get_user(int(telegram_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    transactions = db.get_complete_transactions(user['id'], limit, offset)
    total_count = db.get_transactions_count(user['id'], 'financial')

    return jsonify({
        'transactions': transactions,
        'total_count': total_count,
        'has_more': (offset + limit) < total_count
    })


@app.route('/api/user/all-transactions', methods=['GET'])
def get_all_transactions():
    """Получение всех транзакций для главной страницы с пагинацией"""
    telegram_id = request.args.get('telegram_id')
    limit = int(request.args.get('limit', 10))
    offset = int(request.args.get('offset', 0))

    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    user = db.get_user(int(telegram_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    transactions = db.get_complete_transactions(user['id'], limit, offset)
    total_count = db.get_transactions_count(user['id'], 'all')

    return jsonify({
        'transactions': transactions,
        'total_count': total_count,
        'has_more': (offset + limit) < total_count
    })

@app.route('/api/user/claim-income', methods=['POST'])
def claim_income():
    try:
        data = request.get_json() or {}
        telegram_id = data.get('telegram_id')

        if not telegram_id:
            return jsonify({'success': False, 'message': 'Telegram ID не указан'})

        # Получаем пользователя
        user = db.get_user(telegram_id)
        if not user:
            return jsonify({'success': False, 'message': 'Пользователь не найден'})

        # Деактивируем просроченные авто (чтобы не начислять им доход)
        db.deactivate_expired_cars()

        # Считаем доступный доход
        available_income, income_details = db.get_available_income(user['id'])

        if available_income <= 0:
            return jsonify({'success': False, 'message': 'Нет доступного дохода'})

        # Единый timestamp на весь запрос
        now_ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # ✅ Начисляем доход на баланс пользователя
        db.update_balance(user['id'], available_income)

        # ✅ Обновляем last_income_date ТОЛЬКО тем авто, по которым реально начисляли
        conn = db.get_connection()
        cursor = conn.cursor()

        for detail in income_details:
            user_car_id = detail.get('user_car_id')
            if not user_car_id:
                conn.close()
                return jsonify({
                    'success': False,
                    'message': 'income_details missing user_car_id. Add it in get_available_income().'
                })

            cursor.execute('''
                UPDATE user_cars
                SET last_income_date = ?
                WHERE id = ? AND user_id = ? AND is_active = TRUE
            ''', (now_ts, user_car_id, user['id']))

        conn.commit()
        conn.close()

        # ✅ Транзакции дохода + ✅ реферальные начисления
        for detail in income_details:
            income_amount = round(float(detail.get('income', 0) or 0), 6)
            if income_amount <= 0:
                continue

            # 1) Транзакция дохода пользователю
            db.create_transaction(
                user['id'],
                'income',
                income_amount,
                f'Доход с {detail.get("car_name", "Авто")} ({detail.get("days_calculated", 0)} дней по {detail.get("yield_rate", 0)}%)',
                detail.get('car_id')
            )

            # 2) Реферальный доход рефереру
            db.process_referral_income(user['id'], income_amount)

        # ✅ ВАЖНО: закрываем pending-уведомления о доходе (чтобы следующее уведомление могло прийти снова)
        try:
            if hasattr(db, "clear_pending_income_notifications"):
                db.clear_pending_income_notifications(user['id'])
            else:
                print("⚠️ clear_pending_income_notifications() not found in Database")
        except Exception as e:
            print(f"⚠️ Failed to clear pending income notifications: {e}")

        # Новый баланс
        new_balance = db.get_user_balance(telegram_id)

        return jsonify({
            'success': True,
            'amount': available_income,
            'new_balance': new_balance,
            'details': income_details,
            'notification_cleared': True
        })

    except Exception as e:
        print(f"❌ Error claiming income: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)})


def send_telegram_notification(telegram_id, message):
    """Отправка уведомления через Telegram бота"""
    try:
        bot_token = Config.BOT_TOKEN
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

        payload = {
            'chat_id': telegram_id,
            'text': message,
            'parse_mode': 'HTML'
        }

        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200

    except Exception as e:
        print(f"Error sending Telegram notification: {e}")
        return False


def send_income_notification(telegram_id, amount, income_details):
    """Отправка уведомления о начислении прибыли"""
    try:
        # Формируем детализированное сообщение
        details_text = ""
        for detail in income_details:
            details_text += f"🚗 {detail['car_name']}: +${detail['income']:.2f}\n"

        message = f"""
💰 <b>Получен ежедневный доход!</b>

Общая сумма: <b>${amount:.2f}</b>

{details_text}
💎 Баланс пополнен автоматически.

<b>Следующее начисление через 24 часа</b>
        """

        # Отправляем через Telegram бота
        return send_telegram_notification(telegram_id, message)

    except Exception as e:
        print(f"Error sending income notification: {e}")
        return False
@app.route('/api/user', methods=['GET'])
def get_user():
    telegram_id = request.args.get('telegram_id')
    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    user = db.get_user(int(telegram_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    return jsonify({'user': user})

@app.route('/api/deposit/address', methods=['POST'])
def get_deposit_address():
    data = request.json
    user_id = data.get('user_id')
    currency = data.get('currency')

    if not user_id or not currency:
        return jsonify({'error': 'User ID and currency required'}), 400

    address = crypto_manager.get_deposit_address(user_id, currency)

    if not address:
        return jsonify({'error': 'Failed to generate address'}), 500

    # Создаем запись о платеже
    db.create_payment(user_id, currency, 0, address)

    return jsonify({'address': address, 'currency': currency})


@app.route('/api/withdraw', methods=['POST'])
def withdraw_funds():
    data = request.json
    user_id = data.get('user_id')
    amount = data.get('amount')
    address = data.get('address')

    if not all([user_id, amount, address]):
        return jsonify({'error': 'All fields required'}), 400

    success, message = db.create_withdrawal_request(user_id, float(amount), address)

    if success:
        return jsonify({'message': message})
    else:
        return jsonify({'error': message}), 400


# Новые API endpoints для реальных данных
@app.route('/api/user/stats', methods=['GET'])
def get_user_stats():
    telegram_id = request.args.get('telegram_id')
    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    user = db.get_user(int(telegram_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Начисляем ежедневный доход перед получением статистики
    db.calculate_daily_income_for_user(user['id'])

    # Получаем обновленную статистику
    user_cars = db.get_user_cars(user['id'])
    total_investment = sum(car['purchase_price'] for car in user_cars)
    total_earnings = sum(car['total_earnings'] for car in user_cars)
    active_cars = len([car for car in user_cars if car['is_active']])

    return jsonify({
        'total_cars': len(user_cars),
        'total_investment': total_investment,
        'total_earnings': total_earnings,
        'active_cars': active_cars,
        'balance': user['balance']
    })


@app.route('/api/user/transactions', methods=['GET'])
def get_user_transactions():
    telegram_id = request.args.get('telegram_id')
    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    user = db.get_user(int(telegram_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    conn = db.get_connection()
    cursor = conn.cursor()

    cursor.execute('''
                   SELECT type, amount, description, created_at
                   FROM transactions
                   WHERE user_id = ?
                   ORDER BY created_at DESC LIMIT 20
                   ''', (user['id'],))

    transactions = []
    for tx in cursor.fetchall():
        transactions.append({
            'type': tx[0],
            'amount': tx[1],
            'title': tx[2],
            'date': tx[3].strftime('%d.%m.%Y') if isinstance(tx[3], datetime) else tx[3]
        })

    conn.close()
    return jsonify({'transactions': transactions})


# Добавим эти маршруты в app.py

@app.route('/api/deposit/currencies', methods=['GET'])
def get_deposit_currencies():
    """Получение списка поддерживаемых валют"""
    currencies = crypto_manager.supported_currencies
    currency_info = {}

    for currency in currencies:
        info = crypto_manager.get_currency_info(currency)
        if info:
            currency_info[currency] = info

    return jsonify({'currencies': currency_info})


@app.route('/api/deposit/address', methods=['POST'])
def generate_deposit_address():
    """Генерация адреса для пополнения"""
    data = request.json
    user_id = data.get('user_id')
    currency = data.get('currency')
    amount = data.get('amount', 0)

    if not user_id or not currency:
        return jsonify({'error': 'User ID and currency required'}), 400

    # Проверяем минимальную сумму
    currency_info = crypto_manager.get_currency_info(currency)
    if amount < currency_info['min_deposit']:
        return jsonify({'error': f'Минимальная сумма: {currency_info["min_deposit"]}'}), 400

    # Генерируем адрес
    address = crypto_manager.generate_deposit_address(user_id, currency)

    if not address:
        return jsonify({'error': 'Unsupported currency'}), 400

    # Создаем запись о платеже
    payment_id = db.create_payment_request(user_id, currency, amount, address)

    return jsonify({
        'address': address,
        'currency': currency,
        'payment_id': payment_id,
        'currency_info': currency_info
    })


@app.route('/api/deposit/check', methods=['POST'])
def check_deposit():
    """Проверка статуса депозита (для демо-версии)"""
    data = request.json
    payment_id = data.get('payment_id')

    if not payment_id:
        return jsonify({'error': 'Payment ID required'}), 400

    # В демо-версии автоматически подтверждаем платеж
    # В реальной системе здесь будет проверка блокчейна
    success = db.confirm_payment(payment_id, f"demo_tx_{secrets.token_hex(16)}")

    if success:
        return jsonify({'status': 'completed', 'message': 'Платеж подтвержден'})
    else:
        return jsonify({'status': 'pending', 'message': 'Ожидание подтверждения'})


@app.route('/api/withdraw/request', methods=['POST'])
def request_withdrawal():
    """Запрос на вывод средств"""
    data = request.json
    user_id = data.get('user_id')
    currency = data.get('currency')
    amount = data.get('amount')
    address = data.get('address')

    if not all([user_id, currency, amount, address]):
        return jsonify({'error': 'All fields required'}), 400

    # Валидация адреса
    if not crypto_manager.validate_withdrawal_address(currency, address):
        return jsonify({'error': 'Invalid address format'}), 400

    # Проверяем минимальную сумму вывода
    currency_info = crypto_manager.get_currency_info(currency)
    if amount < currency_info['min_withdrawal']:
        return jsonify({'error': f'Минимальная сумма вывода: {currency_info["min_withdrawal"]}'}), 400

    # Проверяем баланс пользователя
    user = db.get_user_by_id(user_id)
    if not user or user['balance'] < amount:
        return jsonify({'error': 'Недостаточно средств'}), 400

    # Расчет комиссии
    fee = crypto_manager.calculate_withdrawal_fee(currency, amount)
    net_amount = amount - fee

    # Создаем заявку на вывод
    success, message = db.create_withdrawal_request(user_id, amount, fee, net_amount, address, currency)

    if success:
        return jsonify({
            'message': message,
            'fee': fee,
            'net_amount': net_amount,
            'currency': currency
        })
    else:
        return jsonify({'error': message}), 400


@app.route('/api/user/payments', methods=['GET'])
def get_user_payments():
    """Получение истории платежей пользователя"""
    telegram_id = request.args.get('telegram_id')
    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    user = db.get_user(int(telegram_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    payments = db.get_active_payments(user['id'])
    return jsonify({'payments': payments})

@app.route('/api/cars/check-expired', methods=['POST'])
def check_expired():
    """Ручная проверка истекших авто (для отладки)"""
    try:
        from database import Database
        db = Database()
        expired_count = db.check_expired_cars()
        
        return jsonify({
            'success': True,
            'expired_count': expired_count,
            'message': f'Проверено истекших авто: {expired_count}'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/user/cars', methods=['GET'])
def get_user_cars():
    telegram_id = request.args.get('telegram_id')
    if not telegram_id:
        return jsonify({'error': 'Telegram ID required'}), 400

    user = db.get_user(int(telegram_id))
    if not user:
        return jsonify({'error': 'User not found'}), 404

    # Сначала удаляем автомобили, срок которых истёк
    db.remove_expired_cars()

    # Начисляем ежедневный доход перед получением автомобилей
    db.calculate_daily_income_for_user(user['id'])

    # Получаем оставшиеся активные автомобили пользователя
    user_cars = db.get_user_cars(user['id'])
    return jsonify({'cars': user_cars})


@app.route('/api/cars/purchase', methods=['POST'])
def purchase_car():
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        car_id = data.get('car_id')

        if not user_id or not car_id:
            return jsonify({'error': 'Missing user_id or car_id', 'success': False}), 400

        # Используем НОВЫЙ метод для получения автомобиля
        car = db.get_car_by_id(car_id)  # ← ИСПРАВЛЕНО!
        if not car:
            return jsonify({'success': False, 'error': 'Car not found'}), 404

        # Получаем данные пользователя
        user = db.get_user_by_id(user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404

        # Проверяем баланс
        if user['balance'] < car['price']:
            return jsonify({'success': False, 'error': 'Insufficient funds'}), 400

        # Проверяем, не куплен ли уже автомобиль
        user_cars = db.get_user_cars(user_id)
        already_owned = any(c['car_id'] == car_id and c['is_active'] for c in user_cars)
        if already_owned:
            return jsonify({'success': False, 'error': 'Car already owned'}), 400

        # Используем упрощенный метод покупки
        success, message = db.ultra_simple_purchase(user_id, car_id)

        print(f"🎯 PURCHASE RESULT: {success} - {message}")

        if success:
            # СОЗДАЕМ ТРАНЗАКЦИЮ ПОКУПКИ
            db.create_transaction(
                user_id=user_id,
                transaction_type='purchase',
                amount=-car['price'],  # Отрицательная сумма
                description=f'Покупка {car["name"]}',
                car_id=car_id
            )

            # ПОМЕЧАЕМ, ЧТО РЕФЕРАЛ СОВЕРШИЛ ПОКУПКУ
            db.mark_referral_purchase(user_id)

            # РАССЧИТЫВАЕМ РЕФЕРАЛЬНЫЙ ДОХОД
            daily_income = car['price'] * (car['yield_rate'] / 100)
            
            # ОБРАБАТЫВАЕМ РЕФЕРАЛЬНЫЙ ДОХОД
            db.process_referral_income(user_id, daily_income)

            # Получаем обновленный баланс пользователя
            updated_user = db.get_user_by_id(user_id)
            
            return jsonify({
                'success': True, 
                'message': message,
                'new_balance': updated_user['balance'] if updated_user else user['balance']
            })
        else:
            return jsonify({'success': False, 'error': message}), 400

    except Exception as e:
        print(f"💥 PURCHASE ERROR: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'Server error', 'success': False}), 500


@app.route('/api/user/simple-update-balance', methods=['POST'])
def simple_update_balance():
    """Простое пополнение баланса"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        amount = data.get('amount')

        if not user_id or not amount:
            return jsonify({'error': 'User ID and amount required'}), 400

        conn = db.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("BEGIN IMMEDIATE TRANSACTION")

            # Обновляем баланс
            cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?',
                           (amount, user_id))

            # СОЗДАЕМ ТРАНЗАКЦИЮ ПОПОЛНЕНИЯ
            cursor.execute('''
                           INSERT INTO transactions (user_id, type, amount, description, created_at)
                           VALUES (?, 'deposit', ?, 'Пополнение баланса', datetime('now'))
                           ''', (user_id, amount))

            conn.commit()
            return jsonify({'success': True, 'message': 'Balance updated'})
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    except Exception as e:
        logging.error(f"Error updating balance: {e}")
        return jsonify({'error': str(e)}), 500
# Health check endpoint
@app.route('/api/user/update-balance', methods=['POST'])
def update_user_balance():
    """Обновление баланса пользователя (для демо-пополнения)"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        amount = data.get('amount')

        if not user_id or not amount:
            return jsonify({'error': 'User ID and amount required'}), 400

        # Обновляем баланс в базе данных
        db.update_balance(user_id, amount)

        # Создаем транзакцию
        db.create_transaction(
            user_id, 'deposit', amount,
            'Демо пополнение баланса', None
        )

        return jsonify({'success': True, 'message': 'Balance updated'})

    except Exception as e:
        logging.error(f"Error updating balance: {e}")
        return jsonify({'error': str(e)}), 500
#@app.route('/api/user/calculate-income', methods=['POST'])
#def calculate_daily_income():
#    """Начисление ежедневного дохода пользователю"""
#    data = request.json
    user_id = data.get('user_id')

    if not user_id:
        return jsonify({'error': 'User ID required'}), 400

    try:
        db.calculate_daily_income_for_user(user_id)
        return jsonify({'success': True, 'message': 'Daily income calculated'})
    except Exception as e:
        logging.error(f"Error calculating daily income: {e}")
        return jsonify({'error': str(e)}), 500
@app.route('/api/health')
def health_check():
    return jsonify({
        'status': 'ok',
        'server_time': datetime.now().isoformat(),
        'frontend_exists': os.path.exists(FRONTEND_PATH),
        'frontend_path': FRONTEND_PATH
    })

def check_expired_cars_job():
    """Фоновая задача для проверки истекших автомобилей"""
    from database import Database  # <-- ПРОБЛЕМА: циклический импорт!
    db = Database()
    
    try:
        expired_count = db.check_expired_cars()
        if expired_count > 0:
            print(f"🔄 Проверено истекших авто: {expired_count}")
    except Exception as e:
        print(f"⚠️ Ошибка в фоновой задаче: {e}")

# УДАЛИТЕ ЭТУ СТРОКУ:
check_expired_cars_job()  # <-- ЗАПУСК ПРИ ИМПОРТЕ - ОШИБКА!

# Запуск приложения
if __name__ == '__main__':
    print("🚀 Запуск CarShare сервера...")
    print("🌐 Веб-сайт: https://carsharedeli.ru")
    print("📱 API: https://carsharedeli.ru/api/cars")
    print("🤖 Бот готов к работе!")

    # Проверяем существование frontend папки
    frontend_path = '../frontend'
    if not os.path.exists(frontend_path):
        print(f"❌ ВНИМАНИЕ: Папка frontend не найдена по пути: {frontend_path}")
        print("📁 Текущая рабочая директория:", os.getcwd())
        print("📁 Содержимое текущей директории:", os.listdir('.'))
    else:
        print("✅ Frontend папка найдена")
        print("📁 Содержимое frontend:", os.listdir(frontend_path))

    # Важно: используйте порт 8000 (а не 5000), как настроено в systemd
    # И debug=False для продакшена
    app.run(debug=False, host='0.0.0.0', port=8000)