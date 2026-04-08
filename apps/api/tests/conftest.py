from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from looklib_api.main import app
from looklib_db.config import reset_settings_cache
from looklib_db.database import create_all, get_session_factory, reset_engine_cache
from looklib_db.repository import import_catalog, import_pos_fixture, seed_demo_data


@pytest.fixture()
def client(tmp_path, monkeypatch):
    repo_root = Path(__file__).resolve().parents[3]
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("LOOKLIB_PROJECT_ROOT", str(repo_root))
    monkeypatch.setenv("LOOKLIB_DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'api.db'}")
    monkeypatch.setenv("LOOKLIB_STORAGE_DIR", str(storage_dir))
    monkeypatch.setenv("LOOKLIB_PLACEHOLDER_IMAGE", str(repo_root / "tests" / "fixtures" / "images" / "catalog-placeholder.png"))

    reset_settings_cache()
    reset_engine_cache()
    create_all()

    session = get_session_factory()()
    try:
        import_catalog(session)
        seed_demo_data(session)
        import_pos_fixture(session)
    finally:
        session.close()

    with TestClient(app) as test_client:
        yield test_client

    reset_settings_cache()
    reset_engine_cache()
