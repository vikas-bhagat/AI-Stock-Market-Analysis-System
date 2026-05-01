from db_manager import DBManager
from werkzeug.security import generate_password_hash
import os

def seed():
    db = DBManager('database.db')
    # Use a generic admin user for demo
    username = "admin"
    email = "admin@wealthinsight.pro"
    password = "password123"
    hashed_pw = generate_password_hash(password)
    
    # Try adding user
    success = db.add_user(username, email, hashed_pw)
    if success:
        print(f"Successfully created demo user: {username}")
    else:
        print("Demo user might already exist.")

if __name__ == "__main__":
    seed()
