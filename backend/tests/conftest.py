import os
import time
import uuid
from types import SimpleNamespace

# Set before the app is imported, so tests never touch your real database
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SUPABASE_URL"] = "https://test.supabase.co"
os.environ["SUPABASE_PUBLISHABLE_KEY"] = "test-key"
os.environ["FRONTEND_ORIGIN"] = "http://localhost:3000"
os.environ["GEMINI_API_KEY"] = ""  # tests never call the real AI

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth
from app.database import Base, get_db
from app.main import app

PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(engine, "connect", lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    def test_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    # Check tokens against a local test key instead of calling Supabase
    monkeypatch.setattr(auth.jwks_client, "get_signing_key_from_jwt",
                        lambda token: SimpleNamespace(key=PRIVATE_KEY.public_key()))

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def login():
    def make(user_id=None, expires_in=3600):
        claims = {
            "sub": str(user_id or uuid.uuid4()),
            "aud": "authenticated",
            "iss": auth.ISSUER,
            "exp": int(time.time()) + expires_in,
        }
        return {"Authorization": "Bearer " + jwt.encode(claims, PRIVATE_KEY, algorithm="ES256")}

    return make
