"""Pytest configuration and fixtures."""
import hashlib
import hmac
import os
import tempfile
import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="function")
def temp_db():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
    os.environ["WEBHOOK_SECRET"] = "testsecret"
    os.environ["LOG_LEVEL"] = "DEBUG"
    yield db_path
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture(scope="function")
def client(temp_db):
    from app.config import get_settings
    get_settings.cache_clear()
    from app.main import app
    from app.storage import init_db
    init_db()
    with TestClient(app) as test_client:
        yield test_client
    get_settings.cache_clear()


@pytest.fixture
def valid_signature():
    def compute(body: bytes, secret: str = "testsecret") -> str:
        return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return compute


@pytest.fixture
def sample_message():
    return {"message_id": "m1", "from": "+919876543210", "to": "+14155550100", "ts": "2025-01-15T10:00:00Z", "text": "Hello World"}
