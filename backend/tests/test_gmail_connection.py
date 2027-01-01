from urllib.parse import parse_qs, urlparse

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.connectors import gmail
from app.core.config import settings
from app.db import Base, get_db
from app.main import app
from app.models import ConnectedAccount


@pytest.fixture
def env(monkeypatch):
    # Temporary database in memory: the real one is never touched.
    engine = create_engine("sqlite://", poolclass=StaticPool,
                           connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    def override():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = override
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    monkeypatch.setattr(settings, "token_encryption_key", Fernet.generate_key().decode())
    monkeypatch.setattr(gmail, "_exchange_code", lambda code, verifier: {
        "access_token": "a", "refresh_token": "secret-refresh", "scope": gmail.SCOPE})
    monkeypatch.setattr(gmail, "_account_email", lambda token: "test@gmail.com")
    client = TestClient(app)
    client.post("/api/auth/register",
                json={"email": "t@example.com", "password": "Password-123456"})
    yield client, Session
    app.dependency_overrides.clear()


def start(client):
    response = client.get("/api/connectors/gmail/start", follow_redirects=False)
    assert response.status_code == 302
    return parse_qs(urlparse(response.headers["location"]).query)


def finish(client, state):
    response = client.get("/api/connectors/gmail/callback",
                          params={"state": state, "code": "c"}, follow_redirects=False)
    return response.headers["location"]


def test_connection_stores_an_encrypted_token(env):
    client, Session = env
    query = start(client)
    assert query["scope"] == [gmail.SCOPE]
    assert finish(client, query["state"][0]) == "/accounts?gmail=connected"
    with Session() as db:
        account = db.scalar(select(ConnectedAccount))
        assert account.account_email == "test@gmail.com"
        assert "secret-refresh" not in account.encrypted_token
    listed = client.get("/api/connectors").json()
    assert listed[0]["email"] == "test@gmail.com"
    assert "encrypted_token" not in listed[0]


def test_other_browser_cannot_finish(env):
    client, _ = env
    state = start(client)["state"][0]
    assert finish(TestClient(app), state) == "/accounts?gmail=invalid_state"


def test_modified_state_is_rejected(env):
    client, _ = env
    start(client)
    assert finish(client, "falsifie") == "/accounts?gmail=invalid_state"
