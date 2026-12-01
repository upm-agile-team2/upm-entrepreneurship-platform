# Design

## Context

See proposal.md - Why. Relevant current state:

- `config/settings.py` already reads `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` and `DJANGO_ALLOW_ANONYMOUS_ACCESS`, but the database is hard-coded to SQLite and there is no static-file serving outside `runserver`.
- `requirements.txt` has only Django, asgiref, Pillow and sqlparse; no WSGI server or PostgreSQL driver.
- Uploaded avatars (`accounts.User.avatar`, US033) go to `MEDIA_ROOT`, and `config/urls.py` serves them only when `DEBUG` is on.
- `accounts.middleware.AnonymousAccessMiddleware` redirects every non-public path to sign-in when anonymous access is off; a probe URL would be redirected.
- The app is plain WSGI (chat is request/response, no websockets).
- GitHub Actions (`.github/workflows/tests.yml`) runs tests on SQLite and must not change.
- The untracked `deploy-mvp` change (Render) is left as is; this design reuses its settings ideas but targets Kubernetes.

## Goals / Non-Goals

**Goals:**
- One image built with Podman that runs identically on any cluster.
- One chart that works on a local cluster (kind, minikube, k3d or Podman Desktop's Kubernetes) with only a secret key supplied, and on a generic cluster by overriding values.
- Zero new required variables for local development and CI.

**Non-Goals:**
- High availability or more than one web replica.
- Managing TLS; HTTPS, when present, is terminated by the cluster's ingress controller.

## Decisions

### Image: `Containerfile` with a two-stage build on `python:3.12-slim`
- Builder stage installs `requirements.txt` into a virtual environment (`/opt/venv`); runtime stage copies the venv and the source, so build tools stay out of the final image.
- `collectstatic --no-input` runs at build time with a throwaway secret key, so static files are baked into the image and served by WhiteNoise.
- Runs as a non-root user (UID 10001) with `WORKDIR /app`; `/app/media` is the mount point for uploads.
- Default command: `gunicorn config.wsgi:application --bind 0.0.0.0:8000 --worker-class gthread --threads 4 --access-logfile -`, with the worker count in `WEB_CONCURRENCY` (Gunicorn's command-line flags override `GUNICORN_CMD_ARGS`, so the count stays out of the command to keep it tunable from the chart). Threaded workers are needed because plain `sync` workers block on idle browser keep-alive connections when no buffering proxy is in front (found during the local-cluster test: requests hung until the worker timeout).
- The user has a home directory (`/home/app`): Gunicorn 27 creates its control socket there.
- `.containerignore` excludes `.git`, `.venv`, `db.sqlite3`, `media/`, `staticfiles/`, `.env*`, `openspec/`, `__pycache__`.
- Alternative considered: `Dockerfile` naming. Rejected because the team uses Podman, which picks up `Containerfile` by default; Docker still works with `-f Containerfile`.

### Settings
- `DATABASES["default"] = dj_database_url.config(default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=60)`: SQLite remains the default, PostgreSQL when `DATABASE_URL` is set.
- `CSRF_TRUSTED_ORIGINS` from `DJANGO_CSRF_TRUSTED_ORIGINS` (comma separated, empty by default).
- `DJANGO_SECURE_COOKIES=True` enables `SECURE_PROXY_SSL_HEADER`, `SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE`. A separate flag instead of tying it to `DEBUG=False`, because the local cluster is reached over plain HTTP (port-forward) where secure cookies would break sign-in.
- WhiteNoise middleware right after `SecurityMiddleware`; `STORAGES["staticfiles"]` uses `CompressedManifestStaticFilesStorage` only when `DEBUG` is off, so tests and development do not need `collectstatic`.
- `DJANGO_SERVE_MEDIA=True` adds a `django.views.static.serve` route for `MEDIA_URL` regardless of `DEBUG`. WhiteNoise cannot serve files uploaded after startup. Acceptable for a single-replica demo; a sidecar or object storage is the upgrade path.

### Health check
- `GET /healthz/` returns `200 ok` (plain text) without touching templates; it is added to the middleware's public paths. Readiness additionally checks the database connection (`connection.ensure_connection()`), returning 503 on failure, so a pod without a database is taken out of the Service.

### Helm chart at `deploy/helm/upm-platform/`
- `Chart.yaml` (apiVersion v2, `appVersion` = image tag), `values.yaml`, `templates/_helpers.tpl`, `NOTES.txt`.
- `deployment.yaml`: web container on port 8000, `envFrom` the ConfigMap and Secret, media PVC mounted at `/app/media`, liveness and readiness on `/healthz/`, `securityContext` (runAsNonRoot, fsGroup 10001 so the PVC is writable), resource requests/limits from values. `replicaCount: 1` and `strategy: Recreate` because the media PVC is `ReadWriteOnce`.
- Migrations: an `initContainer` in the web Deployment running `python manage.py migrate --no-input`, preceded by a wait-for-database loop. Alternative considered: a Helm `pre-install,pre-upgrade` hook Job. Rejected because on first install the hook would run before the bundled PostgreSQL StatefulSet exists; with one replica the init container is simple and always ordered correctly.
- `service.yaml` (ClusterIP, port 80 → 8000); `ingress.yaml` rendered only when `ingress.enabled` (host, className, optional TLS secret name).
- `configmap.yaml`: `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_SECURE_COOKIES`, `DJANGO_SERVE_MEDIA=True`, `DJANGO_ALLOW_ANONYMOUS_ACCESS`. `ALLOWED_HOSTS` defaults to `localhost,127.0.0.1,<release>-upm-platform` plus the ingress host when enabled.
- `secret.yaml`: `DJANGO_SECRET_KEY` (required: `{{ required }}` fails the install if empty), `DATABASE_URL` built from the PostgreSQL values or taken from `externalDatabase.url`; `existingSecret` lets a cluster supply its own Secret instead.
- `pvc-media.yaml`: size and storageClass from values (defaults: 1Gi, cluster default class).
- PostgreSQL (`postgresql.enabled: true` by default): `postgresql-statefulset.yaml` with the official `postgres:16-alpine` image, `volumeClaimTemplates` (1Gi), a `pg_isready` readiness probe, and a headless Service. Credentials from the chart Secret. Alternative considered: the Bitnami subchart. Rejected to avoid a dependency download and the recent changes to Bitnami's image distribution; a minimal StatefulSet is enough for one instance.
- Image values: `image.repository` (default `localhost/upm-platform`), `image.tag`, `image.pullPolicy: IfNotPresent`, so an image loaded into the local cluster is used without a registry.

### Local workflow (documented in README)
1. `podman build -t localhost/upm-platform:<tag> -f Containerfile .`
2. Load into the cluster: `kind load image-archive` (via `podman save`), `minikube image load`, or nothing for Podman Desktop's cluster sharing the Podman store.
3. `helm install upm deploy/helm/upm-platform --set secretKey=$(python -c 'import secrets;print(secrets.token_urlsafe(50))')`
4. `kubectl port-forward svc/upm-upm-platform 8000:80` and open `http://localhost:8000`.
5. Optional demo data: `kubectl exec deploy/upm-upm-platform -- python manage.py seed_demo` and `createsuperuser`.

### Tests
- Django tests (run in CI unchanged) cover the settings and URL behaviour: `/healthz/` with anonymous access disabled, readiness failure when the DB is unavailable (mocked), media served when `DJANGO_SERVE_MEDIA` is on with `DEBUG` off, 404 without debug details, and SQLite default when `DATABASE_URL` is absent.
- Container and chart behaviour is verified manually with `podman build`, `helm lint`, `helm template` and an install on a local cluster, because CI must not be extended.

## Risks / Trade-offs

- [Media served by Django is slow and single-replica only] → Acceptable for the Sprint Review; documented upgrade path to object storage or a sidecar.
- [Deleting the release with `helm uninstall` keeps the StatefulSet PVC but deletes the media PVC] → Annotate the media PVC with `helm.sh/resource-policy: keep` and document cleanup.
- [Secure cookies off by default on HTTP] → Values comment and README state that `secureCookies: true` is required whenever the site is served over HTTPS.
- [Image not checked in CI, so it can rot] → Accepted by scope; the README lists the manual check (`podman build`, `helm lint`) to run before each Sprint Review.
- [Gunicorn workers vs. small local clusters] → Workers configurable through `GUNICORN_CMD_ARGS` in values; default resources kept small (256Mi).

## Migration Plan

New deployment target, nothing to migrate. Rollback: `helm rollback upm <revision>`; migrations are forward-only, so a rollback past a migration needs a database restore, which is out of scope for the demo. Data entered during the demo is not migrated from developer SQLite databases; `seed_demo` provides demo content.

## Open Questions

- Which local cluster the team standardises on for the Sprint Review (kind, minikube or Podman Desktop) only changes the image-load command in the README.
