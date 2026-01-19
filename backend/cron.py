import schedule
import time
from database import Database

def calculate_daily_income_job():
    """Ежедневное начисление дохода всем пользователям"""
    print("🔄 Calculating daily income for all users...")
    db = Database()
    db.calculate_daily_income()
    print("✅ Daily income calculation completed")

# Запускаем каждый день в 00:00
schedule.every().day.at("00:00").do(calculate_daily_income_job)

if __name__ == "__main__":
    print("⏰ Starting daily income scheduler...")
    while True:
        schedule.run_pending()
        time.sleep(60)