# Design

## Context

See proposal.md - Why. Relevant current state (after `containerize-helm-deployment`):

- `Containerfile` builds a runtime image with all Python dependencies in `/opt/venv`, source in `/app`, `DEBUG=False`, Gunicorn as the command and a non-root user (UID 10001).
- `config/settings.py` reads `DATABASE_URL` (SQLite when unset), `DJANGO_DEBUG`, `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS`. With `DEBUG` on, static files use plain storage (no `collectstatic` needed) and `config/urls.py` serves media.
- The Helm chart runs `postgres:16-alpine`.
- `.env` and `.env.*` are already git-ignored; `media/` and `db.sqlite3` too.
- Team members use macOS (Podman machine) and Linux (rootless Podman); the machine used for testing has podman-compose 1.6.0.

## Goals / Non-Goals

**Goals:**
- `podman compose up` works on a clean clone with zero configuration.
- Edit, save, reload: no rebuild for code or template changes.
- Same file works with `docker compose`.

**Non-Goals:**
- Production-like behaviour (covered by the Helm chart).
- Hot reload of dependency changes: editing `requirements.txt` still needs `podman compose build`.

## Decisions

### Reuse the `Containerfile` image, override how it runs
- `web.build` points at the `Containerfile`, tagged `localhost/upm-platform:compose`, so dependencies come from the same place as the deployment and no second Dockerfile has to be maintained.
- Override `command` with `sh -c "python manage.py migrate --no-input && exec python manage.py runserver 0.0.0.0:8000"`: migrations are applied on each start, then the autoreloading development server runs.
- Environment overrides: `DJANGO_DEBUG=True`, `DJANGO_SERVE_MEDIA=False` (media served by the `DEBUG` route), `DJANGO_SECRET_KEY=compose-local-development-only`, `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0`, `DATABASE_URL=postgres://upm:upm@db:5432/upm`, `PYTHONDONTWRITEBYTECODE=1`.
- Alternative considered: a separate dev stage in the `Containerfile`. Rejected: the runtime image already has everything runserver needs, and a new stage would change the image the chart relies on.

### Bind-mount the source code
- `.:/app` (with `:z` for SELinux hosts such as Fedora) replaces the image's `/app`, so runserver sees the working tree and its autoreloader picks up changes. Static files are served from `static/` by `runserver` with `DEBUG` on, so the image's `staticfiles/` being hidden does not matter.
- Uploaded media goes to `./media/` in the working tree, which is git-ignored and already where the venv workflow stores it, and the files are easy to inspect. It needs its own bind mount (`./media:/app/media:z`): the `Containerfile` declares `VOLUME ["/app/media"]`, so without it Compose puts an anonymous volume over the path, uploads never reach the working tree and are lost on `compose down` (found while verifying persistence).
- `user: "0:0"` for `web`. With rootless Podman, container root maps to the developer's own user, so files written into the working tree (`media/`, new migrations from `makemigrations`) belong to the developer. With UID 10001 they would be unwritable on Linux or owned by a foreign UID. On the macOS Podman machine the mount is writable either way. Acceptable for a development-only container; the image default stays non-root for the deployment.
- Alternative considered: `userns_mode: keep-id`. Rejected: Podman-only, so the file would break with `docker compose`.

### PostgreSQL service
- `postgres:16-alpine` (same as the chart) with `POSTGRES_USER/PASSWORD/DB=upm`, a named volume `pgdata`, and a `pg_isready` health check.
- `web.depends_on.db.condition: service_healthy`, so migrations do not run before the database accepts connections (supported by podman-compose ≥ 1.1 and Docker Compose v2).
- Published on host port `${DB_PORT:-5433}` (5433 by default to avoid clashing with a PostgreSQL installed on the host), so developers can connect a database client.
- The `upm` role is a superuser in the official image, so `manage.py test` can create and drop the `test_upm` database.

### Ports and overrides
- `web` publishes `${WEB_PORT:-8000}:8000`. Compose reads `.env` automatically for these substitutions; no `env_file` is needed, so a missing `.env` is not an error.

### Tests
- No Django code changes, so no new Django tests. The project's rule of one Django test per acceptance criterion does not apply to this tooling-only change. Each scenario is verified by running the stack (see tasks), and the existing suite is run both on SQLite (CI path) and inside the stack on PostgreSQL.

## Risks / Trade-offs

- [Tests that pass on SQLite may fail on PostgreSQL (ordering, case sensitivity)] → Running the suite in the stack is part of the tasks. Failures are reported to the team rather than fixed in this change, since fixing them changes application code.
- [Bind mounts on macOS are slower than native] → Acceptable for this code base. The autoreloader polls only Python files.
- [Running as root inside the dev container] → Development only, never used by the chart; documented in `compose.yaml`.
- [`runserver` is not for production] → The file name and README section say "local development"; the Helm chart stays the deployment path.

## Migration Plan

Additive. Developers keep the venv workflow and can switch at any time. Their existing `db.sqlite3` is not migrated; `seed_demo_ideas` provides sample data. Remove with `podman compose down -v`.
