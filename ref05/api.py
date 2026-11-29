"""FastAPI entry point: uvicorn ref05.api:create_app --factory."""
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.exc import SQLAlchemyError
from .db import database
from .search import Query, Person
from .service import app_route, execute, get_execution, list_nodes, recover


class PersonInput(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    name: str = Field(min_length=2, max_length=128)
    year: int | None = Field(default=None, ge=2000, le=2026)
    region: str | None = Field(default=None, max_length=100)

    @field_validator('name')
    @classmethod
    def valid_name(cls, value):
        from .matching import normalize
        if len(normalize(value)) < 2:
            raise ValueError('nome insuficiente')
        return value.strip()


class Consultation(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    scope_place_id: str | None = None
    act: Literal['nascimento', 'casamento', 'obito']
    person: PersonInput
    purpose: str | None = Field(default=None, min_length=1, max_length=80)
    budget_fraction: float = Field(default=0.5, gt=0, le=1, allow_inf_nan=False)

    @model_validator(mode='after')
    def authorized_purpose(self):
        if self.purpose is None:
            self.purpose = app_route(self.act).purpose
        if self.purpose != app_route(self.act).purpose:
            raise ValueError('finalidade incompatível com o ato')
        return self


def error(status, code, message, **extra):
    return JSONResponse(status_code=status, content=dict(code=code, message=message, **extra))


def create_app(url=None):
    engine, sessions = database(url)

    @asynccontextmanager
    async def lifespan(app):
        try:
            await asyncio.to_thread(recover, sessions)
        except SQLAlchemyError:
            engine.dispose()
            raise RuntimeError('Banco indisponível ou migrações pendentes.') from None
        yield
        engine.dispose()

    app = FastAPI(title='Busca federada sintética', version='0.4.0', lifespan=lifespan,
                  docs_url=None, redoc_url=None)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        known = set(Consultation.model_fields) | set(PersonInput.model_fields) | {'query_id'}
        fields = sorted({str(e['loc'][-1]) for e in exc.errors() if e['loc'] and e['loc'][-1] in known})
        if not fields or fields == ['body']:
            fields = ['person']
        if fields == ['year']:
            message = 'O ano é opcional. Quando informado, deve ser um número inteiro entre 2000 e 2026.'
        else:
            message = ('Verifique ato, pessoa, região, ano opcional (2000–2026) '
                       'e orçamento. Campos extras não são aceitos.')
        return error(422, 'entrada_invalida',
                     message, fields=fields)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        return error(503, 'banco_indisponivel', 'Não foi possível acessar ou persistir a consulta. Tente novamente.')

    @app.middleware('http')
    async def safe_errors(request, call_next):
        try:
            response = await call_next(request)
        except Exception:
            response = error(500, 'erro_interno', 'Não foi possível concluir a operação.')
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'"
        return response

    from .auth import install, principal, permitted
    install(app, sessions)

    @app.post('/consultas', status_code=201)
    async def post_consultation(body: Consultation, request: Request):
        user = principal(request, sessions)
        allowed = permitted(user, body.scope_place_id)
        hint = body.person.region
        if hint is not None:
            permitted(user, hint)
        query = Query(str(uuid4()), body.act, None, body.purpose,
                      body.person.region,
                      body.person.year,
                      Person(**body.person.model_dump()))
        try:
            data = await execute(sessions, query, body.budget_fraction, allowed, user.username)
        except LookupError:
            return error(503, 'dados_nao_carregados', 'Execute a carga dos dados sintéticos.')
        return JSONResponse(status_code=201, content=data,
                            headers={'Location': f'/consultas/{query.id}'})

    @app.get('/consultas/{query_id}')
    async def get_consultation(query_id: UUID, request: Request):
        user = principal(request, sessions)
        data = await asyncio.to_thread(get_execution, sessions, str(query_id))
        if data and not user.admin:
            if data['snapshot'].get('owner') != user.username or any(n['region'] not in permitted(user) for n in data['snapshot']['nodes']):
                return error(404, 'consulta_nao_encontrada', 'Consulta não encontrada.')
        return data if data else error(404, 'consulta_nao_encontrada', 'Identificador de consulta não encontrado.')

    @app.get('/nos')
    async def nodes(request: Request):
        allowed = permitted(principal(request, sessions))
        return [n for n in await asyncio.to_thread(list_nodes, sessions) if n['region'] in allowed]

    app.mount('/', StaticFiles(directory=Path(__file__).with_name('static'), html=True), name='frontend')
    return app
