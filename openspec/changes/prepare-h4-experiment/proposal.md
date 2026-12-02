# Proposal

## Why

US035 validates H4 with real UPM students: they explore investor profiles with a sample project need and decide whether to contact a matching investor. The Sprint 3 Backlog says the script and observation sheet "will be added" to `docs/experiments/`, and the platform has no sample investors, so every session would start from an empty directory. The H4 measure is also defined as a first message sent from the investor's profile, but the "Message" button chosen in the Sprint 3 Design Studio was never added. This change covers T79 (#132).

## What Changes

- Add `python manage.py seed_demo_investors`: six sample investor accounts that cannot sign in, each with a complete profile; two match the experiment's sample need. Safe to run again; `--remove` deletes only them; `--report` counts the students who sent a message to each sample investor.
- Add a "Message" button on the investor profile for students. It posts to the existing `chat:start` view, so no new view or model is needed.
- Add `docs/experiments/h4-investor-profiles-experiment.md` with method, acceptance criteria, preparation, script, questionnaire, observation sheet, results table and the evidence to keep for the final report.

Out of scope: running the sessions, changes derived from the results (T82), and any change to the chat or profile models.

Refs #132; US035.

## Capabilities

### Modified Capabilities

None. The command and the guide are experiment tooling, and the Message button implements the contact action already chosen in the Sprint 3 Design Studio without adding behaviour to a user story's acceptance criteria, so there is no spec delta.

## Impact

- `accounts/management/commands/seed_demo_investors.py`: new command.
- `templates/accounts/investor_profile_detail.html`: Message button for students.
- `accounts/test_seed_demo_investors.py`: tests for the command and the button.
- `docs/experiments/`: new guide and index entry; README instructions.
