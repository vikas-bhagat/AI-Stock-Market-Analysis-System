import sqlite3
from datetime import datetime

DB_PATH = 'simulator.db'

class SimulatorDB:
    def __init__(self):
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(DB_PATH)

    def init_db(self):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                # Virtual Wallet table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sim_wallet (
                        user_id INTEGER PRIMARY KEY,
                        balance REAL DEFAULT 10000.0
                    )
                ''')
                # Orders Table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sim_orders (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        symbol TEXT,
                        type TEXT,
                        order_type TEXT,
                        quantity INTEGER,
                        price REAL,
                        status TEXT DEFAULT 'COMPLETED',
                        timestamp TEXT
                    )
                ''')
                # Delivery Holdings Table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sim_holdings (
                        user_id INTEGER,
                        symbol TEXT,
                        quantity INTEGER,
                        average_price REAL,
                        PRIMARY KEY (user_id, symbol)
                    )
                ''')
                # Intraday Positions Table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sim_positions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        symbol TEXT,
                        quantity INTEGER,
                        entry_price REAL,
                        status TEXT DEFAULT 'OPEN'
                    )
                ''')
                conn.commit()
        except Exception as e:
            print(f"Simulator DB Init Error: {e}")

    def get_wallet(self, user_id):
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sim_wallet WHERE user_id = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                cursor.execute("INSERT INTO sim_wallet (user_id, balance) VALUES (?, ?)", (user_id, 10000.0))
                conn.commit()
                return {'user_id': user_id, 'balance': 10000.0}
            return dict(row)

    def update_wallet(self, user_id, amount):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE sim_wallet SET balance = balance + ? WHERE user_id = ?",
                (amount, user_id)
            )
            conn.commit()

    def execute_order(self, user_id, symbol, action, order_type, qty, price):
        """Executes buy/sell for delivery or intraday, updating wallet & portfolio."""
        with self.get_connection() as conn:
            try:
                cursor = conn.cursor()
                total_val = float(qty) * float(price)
                
                # Check Wallet for Buy
                if action == 'BUY':
                    wallet = self.get_wallet(user_id)
                    if wallet['balance'] < total_val:
                        return False, "Insufficient Virtual Funds."
                    
                    # Deduct from wallet
                    cursor.execute("UPDATE sim_wallet SET balance = balance - ? WHERE user_id = ?", (total_val, user_id))
                    
                    if order_type == 'DELIVERY':
                        # Update sim_holdings
                        cursor.execute("SELECT quantity, average_price FROM sim_holdings WHERE user_id = ? AND symbol = ?", (user_id, symbol))
                        h = cursor.fetchone()
                        if h:
                            curr_qty, curr_avg = h
                            new_qty = curr_qty + qty
                            new_avg = ((curr_avg * curr_qty) + (price * qty)) / new_qty
                            cursor.execute("UPDATE sim_holdings SET quantity=?, average_price=? WHERE user_id=? AND symbol=?", (new_qty, new_avg, user_id, symbol))
                        else:
                            cursor.execute("INSERT INTO sim_holdings (user_id, symbol, quantity, average_price) VALUES (?, ?, ?, ?)", (user_id, symbol, qty, price))
                    
                    elif order_type == 'INTRADAY':
                        # Add to sim_positions
                        cursor.execute("INSERT INTO sim_positions (user_id, symbol, quantity, entry_price) VALUES (?, ?, ?, ?)", (user_id, symbol, qty, price))
                
                elif action == 'SELL':
                    if order_type == 'DELIVERY':
                        cursor.execute("SELECT quantity FROM sim_holdings WHERE user_id = ? AND symbol = ?", (user_id, symbol))
                        h = cursor.fetchone()
                        if not h or h[0] < qty:
                            return False, "Insufficient Holdings."
                        
                        new_qty = h[0] - qty
                        if new_qty == 0:
                            cursor.execute("DELETE FROM sim_holdings WHERE user_id = ? AND symbol = ?", (user_id, symbol))
                        else:
                            cursor.execute("UPDATE sim_holdings SET quantity=? WHERE user_id=? AND symbol=?", (new_qty, user_id, symbol))
                            
                    elif order_type == 'INTRADAY':
                        # Simplified: Sell off open positions for intraday
                        # Just a mockup for the simulator. Real intraday short selling is more complex.
                        cursor.execute("SELECT SUM(quantity) FROM sim_positions WHERE user_id=? AND symbol=? AND status='OPEN'", (user_id, symbol))
                        p_qty = cursor.fetchone()[0] or 0
                        if p_qty < qty:
                            return False, "Insufficient Open Positions."
                        
                        # Close out positions (simplified)
                        cursor.execute("UPDATE sim_positions SET status='CLOSED' WHERE user_id=? AND symbol=?", (user_id, symbol))
                    
                    # Add to wallet
                    cursor.execute("UPDATE sim_wallet SET balance = balance + ? WHERE user_id = ?", (total_val, user_id))

                # Log Order
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                cursor.execute(
                    "INSERT INTO sim_orders (user_id, symbol, type, order_type, quantity, price, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (user_id, symbol, action, order_type, qty, price, timestamp)
                )
                
                conn.commit()
                return True, "Order Executed Successfully"
            except Exception as e:
                conn.rollback()
                return False, f"Error: {str(e)}"

    def get_holdings(self, user_id):
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sim_holdings WHERE user_id = ?", (user_id,))
            return [dict(row) for row in cursor.fetchall()]

    def get_positions(self, user_id):
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sim_positions WHERE user_id = ? AND status = 'OPEN'", (user_id,))
            return [dict(row) for row in cursor.fetchall()]

    def get_orders(self, user_id):
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sim_orders WHERE user_id = ? ORDER BY timestamp DESC", (user_id,))
            return [dict(row) for row in cursor.fetchall()]

sim_db = SimulatorDB()
