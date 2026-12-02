# Tasks

## 1. Setup and isolation

- [ ] 1.1 Add the `simulation/` package and `requirements-simulation.txt` with a pinned CrewAI; verify it installs in a clean Python 3.12 environment and that `python manage.py test` still runs with only `requirements.txt`
- [x] 1.2 Add `simulation/settings.py` and ignore `simulation/.data/`; add a Django test for criterion 3 (Isolation) proving the database and media paths are not the development ones
- [x] 1.3 Add the server lifecycle (migrate, skill catalogue, free loopback port, stop on every exit); add a test proving the server answers on 127.0.0.1 and is stopped after an exception

## 2. Personas

- [x] 2.1 Define 5 students and 5 investors with background, goal and temperament; add a Django test for criterion 1 (Participants) covering counts, distinct names, `.example` emails and no team member names from the README

## 3. Using the application

- [x] 3.1 Implement page reading (text, numbered links and forms, hidden fields); verify with tests on real rendered sign-up, idea and profile pages
- [x] 3.2 Implement the session (cookies, CSRF, password placeholder, host and `/admin/` restrictions); add a `LiveServerTestCase` for criterion 2 (Real application) that signs up both roles, publishes an idea and leaves feedback, and tests that off-host and admin requests are refused
- [x] 3.3 Record each request in `actions.jsonl`; add a test proving form errors and status codes are recorded and passwords are not

## 4. Crew

- [x] 4.1 Add the six experiments with their preparation, CrewAI tools, agents and structured opinion output, with telemetry and tracing disabled before import; verify `python -m simulation --dry-run` builds all agents without an LLM call and that a test checks that the US022, US023 step 1 and US035 prompts stay unprompted
- [x] 4.2 Add `SIMULATION_LLM`, iteration and rate limits, and the single-persona option; add a test that a missing model stops with a clear error before any server starts
- [x] 4.3 Continue when a persona fails or reaches its limit; add a Django test for criterion 7 (Partial failure) using a fake agent

## 5. Reports

- [x] 5.1 Compute the six experiment outcomes from the log; verify with tests on a fixed log, including zero participants, a failed POST and a message to a non-matching investor
- [x] 5.2 Write one report per student; add a Django test for criterion 4 (Student reports) checking five files and their sections
- [x] 5.3 Write the general student and investor reports; add a Django test for criterion 5 (General reports) checking that counts match the log and that each investor has a section
- [x] 5.4 Add the synthetic notice to every report and refuse to overwrite a run; add a Django test for criterion 6 (Synthetic label) and for the existing-directory case

## 6. Documentation

- [x] 6.1 Write `docs/simulations/README.md` (setup, cost, data sent to the provider, limits, how to read results), and add the README section and a note in `docs/experiments/README.md`; verify the documented dry-run command works as written

## 7. Integration verification

- [ ] 7.1 With a model chosen by the person running it, run one persona, then all ten; verify 5 student reports and 2 general reports exist, and that the development `db.sqlite3` is unchanged
- [ ] 7.2 Compare three report claims with `actions.jsonl` and record any mismatch; verify the comparison is noted in the pull request
- [ ] 7.3 Create the task issue and replace the `Refs` line in proposal.md; verify the pull request contains `Closes #<n>`
- [ ] 7.4 Run `python manage.py makemigrations --check --dry-run` and `python manage.py test`, and check the Definition of Done in the README; verify both commands pass and list any pending team review or Product Owner acceptance
