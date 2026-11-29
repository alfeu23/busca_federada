"""Initialize the local PoC, then replace this process with its single API worker."""
import os
import subprocess
import sys

from sqlalchemy import URL

os.environ['DATABASE_URL'] = URL.create(
    'postgresql+psycopg',
    username=os.environ.get('POSTGRES_USER', 'ref05'),
    password=os.environ['POSTGRES_PASSWORD'],
    host='db', port=5432,
    database=os.environ.get('POSTGRES_DB', 'ref05'),
).render_as_string(hide_password=False)

subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], check=True)
subprocess.run([sys.executable, '-m', 'ref05.seed', '--seed', '42'], check=True)
os.execvp(sys.executable, [sys.executable, '-m', 'uvicorn', 'ref05.api:create_app',
                          '--factory', '--host', '0.0.0.0', '--port', '8000',
                          '--workers', '1', '--no-access-log'])
