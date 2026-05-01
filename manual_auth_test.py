from db_manager import DBManager
from werkzeug.security import generate_password_hash, check_password_hash
import os

def test_auth():
    db = DBManager('database.db')
    username = "tester_manual"
    password = "password123"
    email = "manual@test.com"

    print("--- Starting Auth Logic Test ---")
    
    # 1. Register
    hashed_pw = generate_password_hash(password)
    result = db.add_user(username, email, hashed_pw)
    if result:
        print(f"PASS: User {username} registered successfully.")
    else:
        print(f"INFO: User {username} already exists (likely from previous test).")

    # 2. Login
    user_record = db.get_user_by_username(username)
    if user_record:
        if check_password_hash(user_record['password_hash'], password):
            print("PASS: Password verification successful.")
        else:
            print("FAIL: Password verification failed.")
    else:
        print("FAIL: User not found in database.")

    print("--- Auth Logic Test Complete ---")

if __name__ == "__main__":
    test_auth()
