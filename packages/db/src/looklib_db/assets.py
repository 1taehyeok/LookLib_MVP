from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

from .config import get_settings


def ensure_catalog_dir() -> Path:
    settings = get_settings()
    settings.catalog_image_dir.mkdir(parents=True, exist_ok=True)
    return settings.catalog_image_dir


def filename_for_url(source_item_id: str, url: str) -> str:
    suffix = Path(urlparse(url).path).suffix or ".jpg"
    if len(suffix) > 5:
        suffix = ".jpg"
    return f"{source_item_id}{suffix}"


def download_catalog_asset(source_item_id: str, url: str) -> tuple[str, bool, datetime]:
    settings = get_settings()
    target_dir = ensure_catalog_dir()
    filename = filename_for_url(source_item_id, url)
    destination = target_dir / filename
    ok = False
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        destination.write_bytes(response.content)
        ok = True
    except Exception:
        if settings.placeholder_image_path.exists():
            shutil.copyfile(settings.placeholder_image_path, destination)
        else:
            destination.write_bytes(b"")
    return f"storage/catalog-images/{filename}", ok, datetime.now(timezone.utc)
