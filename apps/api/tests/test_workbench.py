from __future__ import annotations

from pathlib import Path

from PIL import Image
import pytest

from looklib_api.workbench import create_compose_preview, create_generated_results, resolve_local_asset_path
from looklib_db.config import reset_settings_cache
from looklib_db.database import create_all, get_session_factory, reset_engine_cache
from looklib_db.models import Item
from looklib_db.repository import import_catalog, seed_demo_data


@pytest.fixture()
def workbench_session(tmp_path, monkeypatch):
    repo_root = Path(__file__).resolve().parents[3]
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("LOOKLIB_PROJECT_ROOT", str(repo_root))
    monkeypatch.setenv("LOOKLIB_DATABASE_URL", f"sqlite+pysqlite:///{tmp_path / 'workbench.db'}")
    monkeypatch.setenv("LOOKLIB_STORAGE_DIR", str(storage_dir))
    monkeypatch.setenv("LOOKLIB_PLACEHOLDER_IMAGE", str(repo_root / "tests" / "fixtures" / "images" / "catalog-placeholder.png"))

    reset_settings_cache()
    reset_engine_cache()
    create_all()

    session = get_session_factory()()
    import_catalog(session)
    seed_demo_data(session)

    try:
        yield session
    finally:
        session.close()
        reset_settings_cache()
        reset_engine_cache()


def _pick_items(session):
    items = session.query(Item).all()
    top = next(item for item in items if item.category.value == "top")
    bottom = next(item for item in items if item.category.value == "bottom")
    outer = next(item for item in items if item.category.value == "outer")
    return top, bottom, outer


def test_compose_preview_creates_deterministic_composite_without_outer(workbench_session):
    top, bottom, _ = _pick_items(workbench_session)

    first = create_compose_preview(
        top=top,
        bottom=bottom,
        outer=None,
        model_settings={"gender": "female", "pose": "walking", "background": "studio", "styleTone": "basic"},
    )
    second = create_compose_preview(
        top=top,
        bottom=bottom,
        outer=None,
        model_settings={"gender": "female", "pose": "walking", "background": "studio", "styleTone": "basic"},
    )

    preview_path = resolve_local_asset_path(first["compositeImagePath"])
    assert preview_path is not None and preview_path.exists()
    assert first["compositeImagePath"] == second["compositeImagePath"]
    assert first["poseLabel"]

    with Image.open(preview_path) as image:
        assert image.size[0] > 0
        assert image.size[1] > 0


def test_generated_results_use_placeholder_fallback_and_create_variants(workbench_session):
    top, bottom, outer = _pick_items(workbench_session)
    top.local_image_path = "storage/catalog-images/does-not-exist.png"

    payload = create_generated_results(
        top=top,
        bottom=bottom,
        outer=outer,
        model_settings={"gender": "female", "pose": "front", "background": "studio", "styleTone": "basic"},
        prompt_text="",
        summary_tags=["Casual", "Work"],
        variant_count=4,
    )
    repeated = create_generated_results(
        top=top,
        bottom=bottom,
        outer=outer,
        model_settings={"gender": "female", "pose": "front", "background": "studio", "styleTone": "basic"},
        prompt_text="",
        summary_tags=["Casual", "Work"],
        variant_count=4,
    )

    composite_path = resolve_local_asset_path(payload["compositeImagePath"])
    assert composite_path is not None and composite_path.exists()
    assert len(payload["results"]) == 4
    assert [entry["id"] for entry in payload["results"]] == ["result-1", "result-2", "result-3", "result-4"]
    assert [entry["imagePath"] for entry in payload["results"]] == [entry["imagePath"] for entry in repeated["results"]]

    for result in payload["results"]:
        image_path = resolve_local_asset_path(result["imagePath"])
        assert image_path is not None and image_path.exists()
        with Image.open(image_path) as image:
            assert image.size[0] > 0
            assert image.size[1] > 0
