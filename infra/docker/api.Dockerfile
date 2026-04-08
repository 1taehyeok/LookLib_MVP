FROM python:3.11-slim

WORKDIR /workspace

RUN apt-get update && apt-get install -y curl build-essential && rm -rf /var/lib/apt/lists/*

CMD ["bash", "-lc", "pip install -r requirements.txt -r apps/api/requirements.txt && PYTHONPATH=/workspace:/workspace/packages/db alembic -c packages/db/alembic.ini upgrade head && PYTHONPATH=/workspace:/workspace/packages/db python -m packages.db.looklib_db.cli import-csv && PYTHONPATH=/workspace:/workspace/packages/db python -m packages.db.looklib_db.cli download-images && PYTHONPATH=/workspace:/workspace/packages/db python -m packages.db.looklib_db.cli seed-demo && PYTHONPATH=/workspace:/workspace/packages/db python -m packages.db.looklib_db.cli import-pos && PYTHONPATH=/workspace:/workspace/packages/db uvicorn apps.api.app.main:app --host 0.0.0.0 --port 8000"]
