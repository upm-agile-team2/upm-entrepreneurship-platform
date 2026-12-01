# Production image for the UPM Student Entrepreneurship Platform.
# Build: podman build -t localhost/upm-platform:dev -f Containerfile .

# --- Builder: install dependencies into a virtual environment ---------------
FROM docker.io/library/python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt

# --- Runtime -----------------------------------------------------------------
FROM docker.io/library/python:3.12-slim

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=False \
    DJANGO_SERVE_MEDIA=True \
    WEB_CONCURRENCY=3

RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home --home-dir /home/app --shell /usr/sbin/nologin app

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app
COPY --chown=app:app . /app

# Bake hashed, compressed static files into the image (served by WhiteNoise).
# The secret key is a throwaway used only for this build step.
RUN DJANGO_SECRET_KEY=collectstatic-only python manage.py collectstatic --no-input \
    && mkdir -p /app/media \
    && chown -R app:app /app/staticfiles /app/media

USER 10001:10001

# Gunicorn reads its worker count from WEB_CONCURRENCY and extra flags from GUNICORN_CMD_ARGS.
# Threaded workers keep idle browser keep-alive connections from blocking every worker
# when no buffering proxy sits in front (e.g. kubectl port-forward).
EXPOSE 8000
VOLUME ["/app/media"]

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--worker-class", "gthread", "--threads", "4", "--access-logfile", "-"]
