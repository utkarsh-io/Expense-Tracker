from fastapi import Request, Response
from fastapi.testclient import TestClient

from app.api.routes.auth import _delete_refresh_cookie, _set_refresh_cookie
from app.vercel import app as vercel_app


def _request(path: str) -> Request:
    return Request({"type": "http", "method": "POST", "path": path, "headers": []})


def test_vercel_api_uses_public_prefix() -> None:
    with TestClient(vercel_app) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/openapi.json").status_code == 200
        assert client.get("/health").status_code == 404


def test_refresh_cookie_follows_the_api_prefix() -> None:
    for path, cookie_path in [
        ("/auth/login", "/auth"),
        ("/api/auth/login", "/api/auth"),
    ]:
        request = _request(path)
        login_response = Response()
        _set_refresh_cookie(login_response, "example-token", request)
        assert f"Path={cookie_path}" in login_response.headers["set-cookie"]

        logout_response = Response()
        _delete_refresh_cookie(logout_response, request)
        assert f"Path={cookie_path}" in logout_response.headers["set-cookie"]
