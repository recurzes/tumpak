FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

# Tesseract is the OCR fallback for scanned pages (docs/spike-ocr.md).
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

# Outside /app, so a bind-mounted backend/ never mixes with the host's .venv.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# Production runs the code baked in; the dev worker mounts backend/ over it instead.
COPY . .
