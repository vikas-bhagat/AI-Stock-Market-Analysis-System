import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv('.env')

EMAIL_USER = os.environ.get('EMAIL_USER')
EMAIL_PASS = os.environ.get('EMAIL_PASS')

def send_otp_email(recipient_email, otp_code):
    """Send OTP email using Gmail SMTP."""
    if not EMAIL_USER or not EMAIL_PASS:
        print("Email credentials not configured")
        return False
    
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USER
        msg['To'] = recipient_email
        msg['Subject'] = 'WealthInsight - Password Reset OTP'
        
        body = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: 'Inter', Arial, sans-serif; background-color: #0d1328; color: #ffffff; padding: 20px; }}
        .container {{ max-width: 500px; margin: 0 auto; background: rgba(10, 20, 45, 0.95); border-radius: 16px; padding: 40px; border: 1px solid rgba(56, 189, 248, 0.3); }}
        .header {{ text-align: center; margin-bottom: 30px; }}
        .header h1 {{ color: #38bdf8; margin: 0; font-size: 28px; }}
        .otp-box {{ background: linear-gradient(135deg, #3a75ff 0%, #38bdf8 100%); border-radius: 12px; padding: 20px; text-align: center; margin: 30px 0; }}
        .otp-code {{ font-size: 36px; font-weight: 700; color: #ffffff; letter-spacing: 8px; }}
        .warning {{ color: #fca5a5; font-size: 14px; margin-top: 20px; }}
        .footer {{ text-align: center; margin-top: 30px; color: #64748b; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>WealthInsight</h1>
            <p style="color: #8f9db5;">Password Reset Request</p>
        </div>
        <p>You requested to reset your WealthInsight password. Use the verification code below:</p>
        
        <div class="otp-box">
            <div class="otp-code">{otp_code}</div>
        </div>
        
        <p class="warning">This code will expire in 10 minutes. Do not share this code with anyone.</p>
        
        <div class="footer">
            <p>If you didn't request this, please ignore this email or contact support.</p>
            <p>&copy; 2024 WealthInsight. All rights reserved.</p>
        </div>
    </div>
</body>
</html>
"""
        
        msg.attach(MIMEText(body, 'html'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_USER, EMAIL_PASS)
        server.sendmail(EMAIL_USER, recipient_email, msg.as_string())
        server.quit()
        
        print(f"OTP sent to {recipient_email}")
        return True
    except Exception as e:
        print(f"Email send failed: {e}")
        return False

def send_welcome_email(recipient_email, username):
    """Send welcome email after successful registration."""
    if not EMAIL_USER or not EMAIL_PASS:
        return False
    
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USER
        msg['To'] = recipient_email
        msg['Subject'] = 'Welcome to WealthInsight!'
        
        body = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: 'Inter', Arial, sans-serif; background-color: #0d1328; color: #ffffff; padding: 20px; }}
        .container {{ max-width: 500px; margin: 0 auto; background: rgba(10, 20, 45, 0.95); border-radius: 16px; padding: 40px; border: 1px solid rgba(56, 189, 248, 0.3); }}
        .header {{ text-align: center; margin-bottom: 30px; }}
        .header h1 {{ color: #38bdf8; margin: 0; font-size: 28px; }}
        .content {{ color: #8f9db5; line-height: 1.6; }}
        .features {{ margin: 20px 0; }}
        .features li {{ margin: 10px 0; color: #e2e8f0; }}
        .btn {{ display: inline-block; background: linear-gradient(135deg, #3a75ff 0%, #38bdf8 100%); color: #ffffff; padding: 14px 30px; border-radius: 9999px; text-decoration: none; font-weight: 600; margin: 20px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>WealthInsight</h1>
            <p style="color: #8f9db5;">Welcome, {username}!</p>
        </div>
        <div class="content">
            <p>Thank you for joining WealthInsight! Your account has been created successfully.</p>
            <p><strong>What you can do:</strong></p>
            <ul class="features">
                <li>Track your portfolio in real-time</li>
                <li>Access AI-powered market predictions</li>
                <li>Generate detailed stock reports</li>
                <li>Simulate trading strategies</li>
            </ul>
            <p><a href="https://yourdomain.com/dashboard" class="btn">Go to Dashboard</a></p>
            <p>Best regards,<br>The WealthInsight Team</p>
        </div>
    </div>
</body>
</html>
"""
        
        msg.attach(MIMEText(body, 'html'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_USER, EMAIL_PASS)
        server.sendmail(EMAIL_USER, recipient_email, msg.as_string())
        server.quit()
        
        return True
    except Exception as e:
        print(f"Welcome email failed: {e}")
        return False

if __name__ == "__main__":
    test_email = "test@example.com"
    send_otp_email(test_email, "123456")