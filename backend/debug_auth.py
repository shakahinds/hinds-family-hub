import sys, os, hashlib, sqlite3
sys.path.insert(0, os.path.dirname(__file__))

from database import init_db, get_connection
import database

# Init DB explicitly
init_db()

# Check what's in the DB
db_path = os.path.join(os.path.dirname(__file__), '..', 'family.db')
print('DB path:', db_path)
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
cursor.execute('SELECT * FROM pin')
rows = cursor.fetchall()
print('PIN rows:', rows)
conn.close()

# Now test the API with context manager
from fastapi.testclient import TestClient
from main import app

with TestClient(app) as c:
    resp = c.post('/api/auth/verify', json={'pin': '1234'})
    print('Status:', resp.status_code)
    print('Body:', resp.text)
