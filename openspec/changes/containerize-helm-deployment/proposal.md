# Proposal

Refs T81 Deploy Sprint 3 (#134). Supports every Sprint 3 story: US024 (#95), US025 (#96), US026 (#97), US027 (#98), US028 (#99), US029 (#100), US030 (#101), US031 (#102), US032 (#103), US033 (#104) and US034 (#105).

## Why

The Sprint 3 Review needs the integrated system running outside a developer's machine (Definition of Done, item 4). Today the platform only runs with `python manage.py runserver`, SQLite and development settings, and the Render plan from Sprint 1 (`deploy-mvp`) was never implemented. Packaging the application as a container image and a Helm chart gives the team one reproducible, ready-to-deploy artifact that runs on a local Kubernetes cluster now and on any generic cluster later.

## What Changes

- Add a `Containerfile` that builds a production image of the Django application with Podman (Python 3.12, non-root user, Gunicorn, static files collected at build time).
- Add a `.containerignore` so the local database, virtual environment, media and secrets never end up in the image.
- Make the settings production-ready while keeping local development and CI unchanged when no new variable is set:
  - read the database from `DATABASE_URL` (PostgreSQL), falling back to SQLite;
  - read `DJANGO_CSRF_TRUSTED_ORIGINS`; enable secure proxy and cookie settings when `DEBUG` is off and HTTPS is used;
  - serve static files with WhiteNoise;
  - serve uploaded media (profile pictures, US033) from a persistent volume when `DJANGO_SERVE_MEDIA` is set, since the `static()` helper only works with `DEBUG` on.
- Add a lightweight health-check endpoint (`/healthz/`) that is reachable without signing in, for Kubernetes probes.
- Add a Helm chart under `deploy/helm/upm-platform/` with:
  - a Deployment for the web application (Gunicorn), with liveness and readiness probes;
  - a migration step that runs `python manage.py migrate` before the web pods serve traffic;
  - a Service and an optional Ingress;
  - a ConfigMap for non-secret settings and a Secret for `DJANGO_SECRET_KEY` and database credentials;
  - a PersistentVolumeClaim for uploaded media;
  - a minimal PostgreSQL StatefulSet with its own PersistentVolumeClaim, which can be disabled to use an external `DATABASE_URL` instead.
- Document in the README how to build the image with Podman, load it into a local cluster, install the chart, seed demo data and open the site.

Out of scope:
- Any change to the CI/CD pipeline (`.github/workflows/`): no image builds, pushes, chart linting or automatic deploys in GitHub Actions.
- Pushing the image to a public or private registry; the image is built and loaded locally.
- Provisioning a cloud or university cluster, DNS, a custom domain or TLS certificates (cert-manager).
- Horizontal scaling: one web replica because the media volume is `ReadWriteOnce`.
- Object storage (S3) for media, backups of PostgreSQL, monitoring and log aggregation.
- The Render deployment described in the separate `deploy-mvp` change, which stays untouched.

## Capabilities

### New Capabilities
- `deployment`: how the platform is packaged and run outside development — container image, Kubernetes deployment through Helm, persistent data and media, production-safe configuration and health checks.

### Modified Capabilities
<!-- None: user-facing behaviour of accounts, ideas and chat does not change. -->

## Impact

- New files: `Containerfile`, `.containerignore`, `deploy/helm/upm-platform/**` (Chart.yaml, values.yaml, templates).
- `config/settings.py`: database URL, CSRF trusted origins, secure proxy and cookie settings, WhiteNoise, media serving flag.
- `config/urls.py`: media serving outside `DEBUG` when enabled; `/healthz/` route.
- `accounts/middleware.py`: `/healthz/` exempt from the authenticated-access policy.
- `requirements.txt`: `gunicorn`, `whitenoise`, `dj-database-url`, `psycopg[binary]`.
- `README.md`: container and Helm instructions and the new environment variables.
- No change to `.github/workflows/tests.yml`; CI keeps running on SQLite without new variables.
