from pathlib import Path

from looklib_db.catalog import load_catalog_rows, parse_temperature_range
from looklib_db.config import reset_settings_cache
from looklib_db.database import create_all, get_session_factory, reset_engine_cache
from looklib_db.models import Item
from looklib_db.repository import import_catalog


def test_parse_temperature_range():
    assert parse_temperature_range("[18,30]") == (18, 30)


def test_catalog_import_is_idempotent(tmp_path, monkeypatch):
    repo_root = Path(__file__).resolve().parents[3]
    monkeypatch.setenv("LOOKLIB_PROJECT_ROOT", str(repo_root))
    monkeypatch.setenv("LOOKLIB_DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'catalog.db'}")
    reset_settings_cache()
    reset_engine_cache()
    create_all()

    session = get_session_factory()()
    try:
        run_one = import_catalog(session)
        run_two = import_catalog(session)
        assert run_one.inserted_count == 270
        assert run_two.updated_count == 270
        assert session.query(Item).count() == 270
        first_item = session.query(Item).first()
        assert first_item.temperature_min_c <= first_item.temperature_max_c
        assert first_item.display_zone is not None
    finally:
        session.close()
        reset_settings_cache()
        reset_engine_cache()


def test_catalog_row_count_matches_csv():
    repo_root = Path(__file__).resolve().parents[3]
    rows = load_catalog_rows(repo_root / "input" / "cralwling.csv")
    assert len(rows) == 270
    assert rows[0].mood_tags
    assert rows[0].tpo_tags
