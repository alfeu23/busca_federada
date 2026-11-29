"""Bootstrap administrator: python -m ref05.accounts (credentials from environment)."""
import os
from .db import database, User
from .auth import password_hash

if __name__ == '__main__':
    username = os.environ['ADMIN_USERNAME']
    password = os.environ['ADMIN_PASSWORD']
    if not password:
        raise SystemExit('ADMIN_PASSWORD must not be empty')
    engine, sessions = database()
    try:
        with sessions.begin() as db:
            if not db.get(User, username):
                db.add(User(username=username, password_hash=password_hash(password), state='SC', admin=1, active=1, grants=[]))
    finally:
        engine.dispose()
