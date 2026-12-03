# UPM Student Entrepreneurship Platform

Web platform for the UPM Innovation Department where students publish their entrepreneurial ideas, receive feedback and connect with potential investors.

Project for **Agile Methods for Software Development: Agile Techniques and Agile Usability** (UPM, 2026-2027) — **Team 2**.

## Team

- Miguel Ángel Martínez Simón
- Javier Campos Soto
- Jorge Benito Díaz
- Alex Ortega Leonato
- Zijie Liang
- Gabriel Peña Sánchez
- Argenis Ronaldo Andrade Zambrano
- Samuel Pérez Vos

## Way of working

Scrum integrated with Lean UX. Sprints last two weeks: week 1 to build the MVP, week 2 to validate it with users and improve it.

| Hypothesis | Business outcome | Sprint |
|---|---|---|
| H1 | Reach 20 published ideas per month | Sprint 1 |
| H2 | At least 20% of the ideas that receive feedback are edited by their author afterwards | Sprint 2 |
| H3 | At least 15% of investor visits end with a student profile being opened | Sprint 3 |

### Sprint 1 goal

Deliver a working MVP in which students can create an account and publish and edit an entrepreneurial idea, and investors can browse the published ideas, filter them by category and view their details, so that the team can validate hypothesis H1 with real users during the second week of the sprint.

## Task board

The Sprint Backlog lives in the organization's GitHub Project (**Team 2 – Sprint Board**):

- Each **user story** is an issue labelled `user-story` (e.g. `US001 Publish an idea`), with its acceptance criteria as a checklist.
- Each **task** is an issue labelled `task` (e.g. `T10 Implement publishing an idea`) that refers to its user story.
- Columns: **Todo → In Progress → In Review → Done**.

## Development workflow

1. Assign yourself an issue from the board and move it to **In Progress**.
2. Create a branch from `main` named after the task, e.g. `T10-publish-idea`.
3. Open a pull request that includes `Closes #<issue number>` and move the issue to **In Review**.
4. Another team member reviews and merges the pull request; the issue moves to **Done**.

### Definition of Done

1. All acceptance criteria of the user story are met.
2. Each acceptance criterion has been tested and all tests pass.
3. The code is in this repository and has been reviewed by at least one other team member.
4. The story works in the integrated MVP, not only on a developer's machine.
5. The screen follows the wireframes agreed in the UX Design Studio.
6. The story has been demonstrated and accepted by the Product Owner in the Sprint Review.

## OpenSpec workflow

We use [OpenSpec](https://github.com/Fission-AI/OpenSpec) for spec-driven development with AI assistants. Install it once (requires Node.js):

```bash
npm install -g @fission-ai/openspec@latest
```

- `openspec/specs/` holds the expected behaviour of each capability (`accounts`, `ideas`), taken from the user stories.
- `openspec/changes/` holds changes in progress; finished changes are moved to `openspec/changes/archive/`.
- `openspec/config.yaml` gives the assistant the project context and rules.

Every new change starts with a proposal linked to its issue. From Claude Code:

1. `/opsx:propose` creates `openspec/changes/<change>/` with the proposal (which must reference the issue, e.g. `Refs #10` or `US001 (#4)`), delta specs, design and tasks. Review it before writing any code.
2. `/opsx:apply` implements the change's tasks.
3. `/opsx:archive` merges the delta specs into `openspec/specs/` and moves the change to the archive once it is done.

`/opsx:explore`, `/opsx:sync` and `/opsx:update` are also available. GitHub Copilot and Codex get the same workflow from `.github/prompts/` and `.agents/skills/`. Run `openspec validate --all` before opening a pull request.

## Tech stack

| Area | Choice |
|---|---|
| Backend and web | Python + Django |
| Frontend | Django templates + Bootstrap |
| Database | SQLite (development), PostgreSQL (deployment) |
| Board and code | GitHub repository + GitHub Projects + Issues |
| Testing and CI | Django tests + GitHub Actions |
| Deployment | Container image (Podman, `Containerfile`) + Helm chart for Kubernetes |

Profile pictures are uploaded media, separate from static assets. Local development stores them under `MEDIA_ROOT` and serves them at `MEDIA_URL` while `DEBUG` is enabled. In the Kubernetes deployment they are stored on a persistent volume and served by Django (`DJANGO_SERVE_MEDIA=True`); see [Deploying with Podman and Helm](#deploying-with-podman-and-helm).

## Getting started

Requirements: Python 3.12 and Git.

```bash
git clone https://github.com/upm-agile-team2/upm-entrepreneurship-platform.git
cd upm-entrepreneurship-platform
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser # optional, for the admin panel at /admin/
python manage.py runserver
```

The site runs at http://127.0.0.1:8000/.

To fill the discovery page with 20 sample ideas for the demo and the user experiments (safe to run more than once):

```bash
python manage.py seed_demo_ideas           # add the sample ideas
python manage.py seed_demo_ideas --remove  # delete them and their demo authors
```

The demo authors cannot sign in. The command tracks its own records with persistent demo keys. Re-running it preserves edits to existing sample ideas, including renamed titles, and does not create duplicate canonical ideas. `--remove` deletes only the exact demo idea and author keys defined by the command; it deletes marked demo authors only when they have no remaining unrelated ideas. Records created by an earlier version of this command have no ownership markers and are intentionally left untouched; review them manually before reseeding or cleanup. The experiment guides are in `docs/experiments/`.

For the H4 experiment, six sample investor profiles (two of them match the experiment's sample need):

```bash
python manage.py seed_demo_investors           # add the sample investors
python manage.py seed_demo_investors --report  # students who messaged each sample investor
python manage.py seed_demo_investors --remove  # delete them
```

Run the tests (GitHub Actions also runs them on every push to `main` and on every pull request):

```bash
python manage.py test
```

### Project structure

| Path | Contents |
|---|---|
| `config/` | Project settings and root URLs |
| `accounts/` | Users, sign up, sign in and log out (US013–US015) |
| `ideas/` | Publishing, editing, browsing and viewing ideas (US001–US004) |
| `templates/` | Shared templates; `base.html` loads Bootstrap and the navigation bar |
| `openspec/` | OpenSpec specs, change proposals and configuration (see [OpenSpec workflow](#openspec-workflow)) |
| `docs/experiments/` | Guides for the Sprint user experiments |

### Environment variables

The defaults work for local development. Deployments must set:

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Secret key |
| `DJANGO_DEBUG` | `False` in deployment |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names |
| `DJANGO_ALLOW_ANONYMOUS_ACCESS` | `True` by default; set to `False` to require authentication for application pages |
| `DATABASE_URL` | Database connection, e.g. `postgres://user:password@host:5432/upm`; SQLite (`db.sqlite3`) when unset |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated origins allowed to submit forms, e.g. `https://upm.example.org`; empty by default |
| `DJANGO_SECURE_COOKIES` | `True` when the site is served over HTTPS behind a proxy or ingress: trusts `X-Forwarded-Proto` and marks session and CSRF cookies secure. `False` by default |
| `DJANGO_SERVE_MEDIA` | `True` to serve uploaded profile pictures from `MEDIA_ROOT` with `DEBUG` off (single-replica deployments). `False` by default |

## Local development with Compose

As an alternative to the virtual environment, `compose.yaml` runs the platform in containers with the same PostgreSQL version as the deployment. Your working tree is mounted into the container, so code and template changes reload without a rebuild.

Requirements: Podman with [podman-compose](https://github.com/containers/podman-compose) (`podman compose` uses it). Docker with Compose v2 works too: replace `podman compose` with `docker compose` below.

```bash
podman compose up -d        # first run builds the image; migrations run on every start
podman compose logs -f web  # follow the development server
```

Open http://localhost:8000/. PostgreSQL is also published on host port 5433 (user, password and database: `upm`) for a database client.

Run management commands inside the stack:

```bash
podman compose exec web python manage.py createsuperuser
podman compose exec web python manage.py seed_demo_ideas
podman compose exec web python manage.py makemigrations   # the files appear in your working tree
podman compose exec web python manage.py test             # runs the tests on PostgreSQL
```

Stop and reset:

```bash
podman compose down      # stop; the database and ./media are kept
podman compose down -v   # also delete the database (uploaded pictures in ./media stay until you delete the folder)
```

If port 8000 or 5433 is already in use, create a `.env` file (git-ignored) with, for example, `WEB_PORT=8001` or `DB_PORT=5434`. After changing `requirements.txt`, rebuild with `podman compose up -d --build`.

## Deploying with Podman and Helm

The platform ships as a container image built from the `Containerfile` and a Helm chart in `deploy/helm/upm-platform/`. Nothing here runs in GitHub Actions: build and deploy by hand. Before each Sprint Review, check that `podman build` and `helm lint` still pass.

Requirements: [Podman](https://podman.io/) (on macOS or Windows, start the VM first with `podman machine init` and `podman machine start`).

### Build and run the image

```bash
podman build -t localhost/upm-platform:dev -f Containerfile .
```

The image runs Gunicorn on port 8000 as a non-root user (UID 10001), with `DEBUG` off, static files collected at build time and served by WhiteNoise, and uploaded media in `/app/media`. To try it on its own with SQLite:

```bash
podman run -d --name upm -p 8000:8000 \
  -e DJANGO_SECRET_KEY=change-me \
  -e DJANGO_ALLOWED_HOSTS=localhost \
  localhost/upm-platform:dev
podman exec upm python manage.py migrate
curl http://localhost:8000/healthz/   # prints "ok"
podman rm -f upm
```

Then open http://localhost:8000/. This SQLite database lives inside the container and is lost when it is removed. Use the Helm chart for a deployment with PostgreSQL and persistent storage.

### Deploy to Kubernetes with Helm

Requirements: [Helm](https://helm.sh/) 3, `kubectl` and a cluster. For a local cluster use [minikube](https://minikube.sigs.k8s.io/), [kind](https://kind.sigs.k8s.io/) or the Kubernetes cluster in Podman Desktop.

The chart deploys:

- the web application (one replica, Gunicorn) with liveness and readiness probes on `/healthz/`;
- a `migrate` init container that waits for the database and runs `python manage.py migrate` before every new web pod starts, so the initial categories and new migrations are always applied;
- a single-instance PostgreSQL StatefulSet with its own volume (disable it with `postgresql.enabled=false` and set `externalDatabase.url` to use another database);
- a persistent volume for uploaded profile pictures, kept when the release is uninstalled;
- a ClusterIP Service and an optional Ingress.

**1. Start a local cluster** (minikube with Podman as an example; on macOS the Podman machine must be rootful: `podman machine set --rootful`):

```bash
minikube start --driver=podman --container-runtime=containerd
```

**2. Build the image and load it into the cluster.** The chart uses `localhost/upm-platform:dev` by default and never pulls it from a registry.

```bash
podman build -t localhost/upm-platform:dev -f Containerfile .
podman save -o upm-platform.tar localhost/upm-platform:dev

minikube image load upm-platform.tar          # minikube
kind load image-archive upm-platform.tar      # kind
# Podman Desktop's cluster uses the Podman image store: nothing to load.
rm upm-platform.tar
```

**3. Install the chart** with a new random secret key:

```bash
helm install upm deploy/helm/upm-platform \
  --set secretKey="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
kubectl get pods -w   # wait until both pods are Running and 1/1 ready
```

**4. Open the site:**

```bash
kubectl port-forward svc/upm-upm-platform 8000:80
```

Then browse http://localhost:8000/.

**5. Optional: add demo data and an admin account:**

```bash
kubectl exec deploy/upm-upm-platform -- python manage.py seed_demo_ideas
kubectl exec -it deploy/upm-upm-platform -- python manage.py createsuperuser
```

**Upgrade** after code changes: build with a new tag, load it, then run

```bash
helm upgrade upm deploy/helm/upm-platform --reuse-values --set image.tag=<new tag>
```

The old pod stops first, because the media volume can only be mounted by one pod. The new pod applies any new migrations before it receives traffic. Roll back with `helm rollback upm <revision>`, but migrations are not reverted.

**Uninstall:**

```bash
helm uninstall upm
# Data is kept on purpose. To delete it too:
kubectl delete pvc upm-upm-platform-media data-upm-upm-platform-postgresql-0
```

**Main values** (see `deploy/helm/upm-platform/values.yaml`):

| Value | Default | Purpose |
|---|---|---|
| `secretKey` | — (required) | Django secret key |
| `existingSecret` | `""` | Use your own Secret with `DJANGO_SECRET_KEY` and `DATABASE_URL` (and `POSTGRES_PASSWORD` with the bundled database) |
| `image.repository` / `image.tag` | `localhost/upm-platform` / `dev` | Image to run |
| `ingress.enabled`, `ingress.host`, `ingress.className` | off | Publish through an ingress controller; the host is added to the allowed hosts and CSRF trusted origins |
| `ingress.tls.enabled`, `ingress.tls.secretName` | off | HTTPS with an existing TLS Secret |
| `django.secureCookies` | `false` | **Set to `true` whenever the site is served over HTTPS.** Keep `false` for plain HTTP such as port-forward, or sign-in fails |
| `django.allowAnonymousAccess` | `true` | `false` requires sign-in for every page |
| `django.allowedHosts`, `django.csrfTrustedOrigins` | `[]` | Extra hosts and origins |
| `gunicorn.workers` | `2` | Gunicorn worker processes (each with 4 threads) |
| `postgresql.enabled` | `true` | Bundled PostgreSQL; set `false` and `externalDatabase.url` for an external one |
| `media.persistence.size`, `postgresql.persistence.size` | `1Gi` | Volume sizes |

Uploaded profile pictures are served by Django from the media volume. This is enough for a single replica. Scaling out would need shared storage (`ReadWriteMany`) or object storage.
