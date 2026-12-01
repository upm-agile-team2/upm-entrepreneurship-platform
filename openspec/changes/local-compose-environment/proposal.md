# Proposal

Refs T81 Deploy Sprint 3 (#134). Follows the `containerize-helm-deployment` change, which added the `Containerfile`, the Helm chart and the `DATABASE_URL` setting.

## Why

Developers run the platform with a local virtual environment and SQLite, while the deployment runs on PostgreSQL inside a container. Differences between the two (database behaviour, Python version, missing system libraries) only show up once something is deployed. A `compose.yaml` lets any team member start the same stack as the deployment, PostgreSQL included, with one command. Code changes still reload instantly, so it can replace the bare virtual environment for day-to-day work.

## What Changes

- Add a `compose.yaml` at the repository root that works with `podman compose` (podman-compose) and `docker compose`, with two services:
  - `db`: PostgreSQL 16, the same major version as the Helm chart, with a named volume and a health check;
  - `web`: built from the existing `Containerfile`, with the source code mounted into the container and Django's development server (`runserver`, `DEBUG` on) so code changes reload without a rebuild. It waits for a healthy database and applies migrations on start.
- Development defaults so the stack starts without any configuration: a non-secret development key, `localhost` allowed hosts, a fixed local database URL. Optional overrides (web port, database port) through a `.env` file, which is already git-ignored.
- Uploaded media and the PostgreSQL data persist across `compose down` / `up`, and are removed with `compose down -v`.
- Document in the README how to start and stop the stack, run management commands (`createsuperuser`, `seed_demo_ideas`, `makemigrations`) and run the tests against PostgreSQL inside it.

Out of scope:
- Any change to the CI/CD pipeline (`.github/workflows/`). CI keeps running on SQLite.
- A production-like compose profile (Gunicorn, `DEBUG` off). The Helm chart covers production-like runs.
- Changes to the `Containerfile`, the Helm chart or application code.
- Replacing the virtual-environment workflow in the README: it stays as the default way to get started.
- Extra services (mail catcher, pgAdmin, Redis).

## Capabilities

### New Capabilities
- `local-development`: how a developer runs the platform locally in containers: one-command start, live code reload, PostgreSQL parity with the deployment, persistent local data, and running management commands and tests in the stack.

### Modified Capabilities
<!-- None: no user-facing behaviour changes. -->

## Impact

- New file: `compose.yaml`.
- `README.md`: new "Local development with Compose" section.
- No changes to Python code, dependencies, the `Containerfile`, the Helm chart or GitHub Actions.
- Requires Podman with `podman-compose` (or Docker with Compose v2) on the developer's machine.
