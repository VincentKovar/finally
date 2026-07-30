# FinAlly — multi-stage build (PLAN.md §11)
#
# Stage 1 builds the Next.js static export. Stage 2 installs the FastAPI
# backend with uv and serves both the API and the built frontend from a
# single container on port 8000.

# ---- Stage 1: build the frontend static export -----------------------
FROM node:20-slim AS frontend-build

WORKDIR /build/frontend

COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install

COPY frontend/ ./
RUN npm run build
# Next.js `output: 'export'` writes the static site to frontend/out/

# ---- Stage 2: backend runtime ------------------------------------------
FROM python:3.12-slim AS backend

# Install uv (fast Python package manager used by backend/pyproject.toml).
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

# Install dependencies first for better layer caching.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Copy the backend application code.
COPY backend/app ./app
COPY backend/README.md ./README.md
RUN uv sync --frozen --no-dev

# Copy the built frontend static export into ./static, served by FastAPI
# (see the StaticFiles mount added in backend/app/main.py).
COPY --from=frontend-build /build/frontend/out ./static

# Runtime volume mount point for the SQLite database (PLAN.md §7, §11).
RUN mkdir -p /app/db

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
