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

Sessions run on 2 December (P1) and 3 December 2026 (P2 and P3, one after the other in the same session), on the MVP with the sample data of this guide and one student account per participant. Times come from the screen recordings; the answers come from the session notes. No names or personal data were recorded.

| Participant | Opened Investors | Filter used (interest) | Profiles opened | Contacted (who) | Matching investor? | Time | Help needed | Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | Yes | Yes (Sustainability) | Elena Vidal, Pablo Navarro | Elena Vidal and Pablo Navarro | Yes | 3 min | None | 3 | 3 | 5 | How many investors there are, to compare and choose |
| P2 | Yes | No (all 6 profiles) | Nadia Rahman, Pablo Navarro, Elena Vidal | Elena Vidal | Yes | 3 min | None | 5 | 4 | 5 | Past projects and feedback given by the investor; LinkedIn; a guided tour |
| P3 | Yes | Yes (Sustainability) | Elena Vidal | Elena Vidal | Yes | 5 min | None | 5 | 4 | 5 | Past projects and feedback given by the investor; LinkedIn; a guided tour |

Q4 for P2 and P3 was answered together, so the same answer appears in both rows.

**What each participant did**

- **P1:** stayed about 2 minutes on the home page, then opened Investors, chose Sustainability (2 profiles), opened Elena Vidal and sent her a message with Message. Going back to the list showed all 6 investors again (the filter was lost), so P1 opened Pablo Navarro and messaged him too.
- **P2:** went straight to Explore → Investors (under 1 minute) and looked at several profiles without the filter, also checked their own profile, Students and Chats, and sent "Hi!" to Elena Vidal from her profile.
- **P3:** first published their own idea (Sustainability, stage Idea, looking for funding and mentoring), then opened Investors, chose Sustainability and messaged Elena Vidal from her profile.

`seed_demo_investors --report` after the last session:

```text
Elena Vidal (matches the sample need): 3 student(s) sent a message
Pablo Navarro (matches the sample need): 1 student(s) sent a message
Irene Costa (does not match): 0 student(s) sent a message
David Kim (does not match): 0 student(s) sent a message
Laura Méndez (does not match): 0 student(s) sent a message
Nadia Rahman (does not match): 0 student(s) sent a message
Students who contacted a matching investor: 3; students who contacted any sample investor: 3.
```

The report matches the observation sheet: 4 messages from 3 students, all to matching investors.

## Results

| Measure | Result |
|---|---|
| Participants | 3 real UPM students, not part of Team 2 |
| Contacted a matching investor | 3 of 3 (100%) |
| Success criterion (≥ 20%) | **Met** |
| Contacted a non-matching investor | 0 of 3 |
| Used the Message button | 3 of 3 |
| Used the interest filter | 2 of 3 |
| Average time to the first message | 3.7 min, with no help |
| Average Q1 / Q2 / Q3 | 4.3 / 3.7 / 5.0 |
| `--report` output | See above (3 students contacted a matching investor) |

**Evidence** (in [h4-evidence/](h4-evidence/)): photo of the P1 session ([p1-session-photo.jpg](h4-evidence/p1-session-photo.jpg)), the filtered investor list ([P1](h4-evidence/p1-1-investors-filtered.jpg), [P3](h4-evidence/p3-1-investors-filtered.jpg)) and the first message sent from each participant ([P1](h4-evidence/p1-2-message-to-elena.jpg), [P2](h4-evidence/p2-message-to-elena.jpg), [P3](h4-evidence/p3-2-message-to-elena.jpg)). The full recordings and the observation spreadsheet are kept by the experiment owner for the appendix of the final report.

## Conclusion

H4 is validated: every participant found and contacted an investor whose interests matched the project, using the investor profiles and the Message button, in less than 4 minutes on average and without help. "Would use it" scored 5/5 for everyone. The lowest score was Q2 (3.7/5): the profiles help to find an investor, but students want more information before deciding.

Limitations: only 3 participants; the sample data has 6 investors with 2 matching, so with the filter the choice is easy; the sessions were moderated and participants knew they had to look for support; P2 and P3 took part in the same session.

## Changes for the Product Backlog (T82, US035)

| # | Change | Evidence |
|---|---|---|
| 1 | Show the investor's past projects and the feedback they have given more clearly on the profile | Raised in the joint P2/P3 response; Q2 is the lowest score |
| 2 | Add a LinkedIn link to the investor profile (social links exist only for students, US034) | P2/P3 session |
| 3 | After sending a message, offer a way back to the investor list and keep the active filter | P1 lost the filter when going back |
| 4 | Show how many investors are available so students can compare more options | P1, Q4 |
| 5 | Add a short guided tour for new users | P2/P3 session |
