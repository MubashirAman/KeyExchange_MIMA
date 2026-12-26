"""Database selection and schema startup. Do not log connection strings."""

import os
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, text, make_url
from sqlalchemy.exc import OperationalError, ArgumentError

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parent


def connect(url=None):
    target = url or os.getenv("DATABASE_URL")
    if target:
        try:
            parsed = make_url(target)
            if parsed.get_backend_name() in ("postgresql", "postgres"):
                eng = create_engine(
                    parsed.set(drivername="postgresql+psycopg"),
                    pool_pre_ping=True,
                    hide_parameters=True,
                    connect_args={"connect_timeout": 3},
                )
                try:
                    with eng.connect() as cn:
                        cn.execute(text("SELECT 1"))
                    return eng
                except OperationalError:
                    eng.dispose()
            elif parsed.get_backend_name() == "sqlite":
                return create_engine(parsed, hide_parameters=True)
        except (ArgumentError, ValueError):
            pass
        print("PostgreSQL connection unavailable. Using local SQLite.", flush=True)
    path = ROOT / ".run"
    path.mkdir(exist_ok=True, mode=0o700)
    return create_engine(
        URL.create("sqlite", database=str(path / "history.sqlite")),
        hide_parameters=True,
    )


def initialize(url=None):
    engine = connect(url)
    cfg = Config(str(BASE / "alembic.ini"))
    with engine.begin() as cn:
        cfg.attributes["connection"] = cn
        command.upgrade(cfg, "head")
    print(
        "KeyExchange database: " + engine.dialect.name + " | Alembic up to date",
        flush=True,
    )
    return engine
