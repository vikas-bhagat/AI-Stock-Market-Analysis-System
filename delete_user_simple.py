import sqlite3

def delete_user_record(email):
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        print(f"Executing: DELETE FROM users WHERE email='{email}'")
        cursor.execute("DELETE FROM users WHERE email=?", (email,))
        
        if cursor.rowcount > 0:
            print(f"Successfully removed user with email: {email}")
        else:
            print(f"No user found with email: {email}")
            
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    # The user mentioned nairaditya734@gamil.com (typo) and earlier nairaditya734@gmail.com
    delete_user_record('nairaditya734@gmail.com')
    delete_user_record('nairaditya734@gamil.com')
