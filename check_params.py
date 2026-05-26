import sqlite3, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
conn = sqlite3.connect('blaze_double.db')
rows = conn.execute("SELECT DISTINCT family, params_json FROM strategy_catalog WHERE status='active' LIMIT 30").fetchall()
for r in rows:
    print(r[0], '|', r[1][:100])
conn.close()
