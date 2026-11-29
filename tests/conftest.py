import os

os.environ["JWT_SECRET"] = "test-only-secret-not-for-production-123456789"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.database import models  # noqa: F401
from app.database.base import Base
from app.database.session import get_db
from app.main import create_app
from app.modules.role.role_entity import Role


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(Role(name="user", description="Regular user"))
        db.commit()
    app = create_app()

    def override_db():
        with Session(engine, expire_on_commit=False) as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        test_client.engine = engine
        yield test_client
    engine.dispose()
    get_settings.cache_clear()


def signup(client, email="one@example.com"):
    response = client.post(
        "/api/auth/register", json={"name": "Test", "email": email, "password": "test-pass-123"}
    )
    assert response.status_code == 201
    res_data = response.json()
    assert res_data["success"] is True
    assert "password" not in res_data["data"]
    login = client.post("/api/auth/login", json={"email": email, "password": "test-pass-123"})
    assert login.status_code == 200
    login_data = login.json()
    assert login_data["success"] is True
    tokens = login_data["data"]
    return {"Authorization": "Bearer " + tokens["access_token"]}, tokens
