"""The six experiment stories: prepared state, instructions and participants."""
import json
from dataclasses import dataclass

from .browser import BrowserSession
from .personas import INVESTORS, PASSWORD, STUDENTS

INTRO = ("We are testing the platform, not you: there are no wrong answers. "
         "You are already signed in and your session starts on the home page. ")
SAMPLE_IDEA = ("title 'Refill stations on campus'; description 'Water refill points that show how many "
               "plastic bottles each school has avoided.'; category Sustainability")
PROJECT_NEED = ("You have a sustainability prototype that lowers energy use in university buildings, and you "
                "need funding and mentoring. ")
# Fixed before any run: the interests that match the US035 project need.
MATCHING_INTERESTS = {"sustainability", "clean energy"}
PUBLIC_COMMENT = "Interesting idea. Who would pay for it, and how much?"
PRIVATE_COMMENT = "The description does not explain what makes this different from existing solutions."


def matches_need(investor):
    return bool(MATCHING_INTERESTS & {i.strip().casefold() for i in investor.interests.split(",")})


def sign_up(base_url, persona):
    session = BrowserSession(base_url, password=PASSWORD, max_requests=100)
    session.post_raw("/accounts/signup/", [
        ("name", persona.name), ("email", persona.email), ("role", persona.role),
        ("password1", PASSWORD), ("password2", PASSWORD)])
    if session.url.endswith("/signup/"):
        raise RuntimeError(f"Could not prepare {persona.name}: {session.page.errors}")
    return session


def _saved(session, path, what):
    """A rejected form renders its own page again instead of redirecting."""
    if session.url.endswith(path) and session.page.errors:
        raise RuntimeError(f"Could not prepare {what}: {session.page.errors}")


def _option(session, path, field_name, label):
    session.open(path)
    for form in session.page.forms:
        for field in form["fields"]:
            if field["name"] == field_name:
                return next(o["value"] for o in field["options"] if o["label"] == label)
    raise RuntimeError(f"{field_name} was not found on {path}")


def _student_profile(session, persona):
    path = "/accounts/profile/"
    session.post_raw(path, [
        ("bio", persona.bio), ("skills", _option(session, path, "skills", persona.skill)),
        ("portfolio_projects", json.dumps([{"title": persona.project}])),
        ("experience", json.dumps([{"role": persona.experience}]))])
    _saved(session, path, f"profile of {persona.name}")


def _publish(session, persona):
    path = "/ideas/new/"
    session.post_raw(path, [
        ("title", persona.idea_title), ("description", persona.idea_description),
        ("category", _option(session, path, "category", persona.idea_category)),
        ("development_stage", "prototype")])
    _saved(session, path, f"idea of {persona.name}")
    session.open("/")
    return next(link["href"] for link in session.page.links if persona.idea_title in link["text"])


def prepare_accounts(base_url, students=False, investors=False):
    return {p.slug: sign_up(base_url, p)
            for p in (STUDENTS if students else []) + (INVESTORS if investors else [])}


def prepare_us016(base_url):
    prepare_accounts(base_url, students=True)


def prepare_investors(base_url):
    prepare_accounts(base_url, investors=True)


def prepare_us022(base_url):
    sessions = prepare_accounts(base_url, students=True, investors=True)
    reviewer = sessions[INVESTORS[0].slug]
    for student in STUDENTS:
        path = _publish(sessions[student.slug], student)
        for text, private in ((PUBLIC_COMMENT, False), (PRIVATE_COMMENT, True)):
            reviewer.open(path)
            number = next(i for i, form in enumerate(reviewer.page.forms, 1)
                          if any(f["name"] == "is_private" for f in form["fields"]))
            reviewer.submit(number, {"text": text, "is_private": private})


def prepare_us023(base_url):
    sessions = prepare_accounts(base_url, students=True, investors=True)
    for student in STUDENTS:
        _student_profile(sessions[student.slug], student)
        _publish(sessions[student.slug], student)


def prepare_us035(base_url):
    sessions = prepare_accounts(base_url, students=True, investors=True)
    path = "/accounts/investors/me/edit/"
    for investor in INVESTORS:
        session = sessions[investor.slug]
        session.post_raw(path, [
            ("bio", investor.bio), ("interest_names", investor.interests), ("experience", investor.experience),
            ("past_projects", investor.project), ("support_offers", investor.support)])
        _saved(session, path, f"profile of {investor.name}")


@dataclass(frozen=True)
class Experiment:
    story: str
    hypothesis: str
    title: str
    participants: tuple
    prepare: object
    steps: tuple
    questions: tuple
    criterion: str
    seed_ideas: bool = False
    optional: bool = False  # runs only when named with --only


EXPERIMENTS = [
    Experiment(
        "US016", "H1", "Students publish a sample idea", tuple(STUDENTS), prepare_us016,
        (INTRO + f"Publish this idea: {SAMPLE_IDEA}.",),
        ("What was difficult?", "What would you change?"),
        "At least 80% publish the sample idea without help in less than 3 minutes"),
    Experiment(
        "US017", "H1", "Investors find ideas with the category filter", tuple(INVESTORS), prepare_investors,
        (INTRO + "Find the ideas in {sector}. Open the idea that interests you most and read its details. "
                 "Then go back to all the ideas and look for one in a different sector.",),
        ("Did you find an idea relevant to your interests?",
         "What information would you need to decide whether to contact the student?",
         "What would you change or add to the platform?"),
        "At least 75% find a relevant idea using the category filter", seed_ideas=True),
    Experiment(
        "US021", "H2", "Investors leave public and private feedback", tuple(INVESTORS), prepare_investors,
        (INTRO + "Find an idea that interests you and leave a public comment with one suggestion for the student. "
                 "Then leave a private comment with a question or criticism you would not want to post publicly.",),
        ("Was leaving feedback easy?", "Did the private option make you more willing to give detailed suggestions?",
         "What would make you give more feedback?"),
        "At least 80% submit feedback without help", seed_ideas=True),
    Experiment(
        "US022", "H2", "Students return to an idea with feedback", tuple(STUDENTS), prepare_us022,
        (INTRO + "You published this idea last week: '{idea_title}'. Have a look at it. "
                 "Do whatever you would really do, and stop when you would leave.",),
        ("What did you notice, and was it useful?", "Would you change your idea? Why, or why not?",
         "What would make you answer someone's comment?"),
        "At least 20% reply or edit their idea after reading the feedback"),
    Experiment(
        "US022-guided", "H2", "Students answer feedback and edit their idea (guided task)", tuple(STUDENTS), prepare_us022,
        (INTRO + "You published this idea last week: '{idea_title}'. Read the feedback it has received, reply to it, "
                 "and edit the idea to take the feedback into account.",),
        ("Was it easy to reply to the feedback?", "Was it easy to edit the idea?", "What would you change?"),
        "None: the task asks for the edit, so this measures whether it can be done, not whether students choose to",
        optional=True),
    Experiment(
        "US023", "H3", "Investors look for an idea and its author", tuple(INVESTORS), prepare_us023,
        (INTRO + "Look for an idea you would consider supporting and decide whether you would like to contact "
                 "its author. Do whatever you would really do, and stop when you would leave.",
         "Continue your session. Find a student who knows {skill} and follow them."),
        ("Was the information about the student useful to decide?", "Could you easily find students by skill?",
         "What information about the student was missing?"),
        "At least 15% open a student profile without being asked", seed_ideas=True),
    Experiment(
        "US035", "H4", "Students look for a suitable investor", tuple(STUDENTS), prepare_us035,
        (INTRO + PROJECT_NEED + "Look for an investor who suits your project and decide whether to contact them. "
                 "Do whatever you would really do, and stop when you would leave.",),
        ("Did you find a suitable investor? Who?", "How easy was it to find and contact them?",
         "What was missing?"),
        "At least 20% contact an investor whose expertise matches their project"),
]


def instructions(experiment, persona):
    index = [p.slug for p in experiment.participants].index(persona.slug)
    return [step.format(sector=persona.sector, idea_title=persona.idea_title, skill=STUDENTS[index].skill)
            for step in experiment.steps]
