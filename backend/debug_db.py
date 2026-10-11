import sys, os, hashlib
sys.path.insert(0, os.path.dirname(__file__))

from database import init_db, DB_PATH

print('DB_PATH:', DB_PATH)
print('Absolute path:', os.path.abspath(DB_PATH))

# Init DB
init_db()

# Now check
import sqlite3
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Check tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
print('Tables:', cursor.fetchall())

# Check pin
cursor.execute('SELECT * FROM pin')
print('PIN rows:', cursor.fetchall())
conn.close()
