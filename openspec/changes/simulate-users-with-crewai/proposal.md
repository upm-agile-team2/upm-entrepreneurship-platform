# Proposal

## Why

The Sprint experiments validate H1-H3 with a few real participants, and their scripts are first exercised in front of those people. The Sprint 1 and 2 simulations were scripted, so they could not show what a user does unprompted, and US035 (H4) has no results yet. Rehearsing the whole platform with simulated students and investors can expose broken flows and confusing screens earlier, when fixing them is cheap.

## What Changes

- Add a CrewAI simulation, run locally on demand, in which 5 students and 5 investors with realistic fictional names use the running application through its own pages and forms.
- Run the six experiment stories: US016 and US017 (H1), US021 and US022 (H2), US023 (H3) and US035 (H4), each from the same prepared starting state for every participant.
- Write one Markdown report per student (5 files), one general student report and one general investor report. The investor report has a section for each investor.
- Label every report as synthetic, and take counts from recorded actions instead of the agents' own claims.
- Use a separate database and media folder, so a run cannot alter development or deployed data.
- Document setup, cost controls and interpretation.

### Acceptance criteria

| Number | Name | Acceptance criterion |
|---|---|---|
| 1 | Participants | Given a run starts, then exactly 5 students and 5 investors with distinct fictional names are defined, with reserved `.example` email addresses. |
| 2 | Real application | Given a persona acts, then the action goes through the application's HTTP pages and forms with that persona's own session. |
| 3 | Isolation | Given a run starts, then it uses only its own database and media, and only a loopback server. |
| 4 | Student reports | Given a run ends, then there is one Markdown file per student with goal, actions, outcomes, problems and opinions. |
| 5 | General reports | Given a run ends, then there is one general Markdown report for students and one for investors, with counts taken from recorded actions. |
| 6 | Synthetic label | Given any report is opened, then it states that the participants and opinions are simulated and do not replace the user experiments. |
| 7 | Partial failure | Given a persona fails or reaches its limit, then the run continues and the reports mark that persona as incomplete. |

### Assumptions

- "Real names" means realistic full names of invented people. Real identifiable people, including team members, are not simulated.
- Individual files are required for students only, as requested.
- The LLM provider is chosen at run time; no provider is hard-coded.

### Out of scope

- Replacing the experiments with real participants or filling in their observation sheets. US035 in particular is intended to collect evidence from real students.
- Changing application behaviour, or fixing problems the simulation finds.
- Running against Render or any other remote deployment, or in CI.
- Avatar uploads and behaviour that needs JavaScript.

Refs #132. Related experiment stories: US016, US017, US021, US022, US023 and US035 (Product Backlog; H4 measurement from the Sprint 3 Design Studio).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The simulation is a development and experiment tool and adds no behaviour required by a user story. The change sets `skip_specs: true`, following `seed-demo-ideas`.

## Impact

- `simulation/`: new package with personas, browser tools, crew, reports, settings and tests.
- `requirements-simulation.txt`: separate pinned CrewAI dependency; `requirements.txt` and deployment are unchanged.
- `docs/simulations/`: guide and reports. `.gitignore`: temporary simulation data.
- `README.md`: how to run the simulation.
- Page content and persona text are sent to the configured LLM provider; runs cost money unless a local model is used.
- No application code, model or migration changes.
