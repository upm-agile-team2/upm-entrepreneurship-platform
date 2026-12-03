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
| Deployment | Render (free tier) |

Profile pictures are uploaded media, separate from static assets. Local development stores them under `MEDIA_ROOT` and serves them at `MEDIA_URL` while `DEBUG` is enabled. Before relying on uploaded pictures in deployment, configure Django's media storage to use durable persistent storage; this repository's local filesystem default does not guarantee upload durability on Render.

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
