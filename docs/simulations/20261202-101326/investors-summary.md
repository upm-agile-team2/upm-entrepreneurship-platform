# General results: investors

> **SYNTHETIC RESULTS.** The participants are invented and played by a language model. Their opinions and ratings are simulated. This does not replace the experiments with real users and does not validate any hypothesis.

- Run: `20261202-101326`
- Date: 2026-12-02 10:13
- Model: `openai/gpt-6.1-terra`
- Application commit: `3776d7c`

## Recorded results

Percentages from so few simulated participants are not evidence. Incomplete sessions are kept in the denominator. The time part of US016 and the questionnaire parts of US021 and US023 are not evaluated.

| Story | Hypothesis | Sessions | Incomplete | Behaviour observed | Real-user criterion (for reference) |
|---|---|---:|---:|---:|---|
| US017 | H1 | 5 | 0 | 5 of 5 | At least 75% find a relevant idea using the category filter |
| US021 | H2 | 5 | 0 | 5 of 5 | At least 80% submit feedback without help |
| US023 | H3 | 5 | 0 | 5 of 5 | At least 15% open a student profile without being asked |

## Results per participant

| Participant | Story | Session | Observed | Recorded facts |
|---|---|---|---|---|
| Beatriz Olmedo | US017 | complete | yes | categories filtered: 1; opened after filter: yes |
| Ricardo Navas | US017 | complete | yes | categories filtered: 1; opened after filter: yes |
| Inés Quiroga | US017 | complete | yes | categories filtered: 1; opened after filter: yes |
| Tomás Berenguer | US017 | complete | yes | categories filtered: 1; opened after filter: yes |
| Helena Duarte | US017 | complete | yes | categories filtered: 1; opened after filter: yes |
| Beatriz Olmedo | US021 | complete | yes | public: 1; private: 1 |
| Ricardo Navas | US021 | complete | yes | public: 1; private: 1 |
| Inés Quiroga | US021 | complete | yes | public: 1; private: 1 |
| Tomás Berenguer | US021 | complete | yes | public: 1; private: 1 |
| Helena Duarte | US021 | complete | yes | public: 1; private: 1 |
| Beatriz Olmedo | US023 | complete | yes | unprompted profiles: 1; skill filter used: no; followed: 1 |
| Ricardo Navas | US023 | complete | yes | unprompted profiles: 1; skill filter used: no; followed: 1 |
| Inés Quiroga | US023 | complete | yes | unprompted profiles: 1; skill filter used: no; followed: 1 |
| Tomás Berenguer | US023 | complete | yes | unprompted profiles: 1; skill filter used: no; followed: 1 |
| Helena Duarte | US023 | complete | yes | unprompted profiles: 1; skill filter used: no; followed: 1 |

## Problems seen (from the request log)

- None recorded.

## Simulated difficulties

- Beatriz Olmedo (US017): The idea pages provided no actual impact figures, collaborators, or feedback.
- Ricardo Navas (US017): The descriptions were brief, and neither idea had collaborators or feedback yet.
- Inés Quiroga (US017): The ideas had brief descriptions and no collaborators or feedback, so it was difficult to judge their progress or potential.
- Tomás Berenguer (US017): The descriptions did not give enough detail to assess the ideas fully.
- Tomás Berenguer (US017): Neither idea had collaborators or feedback yet.
- Helena Duarte (US017): The descriptions were brief, and neither idea had collaborators or feedback yet.
- Beatriz Olmedo (US021): The account does not describe how easy or difficult the feedback process was.
- Beatriz Olmedo (US023): The idea page did not provide savings or cost figures.
- Beatriz Olmedo (US023): I did not establish whether students could be searched by skill.
- Ricardo Navas (US023): Paula's project page offered little detail.
- Ricardo Navas (US023): I saw Python listed on Adrián's profile, but my experience does not establish how easy it is to search for students by skill.
- Inés Quiroga (US023): No puedo valorar si era fácil buscar estudiantes por habilidad con la información que recuerdo.
- Inés Quiroga (US023): Necesitaba más información sobre la validación del prototipo y sus próximos pasos.
- Tomás Berenguer (US023): I cannot tell from this experience how easy it was to find students by skill.
- Tomás Berenguer (US023): Paula’s teaching approach, testing and student-data protection needed more explanation.
- Helena Duarte (US023): Sara’s page did not provide details about project progress, student demand or safeguards.
- Helena Duarte (US023): I saw Paula’s skill on her profile, but did not establish whether students could be searched by skill.

## Beatriz Olmedo

- Background (invented): Runs a small climate fund and reviews dozens of proposals a week.
- Temperament (invented): Direct; looks for numbers.

### US017 (H1): Investors find ideas with the category filter

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find the ideas in Sustainability. Open the idea that interests you most and read its details. Then go back to all the ideas and look for one in a different sector.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** categories filtered: 1; opened after filter: yes

**Actions (from the request log)**

1. GET `/` (category) -> 200 `/`
2. GET `/ideas/12/` -> 200 `/ideas/12/`
3. GET `/` -> 200 `/`
4. GET `/ideas/4/` -> 200 `/ideas/4/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 4
- Did you find an idea relevant to your interests? Yes. Campus composting network is relevant to my climate fund because it proposes measuring kilos of organic waste diverted from landfill.
- What information would you need to decide whether to contact the student? I would need actual or estimated kilos diverted, costs, expected emissions impact, evidence of a pilot, and the student’s plans and funding needs.
- What would you change or add to the platform? I would add structured fields for impact metrics, costs, project stage, funding needs, and evidence from pilots, along with a clear way to contact the student.
- Difficulty: The idea pages provided no actual impact figures, collaborators, or feedback.
- Reasons: The Sustainability filter made it easy to find a relevant idea. I would not decide to contact the student without more evidence and financial detail.

### US021 (H2): Investors leave public and private feedback

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find an idea that interests you and leave a public comment with one suggestion for the student. Then leave a private comment with a question or criticism you would not want to post publicly.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** public: 1; private: 1

**Actions (from the request log)**

1. GET `/ideas/12/` -> 200 `/ideas/12/`
2. POST `/ideas/12/feedback/` -> 200 `/ideas/12/`
3. POST `/ideas/12/feedback/` -> 200 `/ideas/12/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 3
- Was leaving feedback easy? I posted both public and private feedback, but I can't judge how easy the process was from the account.
- Did the private option make you more willing to give detailed suggestions? The private option let me ask a detailed financial question, though I can't say whether it made me more willing to do so.
- What would make you give more feedback? I would give more feedback if the proposal included cost-per-tonne figures, including labour and transport, and a comparison with current disposal costs.
- Difficulty: The account does not describe how easy or difficult the feedback process was.
- Reasons: I gave feedback because the project aims to divert cafeteria waste from landfill. I asked for financial figures because I couldn't assess its sustainability without them.

### US023 (H3): Investors look for an idea and its author

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Look for an idea you would consider supporting and decide whether you would like to contact its author. Do whatever you would really do, and stop when you would leave. / Continue your session. Find a student who knows Energy modelling and follow them.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** unprompted profiles: 1; skill filter used: no; followed: 1

**Actions (from the request log)**

1. GET `/ideas/21/` -> 200 `/ideas/21/`
2. GET `/accounts/students/5/profile/` -> 200 `/accounts/students/5/profile/`
3. GET `/ideas/21/` -> 200 `/ideas/21/`
4. POST `/ideas/21/feedback/` -> 200 `/ideas/21/`
5. GET `/accounts/students/` -> 200 `/accounts/students/`
6. GET `/accounts/students/5/profile/` -> 200 `/accounts/students/5/profile/`
7. POST `/accounts/students/5/follow/` -> 200 `/accounts/students/5/profile/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 3
- Was the information about the student useful to decide? Partly. Marina’s energy engineering background, energy lab experience, Energy modelling skill, and heat-loss map were relevant, but they were not enough to assess the investment.
- Could you easily find students by skill? I can’t tell. I saw Energy modelling listed on Marina’s profile, but I did not establish whether I could find students by skill.
- What information about the student was missing? I wanted evidence of a building pilot, measured energy savings, installation and hardware costs per room, expected payback, and details on handling timetable changes and occupant comfort.
- Difficulty: The idea page did not provide savings or cost figures.
- Difficulty: I did not establish whether students could be searched by skill.
- Reasons: I contacted Marina privately because her background and approach were relevant, but the page lacked the numbers I needed to assess the opportunity. I followed her, but my experience did not establish whether finding students by skill was easy.


## Ricardo Navas

- Background (invented): Former software founder, now a business angel.
- Temperament (invented): Quick; used to trying new products.

### US017 (H1): Investors find ideas with the category filter

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find the ideas in Technology. Open the idea that interests you most and read its details. Then go back to all the ideas and look for one in a different sector.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** categories filtered: 1; opened after filter: yes

**Actions (from the request log)**

1. GET `/` (category) -> 200 `/`
2. GET `/ideas/3/` -> 200 `/ideas/3/`
3. GET `/` -> 200 `/`
4. GET `/ideas/16/` -> 200 `/ideas/16/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 4
- Did you find an idea relevant to your interests? Yes. Sara Ito’s AI study buddy interested me because it applies AI to a focused learning problem.
- What information would you need to decide whether to contact the student? I’d want to know the project’s stage, see a demo, understand how accurately it solves exercises and uses course materials, and learn whether students have tested it. I’d also want to know what Sara is looking for from an investor.
- What would you change or add to the platform? I’d add structured fields for project stage, demos, student testing, and what kind of support the founder is seeking.
- Difficulty: The descriptions were brief, and neither idea had collaborators or feedback yet.
- Reasons: I could filter ideas by sector and open projects that interested me. The short descriptions and lack of feedback left me without enough evidence to decide whether to contact a student.

### US021 (H2): Investors leave public and private feedback

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find an idea that interests you and leave a public comment with one suggestion for the student. Then leave a private comment with a question or criticism you would not want to post publicly.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** public: 1; private: 1

**Actions (from the request log)**

1. GET `/ideas/2/` -> 200 `/ideas/2/`
2. POST `/ideas/2/feedback/` -> 200 `/ideas/2/`
3. POST `/ideas/2/feedback/` -> 200 `/ideas/2/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 5
- Was leaving feedback easy? Yes. I submitted both comments, and the page confirmed them.
- Did the private option make you more willing to give detailed suggestions? Yes. The private option made me more comfortable asking a candid question about differentiation and who would pay.
- What would make you give more feedback? I’d give more feedback if founders responded to questions and shared what they did with suggestions.
- Reasons: I thought a small pilot could help test whether the idea improves equipment use. I asked privately about differentiation and payment because those are important questions for a potential investor.

### US023 (H3): Investors look for an idea and its author

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Look for an idea you would consider supporting and decide whether you would like to contact its author. Do whatever you would really do, and stop when you would leave. / Continue your session. Find a student who knows Python and follow them.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** unprompted profiles: 1; skill filter used: no; followed: 1

**Actions (from the request log)**

1. GET `/ideas/25/` -> 200 `/ideas/25/`
2. GET `/accounts/students/9/profile/` -> 200 `/accounts/students/9/profile/`
3. GET `/` -> 200 `/`
4. GET `/ideas/25/` -> 200 `/ideas/25/`
5. POST `/ideas/25/feedback/` -> 200 `/ideas/25/`
6. GET `/accounts/students/` -> 200 `/accounts/students/`
7. GET `/accounts/students/6/profile/` -> 200 `/accounts/students/6/profile/`
8. POST `/accounts/students/6/follow/` -> 200 `/accounts/students/6/profile/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 3
- Was the information about the student useful to decide? Yes. Paula's data science and peer tutoring experience made her project worth discussing. Adrián's skills, internship and project experience were also useful.
- Could you easily find students by skill? I found Python listed among Adrián's skills, but I can't say whether it was easy to find students by skill generally.
- What information about the student was missing? For Paula, I wanted to know whether students had tried the prototype, what results she had seen, who might pay for it and whether there was a demo.
- Difficulty: Paula's project page offered little detail.
- Difficulty: I saw Python listed on Adrián's profile, but my experience does not establish how easy it is to search for students by skill.
- Reasons: I contacted Paula because her background and the adaptive practice idea seemed worth exploring, although I needed more evidence. I followed Adrián after seeing his Python skill and relevant software experience.


## Inés Quiroga

- Background (invented): Hospital innovation manager, not comfortable with new websites.
- Temperament (invented): Careful; reads instructions twice.

### US017 (H1): Investors find ideas with the category filter

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find the ideas in Health. Open the idea that interests you most and read its details. Then go back to all the ideas and look for one in a different sector.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** categories filtered: 1; opened after filter: yes

**Actions (from the request log)**

1. GET `/` (category) -> 200 `/`
2. GET `/ideas/7/` -> 200 `/ideas/7/`
3. GET `/` -> 200 `/`
4. GET `/ideas/18/` -> 200 `/ideas/18/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 4
- Did you find an idea relevant to your interests? Yes. Sara Ito’s “Peer support for exam stress” interested me because of student mental health, and Daniel Ruiz’s “Accessible campus map” interested me because of accessibility.
- What information would you need to decide whether to contact the student? I would need to know what stage the idea is at, whether it has been tested, who is involved, what support or funding the student needs, and how to contact them. For the peer-support idea, I would also want to understand volunteer training, privacy and safeguarding.
- What would you change or add to the platform? I would add more detail about each idea’s progress, team, evidence, support needed and contact options. Feedback or updates from the student would also help me decide whether to get in touch.
- Difficulty: The ideas had brief descriptions and no collaborators or feedback, so it was difficult to judge their progress or potential.
- Reasons: I found two ideas relevant to my interests and could read their descriptions. I did not contact either student because I would need more information to assess the ideas first.

### US021 (H2): Investors leave public and private feedback

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find an idea that interests you and leave a public comment with one suggestion for the student. Then leave a private comment with a question or criticism you would not want to post publicly.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** public: 1; private: 1

**Actions (from the request log)**

1. GET `/ideas/7/` -> 200 `/ideas/7/`
2. POST `/ideas/7/feedback/` -> 200 `/ideas/7/`
3. POST `/ideas/7/feedback/` -> 200 `/ideas/7/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 4
- Was leaving feedback easy? Yes, leaving feedback seemed straightforward; the page confirmed both submissions.
- Did the private option make you more willing to give detailed suggestions? Yes. The private option made me more comfortable asking a detailed question about a sensitive safety issue.
- What would make you give more feedback? Clear confirmation that private feedback stays private, and a response from the project team, would encourage me to give more feedback.
- Reasons: I submitted a public suggestion and a private question because I was concerned about student safety. The page confirmed both submissions and marked the question as private.

### US023 (H3): Investors look for an idea and its author

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Look for an idea you would consider supporting and decide whether you would like to contact its author. Do whatever you would really do, and stop when you would leave. / Continue your session. Find a student who knows UX design and follow them.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** unprompted profiles: 1; skill filter used: no; followed: 1

**Actions (from the request log)**

1. GET `/ideas/24/` -> 200 `/ideas/24/`
2. GET `/accounts/students/8/profile/` -> 200 `/accounts/students/8/profile/`
3. GET `/ideas/24/` -> 200 `/ideas/24/`
4. POST `/ideas/24/feedback/` -> 200 `/ideas/24/`
5. GET `/accounts/students/` -> 200 `/accounts/students/`
6. GET `/accounts/students/7/profile/` -> 200 `/accounts/students/7/profile/`
7. POST `/accounts/students/7/follow/` -> 200 `/accounts/students/7/profile/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 3
- Was the information about the student useful to decide? Sí. Saber que Iker estudia ingeniería biomédica y ha realizado prácticas de innovación hospitalaria me ayudó a considerar su proyecto.
- Could you easily find students by skill? Vi que Noa tenía UX design entre sus habilidades, pero no puedo decir si era fácil encontrar estudiantes mediante una búsqueda por habilidad.
- What information about the student was missing? Me faltaba saber qué problemas respiratorios detecta el prototipo, cómo se ha validado y cuáles son sus próximos pasos.
- Difficulty: No puedo valorar si era fácil buscar estudiantes por habilidad con la información que recuerdo.
- Difficulty: Necesitaba más información sobre la validación del prototipo y sus próximos pasos.
- Reasons: Contacté a Iker porque su proyecto podría interesar al ámbito hospitalario, pero necesitaba más información antes de decidir si apoyarlo. Seguí a Noa por su habilidad en UX design y su enfoque en productos inclusivos.


## Tomás Berenguer

- Background (invented): Retired head teacher mentoring education start-ups.
- Temperament (invented): Patient; takes time with each page.

### US017 (H1): Investors find ideas with the category filter

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find the ideas in Education. Open the idea that interests you most and read its details. Then go back to all the ideas and look for one in a different sector.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** categories filtered: 1; opened after filter: yes

**Actions (from the request log)**

1. GET `/` (category) -> 200 `/`
2. GET `/ideas/10/` -> 200 `/ideas/10/`
3. GET `/` -> 200 `/`
4. GET `/ideas/11/` -> 200 `/ideas/11/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 4
- Did you find an idea relevant to your interests? Yes. Daniel Ruiz’s Virtual lab simulations interested me because students could practise before a real lab session and repeat experiments at home.
- What information would you need to decide whether to contact the student? I would want to know how far Daniel has developed the idea, which students and courses it is intended for, how the simulations would support learning, and what kind of help or investment he is seeking. I would also like to see a demonstration or early feedback from teachers and students.
- What would you change or add to the platform? I would add space for students to explain their progress, what support they need and how they would like to be contacted. Demonstrations and feedback from potential users would also help me assess an idea.
- Difficulty: The descriptions did not give enough detail to assess the ideas fully.
- Difficulty: Neither idea had collaborators or feedback yet.
- Reasons: I explored ideas relevant to education and opened two that interested me. I would need more evidence and detail before deciding whether to contact a student.

### US021 (H2): Investors leave public and private feedback

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find an idea that interests you and leave a public comment with one suggestion for the student. Then leave a private comment with a question or criticism you would not want to post publicly.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** public: 1; private: 1

**Actions (from the request log)**

1. GET `/ideas/10/` -> 200 `/ideas/10/`
2. POST `/ideas/10/feedback/` -> 200 `/ideas/10/`
3. POST `/ideas/10/feedback/` -> 200 `/ideas/10/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 4
- Was leaving feedback easy? Yes, leaving feedback seemed straightforward; both submissions were confirmed.
- Did the private option make you more willing to give detailed suggestions? I can’t say for certain, but I did use the private option to raise a detailed concern about safety and misplaced confidence.
- What would make you give more feedback? Seeing how Daniel responds to the suggestions and addresses the validation of the simulations would encourage me to give more feedback.
- Reasons: I was interested in helping students prepare for practical sessions and suggested a pilot publicly. I raised the safety concern privately because accurate simulations are especially important for chemistry procedures.

### US023 (H3): Investors look for an idea and its author

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Look for an idea you would consider supporting and decide whether you would like to contact its author. Do whatever you would really do, and stop when you would leave. / Continue your session. Find a student who knows Biomedical devices and follow them.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** unprompted profiles: 1; skill filter used: no; followed: 1

**Actions (from the request log)**

1. GET `/ideas/25/` -> 200 `/ideas/25/`
2. GET `/accounts/students/9/profile/` -> 200 `/accounts/students/9/profile/`
3. GET `/ideas/25/` -> 200 `/ideas/25/`
4. POST `/ideas/25/feedback/` -> 200 `/ideas/25/`
5. GET `/accounts/students/` -> 200 `/accounts/students/`
6. GET `/accounts/students/8/profile/` -> 200 `/accounts/students/8/profile/`
7. POST `/accounts/students/8/follow/` -> 200 `/accounts/students/8/profile/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 3
- Was the information about the student useful to decide? Yes. Paula’s profile and prototype were useful in deciding that I would consider supporting her idea. Iker’s profile also showed his biomedical devices skill and relevant experience.
- Could you easily find students by skill? I saw Biomedical devices listed as a skill on Iker’s profile, but I cannot say whether it was easy to find students by skill.
- What information about the student was missing? I wanted to know how Paula’s prototype identifies misconceptions and chooses exercises, whether it has been tested with students or teachers, what she has learned, and how she handles student data.
- Difficulty: I cannot tell from this experience how easy it was to find students by skill.
- Difficulty: Paula’s teaching approach, testing and student-data protection needed more explanation.
- Reasons: I contacted Paula because her idea showed potential for personalised learning, though I wanted more information before deciding on support. I followed Iker after seeing his relevant skill and experience, and the site confirmed the follow.


## Helena Duarte

- Background (invented): Corporate venture analyst in banking.
- Temperament (invented): Methodical; goes through pages in order.

### US017 (H1): Investors find ideas with the category filter

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find the ideas in Finance. Open the idea that interests you most and read its details. Then go back to all the ideas and look for one in a different sector.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** categories filtered: 1; opened after filter: yes

**Actions (from the request log)**

1. GET `/` (category) -> 200 `/`
2. GET `/ideas/15/` -> 200 `/ideas/15/`
3. GET `/` -> 200 `/`
4. GET `/ideas/18/` -> 200 `/ideas/18/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 4
- Did you find an idea relevant to your interests? Yes. Sara Ito’s Micro-investment club for students was relevant to my interest in finance and investment education, particularly its use of simulated portfolios before real money.
- What information would you need to decide whether to contact the student? I would need to know who the platform is intended for, how it would work, what stage it has reached, and how it would handle regulation and risks when real money is involved. I would also want to understand the business model and what kind of support Sara is seeking.
- What would you change or add to the platform? I would add structured sections for the idea’s stage, target users, business model, regulatory considerations and the support the student is seeking. Progress updates and feedback would also help potential collaborators and investors assess an idea.
- Difficulty: The descriptions were brief, and neither idea had collaborators or feedback yet.
- Reasons: I found a finance idea that interested me and reviewed its description, as well as an idea in Social impact. The limited detail and lack of feedback made it difficult to judge whether I would contact either student.

### US021 (H2): Investors leave public and private feedback

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Find an idea that interests you and leave a public comment with one suggestion for the student. Then leave a private comment with a question or criticism you would not want to post publicly.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** public: 1; private: 1

**Actions (from the request log)**

1. GET `/ideas/16/` -> 200 `/ideas/16/`
2. POST `/ideas/16/feedback/` -> 200 `/ideas/16/`
3. POST `/ideas/16/feedback/` -> 200 `/ideas/16/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 4
- Was leaving feedback easy? Yes. I submitted both public and private feedback, and the site confirmed both submissions.
- Did the private option make you more willing to give detailed suggestions? Yes. The private option made me more comfortable raising detailed concerns about failed projects, misuse of funds, and legal obligations.
- What would make you give more feedback? A response from the project creator to my questions and suggestions would encourage me to give more feedback.
- Reasons: The funding model interested me, so I offered a public suggestion for a small pilot. I used the private option to ask about financial and regulatory risks, and the site marked that question as private.

### US023 (H3): Investors look for an idea and its author

Instruction: We are testing the platform, not you: there are no wrong answers. You are already signed in and your session starts on the home page. Look for an idea you would consider supporting and decide whether you would like to contact its author. Do whatever you would really do, and stop when you would leave. / Continue your session. Find a student who knows Data analysis and follow them.

**Session:** complete

**Counted behaviour observed:** yes

**Recorded facts:** unprompted profiles: 1; skill filter used: no; followed: 1

**Actions (from the request log)**

1. GET `/ideas/16/` -> 200 `/ideas/16/`
2. GET `/accounts/students/4/profile/` -> 200 `/accounts/students/4/profile/`
3. GET `/` -> 200 `/`
4. GET `/ideas/15/` -> 200 `/ideas/15/`
5. POST `/ideas/15/feedback/` -> 200 `/ideas/15/`
6. GET `/accounts/students/` -> 200 `/accounts/students/`
7. GET `/accounts/students/9/profile/` -> 200 `/accounts/students/9/profile/`
8. POST `/accounts/students/9/follow/` -> 200 `/accounts/students/9/profile/`

**Problems seen**

- None recorded.

**Simulated opinion**

- Ease (simulated, 1-5): 3
- Was the information about the student useful to decide? Yes, partly. Sara’s idea and Paula’s skills and portfolio were useful, but they were not enough for a full investment decision.
- Could you easily find students by skill? I found Paula’s Data analysis skill on her profile, but I cannot say whether it was easy to find students by skill.
- What information about the student was missing? Sara’s project page lacked details about its stage, tested demand, investor protection and regulation before real-money investing.
- Difficulty: Sara’s page did not provide details about project progress, student demand or safeguards.
- Difficulty: I saw Paula’s skill on her profile, but did not establish whether students could be searched by skill.
- Reasons: I contacted Sara because the simulation-first approach interested me, but I needed more information before considering support. I followed Paula because her profile listed Data analysis as a skill and included a relevant portfolio project.

