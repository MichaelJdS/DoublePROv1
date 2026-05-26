import sqlite3
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

conn = sqlite3.connect(r'blaze_double.db')
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print('Tables:', [t[0] for t in tables])

for t in tables:
    tname = t[0]
    print(f'\n=== Table: {tname} ===')
    cursor.execute(f'PRAGMA table_info({tname})')
    cols = cursor.fetchall()
    print('Columns:', [(c[1], c[2]) for c in cols])
    cursor.execute(f'SELECT COUNT(*) FROM {tname}')
    print('Count:', cursor.fetchone()[0])
    cursor.execute(f'SELECT * FROM {tname} LIMIT 3')
    rows = cursor.fetchall()
    for row in rows:
        safe_row = tuple(str(x)[:100] if x else x for x in row)
        print('  ', safe_row)

# Get all columns of snapshots table
print('\n\n=== Full snapshots schema ===')
cursor.execute('PRAGMA table_info(snapshots)')
for col in cursor.fetchall():
    print(col)

# Sample recent snapshot
print('\n=== Recent snapshots ===')
cursor.execute('SELECT id, ts, round_id, color, action, confidence FROM snapshots ORDER BY id DESC LIMIT 20')
for row in cursor.fetchall():
    print(row)

# Check rolls table
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%roll%'")
print('\nRoll tables:', cursor.fetchall())

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
all_tables = [t[0] for t in cursor.fetchall()]
print('\nAll tables:', all_tables)

conn.close()
