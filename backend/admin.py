from database import Database


class AdminManager:
    def __init__(self):
        self.db = Database()

    def get_withdrawal_requests(self, status='pending'):
        """Получение заявок на вывод"""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
                       SELECT wr.*, u.username, u.telegram_id
                       FROM withdrawal_requests wr
                                JOIN users u ON wr.user_id = u.id
                       WHERE wr.status = ?
                       ORDER BY wr.created_at DESC
                       ''', (status,))

        requests = []
        for req in cursor.fetchall():
            requests.append({
                'id': req[0],
                'user_id': req[1],
                'amount': req[2],
                'fee': req[3],
                'net_amount': req[4],
                'address': req[5],
                'currency': req[6],
                'status': req[7],
                'created_at': req[8],
                'processed_at': req[9],
                'username': req[10],
                'telegram_id': req[11]
            })

        conn.close()
        return requests

    def approve_withdrawal(self, request_id):
        """Одобрение заявки на вывод"""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        try:
            # Обновляем статус заявки
            cursor.execute('''
                           UPDATE withdrawal_requests
                           SET status       = 'approved',
                               processed_at = CURRENT_TIMESTAMP
                           WHERE id = ?
                           ''', (request_id,))

            # Обновляем статус транзакции
            cursor.execute('''
                           UPDATE transactions
                           SET status = 'completed'
                           WHERE description = 'Заявка на вывод средств'
                             AND user_id = (SELECT user_id FROM withdrawal_requests WHERE id = ?)
                             AND status = 'pending'
                           ''', (request_id,))

            conn.commit()
            return True, 'Заявка одобрена'

        except Exception as e:
            conn.rollback()
            return False, str(e)
        finally:
            conn.close()

    def reject_withdrawal(self, request_id):
        """Отклонение заявки на вывод"""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        try:
            # Получаем данные заявки
            cursor.execute('SELECT user_id, amount FROM withdrawal_requests WHERE id = ?', (request_id,))
            result = cursor.fetchone()

            if result:
                user_id, amount = result

                # Возвращаем средства пользователю
                cursor.execute('UPDATE users SET balance = balance + ? WHERE id = ?', (amount, user_id))

                # Обновляем статус заявки
                cursor.execute('''
                               UPDATE withdrawal_requests
                               SET status       = 'rejected',
                                   processed_at = CURRENT_TIMESTAMP
                               WHERE id = ?
                               ''', (request_id,))

                # Обновляем статус транзакции
                cursor.execute('''
                               UPDATE transactions
                               SET status = 'failed'
                               WHERE description = 'Заявка на вывод средств'
                                 AND user_id = ?
                                 AND status = 'pending'
                               ''', (user_id,))

            conn.commit()
            return True, 'Заявка отклонена'

        except Exception as e:
            conn.rollback()
            return False, str(e)
        finally:
            conn.close()

    def add_car(self, car_data):
        """Добавление нового автомобиля"""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                           INSERT INTO cars (name, image, category, price, yield_rate, year, mileage, description,
                                             total_shares, available_shares)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                           ''', (
                               car_data['name'],
                               car_data['image'],
                               car_data['category'],
                               car_data['price'],
                               car_data['yield_rate'],
                               car_data['year'],
                               car_data['mileage'],
                               car_data['description'],
                               car_data.get('total_shares', 1),
                               car_data.get('available_shares', 1)
                           ))

            conn.commit()
            return True, 'Автомобиль добавлен'

        except Exception as e:
            conn.rollback()
            return False, str(e)
        finally:
            conn.close()

    def update_car_yield(self, car_id, new_yield):
        """Обновление доходности автомобиля"""
        conn = self.db.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('UPDATE cars SET yield_rate = ? WHERE id = ?', (new_yield, car_id))
            conn.commit()
            return True, 'Доходность обновлена'

        except Exception as e:
            conn.rollback()
            return False, str(e)
        finally:
            conn.close()