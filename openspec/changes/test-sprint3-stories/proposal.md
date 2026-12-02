# Proposal

## Why

US036 (T80, #133) asks for every acceptance criterion of the Sprint 3 stories to be tested, and for the stories to work together in the integrated MVP. Each feature task already added its own tests, but nothing checked the flows that cross apps (investor profile to chat, follow to notification, invitation to collaborator), and there was no single place mapping criteria to tests.

Refs #133 (T80). Sources: US024-US034 (#95-#105).

## What Changes

- Add `ideas/test_sprint3_journeys.py` with three request/session journeys across `accounts`, `ideas` and `chat`.
- Add `docs/sprint3-acceptance-coverage.md`, which maps the 30 acceptance criteria of US024-US034 to existing, passing tests and records the run results.

Out of scope: new features, changes to requirements or screens, the H4 experiment (T79), deployment (T81) and the hypothesis review (T82).

## Capabilities

### New Capabilities

None. This change verifies existing behavior.

### Modified Capabilities

None.

## Impact

Tests and documentation only. No models, migrations, views or templates change.
