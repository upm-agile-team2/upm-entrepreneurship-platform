# Tasks

## 1. Compose file (T81, #134)

- [x] 1.1 Add `compose.yaml` with the `db` service (`postgres:16-alpine`, `upm` user/password/database, `pgdata` volume, `pg_isready` health check, `${DB_PORT:-5433}:5432`); verify `podman compose config` parses it with no `.env` present.
- [x] 1.2 Add the `web` service (build from `Containerfile` as `localhost/upm-platform:compose`, `.:/app:z` mount, `user: "0:0"`, development environment, `migrate` then `runserver 0.0.0.0:8000` command, `depends_on` db `service_healthy`, `${WEB_PORT:-8000}:8000`) with comments explaining the dev-only choices; verify `podman compose config` shows the resolved ports and variables.

## 2. Verify the stack

- [x] 2.1 On a clean state, `podman compose up -d` builds and starts both services; verify `curl http://localhost:8000/healthz/` returns `ok`, the discovery page loads with styles, and the web logs show migrations applied after the database became healthy.
- [x] 2.2 Verify database parity: sign up through the browser, then `podman compose exec db psql -U upm -c "select email from accounts_user"` lists the new account; the idea submission form lists the initial categories.
- [x] 2.3 Verify live reload: edit a template and a view while the stack runs, check both changes are served without a rebuild (runserver logs a reload for the view), then revert the edits.
- [x] 2.4 Verify persistence: publish an idea and upload a profile picture, run `podman compose down` and `up -d`, check both are still shown and the picture file is in `./media/avatars/` owned by the developer's user; then `podman compose down -v` and `up -d` and check the account is gone.
- [x] 2.5 Verify `podman compose exec web python manage.py makemigrations --check --dry-run` reports no changes and that a file created from the container in the working tree is owned by the developer's user.
- [x] 2.6 Run `podman compose exec web python manage.py test` against PostgreSQL and record the result. If tests fail only on PostgreSQL, list them in the change notes for the team instead of fixing application code here.
- [x] 2.7 Verify `WEB_PORT=8001` in a temporary `.env` serves the platform on port 8001, then remove the `.env`.

## 3. Documentation

- [x] 3.1 Add a "Local development with Compose" section to the README (requirements, `podman compose up`, open the site, `createsuperuser`, `seed_demo_ideas`, `makemigrations`, tests on PostgreSQL, logs, `down` vs `down -v`, `.env` ports, rebuilding after `requirements.txt` changes, `docker compose` works too); verify by following it from a clean state.

## 4. Final checks

- [x] 4.1 Confirm no changes under `.github/`, `Containerfile`, `deploy/` or application code (`git diff --stat` lists only `compose.yaml` and `README.md`).
- [x] 4.2 Run `python manage.py makemigrations --check --dry-run` and `python manage.py test` in the virtual environment (the CI path); all tests pass.
- [x] 4.3 Run `openspec validate local-compose-environment --strict` and check the Definition of Done in the README.

## Workflow follow-up

- Include the change in the `T81-deploy-sprint-3` pull request (`Closes #134`) for review by another team member.
- Archive after the Sprint 3 Review, together with `containerize-helm-deployment`.
