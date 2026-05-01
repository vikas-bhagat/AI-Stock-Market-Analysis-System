import sqlite3

def check_user():
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email='nairaditya734@gmail.com';")
        user = cursor.fetchone()
        if user:
            print(f"User found: {user}")
        else:
            print("User NOT found.")
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_user()
