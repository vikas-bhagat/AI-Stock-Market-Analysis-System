import os
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
from datetime import datetime

class DBManager:
    def __init__(self, db_path=None):
        self.db_path = db_path
        
    def _get_db_url(self):
        db_url = os.getenv('PSYCOPG2_URL') or os.getenv('DATABASE_URL')
        if not db_url:
            raise ValueError("PSYCOPG2_URL or DATABASE_URL environment variable not set")
        if db_url.startswith("postgresql+psycopg2://"):
            db_url = db_url.replace("postgresql+psycopg2://", "postgresql://")
        return db_url

    def get_connection(self):
        return psycopg2.connect(self._get_db_url())

    def get_dict_connection(self):
        conn = psycopg2.connect(self._get_db_url())
        conn.cursor_factory = RealDictCursor
        return conn

    # --- User Management ---
    def add_user(self, username, email, password_hash):
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
                        (username, email, password_hash)
                    )
            return True
        except psycopg2.IntegrityError:
            return False

    def get_user_by_username(self, username):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
                return cursor.fetchone()

    def get_user_by_id(self, user_id):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
                return cursor.fetchone()

    def get_user_by_email(self, email):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
                return cursor.fetchone()

    # --- Transaction & Portfolio Logic ---
    def record_transaction(self, user_id, symbol, trans_type, price, quantity, asset_type):
        """Records a transaction and updates the portfolio."""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            
            cursor.execute(
                "INSERT INTO transactions (user_id, symbol, type, price, quantity) VALUES (%s, %s, %s, %s, %s)",
                (user_id, symbol, trans_type, price, quantity)
            )

            cursor.execute(
                "SELECT average_price, quantity FROM portfolio WHERE user_id = %s AND symbol = %s",
                (user_id, symbol)
            )
            holding = cursor.fetchone()

            if trans_type == 'BUY':
                if holding:
                    curr_avg, curr_qty = holding
                    new_qty = curr_qty + quantity
                    new_avg = ((curr_avg * curr_qty) + (price * quantity)) / new_qty
                    cursor.execute(
                        "UPDATE portfolio SET average_price = %s, quantity = %s WHERE user_id = %s AND symbol = %s",
                        (new_avg, new_qty, user_id, symbol)
                    )
                else:
                    cursor.execute(
                        "INSERT INTO portfolio (user_id, symbol, average_price, quantity, asset_type) VALUES (%s, %s, %s, %s, %s)",
                        (user_id, symbol, price, quantity, asset_type)
                    )
            elif trans_type == 'SELL' and holding:
                curr_avg, curr_qty = holding
                new_qty = curr_qty - quantity
                if new_qty <= 0:
                    cursor.execute(
                        "DELETE FROM portfolio WHERE user_id = %s AND symbol = %s",
                        (user_id, symbol)
                    )
                else:
                    cursor.execute(
                        "UPDATE portfolio SET quantity = %s WHERE user_id = %s AND symbol = %s",
                        (new_qty, user_id, symbol)
                    )
            
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Transaction error: {e}")
            return False
        finally:
            conn.close()

    def get_portfolio(self, user_id):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM portfolio WHERE user_id = %s", (user_id,))
                return cursor.fetchall()

    def get_portfolio_as_dataframe(self, user_id):
        with self.get_connection() as conn:
            return pd.read_sql_query(
                "SELECT symbol, average_price, quantity, asset_type FROM portfolio WHERE user_id = %s",
                con=conn,
                params=(user_id,)
            )

    def get_transactions(self, user_id, limit=50):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM transactions WHERE user_id = %s ORDER BY timestamp DESC LIMIT %s",
                    (user_id, limit)
                )
                return cursor.fetchall()

    # --- Subscriptions ---
    def get_subscription(self, user_id):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM subscriptions WHERE user_id = %s", (user_id,))
                return cursor.fetchone()

    def update_subscription(self, user_id, plan_type):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO subscriptions (user_id, plan_type, status) VALUES (%s, %s, 'ACTIVE') "
                "ON CONFLICT (user_id) DO UPDATE SET plan_type = %s, status = 'ACTIVE'",
                (user_id, plan_type, plan_type)
            )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Subscription error: {e}")
            return False
        finally:
            conn.close()

    # --- KYC ---
    def add_kyc_data(self, user_id, bank_acc, ifsc, pan, aadhaar, email, phone, business_info):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO kyc_data (user_id, bank_acc, ifsc, pan, aadhaar, email, phone, business_info) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
                "ON CONFLICT (user_id) DO UPDATE SET bank_acc=%s, ifsc=%s, pan=%s, aadhaar=%s, email=%s, phone=%s, business_info=%s",
                (user_id, bank_acc, ifsc, pan, aadhaar, email, phone, business_info,
                 bank_acc, ifsc, pan, aadhaar, email, phone, business_info)
            )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"KYC error: {e}")
            return False
        finally:
            conn.close()

    def get_kyc_data(self, user_id):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM kyc_data WHERE user_id = %s", (user_id,))
                return cursor.fetchone()

    # --- Notifications ---
    def add_notification(self, user_id, symbol, message):
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO notifications (user_id, symbol, message) VALUES (%s, %s, %s)",
                        (user_id, symbol, message)
                    )
            return True
        except Exception as e:
            print(f"Notification error: {e}")
            return False

    def get_unread_notifications(self, user_id):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM notifications WHERE user_id = %s AND is_read = 0 ORDER BY created_at DESC",
                    (user_id,)
                )
                return cursor.fetchall()

    def mark_notifications_read(self, user_id):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE notifications SET is_read = 1 WHERE user_id = %s", (user_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            return False
        finally:
            conn.close()

    # --- Password Reset OTP ---
    def store_otp(self, email, otp):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            expiry = datetime.now() + pd.Timedelta(minutes=10)
            cursor.execute(
                "INSERT INTO password_reset (email, otp, expiry) VALUES (%s, %s, %s) "
                "ON CONFLICT (email) DO UPDATE SET otp=%s, expiry=%s",
                (email, otp, expiry, otp, expiry)
            )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            return False
        finally:
            conn.close()

    def verify_otp(self, email, otp):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM password_reset WHERE email = %s AND otp = %s AND expiry > NOW()",
                    (email, otp)
                )
                return cursor.fetchone() is not None

    def clear_otp(self, email):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM password_reset WHERE email = %s", (email,))
            conn.commit()
            return True
        except:
            return False
        finally:
            conn.close()

    def update_password(self, email, new_password_hash):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET password_hash = %s WHERE email = %s", (new_password_hash, email))
            conn.commit()
            return True
        except:
            conn.rollback()
            return False
        finally:
            conn.close()

    # --- Stock Data Cache ---
    def get_stock_cache(self, symbol):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM stocks WHERE symbol = %s", (symbol,))
                return cursor.fetchone()

    def get_company_name_from_db(self, symbol):
        """Get company name from stocks table if available."""
        stock = self.get_stock_cache(symbol)
        if stock and stock.get('name'):
            return stock['name']
        return None

    def update_stock_cache(self, symbol, name, sector, price):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO stocks (symbol, name, sector, last_price, last_updated) VALUES (%s, %s, %s, %s, NOW()) "
                "ON CONFLICT (symbol) DO UPDATE SET name=%s, sector=%s, last_price=%s, last_updated=NOW()",
                (symbol, name, sector, price, name, sector, price)
            )
            conn.commit()
            return True
        except:
            conn.rollback()
            return False
        finally:
            conn.close()

    # --- Stocks Table (Price Cache) ---
    def cache_price(self, symbol, price):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            from datetime import datetime
            cursor.execute(
                "INSERT INTO stocks (symbol, last_price, last_updated) VALUES (%s, %s, %s) "
                "ON CONFLICT(symbol) DO UPDATE SET last_price = %s, last_updated = %s",
                (symbol, price, datetime.now(), price, datetime.now())
            )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Cache price error: {e}")
            return False
        finally:
            conn.close()

    def get_cached_price(self, symbol):
        with self.get_dict_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT last_price FROM stocks WHERE symbol = %s", (symbol,))
                result = cursor.fetchone()
                return result['last_price'] if result else None

    # --- Mutual Fund Cache ---
    def update_mutual_fund(self, scheme_code, scheme_name, amc_name, nav):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO mutual_funds (scheme_code, scheme_name, amc_name, nav, last_updated) VALUES (%s, %s, %s, %s, NOW()) "
                "ON CONFLICT (scheme_code) DO UPDATE SET scheme_name=%s, amc_name=%s, nav=%s, last_updated=NOW()",
                (scheme_code, scheme_name, amc_name, nav, scheme_name, amc_name, nav)
            )
            conn.commit()
            return True
        except:
            conn.rollback()
            return False
        finally:
            conn.close()

    # --- User Count ---
    def get_user_count(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            return cursor.fetchone()[0]