import logging
import threading
import time
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
import requests
from config import Config

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Базовая ссылка на ваш Mini App
WEB_APP_URL = "https://carsharedeli.ru"


class CarShareBot:
    def __init__(self):
        self.token = Config.BOT_TOKEN
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        self.application = None

        # Запускаем фоновую проверку уведомлений
        self.start_notification_checker()

    def start_notification_checker(self):
        """Запуск фоновой проверки уведомлений о доходе"""

        def check_notifications():
            while True:
                try:
                    self.process_income_notifications()
                    time.sleep(30)  # Проверяем каждые 30 секунд
                except Exception as e:
                    logger.error(f"Error in notification checker: {e}")
                    time.sleep(60)

        thread = threading.Thread(target=check_notifications, daemon=True)
        thread.start()
        logger.info("✅ Income notification checker started")

    def process_income_notifications(self):
        """Обработка ожидающих уведомлений о доходе"""
        try:
            from database import Database
            db = Database()

            notifications = db.get_pending_income_notifications()

            if notifications:
                logger.info(f"📨 Found {len(notifications)} pending income notifications")

            for notification in notifications:
                user_id = notification['user_id']
                amount = notification['amount']
                details = notification['details']

                # Получаем telegram_id пользователя
                user = db.get_user_by_id(user_id)
                if user and user.get('telegram_id'):
                    # Отправляем уведомление
                    if self.send_income_notification_api(user['telegram_id'], amount, details):
                        # Помечаем как отправленное
                        db.mark_notification_sent(notification['id'])
                        logger.info(f"✅ Income notification sent to user {user_id} (${amount:.2f})")
                    else:
                        logger.error(f"❌ Failed to send notification to user {user_id}")
                else:
                    logger.error(f"❌ User not found for notification: {notification}")

        except Exception as e:
            logger.error(f"Error processing income notifications: {e}")

    def send_income_notification_api(self, chat_id, amount, income_details):
        """Отправка уведомления о НАЧИСЛЕННОМ доходе с кнопкой получения (используя API напрямую)"""
        try:
            message = f"""
💰 <b>На ваш счет поступил доход!</b>

💎 Нажмите кнопку "Получить прибыль" в кошельке чтобы зачислить средства на баланс
❗ Необходимо забрать существующий доход в течении 24-х часов чтобы получить новый!

<b>Следующее начисление через 24 часа</b>
            """

            # Создаем инлайн клавиатуру
            keyboard = [
                [InlineKeyboardButton(
                    text="💰 Получить прибыль",
                    web_app=WebAppInfo(url=WEB_APP_URL)
                )]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            # Отправляем сообщение через API
            payload = {
                "chat_id": chat_id,
                "text": message,
                "parse_mode": "HTML",
                "reply_markup": reply_markup.to_json()
            }

            response = requests.post(
                f"{self.base_url}/sendMessage",
                json=payload,
                timeout=10
            )

            if response.status_code == 200:
                logger.info(f"✅ Income notification sent to {chat_id}")
                return True
            else:
                logger.error(f"❌ Failed to send income notification: {response.text}")
                return False

        except Exception as e:
            logger.error(f"❌ Error sending income notification: {e}")
            return False

    def create_main_keyboard(self, referral_code=None):
        """Создает основную клавиатуру с кнопками"""
        if referral_code:
            web_app_url = f"{WEB_APP_URL}?startapp={referral_code}"
        else:
            web_app_url = WEB_APP_URL

        keyboard = [
            [
                InlineKeyboardButton(
                    text="🚗 Инвестировать",
                    web_app=WebAppInfo(url=web_app_url)
                )
            ]
        ]
        return InlineKeyboardMarkup(keyboard)

    def create_play_button(self, referral_code=None):
        """Создает инлайн клавиатуру с кнопкой 'Играть'"""
        if referral_code:
            web_app_url = f"{WEB_APP_URL}?startapp={referral_code}"
        else:
            web_app_url = WEB_APP_URL

        keyboard = [[
            InlineKeyboardButton(
                text="🚗 Инвестировать",
                web_app=WebAppInfo(url=web_app_url)
            )
        ]]
        return InlineKeyboardMarkup(keyboard)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /start"""
        user = update.effective_user
        chat_id = update.effective_chat.id

        # Получаем параметр из команды /start (например: /start ref_ABC123)
        args = context.args
        referral_code = None

        if args and len(args) > 0:
            referral_code = args[0]  # Это будет "ref_B5E9BF3E"
            logger.info(f"👤 {user.first_name} (@{user.username}) sent: /start {referral_code}")
        else:
            logger.info(f"👤 {user.first_name} (@{user.username}) sent: /start")

        # Создаем или получаем пользователя в базе данных через API
        try:
            # Сначала регистрируем пользователя в системе
            user_data = {
                'telegram_id': user.id,
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name
            }

            # Если есть реферальный код, добавляем его
            if referral_code and referral_code.startswith('ref_'):
                user_data['referral_code'] = referral_code

            # Отправляем запрос к вашему API
            response = requests.post(
                f"{WEB_APP_URL}/api/user/create",
                json=user_data,
                timeout=10
            )

            if response.status_code == 200:
                logger.info(f"✅ User {user.id} created/updated in database")

                # Если есть реферальный код, логируем это
                if referral_code and referral_code.startswith('ref_'):
                    logger.info(f"🎯 Referral code processed: {referral_code} for user {user.id}")
            else:
                logger.error(f"❌ Failed to create user: {response.text}")

        except Exception as e:
            logger.error(f"❌ Error creating user: {e}")

        # Текст приветствия
        if referral_code:
            welcome_text = f"""
👋 Добро пожаловать в CarShare, {user.first_name}!

💡 <b>Как это работает:</b>
1. Покупаете доли в автомобилях
2. Автомобили работают в каршеринге
3. Получаете ежедневный доход

Чтобы начать - нажмите кнопку ниже!
            """
        else:
            welcome_text = f"""
👋 Добро пожаловать в CarShare, {user.first_name}!

💡 <b>Как мы работаем:</b>
1. Покупаете доли в автомобилях
2. Автомобили работают в каршеринге
3. Получаете ежедневный доход

Чтобы начать - нажмите кнопку ниже!
            """

        # Отправляем приветственное сообщение
        await update.message.reply_text(
            welcome_text,
            reply_markup=self.create_main_keyboard(referral_code),
            parse_mode='HTML'
        )

        logger.info(f"✅ Message sent to {chat_id}")

    async def catalog_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /catalog"""
        chat_id = update.effective_chat.id

        catalog_text = f"""
📋 <b>Каталог автомобилей</b>

В нашем каталоге доступны автомобили для инвестирования:

🚗 <b>Hyundai Solaris Basic</b> - $20/доля (1% в день)
🚙 <b>Kia Rio Comfort</b> - $50/доля (1% в день)  
🚘 <b>BMW 3 Series Premium</b> - $100/доля (1% в день)

Нажмите кнопку ниже чтобы открыть приложение и начать инвестировать!
        """

        await update.message.reply_text(
            catalog_text,
            reply_markup=self.create_play_button(),
            parse_mode='HTML'
        )

    async def income_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /income"""
        chat_id = update.effective_chat.id

        income_text = """
💰 <b>Информация о доходах</b>

📈 <b>Как работает начисление:</b>
• 1% в день от стоимости каждой доли
• Автоматическое начисление каждые 24 часа
• Уведомление в боте при новом доходе
• Кнопка "Получить прибыль" в уведомлении

💳 <b>Как получить доход:</b>
1. Дождитесь уведомления от бота
2. Нажмите "Получить прибыль" в уведомлении
3. В приложении нажмите кнопку "Получить прибыль"
4. Средства поступят на ваш баланс

⏰ <b>Сроки инвестиции:</b>
• Каждый автомобиль: 30 дней
• Автоматическая продажа по истечении срока
• Возврат стоимости доли на баланс

Начните инвестировать прямо сейчас!
        """

        await update.message.reply_text(
            income_text,
            reply_markup=self.create_main_keyboard(),
            parse_mode='HTML'
        )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /help"""
        help_text = f"""
❓ <b>Помощь по CarShare</b>

📖 <b>Основные команды:</b>
/start - Начало работы
/catalog - Просмотр каталога автомобилей  
/help - Эта справка
/income - Информация о доходах

💼 <b>Как начать инвестировать:</b>
1. Нажмите кнопку "Открыть приложение"
2. Зарегистрируйтесь через Telegram
3. Пополните баланс
4. Выберите автомобиль для инвестирования

💰 <b>Доходность:</b>
• 1% в день от стоимости доли
• Автоматические начисления каждые 24 часа
• Уведомления в боте о новых начислениях
• Кнопка "Получить прибыль" в уведомлениях

🤖 <b>Техническая поддержка:</b> @{Config.BOT_USERNAME}
        """

        await update.message.reply_text(
            help_text,
            reply_markup=self.create_main_keyboard(),
            parse_mode='HTML'
        )

    async def referral_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка команды /referral - получение реферальной ссылки"""
        user = update.effective_user

        try:
            # Получаем реферальную ссылку пользователя через API
            response = requests.get(
                f"{WEB_APP_URL}/api/referral/link?telegram_id={user.id}",
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                referral_link = data.get('link', '')

                if referral_link:
                    # Генерируем уникальный реферальный код для кнопки WebApp
                    web_app_ref_url = f"{WEB_APP_URL}?startapp={referral_link.split('=')[-1]}"

                    referral_text = f"""
👥 <b>Ваша реферальная ссылка:</b>

<code>{referral_link}</code>

📊 <b>Как работает реферальная система:</b>
1. Вы приглашаете друзей по ссылке
2. Друзья регистрируются и покупают автомобили
3. Вы получаете процент от их дохода!

💰 <b>Процентные уровни:</b>
• 1-9 рефералов: 0.1%
• 10-19 рефералов: 0.2%
• 20-49 рефералов: 0.2%
• 50-99 рефералов: 0.4%
• 100+ рефералов: 0.5%

🎯 Приглашайте друзей и увеличивайте свой доход!
                    """

                    keyboard = [
                        [InlineKeyboardButton("📋 Скопировать ссылку", callback_data="copy_referral")],
                        [InlineKeyboardButton("🚀 Открыть Mini App", web_app=WebAppInfo(url=web_app_ref_url))]
                    ]
                    reply_markup = InlineKeyboardMarkup(keyboard)

                    await update.message.reply_text(
                        referral_text,
                        reply_markup=reply_markup,
                        parse_mode='HTML'
                    )
                else:
                    await update.message.reply_text(
                        "⚠️ Реферальная ссылка еще не сгенерирована. Откройте Mini App для начала работы.",
                        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
                            "🚀 Открыть CarShare",
                            web_app=WebAppInfo(url=WEB_APP_URL)
                        )]])
                    )
            else:
                await update.message.reply_text(
                    "❌ Ошибка получения реферальной ссылки. Попробуйте позже."
                )

        except Exception as e:
            logger.error(f"Error getting referral link: {e}")
            await update.message.reply_text(
                "❌ Ошибка получения реферальной ссылки. Попробуйте позже."
            )

    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка нажатий на inline-кнопки"""
        query = update.callback_query
        await query.answer()
        chat_id = query.message.chat.id

        if query.data == "catalog":
            catalog_text = f"""
📋 <b>Каталог автомобилей</b>

В нашем каталоге доступны автомобили для инвестирования:

🚗 <b>Hyundai Solaris Basic</b> - $20/доля (1% в день)
🚙 <b>Kia Rio Comfort</b> - $50/доля (1% в день)  
🚘 <b>BMW 3 Series Premium</b> - $100/доля (1% в день)

Нажмите кнопку ниже чтобы открыть приложение и начать инвестировать!
            """

            await query.edit_message_text(
                catalog_text,
                reply_markup=self.create_play_button(),
                parse_mode='HTML'
            )

        elif query.data == "income_info":
            income_text = """
💰 <b>Информация о доходах</b>

📈 <b>Как работает начисление:</b>
• 1% в день от стоимости каждой доли
• Автоматическое начисление каждые 24 часа
• Уведомление в боте при новом доходе
• Кнопка "Получить прибыль" в уведомлении

💳 <b>Как получить доход:</b>
1. Дождитесь уведомления от бота
2. Нажмите "Получить прибыль" в уведомлении
3. В приложении нажмите кнопку "Получить прибыль"
4. Средства поступят на ваш баланс

⏰ <b>Сроки инвестиции:</b>
• Каждый автомобиль: 30 дней
• Автоматическая продажа по истечении срока
• Возврат стоимости доли на баланс

Начните инвестировать прямо сейчас!
            """

            await query.edit_message_text(
                income_text,
                reply_markup=self.create_main_keyboard(),
                parse_mode='HTML'
            )

        elif query.data == "copy_referral":
            # Получаем текст сообщения (там должна быть ссылка)
            message_text = query.message.text
            # Ищем ссылку в тексте (между <code> и </code>)
            import re
            link_match = re.search(r'<code>(.+?)</code>', message_text)

            if link_match:
                referral_link = link_match.group(1)
                await query.edit_message_text(
                    f"✅ Ссылка скопирована:\n\n<code>{referral_link}</code>\n\nТеперь отправьте ее другу!",
                    parse_mode='HTML'
                )
            else:
                await query.edit_message_text(
                    "⚠️ Не удалось найти ссылку для копирования."
                )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка текстовых сообщений"""
        user = update.effective_user
        text = update.message.text

        # Если сообщение не команда, предлагаем открыть Mini App
        if not text.startswith('/'):
            unknown_text = f"""
❓ <b>Неизвестная команда</b>

Доступные команды:
/start - Начало работы
            """

            await update.message.reply_text(
                unknown_text,
                reply_markup=self.create_main_keyboard(),
                parse_mode='HTML'
            )

    def run(self):
        """Запуск бота"""
        logger.info("🤖 Запуск Telegram бота CarShare...")

        # Создаем приложение
        self.application = Application.builder().token(self.token).build()

        # Регистрируем обработчики
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CallbackQueryHandler(self.handle_callback_query))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))

        # Запускаем бота
        logger.info("✅ Бот запущен и готов к работе!")
        logger.info(f"🌐 Mini App: {WEB_APP_URL}")
        logger.info("💰 Income notification system: ACTIVE")
        logger.info("🔔 Claim income buttons: ENABLED")
        logger.info("👥 Referral system: ACTIVE (using startapp parameter)")

        self.application.run_polling(allowed_updates=Update.ALL_TYPES)


# Запуск бота
if __name__ == '__main__':
    bot = CarShareBot()
    bot.run()