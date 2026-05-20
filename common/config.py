"""Centralized config + DB engine factory."""
import os
from functools import lru_cache

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

load_dotenv()


def _env(key: str, default: str | None = None) -> str:
    val = os.getenv(key, default)
    if val is None:
        raise RuntimeError(f"Missing env var: {key}")
    return val


PG_USER = _env("POSTGRES_USER", "hr")
PG_PASSWORD = _env("POSTGRES_PASSWORD", "hrpass")
PG_DB = _env("POSTGRES_DB", "hr_warehouse")
PG_HOST = _env("POSTGRES_HOST", "postgres")
PG_PORT = _env("POSTGRES_PORT", "5432")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

N_EMPLOYEES = int(os.getenv("N_EMPLOYEES", "500"))
SEED = int(os.getenv("SEED", "42"))

RAW_SCHEMA = "raw"
MART_SCHEMA = "marts"


def db_url(host: str | None = None, port: str | None = None) -> str:
    h = host or PG_HOST
    p = port or PG_PORT
    return f"postgresql+psycopg2://{PG_USER}:{PG_PASSWORD}@{h}:{p}/{PG_DB}"


@lru_cache(maxsize=4)
def get_engine(host: str | None = None, port: str | None = None) -> Engine:
    return create_engine(db_url(host, port), pool_pre_ping=True)
