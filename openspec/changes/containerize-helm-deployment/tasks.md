# Tasks

## 1. Production-ready settings (T81, #134)

- [x] 1.1 Add pinned `gunicorn`, `whitenoise`, `dj-database-url` and `psycopg[binary]` to `requirements.txt`; verify `pip install -r requirements.txt` succeeds in a fresh venv.
- [x] 1.2 Read the database from `DATABASE_URL` with `dj-database-url`, defaulting to SQLite; add a Django test that the default engine is SQLite when `DATABASE_URL` is unset and verify it passes.
- [x] 1.3 Read `DJANGO_CSRF_TRUSTED_ORIGINS` and add the `DJANGO_SECURE_COOKIES` flag (proxy SSL header, secure session and CSRF cookies); add a test that a POST with the trusted origin passes CSRF and verify it passes.
- [x] 1.4 Add WhiteNoise middleware after `SecurityMiddleware` and compressed manifest storage when `DEBUG` is off; verify `DJANGO_DEBUG=False DJANGO_SECRET_KEY=x python manage.py collectstatic --no-input` succeeds and the existing tests still pass.
- [x] 1.5 Serve `MEDIA_URL` when `DJANGO_SERVE_MEDIA` is on, regardless of `DEBUG`; add a test (with `DEBUG=False`, temporary `MEDIA_ROOT`) that an uploaded avatar URL returns 200 and verify it passes.
- [x] 1.6 Add a test that an unknown URL returns 404 without debug information when `DEBUG` is off and verify it passes.
- [x] 1.7 Document `DATABASE_URL`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_SECURE_COOKIES` and `DJANGO_SERVE_MEDIA` in the README environment-variable table and verify `python manage.py runserver` still works with no variable set.

## 2. Health check

- [x] 2.1 Add `GET /healthz/` (200 `ok`) and a readiness mode that returns 503 when the database is unreachable; exempt it in `AnonymousAccessMiddleware`.
- [x] 2.2 Add tests: `/healthz/` returns 200 for an anonymous client with `ALLOW_ANONYMOUS_ACCESS=False`, and readiness returns 503 when the database connection fails (mocked); verify they pass.

## 3. Container image

- [x] 3.1 Add `.containerignore` excluding `.git`, `.venv`, `venv`, `db.sqlite3`, `media/`, `staticfiles/`, `.env*`, `openspec/` and `__pycache__`.
- [x] 3.2 Add the two-stage `Containerfile` (python:3.12-slim, venv in `/opt/venv`, `collectstatic` at build, non-root UID 10001, `/app/media`, Gunicorn on 8000); verify `podman build -t localhost/upm-platform:dev -f Containerfile .` succeeds.
- [x] 3.3 Verify the image excludes local data: `podman run --rm localhost/upm-platform:dev ls -a /app` shows no `db.sqlite3`, `media` contents, `.env` or `.venv`, and `podman run --rm localhost/upm-platform:dev id -u` prints 10001.
- [x] 3.4 Smoke-test the image with SQLite: run it with `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS=localhost`, run `migrate` inside it, and verify `curl localhost:8000/healthz/` returns `ok` and the discovery page loads with styles.
- [x] 3.5 Document the Podman build and run commands in the README and verify they run as written.

## 4. Helm chart

- [x] 4.1 Scaffold `deploy/helm/upm-platform/` with `Chart.yaml`, `values.yaml`, `_helpers.tpl` and `NOTES.txt`; verify `helm lint deploy/helm/upm-platform --set secretKey=x` passes.
- [x] 4.2 Add ConfigMap and Secret templates (`secretKey` required, `existingSecret` support, `DATABASE_URL` from bundled PostgreSQL or `externalDatabase.url`); verify `helm template` fails without `secretKey` and renders both objects with it.
- [x] 4.3 Add the PostgreSQL StatefulSet, headless Service and `volumeClaimTemplates` behind `postgresql.enabled`; verify `helm template --set postgresql.enabled=false --set externalDatabase.url=...` renders no PostgreSQL objects.
- [x] 4.4 Add the media PVC (`helm.sh/resource-policy: keep`) and the web Deployment (1 replica, `Recreate`, wait-for-db and `migrate` init container, media mount, probes on `/healthz/`, security context, resources); verify with `helm template`.
- [x] 4.5 Add the ClusterIP Service and the optional Ingress (rendered only when `ingress.enabled`, adding its host to `ALLOWED_HOSTS` and CSRF origins); verify with `helm template --set ingress.enabled=true --set ingress.host=upm.local`.

## 5. Local cluster deployment and documentation

- [x] 5.1 Load the image into a local cluster and `helm install upm deploy/helm/upm-platform --set secretKey=...`; verify web and PostgreSQL pods reach Ready and `kubectl port-forward` serves the discovery page with styles.
- [x] 5.2 Verify on the deployment: the idea submission form lists the initial categories, and an unknown URL returns 404 without debug information.
- [x] 5.3 Verify persistence: publish an idea and upload a profile picture, delete the web and PostgreSQL pods, and check both are still there after they are recreated.
- [x] 5.4 Verify `helm upgrade` with a new image tag runs migrations in the init container before the new pod becomes Ready.
- [x] 5.5 Walk through every Sprint 3 story on the deployment: investor profile create/view/filter (US024–US026), collaborator request send/manage (US027–US028), chat (US029), project stage (US030), investor notifications (US031–US032), profile picture (US033) and social links (US034).
- [x] 5.6 Write the README "Deploying with Podman and Helm" section (build, load into kind/minikube/Podman Desktop, install, port-forward, `seed_demo`, `createsuperuser`, upgrade, uninstall and PVC cleanup, HTTPS note for `secureCookies`) and verify the steps by following them on a clean cluster.

## 6. Final checks

- [x] 6.1 Confirm `.github/workflows/` is unchanged (`git diff main -- .github/` is empty).
- [x] 6.2 Run `python manage.py makemigrations --check --dry-run` and `python manage.py test`; all tests pass.
- [x] 6.3 Run `openspec validate containerize-helm-deployment --strict` and check the Definition of Done in the README.

## Workflow follow-up

- Open the pull request from `T81-deploy-sprint-3` with `Closes #134` for review by another team member.
- Demonstrate the deployment in the Sprint 3 Review, then archive the change.
