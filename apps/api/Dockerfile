FROM python:3.11-slim

WORKDIR /workspace

COPY packages/db /workspace/packages/db
COPY apps/api /workspace/apps/api
COPY input /workspace/input
COPY storage /workspace/storage
COPY tests/fixtures /workspace/tests/fixtures

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e /workspace/packages/db -e /workspace/apps/api

ENV LOOKLIB_PROJECT_ROOT=/workspace
ENV LOOKLIB_STORAGE_DIR=/workspace/storage

CMD ["python", "-m", "uvicorn", "looklib_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
