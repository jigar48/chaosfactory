"""Persistence. SQLite by default, PostgreSQL through CF_DATABASE_URL. Schema changes go through Alembic."""
import datetime as dt, secrets
from contextlib import contextmanager
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column as col, sessionmaker
from . import config as C
def now(): return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
def uid(): return secrets.token_hex(10)
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__ = 'users'; id: Mapped[str] = col(String(24), primary_key=True, default=uid); email: Mapped[str] = col(String(254), unique=True); password: Mapped[str] = col(String(200)); name: Mapped[str] = col(String(60), default=''); role: Mapped[str] = col(String(12), default='user'); tier: Mapped[str] = col(String(20), default='free'); disabled: Mapped[bool] = col(Boolean, default=False); created: Mapped[dt.datetime] = col(DateTime, default=now)
class Session(Base):
    __tablename__ = 'sessions'; token: Mapped[str] = col(String(64), primary_key=True); user_id: Mapped[str] = col(ForeignKey('users.id', ondelete='CASCADE'), index=True); expires: Mapped[dt.datetime] = col(DateTime); created: Mapped[dt.datetime] = col(DateTime, default=now)
class Project(Base):
    __tablename__ = 'projects'; id: Mapped[str] = col(String(24), primary_key=True, default=uid); user_id: Mapped[str] = col(ForeignKey('users.id', ondelete='CASCADE'), index=True); title: Mapped[str] = col(String(200)); storyboard: Mapped[dict] = col(JSON); version: Mapped[int] = col(Integer, default=1); created: Mapped[dt.datetime] = col(DateTime, default=now); updated: Mapped[dt.datetime] = col(DateTime, default=now, onupdate=now)
class Episode(Base):
    __tablename__ = 'episodes'; id: Mapped[str] = col(String(90), primary_key=True); user_id: Mapped[str | None] = col(ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=True); title: Mapped[str] = col(String(400)); category: Mapped[str] = col(String(60), index=True); manifest: Mapped[dict] = col(JSON); fingerprint: Mapped[dict | None] = col(JSON); visual: Mapped[list | None] = col(JSON)
    visibility: Mapped[str] = col(String(12), default='private', index=True); source: Mapped[str] = col(String(12), default='user'); score: Mapped[float] = col(Float, default=0); exports: Mapped[dict] = col(JSON, default=dict); created: Mapped[dt.datetime] = col(DateTime, default=now, index=True); published: Mapped[dt.datetime | None] = col(DateTime, nullable=True)
STATES = ('CREATED', 'VALIDATING', 'QUEUED', 'PREPARING', 'ANIMATING', 'RENDERING', 'ENCODING', 'VERIFYING', 'COMPLETED', 'FAILED', 'CANCELLED', 'RETRYING', 'WAITING_FOR_REVIEW'); RUNNING = ('PREPARING', 'ANIMATING', 'RENDERING', 'ENCODING', 'VERIFYING'); FINAL = ('COMPLETED', 'FAILED', 'CANCELLED')
class Job(Base):
    __tablename__ = 'jobs'; id: Mapped[str] = col(String(24), primary_key=True, default=uid); kind: Mapped[str] = col(String(16), default='render'); user_id: Mapped[str | None] = col(ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=True); episode_id: Mapped[str] = col(String(90)); state: Mapped[str] = col(String(20), default='QUEUED'); priority: Mapped[int] = col(Integer, default=5); key: Mapped[str] = col(String(80), unique=True); payload: Mapped[dict] = col(JSON); progress: Mapped[float] = col(Float, default=0); attempts: Mapped[int] = col(Integer, default=0); max_attempts: Mapped[int] = col(Integer, default=C.MAX_ATTEMPTS); cancel: Mapped[bool] = col(Boolean, default=False); run_after: Mapped[dt.datetime] = col(DateTime, default=now); lease: Mapped[dt.datetime | None] = col(DateTime, nullable=True); worker_id: Mapped[str | None] = col(String(60), nullable=True); error: Mapped[str | None] = col(Text, nullable=True); result: Mapped[dict | None] = col(JSON, nullable=True); run_id: Mapped[str | None] = col(String(24), index=True, nullable=True); created: Mapped[dt.datetime] = col(DateTime, default=now); started: Mapped[dt.datetime | None] = col(DateTime, nullable=True); finished: Mapped[dt.datetime | None] = col(DateTime, nullable=True)
    __table_args__ = (Index('ix_jobs_pick', 'state', 'priority', 'created'),)
class JobEvent(Base):
    __tablename__ = 'job_events'; id: Mapped[int] = col(Integer, primary_key=True, autoincrement=True); job_id: Mapped[str] = col(ForeignKey('jobs.id', ondelete='CASCADE'), index=True); state: Mapped[str] = col(String(20)); note: Mapped[str | None] = col(Text, nullable=True); at: Mapped[dt.datetime] = col(DateTime, default=now)
class Worker(Base):
    __tablename__ = 'workers'; id: Mapped[str] = col(String(60), primary_key=True); info: Mapped[dict] = col(JSON, default=dict); job_id: Mapped[str | None] = col(String(24), nullable=True); started: Mapped[dt.datetime] = col(DateTime, default=now); seen: Mapped[dt.datetime] = col(DateTime, default=now)
class Idea(Base):
    __tablename__ = 'ideas'; id: Mapped[str] = col(String(24), primary_key=True, default=uid); run_id: Mapped[str] = col(ForeignKey('runs.id', ondelete='CASCADE'), index=True); storyboard: Mapped[dict] = col(JSON); critique: Mapped[dict] = col(JSON); fingerprint: Mapped[dict] = col(JSON); originality: Mapped[dict] = col(JSON); score: Mapped[float] = col(Float); decision: Mapped[str] = col(String(16)); reason: Mapped[str] = col(String(300), default='')
class Run(Base):
    __tablename__ = 'runs'; id: Mapped[str] = col(String(24), primary_key=True, default=uid); day: Mapped[str] = col(String(10), unique=True); target: Mapped[int] = col(Integer); state: Mapped[str] = col(String(16), default='OPEN'); stats: Mapped[dict] = col(JSON, default=dict); created: Mapped[dt.datetime] = col(DateTime, default=now); closed: Mapped[dt.datetime | None] = col(DateTime, nullable=True)
class Setting(Base):
    __tablename__ = 'settings'; key: Mapped[str] = col(String(40), primary_key=True); value: Mapped[dict] = col(JSON)
class Feedback(Base):
    __tablename__ = 'feedback'; id: Mapped[int] = col(Integer, primary_key=True, autoincrement=True); episode_id: Mapped[str] = col(ForeignKey('episodes.id', ondelete='CASCADE'), index=True); voter: Mapped[str] = col(String(64)); laugh: Mapped[int] = col(Integer); note: Mapped[str | None] = col(String(500), nullable=True); reviewer: Mapped[bool] = col(Boolean, default=False); at: Mapped[dt.datetime] = col(DateTime, default=now)
    __table_args__ = (UniqueConstraint('episode_id', 'voter'),)
class Metric(Base):
    __tablename__ = 'metrics'; day: Mapped[str] = col(String(10), primary_key=True); name: Mapped[str] = col(String(40), primary_key=True); episode_id: Mapped[str] = col(String(90), primary_key=True, default=''); n: Mapped[int] = col(Integer, default=0)
class Report(Base):
    __tablename__ = 'reports'; id: Mapped[int] = col(Integer, primary_key=True, autoincrement=True); episode_id: Mapped[str] = col(ForeignKey('episodes.id', ondelete='CASCADE')); reason: Mapped[str] = col(String(500)); state: Mapped[str] = col(String(12), default='open'); at: Mapped[dt.datetime] = col(DateTime, default=now)
class Audit(Base):
    __tablename__ = 'audit'; id: Mapped[int] = col(Integer, primary_key=True, autoincrement=True); actor: Mapped[str] = col(String(60)); action: Mapped[str] = col(String(60)); subject: Mapped[str] = col(String(120), default=''); detail: Mapped[dict] = col(JSON, default=dict); at: Mapped[dt.datetime] = col(DateTime, default=now)
engine = create_engine(C.DB_URL, pool_pre_ping=True, **({'connect_args': {'timeout': 20, 'check_same_thread': False}} if C.DB_URL.startswith('sqlite') else {}))
if C.DB_URL.startswith('sqlite'):
    @event.listens_for(engine, 'connect')
    def _p(c, _): c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA foreign_keys=ON'); c.execute('PRAGMA synchronous=NORMAL')
_S = sessionmaker(engine, expire_on_commit=False)
@contextmanager
def tx():
    s = _S()
    try: yield s; s.commit()
    except BaseException: s.rollback(); raise
    finally: s.close()
def migrate():
    from alembic import command; from alembic.config import Config
    c = Config(); c.set_main_option('script_location', str(C.ROOT/'apps/api/migrations')); c.set_main_option('sqlalchemy.url', C.DB_URL.replace('%', '%%')); command.upgrade(c, 'head')
def setting(s, key, default):
    r = s.get(Setting, key); return {**default, **(r.value if r else {})}
def put_setting(s, key, value):
    r = s.get(Setting, key)
    if r: r.value = value
    else: s.add(Setting(key=key, value=value))
def audit(s, actor, action, subject='', **d): s.add(Audit(actor=actor, action=action, subject=subject, detail=d))
