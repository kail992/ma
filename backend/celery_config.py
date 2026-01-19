from celery import Celery

celery = Celery(
    'tasks',
    broker='redis://localhost:6379/1',
    backend='redis://localhost:6379/2'
)

# Задачи в отдельном файле
@celery.task
def process_payment_async(payment_data):
    # Обработка платежа в фоне
    pass