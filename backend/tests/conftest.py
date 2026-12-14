"""Shared backend test fixtures."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from backend.database import seed_database
from backend.main import app


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path) -> Iterator[TestClient]:
    """Return an API client backed by a freshly seeded temporary database."""
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "undercover.db"))
    seed_database()
    with TestClient(app) as test_client:
        yield test_client
