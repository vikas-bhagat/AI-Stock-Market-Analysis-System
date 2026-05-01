import sqlite3
conn = sqlite3.connect('database.db')
cur = conn.cursor()

print('=== PORTFOLIO TABLE ===')
cur.execute('SELECT * FROM portfolio WHERE user_id = 1')
for row in cur.fetchall():
    print(row)

print('\n=== TRANSACTIONS (last 10) ===')
cur.execute('SELECT * FROM transactions WHERE user_id = 1 ORDER BY id DESC LIMIT 10')
for row in cur.fetchall():
    print(row)