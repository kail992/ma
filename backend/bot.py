import requests
import logging
from config import Config


class TelegramBot:
    def __init__(self):
        self.token = Config.BOT_TOKEN
        self.base_url = f"https://api.telegram.org/bot{self.token}"

    def set_webhook(self):
        """Установка вебхука для бота"""
        webhook_url = f"{Config.SERVER_URL}/webhook"

        try:
            response = requests.post(
                f"{self.base_url}/setWebhook",
                json={"url": webhook_url},
                timeout=10
            )

            if response.status_code == 200:
                logging.info(f"✅ Webhook установлен: {webhook_url}")
                return True
            else:
                logging.error(f"❌ Ошибка установки webhook: {response.text}")
                return False

        except Exception as e:
            logging.error(f"❌ Ошибка подключения webhook: {e}")
            return False

    def send_message(self, chat_id, text, parse_mode='HTML'):
        """Отправка сообщения пользователю"""
        try:
            response = requests.post(
                f"{self.base_url}/sendMessage",
                json={
                    "chat_id": chat_id,
                    "text": text,
                    "parse_mode": parse_mode
                },
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            logging.error(f"Ошибка отправки сообщения: {e}")
            return False

    def send_admin_notification(self, message):
        """Отправка уведомления админу"""
        if Config.ADMIN_USER_ID:
            return self.send_message(Config.ADMIN_USER_ID, message)
        return False


# Создаем экземпляр бота
bot = TelegramBot()