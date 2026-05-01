import sqlite3
import os

def check_system():
    print("--- WealthInsight System Health Check ---")
    
    # Check Database
    db_file = 'database.db'
    if not os.path.exists(db_file):
        print(f"CRITICAL: {db_file} missing!")
    else:
        print(f"PASS: {db_file} exists.")
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [t[0] for t in cursor.fetchall()]
        print(f"Found tables: {tables}")
        required = ['users', 'portfolio', 'transactions']
        for r in required:
            if r in tables:
                print(f"  - table {r}: OK")
            else:
                print(f"  - table {r}: MISSING")
    
    # Check Static Dirs
    static_dirs = ['static/css', 'static/images', 'static/charts']
    for d in static_dirs:
        if os.path.exists(d):
            print(f"PASS: Directory {d} exists.")
        else:
            print(f"WARN: Directory {d} missing. (Auto-creating static/charts is handled in app.py)")

    print("--- End of Report ---")

if __name__ == "__main__":
    check_system()
