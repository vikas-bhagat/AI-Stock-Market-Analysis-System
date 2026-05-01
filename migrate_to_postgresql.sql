-- PostgreSQL Schema for Flask Fintech Platform
-- Run this in psql or any PostgreSQL client

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Stocks Table (Metadata/Cache)
CREATE TABLE IF NOT EXISTS stocks (
    id SERIAL PRIMARY KEY,
    symbol TEXT UNIQUE NOT NULL,
    name TEXT,
    sector TEXT,
    last_price REAL,
    last_updated TIMESTAMP
);

-- 3. Mutual Funds Table (Metadata/Cache)
CREATE TABLE IF NOT EXISTS mutual_funds (
    id SERIAL PRIMARY KEY,
    scheme_code TEXT UNIQUE NOT NULL,
    scheme_name TEXT NOT NULL,
    amc_name TEXT,
    nav REAL,
    last_updated TIMESTAMP
);

-- 4. Transactions Table
CREATE TABLE IF NOT EXISTS transactions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    symbol TEXT NOT NULL,
    type TEXT CHECK(type IN ('BUY', 'SELL')) NOT NULL,
    price REAL NOT NULL,
    quantity REAL NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Portfolio Table
CREATE TABLE IF NOT EXISTS portfolio (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    symbol TEXT NOT NULL,
    average_price REAL NOT NULL,
    quantity REAL NOT NULL,
    asset_type TEXT CHECK(asset_type IN ('STOCK', 'MF')) NOT NULL,
    UNIQUE(user_id, symbol)
);

-- 6. Subscriptions Table
CREATE TABLE IF NOT EXISTS subscriptions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL REFERENCES users(id),
    plan_type TEXT CHECK(plan_type IN ('BASIC', 'PREMIUM')) NOT NULL,
    status TEXT DEFAULT 'ACTIVE',
    start_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expiry_date TIMESTAMP
);

-- 7. KYC Data Table
CREATE TABLE IF NOT EXISTS kyc_data (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL REFERENCES users(id),
    bank_acc TEXT NOT NULL,
    ifsc TEXT NOT NULL,
    pan TEXT NOT NULL,
    aadhaar TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    business_info TEXT,
    verified INTEGER DEFAULT 0
);

-- 8. Notifications / Risk Alerts
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    symbol TEXT NOT NULL,
    message TEXT NOT NULL,
    type TEXT DEFAULT 'RISK_ALERT',
    is_read INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 9. Password Reset OTP Table
CREATE TABLE IF NOT EXISTS password_reset (
    id SERIAL PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    otp TEXT NOT NULL,
    expiry TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);



-- 10. Simulator Wallet
CREATE TABLE IF NOT EXISTS sim_wallet (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    balance REAL DEFAULT 100000
);

-- 11. Simulator Positions
CREATE TABLE IF NOT EXISTS sim_positions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    symbol TEXT NOT NULL,
    quantity REAL NOT NULL,
    avg_price REAL NOT NULL
);

-- 12. Simulator Orders
CREATE TABLE IF NOT EXISTS sim_orders (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    symbol TEXT NOT NULL,
    type TEXT CHECK(type IN ('BUY','SELL')),
    price REAL,
    quantity REAL,
    status TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 13. Simulator Holdings
CREATE TABLE IF NOT EXISTS sim_holdings (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    symbol TEXT NOT NULL,
    quantity REAL,
    avg_price REAL
);

-- 14. AI brain data table
CREATE TABLE IF NOT EXISTS ai_brain_data (
    id SERIAL PRIMARY KEY,
    symbol TEXT NOT NULL,
    prediction REAL NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);



-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON transactions(user_id);
CREATE INDEX IF NOT EXISTS idx_transactions_symbol ON transactions(symbol);
CREATE INDEX IF NOT EXISTS idx_portfolio_user_id ON portfolio(user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON notifications(user_id);
CREATE INDEX IF NOT EXISTS idx_password_reset_email ON password_reset(email);

CREATE INDEX IF NOT EXISTS idx_sim_wallet_user_id ON sim_wallet(user_id);
CREATE INDEX IF NOT EXISTS idx_sim_positions_user_id ON sim_positions(user_id);
CREATE INDEX IF NOT EXISTS idx_sim_orders_user_id ON sim_orders(user_id);
CREATE INDEX IF NOT EXISTS idx_sim_holdings_user_id ON sim_holdings(user_id);
CREATE INDEX IF NOT EXISTS idx_ai_brain_data_user_id ON ai_brain_data(user_id);



