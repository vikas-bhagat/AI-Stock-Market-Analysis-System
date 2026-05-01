import sqlite3
import os

def initialize_database(db_path='database.db'):
    """Initializes the SQLite database with required tables."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 2. Stocks Table (Metadata/Cache)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stocks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT UNIQUE NOT NULL,
            name TEXT,
            sector TEXT,
            last_price REAL,
            last_updated DATETIME
        )
    ''')

    # 3. Mutual Funds Table (Metadata/Cache)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS mutual_funds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scheme_code TEXT UNIQUE NOT NULL,
            scheme_name TEXT NOT NULL,
            amc_name TEXT,
            nav REAL,
            last_updated DATETIME
        )
    ''')

    # 4. Transactions Table
    # Stores historical buy/sell events
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            type TEXT CHECK(type IN ('BUY', 'SELL')) NOT NULL,
            price REAL NOT NULL,
            quantity REAL NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # 5. Portfolio Table
    # Stores current holdings (Aggregated from transactions)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS portfolio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            average_price REAL NOT NULL,
            quantity REAL NOT NULL,
            asset_type TEXT CHECK(asset_type IN ('STOCK', 'MF')) NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id),
            UNIQUE(user_id, symbol)
        )
    ''')
    
    # 6. Subscriptions Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            plan_type TEXT CHECK(plan_type IN ('BASIC', 'PREMIUM')) NOT NULL,
            status TEXT DEFAULT 'ACTIVE',
            start_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            expiry_date DATETIME,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # 7. KYC Data Table (Encrypted simulation)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS kyc_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            bank_acc TEXT NOT NULL,
            ifsc TEXT NOT NULL,
            pan TEXT NOT NULL,
            aadhaar TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            business_info TEXT,
            verified INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # 8. Notifications / Risk Alerts
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            symbol TEXT NOT NULL,
            message TEXT NOT NULL,
            type TEXT DEFAULT 'RISK_ALERT',
            is_read INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # 9. Password Reset OTP Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS password_reset (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            otp TEXT NOT NULL,
            expiry DATETIME NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(email)
        )
    ''')

    conn.commit()
    conn.close()
    print(f"Database initialized successfully at {db_path}")

if __name__ == "__main__":
    # Ensure directory exists if needed, but normally it's current dir
    initialize_database('database.db')
