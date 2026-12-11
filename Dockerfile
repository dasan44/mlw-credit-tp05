FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
COPY --from=ghcr.io/astral-sh/uv:0.13.13@sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
# Réutiliser la couche des dépendances quand seuls les poids changent.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY api.py service.py modele-credit.json release.txt ./
USER 10001:10001
# Render fournit PORT au démarrage. En local, le conteneur écoute sur 10000.
CMD ["sh", "-c", "exec .venv/bin/uvicorn service:app --host 0.0.0.0 --port ${PORT:-10000}"]
