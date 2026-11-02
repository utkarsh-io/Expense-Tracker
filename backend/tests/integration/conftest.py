import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.engine import get_engine
from app.db.session import get_db_session
from app.main import app


@pytest.fixture
def database_session() -> Iterator[Session]:
    if os.getenv("RUN_DATABASE_TESTS") != "1":
        pytest.skip("Set RUN_DATABASE_TESTS=1 to run database integration tests.")

    connection = get_engine().connect()
    outer_transaction = connection.begin()
    session = Session(
        bind=connection,
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def api_client(database_session: Session) -> Iterator[TestClient]:
    def override_session() -> Session:
        return database_session

    app.dependency_overrides[get_db_session] = override_session

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
