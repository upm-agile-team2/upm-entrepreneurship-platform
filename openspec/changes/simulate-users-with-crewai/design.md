# Design

## Context

See proposal.md for motivation. Constraints found in the code:

- The database is fixed to `BASE_DIR / "db.sqlite3"` in `config/settings.py`, and media to `BASE_DIR / "media"`.
- Sign-up takes name, email, role and two passwords, and signs the user in. Forms are server-rendered with CSRF tokens.
- Student and investor views enforce roles with 403 responses.
- Opening a student profile as an investor records a `ProfileVisit`. Feedback, replies and followed-student publications create notifications.
- CI uses Python 3.12 and installs only `requirements.txt`.
- CrewAI (1.15.47 at planning time) requires Python >=3.10,<3.14 and has a large dependency tree.

## Goals / Non-Goals

**Goals:** reproducible setup, honest evidence, bounded cost, tests that need neither CrewAI nor network access.

**Non-Goals:** identical LLM output between runs, statistical validity, visual or accessibility assessment.

## Decisions

### 1. Standalone `simulation` package
Run with `python -m simulation`. It is not added to `INSTALLED_APPS`, so it never ships as an application feature. `manage.py test` still discovers its tests. A management command was rejected because it would need an installed app. CrewAI is imported only in the crew module, so tests run in CI without it.

### 2. Separate settings and a loopback server
`simulation/settings.py` imports `config.settings` and replaces the database and `MEDIA_ROOT` with paths in the git-ignored `simulation/.data/<run-id>/`. The runner migrates, ensures the skill catalogue is not empty, and starts the server as a subprocess on a free `127.0.0.1` port. It stops the server on every exit path. There is no option for another base URL. `manage.py` uses `setdefault` for the settings module if unchanged; the runner sets `DJANGO_SETTINGS_MODULE` explicitly for each subprocess and verifies the resolved database path before migrating.

Pointing at the development server was rejected because it would mix data. Django's in-process client was rejected because agents may run tools inside an event loop, where Django blocks synchronous ORM use.

### 3. Generic browser tools
Each persona gets a session object using the standard library (`urllib` and a cookie jar) and an HTML parser. CrewAI `BaseTool` wrappers expose:

- `open_page(path)`
- `follow_link(number)`
- `submit_form(number, values)`

Pages are returned as readable text with numbered links and forms. Hidden fields, including CSRF tokens, are sent automatically and not shown. The session rejects other hosts, `/admin/`, and forms not on the current page, and does not follow off-host redirects. Generated passwords stay out of prompts: the model writes a placeholder that the session replaces.

One tool per feature was rejected because it would tell the agent where everything is. A browser driver was rejected for its weight; the cost is no JavaScript coverage.

### 4. Experiments, sessions and prompts
Each persona is a CrewAI `Agent` (no delegation, no memory) running one `Crew` per session, so one exception does not end a run. Each participant in each experiment gets a fresh server and database, prepared through the application's own forms so that all participants start alike:

| Story | Participants | Prepared state | Instruction |
|---|---|---|---|
| US016 (H1) | 5 students | Accounts | Publish the given sample idea |
| US017 (H1) | 5 investors | 20 sample ideas | Find an idea in their sector, open it, then look in another sector |
| US021 (H2) | 5 investors | 20 sample ideas | Leave one public and one private comment |
| US022 (H2) | 5 students | Own idea with two identical comments | "You published this idea last week. Have a look at it." |
| US023 (H3) | 5 investors | Sample ideas plus 5 students with profile and idea | Choose an idea and decide about its author; then find a skill and follow |
| US035 (H4) | 5 students | 5 investor profiles | Given the same project need, look for an investor and decide whether to contact them |

US022, US023 step 1 and US035 never mention feedback, profiles or chat. The questionnaire is answered in a separate task after the session, without tools, so that questions cannot reveal what is measured.

### 5. Evidence before narrative
Every request is appended to `actions.jsonl` (no passwords or tokens). All outcomes are computed from it: a successful POST is one that redirects somewhere other than sign-in. Agent statements appear only as simulated opinions.

A US035 contact is a first chat message to an investor whose declared interests match the project need, fixed before the run. The Design Studio defines it as starting from a Message button on the investor profile; that button does not exist in the code, so the route is recorded and reported.

Model response time is not human time, so the 3-minute part of US016 is never evaluated. Thresholds are quoted next to counts, but reports never say that a hypothesis is validated.

### 6. Output
```
docs/simulations/<run-id>/
  students/<name-slug>.md      (5)
  students-summary.md
  investors-summary.md
  actions.jsonl
```
Report code is plain Python, so the structure never depends on the LLM. Each Markdown file opens with the synthetic notice, model, date and run id. An existing run directory is never overwritten.

### 7. Model and cost
`SIMULATION_LLM` is required and passed to CrewAI; credentials use the provider's environment variable. `SIMULATION_LLM` has no default. Provider extras are installed as documented by CrewAI. `max_iter` defaults to 25 per task and each session is limited to 40 page requests and `max_rpm` is configurable. `--dry-run` checks setup without calling an LLM. CrewAI telemetry and tracing are disabled before import (`CREWAI_DISABLE_TELEMETRY=true`, `CREWAI_TRACING_ENABLED=false`). Reports contain token usage where CrewAI provides it.

## Risks / Trade-offs

- [LLM personas are agreeable and unlike real users] -> Synthetic notice, separate opinions, no hypothesis verdicts.
- [Reports mistaken for experiment results] -> Separate directory and an explicit statement in each file and the experiments index.
- [A fictional name matches a real person] -> Common names, reserved email domain, no real biographies, synthetic label.
- [Cost or runaway loops] -> Iteration and rate limits, and a single-persona option for a trial.
- [Text written by one agent steers another] -> Page content is described as untrusted; tools can reach only the loopback application.
- [CrewAI changes] -> Pinned version and one module that imports it.
- [Text pages hide visual problems] -> State the limitation in the guide.

## Migration Plan

Nothing to deploy. To roll back, delete `simulation/`, its requirements file and documentation.
