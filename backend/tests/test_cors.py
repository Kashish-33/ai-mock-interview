import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app

ALLOWED_ORIGIN = "http://localhost:5173"


def test_comma_separated_cors_origins_are_parsed_and_wildcards_rejected() -> None:
    settings = Settings(
        cors_origins=(
            " http://localhost:5173 , https://your-app.vercel.app "
        )
    )

    assert settings.cors_origin_list == [
        "http://localhost:5173",
        "https://your-app.vercel.app",
    ]
    with pytest.raises(ValueError, match="wildcard"):
        Settings(cors_origins="*")


def test_allowed_origin_receives_cors_headers() -> None:
    client = TestClient(app)

    response = client.get("/api/health", headers={"Origin": ALLOWED_ORIGIN})
    preflight = client.options(
        "/api/interviews/start",
        headers={
            "Origin": ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == ALLOWED_ORIGIN
    assert "POST" in preflight.headers["access-control-allow-methods"]
    assert "content-type" in preflight.headers["access-control-allow-headers"].lower()


def test_unlisted_origin_is_not_allowed() -> None:
    client = TestClient(app)
    unlisted_origin = "https://unlisted.example"

    response = client.get("/api/health", headers={"Origin": unlisted_origin})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers
