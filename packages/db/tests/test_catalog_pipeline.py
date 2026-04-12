from pathlib import Path

from looklib_db.catalog import generate_operating_name, load_catalog_rows, parse_temperature_range
from looklib_db.config import reset_settings_cache
from looklib_db.database import create_all, get_session_factory, reset_engine_cache
from looklib_db.enums import Gender
from looklib_db.models import Item
from looklib_db.repository import import_catalog, load_admin_items


def bootstrap_catalog_db(tmp_path, monkeypatch):
    repo_root = Path(__file__).resolve().parents[3]
    monkeypatch.setenv("LOOKLIB_PROJECT_ROOT", str(repo_root))
    monkeypatch.setenv("LOOKLIB_DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'catalog.db'}")
    reset_settings_cache()
    reset_engine_cache()
    create_all()
    session = get_session_factory()()
    return repo_root, session


def test_parse_temperature_range():
    assert parse_temperature_range("[18,30]") == (18, 30)


def test_generate_operating_name():
    assert generate_operating_name(
        gender=Gender.FEMALE,
        sub_category="long_skirt",
        color_tone="soft_beige",
        fit="relaxed",
    ) == "Female / Long Skirt / Soft Beige / Relaxed"


def test_catalog_import_is_idempotent(tmp_path, monkeypatch):
    _, session = bootstrap_catalog_db(tmp_path, monkeypatch)
    try:
        run_one = import_catalog(session)
        run_two = import_catalog(session)
        assert run_one.inserted_count == 270
        assert run_two.updated_count == 270
        assert session.query(Item).count() == 270
        first_item = session.query(Item).first()
        assert first_item is not None
        assert first_item.temperature_min_c <= first_item.temperature_max_c
        assert first_item.display_zone is not None
        assert first_item.operating_name
        assert first_item.status_entry is not None
        assert first_item.status_entry.stock_count >= 0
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


def test_admin_item_filters_include_mood_tpo_and_color(tmp_path, monkeypatch):
    _, session = bootstrap_catalog_db(tmp_path, monkeypatch)
    try:
        import_catalog(session)
        filtered = load_admin_items(
            session,
            role="top",
            gender=["female"],
            mood=["casual"],
            tpo=["daily"],
            color_tone=["neutral"],
            limit=12,
        )
        assert filtered
        assert len(filtered) <= 12
        for item in filtered:
            assert item.category.value == "top"
            assert item.gender.value == "female"
            assert item.color_tone == "neutral"
    finally:
        session.close()
        reset_settings_cache()
        reset_engine_cache()
