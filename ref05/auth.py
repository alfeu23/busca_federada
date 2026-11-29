"""Local accounts and revocable cookie sessions."""
import hashlib
import hmac
import os
import secrets
from datetime import timedelta
from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from .db import User, LoginSession, now
from .places import CATALOG, CITIES, PLACES, expand


def password_hash(password):
    salt = secrets.token_hex(16)
    return salt + ':' + hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()


def verify(password, stored):
    salt, expected = stored.split(':')
    return hmac.compare_digest(hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex(), expected)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def principal(request, sessions):
    with sessions() as db:
        row = db.get(LoginSession, digest(request.cookies.get('session', '')))
        if not row or row.expires_at.timestamp() <= now().timestamp():
            raise HTTPException(401, 'Faça login.')
        user = db.get(User, row.username)
        if not user or not user.active:
            raise HTTPException(401, 'Conta inativa.')
        return user


def permitted(user, scope=None):
    allowed = set(CITIES) if user.admin else expand(user.grants)
    if scope is None:
        return allowed
    if scope not in CATALOG:
        raise HTTPException(403, 'Local não autorizado.')
    selected = expand([scope])
    if not selected or not selected <= allowed:
        raise HTTPException(403, 'Local não autorizado.')
    return selected


def public(user):
    return dict(username=user.username, state=user.state, admin=bool(user.admin), active=bool(user.active), grants=user.grants)


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class Account(Credentials):
    state: str
    grants: list[str] = []
    active: bool = True


def install(app, sessions):
    @app.middleware('http')
    async def csrf(request, call_next):
        if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            if request.headers.get('X-Requested-With') != 'BuscaFederada':
                return Response(status_code=403)
            origin = request.headers.get('origin')
            if origin and origin != str(request.base_url).rstrip('/'):
                return Response(status_code=403)
        return await call_next(request)

    @app.get('/health')
    def health():
        return {'status': 'ok'}

    @app.post('/auth/login')
    def login(body: Credentials, response: Response):
        with sessions.begin() as db:
            user = db.get(User, body.username)
            fallback = '0' * 32 + ':' + '0' * 128
            valid = verify(body.password, user.password_hash if user else fallback)
            if not valid or not user or not user.active:
                raise HTTPException(401, 'Credenciais inválidas.')
            token = secrets.token_urlsafe(32)
            db.add(LoginSession(digest=digest(token), username=user.username, expires_at=now()+timedelta(hours=8)))
            response.set_cookie('session', token, httponly=True, samesite='strict', secure=os.getenv('COOKIE_SECURE') == '1', max_age=28800)
            return public(user)

    @app.post('/auth/logout')
    def logout(request: Request, response: Response):
        with sessions.begin() as db:
            db.execute(delete(LoginSession).where(LoginSession.digest == digest(request.cookies.get('session', ''))))
        response.delete_cookie('session')
        return {'ok': True}

    @app.get('/auth/me')
    def me(request: Request):
        return public(principal(request, sessions))

    @app.get('/places')
    def places(request: Request):
        allowed = permitted(principal(request, sessions))
        return [p for p in PLACES if expand([p['id']]) <= allowed]

    def admin(request):
        if not principal(request, sessions).admin:
            raise HTTPException(403, 'Acesso administrativo necessário.')

    @app.get('/admin/users')
    def users(request: Request):
        admin(request)
        with sessions() as db:
            return [public(u) for u in db.scalars(select(User).order_by(User.username))]

    @app.put('/admin/users/{username}')
    def save(username: str, body: Account, request: Request):
        admin(request)
        if username != body.username or body.state not in {'SC', 'RS', 'PR'}:
            raise HTTPException(422, 'Verifique usuário e estado.')
        if any(g not in CATALOG or CATALOG[g]['state'] != body.state for g in body.grants):
            raise HTTPException(422, 'Permissões devem pertencer ao estado do usuário.')
        with sessions.begin() as db:
            user = db.get(User, username)
            if user and user.admin:
                raise HTTPException(403, 'Administrador protegido; gerencie apenas usuários comuns.')
            if not user:
                user = User(username=username)
                db.add(user)
            user.password_hash = password_hash(body.password)
            user.state, user.grants, user.active = body.state, body.grants, int(body.active)
            db.execute(delete(LoginSession).where(LoginSession.username == username))
            db.flush()
            return public(user)

    @app.delete('/admin/users/{username}')
    def remove(username: str, request: Request):
        admin(request)
        with sessions.begin() as db:
            user = db.get(User, username)
            if not user:
                raise HTTPException(404, 'Usuário não encontrado.')
            if user.admin:
                raise HTTPException(403, 'Contas administrativas não podem ser excluídas.')
            db.execute(delete(LoginSession).where(LoginSession.username == username))
            db.delete(user)
        return {'ok': True}
