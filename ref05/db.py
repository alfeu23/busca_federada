"""Persistência PostgreSQL; resultados públicos nunca contêm tokens."""
import os
from datetime import datetime, timezone
from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Node(Base):
    __tablename__ = 'nodes'
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    metadata_json: Mapped[dict] = mapped_column(JSON)


class SyntheticRecord(Base):
    __tablename__ = 'synthetic_records'
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    node_id: Mapped[str] = mapped_column(ForeignKey('nodes.id'), index=True)
    act: Mapped[str] = mapped_column(String(20), index=True)
    token: Mapped[str] = mapped_column(String(128), index=True)
    name: Mapped[str | None] = mapped_column(String(128))
    event_year: Mapped[int | None] = mapped_column(Integer)
    region: Mapped[str | None] = mapped_column(String(100))


class Dataset(Base):
    __tablename__ = 'datasets'
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    manifest: Mapped[dict] = mapped_column(JSON)


class Execution(Base):
    __tablename__ = 'executions'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(30))
    snapshot: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class AuditEvent(Base):
    __tablename__ = 'audit_events'
    execution_id: Mapped[str] = mapped_column(ForeignKey('executions.id'), primary_key=True)
    sequence: Mapped[int] = mapped_column(Integer, primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)


def database(url=None):
    url = url or os.environ.get('DATABASE_URL')
    if not url:
        raise RuntimeError('Defina DATABASE_URL antes de iniciar.')
    engine = create_engine(url, pool_pre_ping=True, hide_parameters=True,
                           pool_timeout=3,
                           connect_args={'connect_timeout': 3,
                                         'options': '-c statement_timeout=3000'})
    return engine, sessionmaker(engine, expire_on_commit=False)


class User(Base):
    __tablename__ = 'users'
    username: Mapped[str] = mapped_column(String(80), primary_key=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    state: Mapped[str] = mapped_column(String(2))
    admin: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[int] = mapped_column(Integer, default=1)
    grants: Mapped[list] = mapped_column(JSON, default=list)


class LoginSession(Base):
    __tablename__ = 'login_sessions'
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(ForeignKey('users.username'))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
