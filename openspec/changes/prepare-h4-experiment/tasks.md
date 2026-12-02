# Tasks

## 1. Sample investors (T79, #132)

- [x] 1.1 Add `seed_demo_investors` with six investor accounts and complete profiles; test that they are created with unusable passwords, profiles and interests
- [x] 1.2 Make it idempotent and reuse existing interests ignoring case; test both
- [x] 1.3 Test that the interest filter returns exactly the two matching sample investors
- [x] 1.4 Add `--remove` and test that real investors are kept
- [x] 1.5 Add `--report` and test the per-investor and total counts, and the message when there is no sample data

## 2. Contact action

- [x] 2.1 Add the "Message" button on the investor profile for students; test that it posts the investor to `chat:start`, opens the conversation, and is hidden on the investor's own profile

## 3. Guide

- [x] 3.1 Write `docs/experiments/h4-investor-profiles-experiment.md` and add it to the index and the README
- [x] 3.2 Run `python manage.py test` and check the Definition of Done in the README
