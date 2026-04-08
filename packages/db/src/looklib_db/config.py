from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str
    project_root: Path
    input_dir: Path
    output_dir: Path
    storage_dir: Path
    catalog_image_dir: Path
    placeholder_image_path: Path
    default_store_name: str
    admin_username: str
    admin_password: str
    static_admin_token: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    project_root = Path(os.getenv("LOOKLIB_PROJECT_ROOT", Path.cwd())).resolve()
    input_dir = Path(os.getenv("LOOKLIB_INPUT_DIR", project_root / "input")).resolve()
    output_dir = Path(os.getenv("LOOKLIB_OUTPUT_DIR", project_root / "output")).resolve()
    storage_dir = Path(os.getenv("LOOKLIB_STORAGE_DIR", project_root / "storage")).resolve()
    catalog_image_dir = Path(
        os.getenv("LOOKLIB_CATALOG_IMAGE_DIR", storage_dir / "catalog-images")
    ).resolve()
    placeholder_image_path = Path(
        os.getenv(
            "LOOKLIB_PLACEHOLDER_IMAGE",
            project_root / "tests" / "fixtures" / "images" / "catalog-placeholder.png",
        )
    ).resolve()

    return Settings(
        database_url=os.getenv(
            "LOOKLIB_DATABASE_URL",
            "postgresql+psycopg://looklib:looklib@localhost:5432/looklib",
        ),
        project_root=project_root,
        input_dir=input_dir,
        output_dir=output_dir,
        storage_dir=storage_dir,
        catalog_image_dir=catalog_image_dir,
        placeholder_image_path=placeholder_image_path,
        default_store_name=os.getenv("LOOKLIB_DEFAULT_STORE_NAME", "LookLib Demo Store"),
        admin_username=os.getenv("LOOKLIB_ADMIN_USERNAME", "admin"),
        admin_password=os.getenv("LOOKLIB_ADMIN_PASSWORD", "looklib123"),
        static_admin_token=os.getenv("LOOKLIB_STATIC_ADMIN_TOKEN", "looklib-admin-token"),
    )


def reset_settings_cache() -> None:
    get_settings.cache_clear()
