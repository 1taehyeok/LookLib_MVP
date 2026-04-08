from __future__ import annotations

import argparse
from pathlib import Path

from .database import get_session_factory
from .repository import import_catalog, import_pos_fixture, redownload_catalog_images, reset_db, seed_demo_data


def main() -> None:
    parser = argparse.ArgumentParser(description="LookLib DB utilities")
    subparsers = parser.add_subparsers(dest="command", required=True)

    import_parser = subparsers.add_parser("import-csv")
    import_parser.add_argument("--csv", type=Path, default=None)
    import_parser.add_argument("--download-images", action="store_true")
    import_legacy = subparsers.add_parser("import-catalog")
    import_legacy.add_argument("--csv", type=Path, default=None)
    import_legacy.add_argument("--download-images", action="store_true")

    subparsers.add_parser("download-images")
    subparsers.add_parser("seed-demo")
    subparsers.add_parser("reset-db")

    pos_parser = subparsers.add_parser("import-pos")
    pos_parser.add_argument("--fixture", type=Path, default=None)
    pos_fixture_parser = subparsers.add_parser("import-pos-fixture")
    pos_fixture_parser.add_argument("--fixture", type=Path, default=None)

    args = parser.parse_args()
    session = get_session_factory()()
    try:
        if args.command in {"import-csv", "import-catalog"}:
            run = import_catalog(session, csv_path=args.csv, download_images=args.download_images)
            print({"inserted": run.inserted_count, "updated": run.updated_count, "downloaded": run.downloaded_asset_count})
        elif args.command == "download-images":
            print({"downloaded": redownload_catalog_images(session)})
        elif args.command == "seed-demo":
            print(seed_demo_data(session))
        elif args.command == "reset-db":
            reset_db(session)
            print({"reset": True})
        elif args.command in {"import-pos", "import-pos-fixture"}:
            print({"count": import_pos_fixture(session, args.fixture)})
    finally:
        session.close()


if __name__ == "__main__":
    main()
