# Investor profiles experiment (Sprint 3, H4)

Experiment story US035, prepared in T79 (#132).

**H4:** we believe that at least 20% of students who explore investor profiles contact at least one investor whose expertise matches their project, if John gets easier access to relevant investors through profiles that show their expertise, interests and the support they offer.

| | |
|---|---|
| **Method** | Moderated usability test (think aloud) with real UPM students + short questionnaire, plus the chat records counted by `seed_demo_investors --report` |
| **Participants** | 3–5 real UPM students who are not part of Team 2 (no simulated profiles) |
| **Sample project need** | "Sustainability prototype looking for funding and mentoring" |
| **Measure** | Contact = the participant sends a first message, from the investor's profile, to an investor whose interests match the need (Elena Vidal or Pablo Navarro in the sample data) |
| **Success criterion** | At least 20% of the participants contact a matching investor |
| **Stories under test** | US025 View an investor profile, US026 Filter investor profiles, US029 Chat |
| **Owner** | Argenis Ronaldo Andrade Zambrano |
| **Estimate** | 3 SP, 4 h (recruiting 1 h, sessions 2 h, analysis 1 h); preparation is part of T79 |

## Acceptance criteria (US035)

| Number | Name | Acceptance criterion |
|---|---|---|
| 1 | Participants | Given the experiment is run, then at least 3 UPM students matching the participant profile have completed the session. |
| 2 | Same conditions | Given a session starts, then the participant uses the MVP loaded with the same sample investor profiles and receives the same instructions from this script. |
| 3 | Results recorded | Given a session ends, then its row of the observation sheet is complete (profiles opened, filters used, investor chosen, contact made, time, help needed, answers). |
| 4 | Decision | Given all sessions are done, then the results state whether the success criterion was met and which changes are added to the Product Backlog, with the user story they belong to. |

## Preparation

1. Load the sample data on the machine used for the sessions:

   ```bash
   python manage.py migrate
   python manage.py seed_demo_ideas
   python manage.py seed_demo_investors
   python manage.py runserver
   ```

   `seed_demo_investors` creates six investors with complete profiles. Two match the sample need (Sustainability, funding and mentoring); the other four cover finance, health, education and AI. The demo investors cannot sign in.
2. Create one student account per participant (or let them sign up at the start of the session).
3. Prepare a phone or screen recorder for screenshots of each step (profiles opened, filter used, message sent). Ask for consent before recording and do not record faces, names or personal data.

## Script (about 15 minutes)

1. **Introduction:** "We are testing the platform, not you. Please think aloud. We will not record your name or any personal data."
2. **Context:** "You have a sustainability prototype and you are looking for funding and mentoring to take it further."
3. **Task (unprompted):** "Use the platform to find someone who could help you, and contact them if you think it is worth it." Do not mention the filter or the Message button. Observe:
   - whether they open **Investors** in the menu;
   - whether they use the **interest filter** and which interest they pick;
   - which profiles they open;
   - whether they press **Message** on a profile and send a first message.
4. **Questionnaire** (1 = strongly disagree, 5 = strongly agree):
   - Q1. It was easy to find an investor who fits my project.
   - Q2. The investor profile gave me enough information to decide whether to contact them.
   - Q3. I would use this to contact real investors.
   - Q4 (open). What information was missing to decide?

## Observation sheet

| Participant | Opened Investors | Filter used (interest) | Profiles opened | Contacted (who) | Matching investor? | Time | Help needed | Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | | | | | | | | | | | |
| P2 | | | | | | | | | | | |
| P3 | | | | | | | | | | | |
| P4 | | | | | | | | | | | |
| P5 | | | | | | | | | | | |

After the last session, run `python manage.py seed_demo_investors --report` and copy its output below: it counts the students who sent a message to each sample investor, so the observation sheet can be checked against the real data.

## Results

| Measure | Result |
|---|---|
| Participants | |
| Contacted a matching investor | _ of _ (_%) |
| Success criterion (≥ 20%) | Met / Not met |
| Used the interest filter | _ of _ |
| Average Q1 / Q2 / Q3 | |
| `--report` output | |

**Evidence for the final report:** keep the filled observation sheet, the questionnaire answers, the `--report` output and the screenshots together in the appendix.

**Conclusion and changes.** Summarise what the results say about H4 and list the changes proposed for the Product Backlog under T82 (US035), showing the before and after of anything that changes in the interface.
