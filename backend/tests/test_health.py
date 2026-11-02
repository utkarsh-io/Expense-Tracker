from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import get_db_session
from app.main import app

client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "expense-tracker-api",
    }


def test_cors_preflight_for_react_development_origin() -> None:
    response = client.options(
        "/groups",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["access-control-allow-credentials"] == "true"


def test_cors_rejects_an_unconfigured_origin() -> None:
    response = client.options(
        "/groups",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


class StubSession:
    def __init__(self, error: SQLAlchemyError | None = None) -> None:
        self.error = error

    def execute(self, statement: object) -> None:
        if self.error is not None:
            raise self.error


def test_readiness_check_when_database_is_reachable() -> None:
    def override_session() -> StubSession:
        return StubSession()

    app.dependency_overrides[get_db_session] = override_session

    try:
        response = client.get("/health/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "reachable"}


def test_readiness_check_when_database_is_unavailable() -> None:
    def override_session() -> StubSession:
        return StubSession(SQLAlchemyError("connection failed"))

    app.dependency_overrides[get_db_session] = override_session

    try:
        response = client.get("/health/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is unavailable."}
