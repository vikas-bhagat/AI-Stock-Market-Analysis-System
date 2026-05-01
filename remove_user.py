import sqlite3

def remove_user(email):
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # 1. Get user_id
        cursor.execute("SELECT id FROM users WHERE email=?", (email,))
        user = cursor.fetchone()
        
        if not user:
            print(f"User with email {email} not found.")
            return

        user_id = user[0]
        print(f"Removing user {email} (ID: {user_id})...")

        # 2. Delete from dependent tables
        tables = ['transactions', 'portfolio', 'subscriptions', 'kyc_data', 'notifications']
        for table in tables:
            cursor.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
            print(f"Deleted from {table}.")

        # 3. Delete from users table
        cursor.execute("DELETE FROM users WHERE id=?", (user_id,))
        print("Deleted from users.")

        conn.commit()
        print("Success: User and all associated data removed.")
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    # Remove both variants just in case of typos
    remove_user('nairaditya734@gmail.com')
    remove_user('nairaditya734@gamil.com')
