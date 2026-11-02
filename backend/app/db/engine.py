from functools import lru_cache

from pydantic import SecretStr
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL, make_url

from app.core.config import get_settings


def _as_psycopg_url(value: SecretStr) -> URL:
    """Select psycopg 3 explicitly without reconstructing the secret URL."""
    url = make_url(value.get_secret_value())
    return url.set(drivername="postgresql+psycopg")


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    connection_url = settings.database_url_pooled or settings.database_url

    if connection_url is None:
        raise RuntimeError("DATABASE_URL or DATABASE_URL_POOLED must be configured.")

    return create_engine(
        _as_psycopg_url(connection_url),
        pool_pre_ping=True,
        pool_recycle=300,
    )


def get_migration_url() -> URL:
    settings = get_settings()

    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL must be configured for migrations.")

    return _as_psycopg_url(settings.database_url)
