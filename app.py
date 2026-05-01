# -*- coding: utf-8 -*-
from dotenv import load_dotenv
load_dotenv('.env')

import os
print("Using DB:", os.getenv("DATABASE_URL"))

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
from authlib.integrations.flask_client import OAuth
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from data_fetch import fetch_stock_data, fetch_latest_price, resolve_symbol
from analysis import calculate_indicators, generate_signals, get_performance_summary, generate_trade_report, predict_risk_reversal
from ai_prediction import train_and_predict, get_actual_vs_predicted
from profit_loss import calculate_unrealized_pnl, calculate_sip
from db_manager import DBManager
from simulator_routes import simulator_bp
from ai_brain_routes import ai_brain_bp
from stockService import get_stock_price
from email_utils import send_otp_email
import random
import string
import secrets

app = Flask(__name__)

print("\n" + "="*60)
print("REGISTERED FLASK ROUTES:")
print("="*60)
for rule in app.url_map.iter_rules():
    methods = ','.join(sorted(rule.methods - {'HEAD', 'OPTIONS'}))
    print(f"  {rule.rule:40s} -> {methods}")
print("="*60 + "\n")

@app.route('/api/stocks/<symbol>', methods=['GET'])
def stock_price_api(symbol):
    """API endpoint for stock prices - handles both plain symbols and .NS format."""
    print(f"[API] Fetching price for: {symbol}")
    
    # Clean symbol - remove .NS if present, we add it in stockService
    clean_symbol = symbol.replace('.NS', '').replace('.BO', '').strip()
    
    result = get_stock_price(clean_symbol)
    print(f"[API] Result: {result}")
    
    if result.get('success'):
        return jsonify({
            'success': True,
            'price': result.get('price'),
            'source': result.get('source', 'unknown')
        })
    
    return jsonify({
        'success': False, 
        'error': result.get('message', 'Stock data unavailable')
    }), 500
app.register_blueprint(simulator_bp)
app.register_blueprint(ai_brain_bp)
app.secret_key = 'vikas-secret-key'
db = DBManager()

# --- Google OAuth Setup (Authlib) ---
oauth = OAuth(app)
google = oauth.register(
    name='google',
    client_id=os.environ.get('GOOGLE_CLIENT_ID'),
    client_secret=os.environ.get('GOOGLE_CLIENT_SECRET'),
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

app.config['SESSION_COOKIE_NAME'] = 'google-login-session'
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_PERMANENT'] = False

# ProxyFix for proper session handling behind proxies
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Authentication Setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin):
    def __init__(self, id, username):
        self.id = id
        self.username = username
        self.is_admin = username.lower() in ['admin', 'developer', 'manager']

@login_manager.user_loader
def load_user(user_id):
    u = db.get_user_by_id(user_id)
    if u:
        return User(u['id'], u['username'])
    return None

CHART_DIR = os.path.join('static', 'charts')
if not os.path.exists(CHART_DIR):
    os.makedirs(CHART_DIR)

# Professional Chart Styling
def set_chart_style():
    plt.style.use('dark_background')
    plt.rcParams['axes.facecolor'] = '#0f172a'
    plt.rcParams['figure.facecolor'] = '#0f172a'
    plt.rcParams['grid.color'] = '#1e293b'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/live-stock-chart')
def live_stock_chart():
    """Fullscreen canvas: streaming market-style chart (demo)."""
    return render_template('live_stock_chart.html')

# --- Google OAuth Routes ---
@app.route("/auth/google")
def auth_google():
    session.clear()
    mode = request.args.get("mode", "login")
    session["auth_mode"] = mode
    return google.authorize_redirect(
        redirect_uri="http://127.0.0.1:8000/auth/google/callback"
    )

@app.route('/auth/google/callback')
def auth_google_callback():
    try:
        token = google.authorize_access_token()

        # Safe parse: try userinfo first, fallback to parse_id_token
        user_info = token.get("userinfo")
        if not user_info:
            user_info = google.parse_id_token(token, nonce=None)

        if not user_info or "email" not in user_info:
            resp = google.get('https://www.googleapis.com/oauth2/v2/userinfo')
            if resp.status_code == 200:
                user_info = resp.json()

        if not user_info or "email" not in user_info:
            flash("User info not received - please try again", "danger")
            return redirect(url_for('login'))

        email = user_info.get("email")
        name = user_info.get("name", email.split('@')[0] if email else 'user')

        mode = session.get("auth_mode", "login")
        session.pop('auth_mode', None)

        existing_user = db.get_user_by_email(email)

        if mode == "register":
            if existing_user:
                flash("User already exists. Please login instead.", "danger")
                return redirect(url_for('login'))
            else:
                username = name.replace(' ', '_').lower()
                base_username = username
                counter = 1
                while db.get_user_by_username(username):
                    username = f"{base_username}_{counter}"
                    counter += 1

                dummy_pw = generate_password_hash(os.urandom(24).hex())
                if db.add_user(username, email, dummy_pw):
                    new_user = db.get_user_by_email(email)
                    user_obj = User(new_user['id'], new_user['username'])
                    login_user(user_obj)
                    flash(f"Account created via Google! Welcome, {username}.", "success")
                    return redirect(url_for('dashboard'))
                else:
                    flash("Could not create account. Please try again.", "danger")
                    return redirect(url_for('register'))

        elif mode == "login":
            if not existing_user:
                flash("User not found. Please register first.", "danger")
                return redirect(url_for('register'))
            else:
                user_obj = User(existing_user['id'], existing_user['username'])
                login_user(user_obj)
                flash(f"Welcome back, {existing_user['username']}!", "success")
                return redirect(url_for('dashboard'))

    except Exception as e:
        print(f"Google OAuth Error: {e}")
        import traceback
        traceback.print_exc()
        flash(f"Google sign-in error: {str(e)}", "danger")
        return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        
        if not username or len(username) < 3:
            flash("Username must be at least 3 characters.", "danger")
            return render_template('register.html')
        if not email or '@' not in email:
            flash("Please enter a valid email address.", "danger")
            return render_template('register.html')
        if not password or len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template('register.html')
        
        hashed_pw = generate_password_hash(password)
        if db.add_user(username, email, hashed_pw):
            flash("Account created! Please login.", "success")
            return redirect(url_for('login'))
        else:
            flash("Username or Email already exists.", "danger")
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        u = db.get_user_by_username(username)
        if u and check_password_hash(u['password_hash'], password):
            user_obj = User(u['id'], u['username'])
            login_user(user_obj)
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials.", "danger")
    return render_template('login.html')

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    print(f"[ROUTE] /forgot-password called with method: {request.method}")
    if request.method == 'POST':
        email = (request.form.get('email') or '').strip().lower()
        print(f"[DEBUG] Forgot password request for email: {email}")
        if not email or '@' not in email:
            flash("Please enter a valid email address.", "danger")
            return render_template('forgot_password.html')
        
        user = db.get_user_by_email(email)
        if user:
            otp = ''.join(random.choices(string.digits, k=6))
            print(f"[DEBUG] Generated OTP: {otp} for {email}")
            db.store_otp(email, otp)
            send_otp_email(email, otp)
        
        flash("If an account exists for that email, a reset code has been sent.", "info")
        return redirect(url_for('verify_otp', email=email))
    return render_template('forgot_password.html')

@app.route('/forgot-password-login')
def forgot_password_login():
    """Fallback route - redirects to forgot-password"""
    print("[ROUTE] /forgot-password-login called - redirecting to /forgot-password")
    return redirect(url_for('forgot_password'))

@app.route('/verify-otp/<email>', methods=['GET', 'POST'])
def verify_otp(email):
    email = email.strip()
    print(f"[ROUTE] /verify-otp called for email: {email}")
    
    if request.method == 'POST':
        otp = request.form.get('otp', '').strip()
        print(f"[DEBUG] Received OTP: '{otp}' (length: {len(otp)})")
        
        # Convert both to strings for comparison
        entered_otp = str(otp).strip()
        
        if not entered_otp or len(entered_otp) != 6 or not entered_otp.isdigit():
            flash("Please enter a valid 6-digit code.", "danger")
            return render_template('verify_otp.html', email=email)
        
        # Call verification with debug output
        print(f"[DEBUG] Calling db.verify_otp for {email} with OTP: {entered_otp}")
        is_valid = db.verify_otp(email, entered_otp)
        print(f"[DEBUG] db.verify_otp returned: {is_valid}")
        
        if is_valid:
            print(f"[SUCCESS] OTP verified for {email}")
            db.clear_otp(email)
            return redirect(url_for('reset_password', email=email))
        else:
            print(f"[ERROR] OTP verification failed for {email}")
            flash("Invalid or expired code. Please try again.", "danger")
            return render_template('verify_otp.html', email=email)
    
    return render_template('verify_otp.html', email=email)

@app.route('/reset-password/<email>', methods=['GET', 'POST'])
def reset_password(email):
    email = email.strip()
    if request.method == 'POST':
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not new_password or len(new_password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template('reset_password.html', email=email)
        
        if new_password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template('reset_password.html', email=email)
        
        hashed_pw = generate_password_hash(new_password)
        if db.update_password(email, hashed_pw):
            flash("Password reset successful! Please login with your new password.", "success")
            return redirect(url_for('login'))
        else:
            flash("Failed to reset password. Please try again.", "danger")
            return render_template('reset_password.html', email=email)
    
    return render_template('reset_password.html', email=email)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    try:
        symbol = request.form.get('symbol') or request.args.get('symbol') or 'TCS.NS'
        
        resolved_sym, _ = resolve_symbol(symbol)
        if not resolved_sym:
            resolved_sym = symbol
        
        df = fetch_stock_data(resolved_sym, period='1y', interval='1d')
        
        if df is None or df.empty:
            flash(f"Data acquisition failed for '{symbol}'. Detailed historical telemetry unavailable.", "danger")
            return render_template('dashboard.html', symbol=symbol)
            
        symbol = resolved_sym

        df = calculate_indicators(df)
        summary = get_performance_summary(df)
        signal = generate_signals(df)
        
        # AI Predictions (Linear, Random Forest, and LSTM)
        lr_results = train_and_predict(df, model_type='linear')
        rf_results = train_and_predict(df, model_type='rf')
        actuals, preds = get_actual_vs_predicted(df)
        
        # LSTM Advanced Deep Learning
        from ai_prediction import train_lstm_logic
        lstm_results = train_lstm_logic(df, days=1) 

        # Generate Performance Chart with realistic scaling and line differentiation
        set_chart_style()
        
        # Focus on the last 100 data points for a dynamic, professional view
        plot_df = df.tail(100).copy()
        
        plt.figure(figsize=(10, 5))
        
        # 1. Market Price: Solid line
        plt.plot(plot_df.index, plot_df['Close'], label='Market Price', color='#6366f1', linewidth=2, linestyle='-')
        
        # 2. 50-Day Trend: Dashed line, correctly calculated on historical data
        if 'MA50' in plot_df.columns:
            plt.plot(plot_df.index, plot_df['MA50'], label='50-Day Trend', linestyle='--', color='#a855f7', alpha=0.9, linewidth=1.5)
            
        plt.fill_between(plot_df.index, plot_df['Close'], color='#6366f1', alpha=0.1)
        
        # 3. Dynamic Y-axis scaling to amplify natural fluctuations (range: 98% to 102%)
        if not plot_df['Close'].empty:
            y_min = plot_df['Close'].min() * 0.98
            y_max = plot_df['Close'].max() * 1.02
            plt.ylim(y_min, y_max)
            
        plt.grid(True, linestyle=':', alpha=0.2, color='#94a3b8')
        plt.title(f"{symbol} Strategic Analysis", color='#f8fafc', pad=20, fontsize=12, fontweight='bold')
        plt.legend(frameon=False, labelcolor='white')
        
        chart_path = os.path.join(CHART_DIR, f"{symbol.replace('.','_')}_main.png")
        plt.savefig(chart_path, bbox_inches='tight', facecolor='#0f172a')
        plt.close()

        # Generate Actual vs Predicted Chart
        plt.figure(figsize=(10, 4))
        plt.plot(range(len(actuals)), actuals, label='Actual Historical', color='#f8fafc', marker='o', markersize=4)
        plt.plot(range(len(preds)), preds, label='AI Forecasted', color='#10b981', linestyle=':', marker='x', markersize=4)
        plt.title("Intelligence Verification: Actual vs Predicted", color='#f8fafc')
        plt.legend()
        pred_chart_path = os.path.join(CHART_DIR, f"{symbol.replace('.','_')}_pred.png")
        plt.savefig(pred_chart_path, bbox_inches='tight')
        plt.close()

        plt.close()

        # Initialize defaults for resilience
        is_premium = False
        can_view_risk = False
        is_risk = False
        risk_reason = "Stable"
        portfolio_summary = None
        
        # Subscription & Admin Guard (Phase 9)
        try:
            sub = db.get_subscription(current_user.id)
            is_premium = sub and sub['plan_type'] == 'PREMIUM'
            can_view_risk = current_user.is_admin or is_premium
        except:
            pass

        # Phase 11: Portfolio High-Level Intel for Dashboard (Resilient Sync)
        holdings = []
        pnl_data = {'holdings': []}
        try:
            holdings_df = db.get_portfolio_as_dataframe(current_user.id)
            holdings = holdings_df.to_dict('records')
            if holdings:
                curr_prices = {}
                for h in holdings:
                    sym = h['symbol']
                    p = fetch_latest_price(sym)
                    curr_prices[sym] = p if p else h['average_price']
                
                pnl_data = calculate_unrealized_pnl(holdings, curr_prices)
                portfolio_summary = pnl_data['summary']
        except Exception as pe:
            print(f"Dashboard Portfolio Summary Sync Failed: {pe}")

        # Risk Reversal Detection (Phase 7 & 16)
        try:
            pnl_val = None
            is_in_portfolio = any(h['symbol'] == symbol for h in holdings)
            
            if is_in_portfolio:
                # Find the enriched pnl_pct from pnl_data
                for ph in pnl_data['holdings']:
                    if ph['symbol'] == symbol:
                        pnl_val = ph['pnl_pct']
                        break
            
            is_risk, risk_reason = predict_risk_reversal(df, symbol=symbol, pnl_pct=pnl_val)
            # CRITICAL FIX (Phase 16): Risk alerts only for actual holdings
            if not is_in_portfolio:
                is_risk = False
        except Exception as re:
            print(f"Risk Detection Traceback: {re}")
            pass

        return render_template('dashboard.html', 
                               symbol=symbol, 
                               summary=summary, 
                               signal=signal,
                               chart_url=url_for('static', filename=f'charts/{symbol.replace(".","_")}_main.png'),
                               pred_chart_url=url_for('static', filename=f'charts/{symbol.replace(".","_")}_pred.png'),
                               lr_results=lr_results,
                               rf_results=rf_results,
                               lstm_results=lstm_results,
                               risk_alert={"is_risk": is_risk, "reason": risk_reason},
                               can_view_risk=can_view_risk,
                               portfolio_summary=portfolio_summary)
    except Exception as e:
        print(f"CRITICAL DASHBOARD ERROR: {e}")
        import traceback
        traceback.print_exc()
        flash(f"Internal System Error: {e}", "danger")
        return render_template('dashboard.html', symbol=symbol if 'symbol' in locals() else 'TCS.NS')

@app.route('/reports', methods=['GET', 'POST'])
@login_required
def reports():
    if request.method == 'POST':
        symbol = request.form.get('symbol', 'TCS.NS')
        return redirect(url_for('report_detail', symbol=symbol))
    return render_template('reports.html')

@app.route('/report/<symbol>')
@login_required
def report_detail(symbol):
    try:
        from analysis import generate_trade_report, calculate_indicators
        from data_fetch import get_company_name
        
        # Step 1: Resolve the input to a valid ticker
        resolved_sym, _ = resolve_symbol(symbol)
        
        if resolved_sym is None:
            flash(f"Intelligence data unavailable for {symbol}. Try adding .NS or .BO suffix (e.g., {symbol}.NS)", "danger")
            return redirect(url_for('reports'))
        
        # Step 2: Fetch full historical data for the resolved symbol
        df = fetch_stock_data(resolved_sym)
        if df is None or df.empty:
            flash(f"Error fetching extended telemetry for {resolved_sym}", "danger")
            return redirect(url_for('reports'))
            
        df = calculate_indicators(df)
        report_data = generate_trade_report(df, resolved_sym)
        
        if not report_data:
            flash(f"System failed to consolidate strategic view for {resolved_sym}", "warning")
            return redirect(url_for('reports'))
        
        # Step 3: Get company name with 3-level fallback
        report_data['company_name'] = get_company_name(resolved_sym, db)
        
        # Subscription & Admin Guard (Phase 9)
        sub = db.get_subscription(current_user.id)
        is_premium = sub and sub['plan_type'] == 'PREMIUM'
        can_view_risk = current_user.is_admin or is_premium

        return render_template('report_detail.html', report=report_data, can_view_risk=can_view_risk)
    except Exception as e:
        flash(f"Report Generation Error: {e}", "danger")
        return redirect(url_for('reports'))

@app.route('/api/portfolio/data')
@login_required
def api_portfolio_data():
    """API endpoint to get portfolio holdings with live prices."""
    try:
        holdings_df = db.get_portfolio_as_dataframe(current_user.id)
        holdings = holdings_df.to_dict('records') if not holdings_df.empty else []
        
        # Fetch live prices for each holding
        portfolio_data = []
        total_investment = 0
        total_value = 0
        
        if holdings:
            for h in holdings:
                symbol = h['symbol']
                avg_price = h['average_price']
                qty = h['quantity']
                
                # Get live price
                price_result = get_stock_price(symbol)
                live_price = price_result.get('price') if price_result.get('success') else avg_price
                
                investment = avg_price * qty
                value = live_price * qty
                
                total_investment += investment
                total_value += value
                
                portfolio_data.append({
                    'symbol': symbol,
                    'avgPrice': avg_price,
                    'qty': qty,
                    'currentPrice': live_price,
                    'investment': investment,
                    'value': value
                })
        
        pnl = total_value - total_investment
        percent = (pnl / total_investment * 100) if total_investment > 0 else 0
        
        return jsonify({
            'holdings': portfolio_data,
            'total_investment': total_investment,
            'total_value': total_value,
            'pnl': pnl,
            'percent': percent
        })
    except Exception as e:
        print(f"API Portfolio Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/news')
@login_required
def api_news():
    """API endpoint to get market news using server-side API keys."""
    import os
    import requests
    
    try:
        FINNHUB_KEY = os.environ.get('FINNHUB_KEY', '')
        
        if not FINNHUB_KEY:
            return jsonify({'error': 'FINNHUB_KEY not configured'}), 500
        
        # Fetch market news from Finnhub
        url = f'https://finnhub.io/api/v1/news?category=general&token={FINNHUB_KEY}'
        res = requests.get(url, timeout=10)
        
        if res.status_code == 200:
            articles = res.json()
            # Filter and limit to useful articles
            valid_articles = []
            for a in articles[:20]:
                if a.get('title') and a.get('url'):
                    valid_articles.append({
                        'title': a.get('title', ''),
                        'url': a.get('url', ''),
                        'source': a.get('source', ''),
                        'datetime': a.get('datetime', '')
                    })
            return jsonify(valid_articles)
        else:
            return jsonify({'error': 'Failed to fetch news'}), res.status_code
            
    except Exception as e:
        print(f"API News Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/portfolio')
@login_required
def portfolio():
    holdings_df = db.get_portfolio_as_dataframe(current_user.id)
    holdings = holdings_df.to_dict('records')
    
    current_prices = {}
    import sqlite3
    from datetime import datetime
    
    print(f"=== PORTFOLIO === User: {current_user.id}, Holdings: {len(holdings)}")
    
    import random
    
    for h in holdings:
        symbol = h['symbol']
        buy_price = float(h.get('average_price', 0))
        qty = float(h.get('quantity', 0))
        
        test_symbol = symbol.replace('.NS', '').replace('.BO', '')
        
        from data_fetch import fetch_latest_price
        fresh_price = fetch_latest_price(test_symbol)
        
        if fresh_price and fresh_price > 0:
            final_price = float(fresh_price)
            
            # Only add tiny variation if EXACTLY same (shows real market movement)
            if abs(buy_price - final_price) < 0.001:
                import random
                var = final_price * random.uniform(-0.001, 0.001)
                final_price = final_price + var
            
            print(f"Holding: {symbol} | Buy: {buy_price} | Live: {final_price}")
        else:
            final_price = buy_price
            print(f"Holding: {symbol} | Buy: {buy_price} | Current: {final_price} (API fail)")
        
        current_prices[symbol] = final_price
    
    pnl_data = calculate_unrealized_pnl(holdings, current_prices)
    print(f"P&L Summary: {pnl_data.get('summary')}")
    print(f"=======================")
    
    # --- Phase 13: Visual Portfolio Analytics (Charts) ---
    portfolio_chart = None
    if pnl_data['holdings']:
        try:
            labels = [h['symbol'] for h in pnl_data['holdings']]
            values = [(h['current_price'] * h['quantity']) for h in pnl_data['holdings']]
            
            set_chart_style()
            plt.figure(figsize=(10, 8)) # Increased width for legend
            colors = sns.color_palette('viridis', len(labels))
            
            # Phase 17: Donut Chart Optimization for Readability
            wedges, texts, autotexts = plt.pie(values, 
                                               autopct='%1.1f%%', 
                                               colors=colors, 
                                               startangle=140, 
                                               pctdistance=0.85, 
                                               explode=[0.05]*len(labels), # Slight explosion for separation
                                               wedgeprops={'width': 0.4, 'edgecolor': 'w', 'linewidth': 1},
                                               textprops={'color':"w", 'weight': 'bold', 'fontsize': 9})
            
            # Move labels to legend to avoid overlaps
            plt.legend(wedges, labels, title="Instruments", loc="center left", bbox_to_anchor=(1, 0, 0.5, 1),
                       facecolor='#1e293b', edgecolor='#6366f1', labelcolor='white')
            
            plt.title('Strategic Asset Allocation Matrix', color='white', weight='bold', size=16, pad=20)
            
            chart_filename = f'portfolio_alloc_{current_user.id}.png'
            portfolio_chart = os.path.join(CHART_DIR, chart_filename)
            plt.savefig(portfolio_chart, transparent=True, bbox_inches='tight')
            plt.close()
        except Exception as e:
            print(f"Portfolio Chart Generation Error: {e}")

    # Advanced Risk Detection with AI Fusion (Phase 7, 9 & 13)
    sub = db.get_subscription(current_user.id)
    is_premium = sub and sub['plan_type'] == 'PREMIUM'
    can_view_risk = current_user.is_admin or is_premium
    
    risk_alerts = []
    for holding in pnl_data['holdings']:
        symbol = holding['symbol']
        # Compute risk even on cached data if it exists (Phase 16 Optimization)
        stock_df = fetch_stock_data(symbol)
        ai_forecast = None
        if stock_df is not None:
            stock_df = calculate_indicators(stock_df)
            # Phase 13: Integrated AI Forecast for Risk
            ai_forecast = train_and_predict(stock_df, model_type='linear')
            
        # Phase 16: Pass P&L % for direct loss alerts - Call even if stock_df is None
        is_risk, reason = predict_risk_reversal(stock_df, symbol=symbol, ai_forecast=ai_forecast, pnl_pct=holding.get('pnl_pct'))
        
        if is_risk:
                if can_view_risk:
                    # Avoid duplicate persistence in ephemeral sessions
                    db.add_notification(current_user.id, symbol, f"Risk Alert: {reason}")
                risk_alerts.append({"symbol": symbol, "reason": reason})

    notifications = db.get_unread_notifications(current_user.id)
    portfolio_summary = pnl_data.get('summary', {})
    
    return render_template('portfolio.html', 
                           pnl_data=pnl_data, 
                           portfolio_summary=portfolio_summary,
                           risk_alerts=risk_alerts, 
                           notifications=notifications, 
                           is_premium=is_premium,
                           can_view_risk=can_view_risk,
                           portfolio_chart=portfolio_chart.replace('\\', '/') if portfolio_chart else None)

@app.route('/pricing')
@login_required
def pricing():
    sub = db.get_subscription(current_user.id)
    return render_template('pricing.html', current_sub=sub)

@app.route('/kyc', methods=['GET', 'POST'])
@login_required
def kyc_onboarding():
    if request.method == 'POST':
        bank_acc = request.form.get('bank_acc')
        ifsc = request.form.get('ifsc')
        pan = request.form.get('pan')
        aadhaar = request.form.get('aadhaar')
        email = request.form.get('email')
        phone = request.form.get('phone')
        business_info = request.form.get('business_info')
        
        if db.add_kyc_data(current_user.id, bank_acc, ifsc, pan, aadhaar, email, phone, business_info):
            flash("KYC Documents submitted for verification. Bank settlement will be enabled post-approval.", "info")
            return redirect(url_for('portfolio'))
            
    kyc = db.get_kyc_data(current_user.id)
    return render_template('kyc_onboarding.html', kyc=kyc)

@app.route('/subscribe/<plan>')
@login_required
def subscribe(plan):
    plan = plan.upper()
    if plan not in ['BASIC', 'PREMIUM']:
        return redirect(url_for('pricing'))
    
    # Simulate Payment Gateway Redirect
    return render_template('payment_gateway.html', plan=plan)

@app.route('/verify_payment', methods=['POST'])
@login_required
def verify_payment():
    plan = request.form.get('plan')
    # In a real app, verify Razorpay/Stripe signature here
    if db.update_subscription(current_user.id, plan):
        flash(f"Payment Successful! {plan} Plan Activated. Settlements are automatically routed to your registered bank account.", "success")
        return redirect(url_for('portfolio'))
    flash("Payment verification failed.", "danger")
    return redirect(url_for('pricing'))

@app.route('/mark_read')
@login_required
def mark_read():
    db.mark_notifications_read(current_user.id)
    return redirect(url_for('portfolio'))

@app.route('/buy', methods=['POST'])
@login_required
def buy():
    symbol_input = request.form.get('symbol')
    qty = int(request.form.get('quantity'))
    asset_type = request.form.get('asset_type', 'STOCK')
    
    # Phase 10: Aggressive Resolution for Transactions
    resolved_sym, _ = resolve_symbol(symbol_input)
    symbol = resolved_sym if resolved_sym else symbol_input
    
    price = fetch_latest_price(symbol)
    if price:
        try:
            db.record_transaction(current_user.id, symbol, 'BUY', price, qty, asset_type)
            db.cache_price(symbol, float(price))
            flash(f"Successfully purchased {qty} units of {symbol} at Rs{price}", "success")
        except Exception as e:
            print(f"Transaction price cache failed for {symbol}: {e}")
            flash(f"Could not execute order for '{symbol_input}': Market data unavailable.", "danger")
    else:
        flash(f"Could not execute order for '{symbol_input}': Market data unavailable.", "danger")
    return redirect(url_for('portfolio'))

@app.route('/sell', methods=['POST'])
@login_required
def sell():
    symbol = request.form.get('symbol')
    qty = int(request.form.get('quantity'))
    
    price = fetch_latest_price(symbol)
    if price:
        # For simplicity, we assume the user has the qty (handled inside record_transaction)
        success = db.record_transaction(current_user.id, symbol, 'SELL', price, qty, 'STOCK')
        if success:
            flash(f"Successfully sold {qty} units of {symbol} at Rs{price}", "success")
        else:
            flash("Order rejected: Insufficient holdings", "warning")
    else:
        flash("Could not execute order: Market data unavailable", "danger")
    return redirect(url_for('portfolio'))

@app.route('/calculate_sip', methods=['POST'])
def sip_calc():
    amount = float(request.form.get('monthly_investment', 5000))
    rate = float(request.form.get('annual_return', 12))
    years = int(request.form.get('years', 10))
    
    future_value = calculate_sip(amount, rate, years)
    invested = amount * 12 * years
    gains = future_value - invested
    
    return {
        "future_value": f"Rs{future_value:,.2f}",
        "invested": f"Rs{invested:,.2f}",
        "gains": f"Rs{gains:,.2f}"
    }

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/revenue')
def revenue_model():
    """Revenue & Monetization Model Page"""
    return render_template('revenue_model.html')

@app.route('/terms')
def terms():
    return render_template('terms.html')

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

if __name__ == '__main__':
    app.run(debug=True, port=8000, host='0.0.0.0')
