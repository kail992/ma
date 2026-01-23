import sqlite3
import json
from datetime import datetime, timedelta
from config import Config


class Database:
    def __init__(self, db_path=Config.DATABASE_URL):
        self.db_path = db_path
        self.init_db()
        self.migrate_database()
        self.initialize_referral_codes()
        self.fix_withdrawal_table()

    def get_connection(self):
        import time
        max_retries = 5
        retry_delay = 1  # секунды

        for attempt in range(max_retries):
            try:
                conn = sqlite3.connect(
                    self.db_path,
                    timeout=30.0,
                    check_same_thread=False  # Разрешаем доступ из разных потоков
                )
                # Оптимизации для предотвращения блокировок
                conn.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
                conn.execute("PRAGMA busy_timeout=5000")  # 5 секунд
                conn.execute("PRAGMA synchronous=NORMAL")
                conn.execute("PRAGMA cache_size=10000")
                return conn
            except sqlite3.OperationalError as e:
                if "locked" in str(e) and attempt < max_retries - 1:
                    print(f"⚠️ Database locked, retrying in {retry_delay}s... (attempt {attempt + 1})")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    raise e

    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        # Таблица для уведомлений о доходе
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS income_notifications
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           user_id
                           INTEGER
                           NOT
                           NULL,
                           amount
                           REAL
                           NOT
                           NULL,
                           details
                           TEXT
                           NOT
                           NULL,
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           notified
                           BOOLEAN
                           DEFAULT
                           FALSE,
                           FOREIGN
                           KEY
                       (
                           user_id
                       ) REFERENCES users
                       (
                           id
                       )
                           )
                       ''')

        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS referrals
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           referrer_id
                           INTEGER
                           NOT
                           NULL,
                           referred_id
                           INTEGER
                           NOT
                           NULL
                           UNIQUE,
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           has_purchased
                           BOOLEAN
                           DEFAULT
                           FALSE,
                           FOREIGN
                           KEY
                       (
                           referrer_id
                       ) REFERENCES users
                       (
                           id
                       ),
                           FOREIGN KEY
                       (
                           referred_id
                       ) REFERENCES users
                       (
                           id
                       )
                           )
                       ''')

        # Таблица реферальных начислений
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS referral_earnings
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           referrer_id
                           INTEGER
                           NOT
                           NULL,
                           referred_id
                           INTEGER
                           NOT
                           NULL,
                           amount
                           REAL
                           NOT
                           NULL,
                           description
                           TEXT
                           NOT
                           NULL,
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           FOREIGN
                           KEY
                       (
                           referrer_id
                       ) REFERENCES users
                       (
                           id
                       ),
                           FOREIGN KEY
                       (
                           referred_id
                       ) REFERENCES users
                       (
                           id
                       )
                           )
                       ''')

        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS crypto_payments
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           user_id
                           INTEGER
                           NOT
                           NULL,
                           payment_id
                           TEXT
                           UNIQUE
                           NOT
                           NULL,
                           amount
                           REAL
                           NOT
                           NULL,
                           currency
                           TEXT
                           NOT
                           NULL,
                           address
                           TEXT
                           NOT
                           NULL,
                           tx_hash
                           TEXT,
                           status
                           TEXT
                           DEFAULT
                           'pending',
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           updated_at
                           TIMESTAMP,
                           FOREIGN
                           KEY
                       (
                           user_id
                       ) REFERENCES users
                       (
                           id
                       )
                           )
                       ''')
        # Пользователи

        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS users
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           telegram_id
                           INTEGER
                           UNIQUE,
                           username
                           TEXT,
                           first_name
                           TEXT,
                           last_name
                           TEXT,
                           balance
                           REAL
                           DEFAULT
                           0.0,
                           wallet_id
                           TEXT
                           UNIQUE,
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           referral_code
                           TEXT
                           UNIQUE, -- ← ДОБАВЛЯЕМ ЭТУ КОЛОНКУ
                           referral_link
                           TEXT    -- ← И ЭТУ КОЛОНКУ
                       )
                       ''')

        # Автомобили
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS cars
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           name
                           TEXT
                           NOT
                           NULL,
                           image
                           TEXT,
                           category
                           TEXT
                           NOT
                           NULL,
                           price
                           REAL
                           NOT
                           NULL,
                           yield_rate
                           REAL
                           NOT
                           NULL,
                           year
                           INTEGER,
                           mileage
                           TEXT,
                           description
                           TEXT,
                           total_shares
                           INTEGER
                           DEFAULT
                           1,
                           available_shares
                           INTEGER
                           DEFAULT
                           1,
                           is_active
                           BOOLEAN
                           DEFAULT
                           TRUE,
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           investment_days
                           INTEGER DEFAULT
                           30
                       )
                       ''')

        # Владения автомобилями
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS user_cars
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           user_id
                           INTEGER,
                           car_id
                           INTEGER,
                           shares
                           INTEGER
                           DEFAULT
                           1,
                           purchase_price
                           REAL,
                           purchase_date
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           total_earnings
                           REAL
                           DEFAULT
                           0.0,
                           is_active
                           BOOLEAN
                           DEFAULT
                           TRUE,
                           last_income_date
                           TIMESTAMP, -- ← ДОБАВЛЯЕМ ЭТУ КОЛОНКУ
                           FOREIGN
                           KEY
                       (
                           user_id
                       ) REFERENCES users
                       (
                           id
                       ),
                           FOREIGN KEY
                       (
                           car_id
                       ) REFERENCES cars
                       (
                           id
                       )
                           )
                       ''')

        
        
        # Транзакции
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS transactions
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           user_id
                           INTEGER,
                           type
                           TEXT
                           NOT
                           NULL,
                           amount
                           REAL
                           NOT
                           NULL,
                           description
                           TEXT,
                           car_id
                           INTEGER,
                           status
                           TEXT
                           DEFAULT
                           'completed',
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           FOREIGN
                           KEY
                       (
                           user_id
                       ) REFERENCES users
                       (
                           id
                       ),
                           FOREIGN KEY
                       (
                           car_id
                       ) REFERENCES cars
                       (
                           id
                       )
                           )
                       ''')

        # Заявки на вывод
        cursor.execute('''
                        CREATE TABLE IF NOT EXISTS withdrawal_requests
                        (
                           id INTEGER PRIMARY KEY AUTOINCREMENT,
                           telegram_id INTEGER NOT NULL,  
                           user_id INTEGER,
                           amount REAL NOT NULL,
                           fee REAL NOT NULL,
                           net_amount REAL NOT NULL,
                           address TEXT NOT NULL,
                           currency TEXT DEFAULT 'USDT',
                           status TEXT DEFAULT 'pending',
                           created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                           processed_at TIMESTAMP,
                           FOREIGN KEY (user_id) REFERENCES users (id)
                           )
                       ''')

        # Крипто-адреса для пополнения
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS crypto_addresses
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           user_id
                           INTEGER,
                           currency
                           TEXT
                           NOT
                           NULL,
                           address
                           TEXT
                           NOT
                           NULL,
                           is_active
                           BOOLEAN
                           DEFAULT
                           TRUE,
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           FOREIGN
                           KEY
                       (
                           user_id
                       ) REFERENCES users
                       (
                           id
                       )
                           )
                       ''')

        # Платежи
        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS payments
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           user_id
                           INTEGER,
                           currency
                           TEXT
                           NOT
                           NULL,
                           amount
                           REAL
                           NOT
                           NULL,
                           address
                           TEXT
                           NOT
                           NULL,
                           tx_hash
                           TEXT,
                           status
                           TEXT
                           DEFAULT
                           'pending',
                           created_at
                           TIMESTAMP
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           confirmed_at
                           TIMESTAMP,
                           FOREIGN
                           KEY
                       (
                           user_id
                       ) REFERENCES users
                       (
                           id
                       )
                           )
                       ''')

        conn.commit()
        conn.close()

    def remove_expired_cars(self):
        """Удаляет все автомобили, у которых срок истёк, и возвращает деньги пользователю"""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            # Берём все активные авто
            cursor.execute('''
                SELECT uc.id, uc.user_id, uc.car_id, uc.purchase_price, c.investment_days, uc.purchase_date
                FROM user_cars uc
                JOIN cars c ON uc.car_id = c.id
                WHERE uc.is_active = TRUE
            ''')
            user_cars = cursor.fetchall()

            for car in user_cars:
                user_car_id, user_id, car_id, purchase_price, investment_days, purchase_date = car
                days_passed = int((datetime.now() - datetime.strptime(purchase_date, "%Y-%m-%d %H:%M:%S")).days)

                if days_passed >= investment_days:
                    # Возврат денег пользователю
                    cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?', (purchase_price, user_id))

                    # Создаём транзакцию
                    self.create_transaction(user_id, purchase_price, f"Автопродажа авто {car_id}")

                    # Полное удаление авто из базы
                    cursor.execute('DELETE FROM user_cars WHERE id = ?', (user_car_id,))
                    print(f"Авто {car_id} пользователя {user_id} удалено после окончания срока")

            conn.commit()
        finally:
            conn.close()

    def create_user(self, telegram_id, username, first_name, last_name):
        conn = self.get_connection()
        cursor = conn.cursor()

        wallet_id = f"CSH-{telegram_id:08d}"

        try:
            cursor.execute('''
                           INSERT INTO users (telegram_id, username, first_name, last_name, wallet_id)
                           VALUES (?, ?, ?, ?, ?)
                           ''', (telegram_id, username, first_name, last_name, wallet_id))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def simple_purchase_car(self, user_id, car_id):
        """Упрощенный метод покупки с минимальными операциями"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Начинаем транзакцию
            cursor.execute("BEGIN IMMEDIATE TRANSACTION")

            # 1. Проверяем баланс и получаем цену автомобиля
            cursor.execute('''
                           SELECT u.balance, c.price, c.name
                           FROM users u,
                                cars c
                           WHERE u.id = ?
                             AND c.id = ?
                           ''', (user_id, car_id))

            result = cursor.fetchone()
            if not result:
                return False, 'Данные не найдены'

            user_balance, car_price, car_name = result

            # 2. Проверяем баланс
            if user_balance < car_price:
                return False, 'Недостаточно средств'

            # 3. Обновляем баланс
            cursor.execute('UPDATE users SET balance = balance - ? WHERE id = ?',
                           (car_price, user_id))

            # 4. Добавляем автомобиль пользователю
            cursor.execute('''
                           INSERT INTO user_cars (user_id, car_id, shares, purchase_price)
                           VALUES (?, ?, 1, ?)
                           ''', (user_id, car_id, car_price))

            # 5. Создаем транзакцию (опционально, можно убрать если проблема сохраняется)
            cursor.execute('''
                           INSERT INTO transactions (user_id, type, amount, description, car_id)
                           VALUES (?, 'purchase', ?, ?, ?)
                           ''', (user_id, -car_price, f'Покупка {car_name}', car_id))

            # Коммитим все изменения
            conn.commit()
            return True, 'Покупка успешно завершена'

        except Exception as e:
            conn.rollback()
            print(f"❌ Simple purchase error: {e}")
            return False, str(e)
        finally:
            conn.close()

    def migrate_database(self):
        """Добавляем недостающие колонки в существующую базу"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # 1. Проверяем существует ли колонка last_income_date
            cursor.execute("PRAGMA table_info(user_cars)")
            columns = [column[1] for column in cursor.fetchall()]

            if 'last_income_date' not in columns:
                print("🔄 Добавляем колонку last_income_date в таблицу user_cars...")
                cursor.execute('ALTER TABLE user_cars ADD COLUMN last_income_date TIMESTAMP')
                print("✅ Колонка last_income_date добавлена")

            # 2. Проверяем существует ли колонка referral_code в users
            cursor.execute("PRAGMA table_info(users)")
            user_columns = [column[1] for column in cursor.fetchall()]

            if 'referral_code' not in user_columns:
                print("🔄 Добавляем колонку referral_code в таблицу users...")
                cursor.execute('ALTER TABLE users ADD COLUMN referral_code TEXT UNIQUE')
                print("✅ Колонка referral_code добавлена")

            if 'referral_link' not in user_columns:
                print("🔄 Добавляем колонку referral_link в таблицу users...")
                cursor.execute('ALTER TABLE users ADD COLUMN referral_link TEXT')
                print("✅ Колонка referral_link добавлена")

            conn.commit()

            # 3. Проверяем существование таблицы referrals
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='referrals'")
            if not cursor.fetchone():
                print("🔄 Создаем таблицу referrals...")
                cursor.execute('''
                               CREATE TABLE IF NOT EXISTS referrals
                               (
                                   id
                                   INTEGER
                                   PRIMARY
                                   KEY
                                   AUTOINCREMENT,
                                   referrer_id
                                   INTEGER
                                   NOT
                                   NULL,
                                   referred_id
                                   INTEGER
                                   NOT
                                   NULL
                                   UNIQUE,
                                   created_at
                                   TIMESTAMP
                                   DEFAULT
                                   CURRENT_TIMESTAMP,
                                   has_purchased
                                   BOOLEAN
                                   DEFAULT
                                   FALSE,
                                   FOREIGN
                                   KEY
                               (
                                   referrer_id
                               ) REFERENCES users
                               (
                                   id
                               ),
                                   FOREIGN KEY
                               (
                                   referred_id
                               ) REFERENCES users
                               (
                                   id
                               )
                                   )
                               ''')
                print("✅ Таблица referrals создана")

            # 4. Проверяем существование таблицы referral_earnings
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='referral_earnings'")
            if not cursor.fetchone():
                print("🔄 Создаем таблицу referral_earnings...")
                cursor.execute('''
                               CREATE TABLE IF NOT EXISTS referral_earnings
                               (
                                   id
                                   INTEGER
                                   PRIMARY
                                   KEY
                                   AUTOINCREMENT,
                                   referrer_id
                                   INTEGER
                                   NOT
                                   NULL,
                                   referred_id
                                   INTEGER
                                   NOT
                                   NULL,
                                   amount
                                   REAL
                                   NOT
                                   NULL,
                                   description
                                   TEXT
                                   NOT
                                   NULL,
                                   created_at
                                   TIMESTAMP
                                   DEFAULT
                                   CURRENT_TIMESTAMP,
                                   FOREIGN
                                   KEY
                               (
                                   referrer_id
                               ) REFERENCES users
                               (
                                   id
                               ),
                                   FOREIGN KEY
                               (
                                   referred_id
                               ) REFERENCES users
                               (
                                   id
                               )
                                   )
                               ''')
                print("✅ Таблица referral_earnings создана")

        except Exception as e:
            print(f"❌ Ошибка миграции: {e}")
        finally:
            conn.close()

    def get_user(self, telegram_id):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,))
        user = cursor.fetchone()

        conn.close()

        if user:
            return {
                'id': user[0],
                'telegram_id': user[1],
                'username': user[2],
                'first_name': user[3],
                'last_name': user[4],
                'balance': user[5],
                'wallet_id': user[6],
                'created_at': user[7]
            }
        return None

    def create_crypto_payment(self, user_id, payment_id, amount, currency, address):
        """Создание записи о криптоплатеже"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       INSERT INTO crypto_payments
                           (user_id, payment_id, amount, currency, address, status, created_at)
                       VALUES (?, ?, ?, ?, ?, 'pending', CURRENT_TIMESTAMP)
                       ''', (user_id, payment_id, amount, currency, address))

        conn.commit()
        conn.close()

    def update_payment_status(self, payment_id, status, tx_hash=None):
        """Обновление статуса платежа"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if tx_hash:
            cursor.execute('''
                           UPDATE crypto_payments
                           SET status     = ?,
                               tx_hash    = ?,
                               updated_at = CURRENT_TIMESTAMP
                           WHERE payment_id = ?
                           ''', (status, tx_hash, payment_id))
        else:
            cursor.execute('''
                           UPDATE crypto_payments
                           SET status     = ?,
                               updated_at = CURRENT_TIMESTAMP
                           WHERE payment_id = ?
                           ''', (status, payment_id))

        conn.commit()
        conn.close()

    def get_or_create_user(self, telegram_id, username, first_name, last_name):
        user = self.get_user(telegram_id)

        if not user:
            # Создаем нового пользователя
            success = self.create_user(telegram_id, username, first_name, last_name)
            if success:
                user = self.get_user(telegram_id)

                # Генерируем реферальный код для нового пользователя
                if user:
                    self.get_or_create_referral_code(user['id'])
                    # Обновляем ссылку
                    self.get_referral_link(user['id'])

        return user

    def get_or_create_referral_code(self, user_id):
        """Получаем или создаем реферальный код для пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Проверяем есть ли уже код
        cursor.execute('SELECT referral_code FROM users WHERE id = ?', (user_id,))
        result = cursor.fetchone()

        if result and result[0]:
            conn.close()
            return result[0]

        # Генерируем новый уникальный код
        import secrets

        for _ in range(5):  # Пытаемся 5 раз сгенерировать уникальный код
            code = secrets.token_hex(4).upper()  # 8-символьный код

            # Проверяем уникальность кода
            cursor.execute('SELECT id FROM users WHERE referral_code = ?', (code,))
            if not cursor.fetchone():
                # Сохраняем код
                cursor.execute('UPDATE users SET referral_code = ? WHERE id = ?', (code, user_id))
                conn.commit()
                conn.close()
                return code

        # Если не удалось сгенерировать уникальный код
        conn.close()
        return None

    def get_referral_link(self, user_id):
        """Получаем реферальную ссылку"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT referral_link FROM users WHERE id = ?', (user_id,))
        result = cursor.fetchone()

        if result and result[0]:
            conn.close()
            return result[0]

        # Создаем ссылку
        code = self.get_or_create_referral_code(user_id)
        link = f"https://t.me/{Config.BOT_USERNAME}?start=ref_{code}"

        cursor.execute('UPDATE users SET referral_link = ? WHERE id = ?', (link, user_id))
        conn.commit()
        conn.close()

        return link

    def add_referral(self, referrer_id, referred_id):
        """Добавление реферала"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            # Проверяем, не является ли пользователь сам себе рефералом
            if referrer_id == referred_id:
                return False, "Нельзя использовать собственную ссылку"

            # Проверяем, не зарегистрирован ли уже пользователь по реферальной ссылке
            cursor.execute('SELECT id FROM referrals WHERE referred_id = ?', (referred_id,))
            if cursor.fetchone():
                return False, "Пользователь уже зарегистрирован по реферальной ссылке"

            # Добавляем реферала
            cursor.execute('''
                           INSERT INTO referrals (referrer_id, referred_id)
                           VALUES (?, ?)
                           ''', (referrer_id, referred_id))

            conn.commit()
            conn.close()
            return True, "Реферал добавлен"

        except Exception as e:
            return False, str(e)

    def fix_withdrawal_table(self):
        """Исправление таблицы withdrawal_requests"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # Проверяем структуру таблицы
            cursor.execute("PRAGMA table_info(withdrawal_requests)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            print("🔍 Структура withdrawal_requests:", column_names)
            
            # Если таблицы вообще нет, создаем заново
            if not columns:
                print("🔄 Таблица withdrawal_requests не найдена, создаем заново...")
                cursor.execute('''
                    CREATE TABLE withdrawal_requests (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        telegram_id INTEGER NOT NULL,
                        user_id INTEGER,
                        amount REAL NOT NULL,
                        fee REAL NOT NULL,
                        net_amount REAL NOT NULL,
                        address TEXT NOT NULL,
                        currency TEXT DEFAULT 'USDT',
                        status TEXT DEFAULT 'pending',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        processed_at TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users (id)
                    )
                ''')
                conn.commit()
                print("✅ Таблица withdrawal_requests создана заново")
                return
            
            # Проверяем наличие колонки telegram_id
            if 'telegram_id' not in column_names:
                print("🔄 Добавляем колонку telegram_id в withdrawal_requests...")
                cursor.execute('ALTER TABLE withdrawal_requests ADD COLUMN telegram_id INTEGER')
                conn.commit()
                print("✅ Колонка telegram_id добавлена")
                
            # Убедимся, что она NOT NULL
            cursor.execute("PRAGMA table_info(withdrawal_requests)")
            columns = cursor.fetchall()
            
            # Проверяем есть ли старые записи и добавляем telegram_id для них
            cursor.execute('SELECT id, user_id FROM withdrawal_requests WHERE telegram_id IS NULL')
            old_records = cursor.fetchall()
            
            if old_records:
                print(f"🔄 Найдено {len(old_records)} старых записей без telegram_id")
                for record_id, user_id in old_records:
                    if user_id:
                        # Находим telegram_id по user_id
                        cursor.execute('SELECT telegram_id FROM users WHERE id = ?', (user_id,))
                        user_result = cursor.fetchone()
                        if user_result:
                            telegram_id = user_result[0]
                            cursor.execute('UPDATE withdrawal_requests SET telegram_id = ? WHERE id = ?', 
                                        (telegram_id, record_id))
                            print(f"   → Запись {record_id}: добавлен telegram_id = {telegram_id}")
                
                conn.commit()
                print("✅ Старые записи обновлены")
                
        except Exception as e:
            print(f"❌ Ошибка фиксации таблицы withdrawal_requests: {e}")
            conn.rollback()
        finally:
            conn.close()

    def mark_referral_purchase(self, user_id):
        """Помечаем, что реферал совершил покупку"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       UPDATE referrals
                       SET has_purchased = TRUE
                       WHERE referred_id = ?
                       ''', (user_id,))

        conn.commit()
        conn.close()

    def add_referral_earning(self, referrer_id, referred_id, amount, description):
        """Добавление реферального заработка"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       INSERT INTO referral_earnings (referrer_id, referred_id, amount, description)
                       VALUES (?, ?, ?, ?)
                       ''', (referrer_id, referred_id, amount, description))

        # Начисляем на баланс
        cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?',
                       (amount, referrer_id))

        conn.commit()
        conn.close()

    def process_referral_income(self, user_id, car_income):
        """Обработка реферального дохода с покупки автомобиля"""
        # Находим реферера этого пользователя
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       SELECT referrer_id
                       FROM referrals
                       WHERE referred_id = ?
                         AND has_purchased = TRUE
                       ''', (user_id,))

        result = cursor.fetchone()
        if not result:
            conn.close()
            return

        referrer_id = result[0]

        # Получаем количество рефералов с покупками у реферера
        cursor.execute('''
                       SELECT COUNT(*)
                       FROM referrals
                       WHERE referrer_id = ?
                         AND has_purchased = TRUE
                       ''', (referrer_id,))
        referrals_count = cursor.fetchone()[0]

        # Определяем процент
        percentage = self.get_referral_percentage(referrals_count)

        if percentage > 0:
            # Рассчитываем реферальный бонус
            referral_bonus = car_income * (percentage / 100)

            if referral_bonus > 0:
                # Добавляем реферальный заработок
                self.add_referral_earning(
                    referrer_id,
                    user_id,
                    referral_bonus,
                    f'Реферальный бонус ({percentage}% от дохода реферала)'
                )

        conn.close()

    def get_referral_percentage(self, referrals_count: int) -> float:
        """
        Возвращает процент (в процентах) от дневного дохода реферала,
        который получает реферер, в зависимости от количества рефералов с покупками.
        Таблица:
        1-9   = 0.1%
        10-19 = 0.2%
        20-49 = 0.2%
        50-99 = 0.4%
        100+  = 0.5%
        """
        if referrals_count >= 100:
            return 0.5
        if referrals_count >= 50:
            return 0.4
        if referrals_count >= 20:
            return 0.2
        if referrals_count >= 10:
            return 0.2
        if referrals_count >= 1:
            return 0.1
        return 0.0


    def get_referral_stats(self, user_id):
        """Получение статистики по рефералам"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Общее количество рефералов
            cursor.execute('''
                           SELECT COUNT(*)
                           FROM referrals
                           WHERE referrer_id = ?
                           ''', (user_id,))
            total_referrals = cursor.fetchone()[0] or 0

            # Количество рефералов с покупками
            cursor.execute('''
                           SELECT COUNT(*)
                           FROM referrals
                           WHERE referrer_id = ?
                             AND has_purchased = TRUE
                           ''', (user_id,))
            referrals_with_purchases = cursor.fetchone()[0] or 0

            # Сумма заработанных реферальных бонусов
            cursor.execute('''
                           SELECT COALESCE(SUM(amount), 0)
                           FROM referral_earnings
                           WHERE referrer_id = ?
                           ''', (user_id,))
            total_earnings = cursor.fetchone()[0] or 0

            # Текущий процент в зависимости от количества рефералов с покупками
            percentage = self.get_referral_percentage(referrals_with_purchases)

            # Список последних рефералов
            cursor.execute('''
                           SELECT r.referred_id,
                                  u.username,
                                  u.first_name,
                                  u.last_name,
                                  r.has_purchased,
                                  r.created_at
                           FROM referrals r
                                    LEFT JOIN users u ON r.referred_id = u.id
                           WHERE r.referrer_id = ?
                           ORDER BY r.created_at DESC LIMIT 10
                           ''', (user_id,))

            recent_referrals = []
            for row in cursor.fetchall():
                referred_id, username, first_name, last_name, has_purchased, created_at = row

                # Формируем имя для отображения
                if username:
                    display_name = f"@{username}"
                elif first_name or last_name:
                    display_name = f"{first_name or ''} {last_name or ''}".strip()
                else:
                    display_name = f"User {referred_id}"

                recent_referrals.append({
                    'id': referred_id,
                    'name': display_name,
                    'has_purchased': bool(has_purchased),
                    'date': created_at.strftime('%d.%m.%Y') if isinstance(created_at, datetime) else created_at
                })

            return {
                'total_referrals': total_referrals,
                'referrals_with_purchases': referrals_with_purchases,
                'total_earnings': total_earnings,
                'current_percentage': percentage,
                'recent_referrals': recent_referrals
            }

        except Exception as e:
            print(f"Error getting referral stats: {e}")
            return {
                'total_referrals': 0,
                'referrals_with_purchases': 0,
                'total_earnings': 0,
                'current_percentage': 0,
                'recent_referrals': []
            }
        finally:
            conn.close()

    def update_balance(self, user_id, amount):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?', (amount, user_id))
        conn.commit()
        conn.close()

    def calculate_daily_income(self):
        """Начисление ежедневного дохода (1% в день)"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Получаем все активные автомобили пользователей
            cursor.execute('''
                           SELECT uc.id, uc.user_id, uc.car_id, uc.purchase_price, uc.purchase_date
                           FROM user_cars uc
                           WHERE uc.is_active = TRUE
                           ''')

            user_cars = cursor.fetchall()

            for car in user_cars:
                user_car_id, user_id, car_id, purchase_price, purchase_date = car

                # Проверяем, прошло ли 24 часа с момента покупки
                purchase_time = datetime.strptime(purchase_date, '%Y-%m-%d %H:%M:%S') if isinstance(purchase_date,
                                                                                                    str) else purchase_date
                time_since_purchase = datetime.now() - purchase_time

                if time_since_purchase.days >= 1:
                    # Начисляем 1% от стоимости покупки
                    daily_income = purchase_price * 0.01

                    # Обновляем баланс пользователя
                    cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?',
                                   (daily_income, user_id))

                    # Обновляем общий заработок по автомобилю
                    cursor.execute('UPDATE user_cars SET total_earnings = total_earnings + ? WHERE id = ?',
                                   (daily_income, user_car_id))

                    # Создаем транзакцию дохода
                    car_name = self.get_cars(car_id)['name']
                    self.create_transaction(
                        user_id, 'income', daily_income,
                        f'Доход с {car_name}', car_id
                    )

                    # Проверяем, прошло ли 30 дней для автоматической продажи
                    if time_since_purchase.days >= 30:
                        cursor.execute('UPDATE user_cars SET is_active = FALSE WHERE id = ?', (user_car_id,))

            conn.commit()
            print("✅ Ежедневный доход начислен")

        except Exception as e:
            conn.rollback()
            print(f"Error calculating daily income: {e}")
        finally:
            conn.close()

    def create_transaction(self, user_id, transaction_type, amount, description, car_id=None):
        """Создание транзакции"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                           INSERT INTO transactions (user_id, type, amount, description, car_id, created_at)
                           VALUES (?, ?, ?, ?, ?, datetime('now'))
                           ''', (user_id, transaction_type, amount, description, car_id))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error creating transaction: {e}")
            return False

    def get_default_investment_days(self, car_name):
        """Возвращает дефолтные сроки инвестиций на основе имени автомобиля"""
        car_name_lower = car_name.lower()
        
        if 'kia' in car_name_lower and 'rio' in car_name_lower:
            return 20
        elif 'mazda' in car_name_lower:
            return 25
        elif 'audi' in car_name_lower:
            return 25
        elif 'corolla' in car_name_lower:
            return 30
        elif 'bmw' in car_name_lower:
            return 40
        elif 'camry' in car_name_lower:
            return 40
        elif 'mercedes' in car_name_lower or 'benz' in car_name_lower:
            return 50
        elif 'porsche' in car_name_lower:
            return 50
        else:
            return 30

    def add_investment_days_column(self):
        """Добавление колонки investment_days если ее нет"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Проверяем есть ли колонка
        cursor.execute("PRAGMA table_info(cars)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'investment_days' not in columns:
            print("🔄 Добавляем колонку investment_days...")
            cursor.execute('ALTER TABLE cars ADD COLUMN investment_days INTEGER DEFAULT 30')
            conn.commit()
            print("✅ Колонка добавлена")
            
            # Устанавливаем правильные значения
            self.fix_car_investment_days()
        else:
            print("✅ Колонка investment_days уже существует")
        
        conn.close()

    def check_table_structure(self):
        """Проверка структуры таблицы cars"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA table_info(cars)")
        columns = cursor.fetchall()
        
        print("📋 Структура таблицы cars:")
        for col in columns:
            print(f"  {col[1]} ({col[2]}) - индекс: {col[0]}")
        
        conn.close()

    def fix_car_investment_days(self):
        """Исправление сроков инвестиций для всех автомобилей"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Получаем все автомобили
        cursor.execute('SELECT id, name FROM cars')
        all_cars = cursor.fetchall()
        
        for car_id, car_name in all_cars:
            # Определяем правильные значения
            if 'Kia Rio' in car_name:
                yield_rate = 3.0
                investment_days = 20
            elif 'Mazda 3' in car_name:
                yield_rate = 4.0
                investment_days = 25
            elif 'Audi A6' in car_name:
                yield_rate = 4.5
                investment_days = 25
            elif 'Toyota Corolla' in car_name:
                yield_rate = 5.0
                investment_days = 30
            elif 'BMW 3' in car_name:
                yield_rate = 5.5
                investment_days = 40
            elif 'Toyota Camry' in car_name:
                yield_rate = 6.0
                investment_days = 40
            elif 'Mercedes-Benz' in car_name:
                yield_rate = 6.5
                investment_days = 50
            elif 'Porsche 911' in car_name:
                yield_rate = 7.0
                investment_days = 50
            else:
                yield_rate = 1.0
                investment_days = 30
            
            # Обновляем в базе
            cursor.execute('''
                        UPDATE cars 
                        SET yield_rate = ?, investment_days = ?
                        WHERE id = ?
                        ''', (yield_rate, investment_days, car_id))
            
            print(f"✅ Исправлен {car_name}: {yield_rate}% на {investment_days} дней")
        
        conn.commit()
        conn.close()
        print("🎯 Все автомобили исправлены!")

    def get_car_by_id(self, car_id):
        """Получение конкретного автомобиля по ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM cars WHERE id = ? AND is_active = TRUE', (car_id,))
        car_data = cursor.fetchone()
        
        if not car_data:
            conn.close()
            return None
        
        # Используем существующую логику обработки
        try:
            car_id_db = car_data[0]
            name = car_data[1]
            
            # ВАЖНО: Принудительно устанавливаем правильные значения независимо от базы
            if 'Kia Rio' in name:
                yield_rate = 3.0
                investment_days = 20
            elif 'Mazda 3' in name:
                yield_rate = 4.0
                investment_days = 25
            elif 'Audi A6' in name:
                yield_rate = 4.5
                investment_days = 25
            elif 'Toyota Corolla' in name:
                yield_rate = 5.0
                investment_days = 30
            elif 'BMW 3' in name:
                yield_rate = 5.5
                investment_days = 40
            elif 'Toyota Camry' in name:
                yield_rate = 6.0
                investment_days = 40
            elif 'Mercedes-Benz' in name:
                yield_rate = 6.5
                investment_days = 50
            elif 'Porsche 911' in name:
                yield_rate = 7.0
                investment_days = 50
            else:
                # Значения из базы или дефолтные
                yield_rate = car_data[5] if len(car_data) > 5 and car_data[5] else 1.0
                investment_days = car_data[11] if len(car_data) > 11 and car_data[11] else 30
            
            car = {
                'id': car_id_db,
                'name': name,
                'image': car_data[2],
                'category': car_data[3],
                'price': car_data[4],
                'yield_rate': float(yield_rate),
                'year': car_data[6],
                'mileage': car_data[7],
                'description': car_data[8],
                'total_shares': car_data[9],
                'available_shares': car_data[10],
                'investment_days': int(investment_days)
            }
            
            print(f"📊 get_car_by_id: {name} - {yield_rate}% на {investment_days} дней")
            
            conn.close()
            return car
            
        except Exception as e:
            print(f"❌ Error processing car {car_data[1]}: {e}")
            conn.close()
            return None

    def get_cars(self, category=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if category and category != 'all':
            cursor.execute('SELECT * FROM cars WHERE category = ? AND is_active = TRUE', (category,))
        else:
            cursor.execute('SELECT * FROM cars WHERE is_active = TRUE')
        
        cars = []
        for car in cursor.fetchall():
            try:
                # Извлекаем данные
                car_id = car[0]
                name = car[1]
                
                # ВАЖНО: Принудительно устанавливаем правильные значения независимо от базы
                if 'Kia Rio' in name:
                    yield_rate = 3.0
                    investment_days = 20
                elif 'Mazda 3' in name:
                    yield_rate = 4.0
                    investment_days = 25
                elif 'Audi A6' in name:
                    yield_rate = 4.5
                    investment_days = 25
                elif 'Toyota Corolla' in name:
                    yield_rate = 5.0
                    investment_days = 30
                elif 'BMW 3' in name:
                    yield_rate = 5.5
                    investment_days = 40
                elif 'Toyota Camry' in name:
                    yield_rate = 6.0
                    investment_days = 40
                elif 'Mercedes-Benz' in name:
                    yield_rate = 6.5
                    investment_days = 50
                elif 'Porsche 911' in name:
                    yield_rate = 7.0
                    investment_days = 50
                else:
                    # Значения из базы или дефолтные
                    yield_rate = car[5] if len(car) > 5 and car[5] else 1.0
                    investment_days = car[11] if len(car) > 11 and car[11] else 30
                
                car_data = {
                    'id': car_id,
                    'name': name,
                    'image': car[2],
                    'category': car[3],
                    'price': car[4],
                    'yield_rate': float(yield_rate),
                    'year': car[6],
                    'mileage': car[7],
                    'description': car[8],
                    'total_shares': car[9],
                    'available_shares': car[10],
                    'investment_days': int(investment_days)
                }
                
                print(f"📊 get_cars: {name} - {yield_rate}% на {investment_days} дней")
                
                cars.append(car_data)
                
            except Exception as e:
                print(f"❌ Error processing car {car[1]}: {e}")
                continue
        
        conn.close()
        return cars
    
    def get_car(self, category=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if category and category != 'all':
            cursor.execute('SELECT * FROM cars WHERE category = ? AND is_active = TRUE', (category,))
        else:
            cursor.execute('SELECT * FROM cars WHERE is_active = TRUE')
        
        cars = []
        for car in cursor.fetchall():
            try:
                # Извлекаем данные
                car_id = car[0]
                name = car[1]
                
                # ВАЖНО: Принудительно устанавливаем правильные значения независимо от базы
                if 'Kia Rio' in name:
                    yield_rate = 3.0
                    investment_days = 20
                elif 'Mazda 3' in name:
                    yield_rate = 4.0
                    investment_days = 25
                elif 'Audi A6' in name:
                    yield_rate = 4.5
                    investment_days = 25
                elif 'Toyota Corolla' in name:
                    yield_rate = 5.0
                    investment_days = 30
                elif 'BMW 3' in name:
                    yield_rate = 5.5
                    investment_days = 40
                elif 'Toyota Camry' in name:
                    yield_rate = 6.0
                    investment_days = 40
                elif 'Mercedes-Benz' in name:
                    yield_rate = 6.5
                    investment_days = 50
                elif 'Porsche 911' in name:
                    yield_rate = 7.0
                    investment_days = 50
                else:
                    # Значения из базы или дефолтные
                    yield_rate = car[5] if len(car) > 5 and car[5] else 1.0
                    investment_days = car[11] if len(car) > 11 and car[11] else 30
                
                car_data = {
                    'id': car_id,
                    'name': name,
                    'image': car[2],
                    'category': car[3],
                    'price': car[4],
                    'yield_rate': float(yield_rate),
                    'year': car[6],
                    'mileage': car[7],
                    'description': car[8],
                    'total_shares': car[9],
                    'available_shares': car[10],
                    'investment_days': int(investment_days)
                }
                
                print(f"📊 get_cars: {name} - {yield_rate}% на {investment_days} дней")
                
                cars.append(car_data)
                
            except Exception as e:
                print(f"❌ Error processing car {car[1]}: {e}")
                continue
        
        conn.close()
        return cars

    def purchase_car(self, user_id, car_id):
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            print(f"🛒 Database purchase: user_id={user_id}, car_id={car_id}")

            # Получаем данные об автомобиле
            car = self.get_cars(car_id)
            if not car:
                print("❌ Car not found")
                return False, 'Автомобиль не найден'

            print(f"🚗 Car found: {car['name']}, price: {car['price']}")

            # Проверяем баланс пользователя
            user = self.get_user_by_id(user_id)
            if not user:
                print("❌ User not found")
                return False, 'Пользователь не найден'

            print(f"👤 User balance: {user['balance']}, required: {car['price']}")

            # Проверяем, не куплен ли уже автомобиль
            cursor.execute('SELECT id FROM user_cars WHERE user_id = ? AND car_id = ? AND is_active = TRUE',
                           (user_id, car_id))
            existing_car = cursor.fetchone()
            if existing_car:
                print("❌ Car already owned")
                return False, 'Вы уже владеете этим автомобилем'

            if user['balance'] < car['price']:
                print("❌ Insufficient funds")
                return False, 'Недостаточно средств'

            # Обновляем баланс
            cursor.execute('UPDATE users SET balance = balance - ? WHERE id = ?',
                           (car['price'], user_id))

            # Добавляем автомобиль пользователю
            cursor.execute('''
                           INSERT INTO user_cars (user_id, car_id, shares, purchase_price, purchase_date)
                           VALUES (?, ?, 1, ?, CURRENT_TIMESTAMP)
                           ''', (user_id, car_id, car['price']))

            # Создаем транзакцию
            self.create_transaction(
                user_id, 'purchase', -car['price'],
                f'Покупка {car["name"]}', car_id
            )

            conn.commit()
            print("✅ Purchase successful in database")
            return True, 'Покупка успешно завершена'

        except Exception as e:
            conn.rollback()
            print(f"❌ Database purchase error: {e}")
            return False, str(e)
        finally:
            conn.close()

    def ultra_simple_purchase(self, user_id, car_id):
        """Сверх-упрощенная покупка - только основные операции"""
        import time

        for attempt in range(3):
            try:
                conn = self.get_connection()
                cursor = conn.cursor()

                # ТОЛЬКО 2 операции: проверка баланса и обновление
                cursor.execute('SELECT balance FROM users WHERE id = ?', (user_id,))
                user_balance = cursor.fetchone()[0]

                cursor.execute('SELECT price, name FROM cars WHERE id = ?', (car_id,))
                car_data = cursor.fetchone()
                car_price, car_name = car_data

                if user_balance < car_price:
                    conn.close()
                    return False, 'Недостаточно средств'

                # Обновляем баланс
                cursor.execute('UPDATE users SET balance = balance - ? WHERE id = ?',
                               (car_price, user_id))

                # Добавляем автомобиль (теперь с last_income_date)
                cursor.execute('''
                               INSERT INTO user_cars (user_id, car_id, shares, purchase_price, last_income_date)
                               VALUES (?, ?, 1, ?, CURRENT_TIMESTAMP)
                               ''', (user_id, car_id, car_price))

                conn.commit()
                conn.close()

                print(f"✅ Ultra simple purchase successful: user {user_id} bought car {car_id}")
                return True, 'Покупка успешна'

            except sqlite3.OperationalError as e:
                if "locked" in str(e) and attempt < 2:
                    print(f"🔄 Database locked, retrying... (attempt {attempt + 1})")
                    time.sleep(0.5)
                    continue
                else:
                    return False, f'Ошибка базы данных: {e}'
            except Exception as e:
                return False, f'Ошибка: {e}'

    # Обновленный метод calculate_daily_income_for_user
    def calculate_daily_income_for_user(self, user_id):
        """Упрощенный метод начисления дохода (заглушка)"""
        print(f"⚠️ Daily income calculation disabled for user {user_id}")
        return True
        # try:
        #     # Простая логика без сложных запросов
        #     conn = self.get_connection()
        #     cursor = conn.cursor()
        #
        #     # Просто возвращаем успех без реальных операций
        #     conn.close()
        #     return True
        #
        # except Exception as e:
        #     print(f"⚠️ Income calculation skipped: {e}")
        #     return False

    def simple_daily_income(self, user_id):
        """Упрощенное начисление ежедневного дохода"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            # Получаем активные автомобили пользователя
            cursor.execute('''
                           SELECT uc.id, uc.purchase_price, c.name
                           FROM user_cars uc
                                    JOIN cars c ON uc.car_id = c.id
                           WHERE uc.user_id = ?
                             AND uc.is_active = TRUE
                           ''', (user_id,))

            user_cars = cursor.fetchall()
            total_income = 0

            for car in user_cars:
                car_id, purchase_price, car_name = car
                daily_income = purchase_price * 0.01  # 1% в день

                # Начисляем доход
                cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?',
                               (daily_income, user_id))

                # Обновляем общий заработок
                cursor.execute('UPDATE user_cars SET total_earnings = total_earnings + ? WHERE id = ?',
                               (daily_income, car_id))

                total_income += daily_income

            conn.commit()
            conn.close()

            print(f"✅ Начислен доход ${total_income:.2f} пользователю {user_id}")
            return True

        except Exception as e:
            print(f"⚠️ Income calculation error: {e}")
            return False

    def get_available_income(self, user_id):
        """Получение суммы доступной для начисления прибыли"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Получаем активные автомобили пользователя
            cursor.execute('''
                        SELECT uc.id, uc.car_id, uc.purchase_price, uc.purchase_date, 
                                uc.last_income_date, c.name, c.yield_rate, 
                                COALESCE(c.investment_days, 30) as investment_days
                        FROM user_cars uc
                        JOIN cars c ON uc.car_id = c.id
                        WHERE uc.user_id = ?
                            AND uc.is_active = TRUE
                        ''', (user_id,))

            user_cars = cursor.fetchall()
            total_income = 0
            income_details = []

            for car in user_cars:
                user_car_id, car_id, purchase_price, purchase_date, last_income_date, car_name, yield_rate, investment_days = car

                # ДЕБАГ: выводим данные
                print(f"💰 {car_name}: yield={yield_rate}%, days={investment_days}")

                if last_income_date is None:
                    last_income_date = purchase_date

                # Преобразуем даты
                if isinstance(last_income_date, str):
                    last_income_date = datetime.strptime(last_income_date, '%Y-%m-%d %H:%M:%S')
                if isinstance(purchase_date, str):
                    purchase_date = datetime.strptime(purchase_date, '%Y-%m-%d %H:%M:%S')

                # Проверяем, не истек ли срок автомобиля
                days_passed = (datetime.now() - purchase_date).days
                
                print(f"   Прошло дней с покупки: {days_passed} из {investment_days}")
                
                if days_passed >= investment_days:
                    print(f"   ❌ Истек срок")
                    continue

                # Рассчитываем дни с последнего начисления
                now = datetime.now()
                if last_income_date:
                    days_since_last = (now - last_income_date).days
                else:
                    days_since_last = (now - purchase_date).days
                
                # Не даем считать больше дней чем осталось
                days_remaining = investment_days - days_passed
                days_to_calculate = min(days_since_last, days_remaining)
                
                if days_to_calculate > 0:
                    daily_income = purchase_price * (yield_rate / 100)
                    total_car_income = daily_income * days_to_calculate
                    total_income += total_car_income

                    income_details.append({
                        'user_car_id': user_car_id,   # ← ВАЖНО, добавили
                        'car_id': car_id,
                        'car_name': car_name,
                        'income': total_car_income,
                        'days_calculated': days_to_calculate,
                        'yield_rate': yield_rate,
                        'days_remaining': days_remaining,
                        'total_days': investment_days
                    })
                    
                    print(f"   ✅ Доход за {days_to_calculate} дней: ${total_car_income:.2f}")

            print(f"💰 Общий доступный доход: ${total_income:.2f}")
            return total_income, income_details

        except Exception as e:
            print(f"❌ Error calculating available income: {e}")
            import traceback
            traceback.print_exc()
            return 0, []
        finally:
            conn.close()

    def update_car_investment_days(self):
        """Обновление сроков инвестиций для автомобилей"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Устанавливаем правильные сроки для каждого автомобиля
        car_settings = {
            'Kia Rio Comfort': {'yield_rate': 3.0, 'investment_days': 20},
            'Mazda 3 Hatchback': {'yield_rate': 4.0, 'investment_days': 25},
            'Audi A6 Business': {'yield_rate': 4.5, 'investment_days': 25},
            'Toyota Corolla Standard': {'yield_rate': 5.0, 'investment_days': 30},
            'BMW 3 Series Premium': {'yield_rate': 5.5, 'investment_days': 40},
            'Toyota Camry Executive': {'yield_rate': 6.0, 'investment_days': 40},
            'Mercedes-Benz S-Class': {'yield_rate': 6.5, 'investment_days': 50},
            'Porsche 911 Turbo S': {'yield_rate': 7.0, 'investment_days': 50}
        }
        
        for car_name, settings in car_settings.items():
            cursor.execute('''
                        UPDATE cars 
                        SET yield_rate = ?, investment_days = ?
                        WHERE name = ?
                        ''', (settings['yield_rate'], settings['investment_days'], car_name))
            print(f"🔄 Обновлен {car_name}: {settings['yield_rate']}% на {settings['investment_days']} дней")
        
        conn.commit()
        conn.close()
        print("✅ Сроки инвестиций обновлены")

    def get_user_balance(self, telegram_id):
        """Получение баланса пользователя по telegram_id"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT balance FROM users WHERE telegram_id = ?', (telegram_id,))
        result = cursor.fetchone()

        conn.close()

        return result[0] if result else 0.0

    def create_withdrawal_request(self, telegram_id, amount, net_amount, fee, address, status='pending'):
        """Создание заявки на вывод средств и списание баланса"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Начинаем транзакцию
            cursor.execute("BEGIN IMMEDIATE TRANSACTION")
            
            # Находим user_id и текущий баланс по telegram_id
            cursor.execute('SELECT id, balance FROM users WHERE telegram_id = ?', (telegram_id,))
            user_result = cursor.fetchone()
            
            if not user_result:
                conn.rollback()
                raise ValueError("Пользователь не найден")
                
            user_id, current_balance = user_result
            
            # Проверяем достаточно ли средств
            if current_balance < amount:
                conn.rollback()
                raise ValueError("Недостаточно средств на балансе")
            
            # Списание баланса
            new_balance = current_balance - amount
            cursor.execute('UPDATE users SET balance = ? WHERE id = ?', (new_balance, user_id))
            
            # Создаем заявку на вывод
            cursor.execute('''
                INSERT INTO withdrawal_requests 
                (telegram_id, user_id, amount, net_amount, fee, address, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ''', (telegram_id, user_id, amount, net_amount, fee, address, status))
            
            withdrawal_id = cursor.lastrowid
            
            # Создаем транзакцию вывода
            cursor.execute('''
                INSERT INTO transactions (user_id, type, amount, description, status)
                VALUES (?, 'withdrawal', ?, ?, 'pending')
            ''', (user_id, -amount, f'Заявка на вывод #{withdrawal_id}'))
            
            # Коммитим все изменения
            conn.commit()
            
            print(f"✅ Заявка на вывод #{withdrawal_id} создана. Баланс списан.")
            print(f"   Старый баланс: ${current_balance:.2f}")
            print(f"   Новый баланс: ${new_balance:.2f}")
            print(f"   Сумма вывода: ${amount:.2f}")
            
            return withdrawal_id, new_balance
            
        except Exception as e:
            conn.rollback()
            print(f"❌ Error creating withdrawal request: {e}")
            raise e
        finally:
            conn.close()

    def claim_daily_income(self, user_id):
        """Начисление накопленной прибыли пользователю и сброс времени начисления"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("BEGIN IMMEDIATE TRANSACTION")

            # Получаем ВЕСЬ накопленный доход
            total_income, income_details = self.get_available_income(user_id)
            print(f"💰 Total accumulated income for user {user_id}: ${total_income:.2f}")

            if total_income > 0:
                # Получаем текущий баланс пользователя
                cursor.execute('SELECT balance FROM users WHERE id = ?', (user_id,))
                current_balance = cursor.fetchone()[0]

                # Обновляем баланс пользователя
                cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?',
                               (total_income, user_id))

                # Получаем новый баланс
                new_balance = current_balance + total_income

                # ВАЖНОЕ ИЗМЕНЕНИЕ: обновляем last_income_date для каждого автомобиля только ПОСЛЕ начисления
                # Это сбрасывает таймер для следующего накопления
                for car_detail in income_details:
                    cursor.execute('''
                                   UPDATE user_cars
                                   SET last_income_date = CURRENT_TIMESTAMP,
                                       total_earnings   = total_earnings + ?
                                   WHERE user_id = ?
                                     AND car_id IN (SELECT id FROM cars WHERE name = ?)
                                     AND is_active = TRUE
                                   ''', (car_detail['income'], user_id, car_detail['car_name']))

                # Создаем транзакцию
                description = f"Накопленный доход с {len(income_details)} автомобилей"
                cursor.execute('''
                               INSERT INTO transactions (user_id, type, amount, description, status)
                               VALUES (?, 'income', ?, ?, 'completed')
                               ''', (user_id, total_income, description))

                conn.commit()
                print(f"✅ Income claimed successfully: ${total_income:.2f} for user {user_id}")
                return True, total_income, income_details, new_balance
            else:
                conn.rollback()
                print(f"⚠️ No accumulated income available for user {user_id}")
                return False, 0, [], 0

        except Exception as e:
            conn.rollback()
            print(f"❌ Error claiming daily income: {e}")
            return False, 0, [], 0
        finally:
            conn.close()

    def get_all_transactions(self, user_id, limit=10, offset=0):
        """Получение всех транзакций с пагинацией"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       SELECT type, amount, description, created_at, car_id
                       FROM transactions
                       WHERE user_id = ?
                       ORDER BY created_at DESC LIMIT ?
                       OFFSET ?
                       ''', (user_id, limit, offset))

        transactions = []
        for tx in cursor.fetchall():
            transactions.append({
                'type': tx[0],
                'amount': tx[1],
                'title': tx[2],
                'date': tx[3].strftime('%d.%m.%Y') if isinstance(tx[3], datetime) else tx[3],
                'car_id': tx[4]
            })

        conn.close()
        return transactions

    def get_financial_transactions(self, user_id, limit=10, offset=0):
        """Получение ТОЛЬКО финансовых транзакций (для кошелька)"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # ТОЛЬКО финансовые транзакции
        cursor.execute('''
                       SELECT type, amount, description, created_at, car_id
                       FROM transactions
                       WHERE user_id = ?
                       ORDER BY created_at DESC LIMIT ?
                       OFFSET ?
                       ''', (user_id, limit, offset))

        transactions = []
        for tx in cursor.fetchall():
            transactions.append({
                'type': tx[0],
                'amount': tx[1],
                'title': tx[2],
                'date': tx[3].strftime('%d.%m.%Y') if isinstance(tx[3], datetime) else tx[3],
                'car_id': tx[4]
            })

        conn.close()
        return transactions

    def get_transactions_count(self, user_id, transaction_type='all'):
        """Получение общего количества транзакций"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if transaction_type == 'financial':
            cursor.execute('''
                           SELECT COUNT(*)
                           FROM transactions
                           WHERE user_id = ?
                           ''', (user_id,))
        else:
            cursor.execute('''
                           SELECT COUNT(*)
                           FROM transactions
                           WHERE user_id = ?
                           ''', (user_id,))

        count = cursor.fetchone()[0]
        conn.close()
        return count

    def initialize_referral_codes(self):
        """Инициализация реферальных кодов для существующих пользователей"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Получаем всех пользователей без реферального кода
            cursor.execute('SELECT id FROM users WHERE referral_code IS NULL')
            users = cursor.fetchall()

            import secrets
            updated = 0

            for user in users:
                user_id = user[0]
                # Генерируем уникальный код
                code = secrets.token_hex(4).upper()  # 8-символьный код

                # Проверяем уникальность кода
                cursor.execute('SELECT id FROM users WHERE referral_code = ?', (code,))
                if cursor.fetchone():
                    continue  # Если код уже существует, пропускаем

                # Обновляем код пользователя
                cursor.execute('UPDATE users SET referral_code = ? WHERE id = ?', (code, user_id))
                updated += 1

            conn.commit()
            print(f"✅ Инициализировано {updated} реферальных кодов")

        except Exception as e:
            print(f"❌ Ошибка инициализации реферальных кодов: {e}")
        finally:
            conn.close()

    def get_complete_transactions(self, user_id, limit=10, offset=0):
        """Получение всех транзакций пользователя"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute('''
                           SELECT type,
                                  amount,
                                  description,
                                  car_id,
                                  created_at
                           FROM transactions
                           WHERE user_id = ?
                           ORDER BY created_at DESC LIMIT ?
                           OFFSET ?
                           ''', (user_id, limit, offset))

            transactions = []
            for row in cursor.fetchall():
                transaction_type, amount, description, car_id, created_at = row

                # Форматируем дату
                if isinstance(created_at, str):
                    date_str = created_at.split()[0]  # Берем только дату
                else:
                    date_str = created_at.strftime('%d.%m.%Y')

                transactions.append({
                    'type': transaction_type,
                    'amount': float(amount),
                    'title': description,
                    'date': date_str,
                    'car_id': car_id
                })

            conn.close()
            return transactions

        except Exception as e:
            print(f"Error getting transactions: {e}")
            return []

    def clear_pending_income_notifications(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('''
                UPDATE income_notifications
                SET notified = TRUE
                WHERE user_id = ? AND notified = FALSE
            ''', (user_id,))
            conn.commit()
        finally:
            conn.close()

    def generate_income_notifications(self):
        """
        Создаёт уведомления для пользователей, у которых появился доступный доход.
        Важно: record_income_notification уже защищён от дублей.
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            # Берём всех пользователей, у кого есть активные авто
            cursor.execute('''
                SELECT DISTINCT user_id
                FROM user_cars
                WHERE is_active = TRUE
            ''')
            user_ids = [row[0] for row in cursor.fetchall()]
        finally:
            conn.close()

        # Для каждого пользователя считаем доход и, если он > 0, создаём уведомление
        for user_id in user_ids:
            total_income, income_details = self.get_available_income(user_id)
            if total_income > 0:
                self.record_income_notification(user_id, total_income, income_details)

    def record_income_notification(self, user_id, amount, income_details):
        """Запись уведомления о начисленном доходе (без дублей)"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # 1) Если уже есть pending-уведомление — новое не создаем
            cursor.execute('''
                SELECT 1
                FROM income_notifications
                WHERE user_id = ? AND notified = FALSE
                LIMIT 1
            ''', (user_id,))
            if cursor.fetchone():
                return False  # уже есть уведомление в очереди

            # 2) Иначе создаем
            cursor.execute('''
                INSERT INTO income_notifications (user_id, amount, details, created_at, notified)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP, FALSE)
            ''', (user_id, amount, json.dumps(income_details)))

            conn.commit()
            return True
        except Exception as e:
            print(f"Error recording income notification: {e}")
            return False
        finally:
            conn.close()

    def get_pending_income_notifications(self):
        """Получение неначисленных уведомлений о доходе"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       SELECT id, user_id, amount, details
                       FROM income_notifications
                       WHERE notified = FALSE
                       ''')

        notifications = []
        for notif in cursor.fetchall():
            notifications.append({
                'id': notif[0],
                'user_id': notif[1],
                'amount': notif[2],
                'details': json.loads(notif[3])
            })

        conn.close()
        return notifications

    def mark_notification_sent(self, notification_id):
        """Пометить уведомление как отправленное"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       UPDATE income_notifications
                       SET notified = TRUE
                       WHERE id = ?
                       ''', (notification_id,))

        conn.commit()
        conn.close()

    def deactivate_expired_cars(self):
        """Автоматическое отключение автомобилей после индивидуального срока"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                        SELECT uc.id, uc.user_id, uc.car_id, uc.purchase_date, 
                                c.name, c.investment_days, uc.purchase_price
                        FROM user_cars uc
                        JOIN cars c ON uc.car_id = c.id
                        WHERE uc.is_active = TRUE
                        ''')

            user_cars = cursor.fetchall()
            now = datetime.now()

            for car in user_cars:
                user_car_id, user_id, car_id, purchase_date, car_name, investment_days, purchase_price = car

                if isinstance(purchase_date, str):
                    purchase_date = datetime.strptime(purchase_date, '%Y-%m-%d %H:%M:%S')

                days_passed = (now - purchase_date).days
                print(f"📅 {car_name}: прошло {days_passed} дней из {investment_days}")

                if days_passed >= investment_days:
                    # Деактивируем автомобиль
                    cursor.execute('UPDATE user_cars SET is_active = FALSE WHERE id = ?', (user_car_id,))

                    # Возвращаем стоимость автомобиля на баланс
                    cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?',
                                (purchase_price, user_id))

                    # Создаем транзакцию возврата
                    self.create_transaction(
                        user_id, 'sale', purchase_price,
                        f'Автоматическая продажа {car_name} через {investment_days} дней', car_id
                    )

                    print(f"✅ Автомобиль {car_name} деактивирован после {investment_days} дней")

            conn.commit()

        except Exception as e:
            conn.rollback()
            print(f"❌ Error deactivating expired cars: {e}")
        finally:
            conn.close()

    def purchase_car(self, user_id, car_id):
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            print(f"🛒 Database purchase: user_id={user_id}, car_id={car_id}")

            # Получаем данные об автомобиле
            cursor.execute('SELECT * FROM cars WHERE id = ?', (car_id,))
            car_data = cursor.fetchone()
            if not car_data:
                print("❌ Car not found")
                return False, 'Автомобиль не найден'

            car = {
                'id': car_data[0],
                'name': car_data[1],
                'price': car_data[4]
            }

            print(f"🚗 Car found: {car['name']}, price: {car['price']}")

            # Проверяем баланс пользователя
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            user_data = cursor.fetchone()
            if not user_data:
                print("❌ User not found")
                return False, 'Пользователь не найден'

            user_balance = user_data[5]  # balance field
            print(f"👤 User balance: {user_balance}, required: {car['price']}")

            if user_balance < car['price']:
                print("❌ Insufficient funds")
                return False, 'Недостаточно средств'

            # Обновляем баланс
            cursor.execute('UPDATE users SET balance = balance - ? WHERE id = ?',
                           (car['price'], user_id))

            # Добавляем автомобиль пользователю
            cursor.execute('''
                           INSERT INTO user_cars (user_id, car_id, shares, purchase_price, purchase_date)
                           VALUES (?, ?, 1, ?, CURRENT_TIMESTAMP)
                           ''', (user_id, car_id, car['price']))

            # Создаем транзакцию
            cursor.execute('''
                           INSERT INTO transactions (user_id, type, amount, description, car_id, status)
                           VALUES (?, 'purchase', ?, ?, ?, 'completed')
                           ''', (user_id, -car['price'], f'Покупка {car["name"]}', car_id))

            conn.commit()
            print("✅ Purchase successful in database")
            return True, 'Покупка успешно завершена'

        except Exception as e:
            conn.rollback()
            print(f"❌ Database purchase error: {e}")
            return False, str(e)
        finally:
            conn.close()

    def get_user_cars(self, user_id):
        """Получение автомобилей пользователя С investment_days"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                uc.*,
                c.name,
                c.image,
                c.yield_rate,
                c.investment_days,  -- ДОБАВЛЕНО ЭТО ПОЛЕ! (используйте -- вместо #)
                c.category
            FROM user_cars uc
            JOIN cars c ON uc.car_id = c.id
            WHERE uc.user_id = ?
            ORDER BY uc.purchase_date DESC
        ''', (user_id,))
        
        cars = cursor.fetchall()
        conn.close()
        
        # Преобразуем в словари с правильными ключами
        result = []
        for car in cars:
            car_dict = {
                'id': car[0],
                'user_id': car[1],
                'car_id': car[2],
                'shares': car[3],
                'purchase_price': car[4],
                'purchase_date': car[5],
                'total_earnings': car[6],
                'is_active': bool(car[7]),
                'last_income_date': car[8],
                'name': car[9],
                'image': car[10],
                'yield_rate': car[11],
                'investment_days': car[12],  # Это поле теперь есть!
                'category': car[13]
            }
            
            # ОТЛАДКА: Выводим в логи сервера
            print(f"🚗 User car loaded: {car_dict['name']}, investment_days={car_dict['investment_days']}")
            
            result.append(car_dict)
        
        return result

    def get_recent_activities(self, user_id, limit=10):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       SELECT type, description, amount, created_at, car_id
                       FROM transactions
                       WHERE user_id = ?
                       ORDER BY created_at DESC LIMIT ?
                       ''', (user_id, limit))

        activities = []
        for activity in cursor.fetchall():
            activities.append({
                'type': activity[0],
                'title': activity[1],
                'amount': activity[2],
                'date': activity[3],
                'car_id': activity[4]
            })

        conn.close()
        return activities

    def get_user_by_id(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()

        conn.close()

        if user:
            return {
                'id': user[0],
                'telegram_id': user[1],
                'username': user[2],
                'first_name': user[3],
                'last_name': user[4],
                'balance': user[5],
                'wallet_id': user[6],
                'created_at': user[7]
            }
        return None

    def add_crypto_address(self, user_id, currency, address):
        conn = self.get_connection()
        cursor = conn.cursor()

        # Деактивируем старые адреса для этой валюты
        cursor.execute('''
                       UPDATE crypto_addresses
                       SET is_active = FALSE
                       WHERE user_id = ?
                         AND currency = ?
                       ''', (user_id, currency))

        # Добавляем новый адрес
        cursor.execute('''
                       INSERT INTO crypto_addresses (user_id, currency, address)
                       VALUES (?, ?, ?)
                       ''', (user_id, currency, address))

        conn.commit()
        conn.close()

    def get_crypto_address(self, user_id, currency):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       SELECT address
                       FROM crypto_addresses
                       WHERE user_id = ?
                         AND currency = ?
                         AND is_active = TRUE
                       ORDER BY created_at DESC LIMIT 1
                       ''', (user_id, currency))

        result = cursor.fetchone()
        conn.close()

        return result[0] if result else None

    def create_payment(self, user_id, currency, amount, address):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       INSERT INTO payments (user_id, currency, amount, address, status)
                       VALUES (?, ?, ?, ?, 'pending')
                       ''', (user_id, currency, amount, address))

        conn.commit()
        conn.close()

    def add_demo_cars(self):
        """Добавление автомобилей с новой структурой доходности"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) FROM cars')
        count = cursor.fetchone()[0]

        if count == 0:
            print("🔄 Добавление автомобилей с новой доходностью...")
            real_cars = [
                {
                    'name': 'Kia Rio Comfort',
                    'image': 'images/kia_rio.jpg',
                    'category': 'economy',
                    'price': 10.0,
                    'yield_rate': 3.0,  # 3% в день
                    'year': 2023,
                    'mileage': '38 000 км',
                    'description': 'Компактный и экономичный автомобиль. 3% в день.',
                    'total_shares': 50,
                    'available_shares': 50,
                    'investment_days': 20  # 20 дней срок
                },
                {
                    'name': 'Mazda 3 Hatchback',
                    'image': 'images/mazda_3.jpg',
                    'category': 'economy',
                    'price': 25.0,
                    'yield_rate': 4.0,  # 4% в день
                    'year': 2023,
                    'mileage': '35 000 км',
                    'description': 'Стильный хэтчбек. 4% в день.',
                    'total_shares': 90,
                    'available_shares': 90,
                    'investment_days': 25  # 25 дней срок
                },
                {
                    'name': 'Audi A6 Business',
                    'image': 'images/audi_a6.jpg',
                    'category': 'economy',
                    'price': 40.0,
                    'yield_rate': 4.5,  # 4.5% в день
                    'year': 2023,
                    'mileage': '32 000 км',
                    'description': 'Комфортабельный седан бизнес-класса. 4.5% в день.',
                    'total_shares': 30,
                    'available_shares': 30,
                    'investment_days': 25  # 25 дней срок
                },
                {
                    'name': 'Toyota Corolla Standard',
                    'image': 'images/toyota_corolla.jpg',
                    'category': 'economy',
                    'price': 70.0,
                    'yield_rate': 5.0,  # 5% в день
                    'year': 2023,
                    'mileage': '40 000 км',
                    'description': 'Надежный автомобиль. 5% в день.',
                    'total_shares': 120,
                    'available_shares': 120,
                    'investment_days': 30  # 30 дней срок
                },
                {
                    'name': 'BMW 3 Series Premium',
                    'image': 'images/bmw_3.jpg',
                    'category': 'premium',
                    'price': 125.0,
                    'yield_rate': 5.5,  # 5.5% в день
                    'year': 2024,
                    'mileage': '15 000 км',
                    'description': 'Премиальный седан. 5.5% в день.',
                    'total_shares': 25,
                    'available_shares': 25,
                    'investment_days': 40  # 40 дней срок
                },
                {
                    'name': 'Toyota Camry Executive',
                    'image': 'images/toyota_camry.jpg',
                    'category': 'premium',
                    'price': 160.0,
                    'yield_rate': 6.0,  # 6% в день
                    'year': 2023,
                    'mileage': '25 000 км',
                    'description': 'Популярный седан премиум-класса. 6% в день.',
                    'total_shares': 40,
                    'available_shares': 40,
                    'investment_days': 40  # 40 дней срок
                },
                {
                    'name': 'Mercedes-Benz S-Class',
                    'image': 'images/hyundai_solaris.jpg',
                    'category': 'premium',
                    'price': 250.0,
                    'yield_rate': 6.5,  # 6.5% в день
                    'year': 2024,
                    'mileage': '10 000 км',
                    'description': 'Флагманский седан. 6.5% в день.',
                    'total_shares': 15,
                    'available_shares': 15,
                    'investment_days': 50  # 50 дней срок
                },
                {
                    'name': 'Porsche 911 Turbo S',
                    'image': 'images/porsche_911.jpg',
                    'category': 'premium',
                    'price': 400.0,
                    'yield_rate': 7.0,  # 7% в день
                    'year': 2024,
                    'mileage': '8 000 км',
                    'description': 'Легендарный спортивный автомобиль. 7% в день.',
                    'total_shares': 15,
                    'available_shares': 15,
                    'investment_days': 50  # 50 дней срок
                }
            ]

            for car in real_cars:
                cursor.execute('''
                    INSERT INTO cars (name, image, category, price, yield_rate, year, mileage, description, 
                                    total_shares, available_shares, investment_days)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    car['name'], car['image'], car['category'], car['price'],
                    car['yield_rate'], car['year'], car['mileage'], car['description'],
                    car['total_shares'], car['available_shares'], car['investment_days']
                ))

            conn.commit()
            print(f"✅ {len(real_cars)} автомобилей добавлены с разными сроками инвестиций")

        conn.close()

    # Добавим эти методы в класс Database


    def check_expired_cars(self):
        """Проверяет автомобили, у которых истек срок, и возвращает деньги"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # Находим авто, купленные больше N дней назад
            cursor.execute('''
                SELECT uc.id, uc.user_id, uc.car_id, uc.purchase_price, c.name, 
                    uc.purchase_date, c.investment_days
                FROM user_cars uc
                JOIN cars c ON uc.car_id = c.id
                WHERE uc.is_active = 1 
                AND DATE(uc.purchase_date, '+' || c.investment_days || ' days') <= DATE('now')
            ''')
            
            expired_cars = cursor.fetchall()
            
            for car in expired_cars:
                user_car_id, user_id, car_id, purchase_price, car_name, purchase_date, investment_days = car
                
                # 1. Возвращаем деньги на баланс
                cursor.execute('''
                    UPDATE users 
                    SET balance = balance + ? 
                    WHERE id = ?
                ''', (purchase_price, user_id))
                
                # 2. Создаем запись о возврате
                cursor.execute('''
                    INSERT INTO transactions 
                    (user_id, type, amount, description, car_id)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    user_id, 
                    'car_return', 
                    purchase_price, 
                    f'Возврат средств за автомобиль {car_name} (срок {investment_days} дней истек)',
                    car_id
                ))
                
                # 3. Помечаем авто как неактивное
                cursor.execute('''
                    UPDATE user_cars 
                    SET is_active = 0, 
                        total_earnings = total_earnings + ?
                    WHERE id = ?
                ''', (purchase_price, user_car_id))
                
                # 4. Освобождаем долю в основном каталоге
                cursor.execute('''
                    UPDATE cars 
                    SET available_shares = available_shares + 1 
                    WHERE id = ?
                ''', (car_id,))
                
                print(f"✅ Авто {car_name} возвращено пользователю {user_id}. Возвращено ${purchase_price}")
            
            conn.commit()
            return len(expired_cars)
            
        except Exception as e:
            conn.rollback()
            print(f"❌ Ошибка при проверке истекших авто: {e}")
            return 0
        finally:
            conn.close()

    def create_payment_request(self, user_id, currency, amount, address):
        """Создание запроса на пополнение"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                           INSERT INTO payments (user_id, currency, amount, address, status)
                           VALUES (?, ?, ?, ?, 'pending')
                           ''', (user_id, currency, amount, address))

            payment_id = cursor.lastrowid
            conn.commit()
            return payment_id
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def confirm_payment(self, payment_id, tx_hash):
        """Подтверждение платежа"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Получаем данные платежа
            cursor.execute('SELECT user_id, amount FROM payments WHERE id = ?', (payment_id,))
            payment = cursor.fetchone()

            if payment:
                user_id, amount = payment

                # Обновляем баланс пользователя
                cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?', (amount, user_id))

                # Обновляем статус платежа
                cursor.execute('''
                               UPDATE payments
                               SET status       = 'completed',
                                   tx_hash      = ?,
                                   confirmed_at = CURRENT_TIMESTAMP
                               WHERE id = ?
                               ''', (tx_hash, payment_id))

                # Создаем транзакцию
                self.create_transaction(
                    user_id, 'deposit', amount,
                    f'Пополнение баланса', None
                )

                conn.commit()
                return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_payment_by_address(self, address):
        """Получение платежа по адресу"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM payments WHERE address = ?', (address,))
        payment = cursor.fetchone()

        conn.close()

        if payment:
            return {
                'id': payment[0],
                'user_id': payment[1],
                'currency': payment[2],
                'amount': payment[3],
                'address': payment[4],
                'tx_hash': payment[5],
                'status': payment[6],
                'created_at': payment[7],
                'confirmed_at': payment[8]
            }
        return None

    def get_active_payments(self, user_id):
        """Получение активных платежей пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       SELECT *
                       FROM payments
                       WHERE user_id = ?
                         AND status = 'pending'
                       ORDER BY created_at DESC
                       ''', (user_id,))

        payments = []
        for payment in cursor.fetchall():
            payments.append({
                'id': payment[0],
                'user_id': payment[1],
                'currency': payment[2],
                'amount': payment[3],
                'address': payment[4],
                'tx_hash': payment[5],
                'status': payment[6],
                'created_at': payment[7],
                'confirmed_at': payment[8]
            })

        conn.close()
        return payments

    def apply_referral_bonus_on_first_purchase(self, buyer_user_id, purchase_amount):
        """
        Начисляет реферальный бонус ТОЛЬКО при первой покупке реферала
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            # Ищем реферала, который ещё не покупал
            cursor.execute("""
                SELECT id, referrer_id
                FROM referrals
                WHERE referred_id = ?
                AND (has_purchased IS NULL OR has_purchased = 0)
                LIMIT 1
            """, (buyer_user_id,))
            referral = cursor.fetchone()

            # Если не реферал или бонус уже выдан — выходим
            if not referral:
                return

            referral_id, referrer_id = referral

            # ===== БОНУС =====
            # ПРОСТОЙ ВАРИАНТ: 5% от первой покупки
            bonus = round(purchase_amount * 0.05, 2)

            if bonus <= 0:
                return

            # Начисляем деньги рефереру
            cursor.execute(
                "UPDATE users SET balance = balance + ? WHERE id = ?",
                (bonus, referrer_id)
            )

            # Помечаем, что бонус уже выдан
            cursor.execute(
                "UPDATE referrals SET has_purchased = 1 WHERE id = ?",
                (referral_id,)
            )

            conn.commit()
            print(f"Реферальный бонус {bonus}$ начислен пользователю {referrer_id}")

        except Exception as e:
            conn.rollback()
            print("Ошибка реферального бонуса:", e)
        finally:
            conn.close()


    def process_daily_income(self):
        """Начисление ежедневного дохода всем пользователям"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            # Получаем все активные автомобили пользователей
            cursor.execute('''
                           SELECT uc.id, uc.user_id, uc.car_id, uc.shares, c.yield_rate, c.price
                           FROM user_cars uc
                                    JOIN cars c ON uc.car_id = c.id
                           WHERE uc.is_active = TRUE
                           ''')

            user_cars = cursor.fetchall()

            for car in user_cars:
                user_car_id, user_id, car_id, shares, yield_rate, car_price = car

                # Рассчитываем дневной доход (месячная доходность / 30 дней)
                daily_income = (car_price * (yield_rate / 100)) / 30

                # Начисляем доход
                cursor.execute('''
                               UPDATE users
                               SET balance = balance + ?
                               WHERE id = ?
                               ''', (daily_income, user_id))

                # Обновляем общий заработок по автомобилю
                cursor.execute('''
                               UPDATE user_cars
                               SET total_earnings = total_earnings + ?
                               WHERE id = ?
                               ''', (daily_income, user_car_id))

                # Создаем транзакцию дохода
                car_name = self.get_cars(car_id)['name']
                self.create_transaction(
                    user_id, 'income', daily_income,
                    f'Доход с {car_name}', car_id
                )

            conn.commit()

        except Exception as e:
            conn.rollback()
            print(f"Error processing daily income: {e}")
        finally:
            conn.close()

