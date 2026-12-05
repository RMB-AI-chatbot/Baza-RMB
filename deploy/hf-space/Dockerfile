# baza-RMB free pilot: everything in one container for a Hugging Face Docker Space.
#   nginx :7860 (public)  ->  AI service 127.0.0.1:8000   (chat API, widget)
#                         ->  staff portal (PHP-FPM)       (dashboard)
#   case service (PHP-FPM) on 127.0.0.1:8081, reached only from inside the container
# The database is external (Supabase Postgres + pgvector): set DATABASE_URL as a Space secret.
# Built by scripts/pilot/build-space.sh, which copies the project files next to this Dockerfile.
FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends nginx php8.2-fpm php8.2-pgsql php8.2-curl supervisor ca-certificates \
 && rm -rf /var/lib/apt/lists/* /etc/nginx/sites-enabled/default

# --- AI service ---------------------------------------------------------------------------------
WORKDIR /app/ai-service
COPY ai-service/requirements.lock ./
RUN pip install -r requirements.lock
COPY ai-service/pyproject.toml ./
COPY ai-service/app ./app
RUN pip install --no-deps .

# The embedding model is built into the image, so a restart does not download 2.2 GB again.
#   Local test builds on a slow network: --build-arg BAKE_MODEL=0 and mount a model cache at /models.
ARG BAKE_MODEL=1
ENV EMBEDDING_MODEL=intfloat/multilingual-e5-large MODEL_CACHE_DIR=/models
RUN if [ "$BAKE_MODEL" = "1" ]; then \
        python -c "from fastembed import TextEmbedding; TextEmbedding('intfloat/multilingual-e5-large', cache_dir='/models')"; \
    else mkdir -p /models; fi

# --- PHP services, widget, database changes, container config -------------------------------------
COPY admin-portal /app/admin-portal
COPY case-service /app/case-service
COPY web/widget /app/web/widget
COPY db/init /app/db/init
COPY data/sources.yaml /app/data/sources.yaml
COPY deploy /app/deploy

# Hugging Face runs the container as user 1000; everything that is written goes to /tmp or /data.
RUN useradd --create-home --uid 1000 user \
 && mkdir -p /data /tmp/php-sessions \
 && cp -r /app/data/. /data/ \
 && chown -R 1000:1000 /data /models /tmp/php-sessions \
 && chmod +x /app/deploy/entrypoint.sh /app/deploy/scheduler.sh
USER 1000

# Settings that are not secret (secrets: DATABASE_URL, GROQ_API_KEY, APP_SECRET, PORTAL_ADMIN_EMAIL,
# PORTAL_ADMIN_PASSWORD; see docs/PILOT_HUGGINGFACE.md)
ENV ENVIRONMENT=production \
    LLM_PROVIDER=groq \
    ANSWER_MODEL=openai/gpt-oss-120b \
    ANSWER_FALLBACK_MODEL=qwen/qwen3.8-27b \
    ROUTER_MODEL=openai/gpt-oss-20b \
    OCR_MODEL=qwen/qwen3.8-27b \
    ANSWER_EFFORT=low \
    DATA_DIR=/data \
    CASE_SERVICE_URL=http://127.0.0.1:8081 \
    AI_ADMIN_URL=http://127.0.0.1:8000/api/v1/admin \
    TRUST_PROXY=true \
    SERVE_TEST_PAGE=false \
    CORS_ORIGINS=https://www.rmb.gov.rw,https://rmb.gov.rw,https://rmbnew.prod.risa.rw \
    PORTAL_REQUIRE_2FA=true \
    PORTAL_SESSION_MINUTES=30 \
    PORTAL_ADMIN_NAME="RMB Administrator" \
    CHAT_RETENTION_DAYS=365 \
    DB_POOL_MAX=4 \
    DB_SSLMODE=require

EXPOSE 7860
WORKDIR /app
CMD ["/app/deploy/entrypoint.sh"]
