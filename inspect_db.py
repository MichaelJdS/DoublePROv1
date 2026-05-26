import sqlite3

conn = sqlite3.connect(r'blaze_double.db')
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print('Tables:', tables)

for t in tables:
    tname = t[0]
    print(f'\n=== Table: {tname} ===')
    cursor.execute(f'PRAGMA table_info({tname})')
    cols = cursor.fetchall()
    print('Columns:', cols)
    cursor.execute(f'SELECT COUNT(*) FROM {tname}')
    print('Count:', cursor.fetchone())
    cursor.execute(f'SELECT * FROM {tname} LIMIT 10')
    rows = cursor.fetchall()
    for row in rows:
        print(row)

conn.close()
