import importlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock
from urllib.request import urlopen

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import SimpleTestCase

from accounts.models import InvestorProfile, Skill, StudentProfile
from ideas.models import Category, Feedback, Idea
from simulation import experiments, personas, reports
from simulation.__main__ import main
from simulation.browser import BrowserSession, PageParser, Refused
from simulation.metrics import outcome
from simulation.runner import run
from simulation.server import ROOT, running_app

BY_STORY = {e.story: e for e in experiments.EXPERIMENTS}


def entry(method, path, status=200, redirect=None, final=None, final_status=200, step=1, **kwargs):
    return {"event": "request", "method": method, "path": path, "query": kwargs.get("query", {}),
            "values": kwargs.get("values", {}), "status": status, "redirect": redirect,
            "final_path": final or redirect or path, "final_status": final_status,
            "errors": kwargs.get("errors", []), "step": step}


class PersonaTests(SimpleTestCase):
    """Criterion 1: participants."""

    def test_five_students_and_five_investors_with_distinct_fictional_identities(self):
        self.assertEqual((len(personas.STUDENTS), len(personas.INVESTORS)), (5, 5))
        self.assertEqual(len({p.name for p in personas.PERSONAS}), 10)
        self.assertEqual(len({p.email for p in personas.PERSONAS}), 10)
        for persona in personas.PERSONAS:
            self.assertTrue(persona.email.endswith(".example"))

    def test_no_persona_is_a_team_member(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for persona in personas.PERSONAS:
            self.assertNotIn(persona.name, readme)


class NeutralPersonaTests(SimpleTestCase):
    def test_temperaments_do_not_decide_the_measured_behaviour(self):
        pattern = r"stranger|contact|repl|feedback|critici|comment|biograph|profile|people|optional|gives? up|leaves"
        for persona in personas.PERSONAS:
            self.assertIsNone(re.search(pattern, persona.temperament, re.I), persona.name)


class PromptTests(SimpleTestCase):
    def test_unprompted_tasks_do_not_reveal_the_measured_behaviour(self):
        student, investor = personas.STUDENTS[0], personas.INVESTORS[0]
        hidden = {
            "US022": (student, r"feedback|comment|reply|edit|notification"),
            "US023": (investor, r"profile"),
            "US035": (student, r"profile|chat|message|filter"),
        }
        for story, (persona, pattern) in hidden.items():
            first = experiments.instructions(BY_STORY[story], persona)[0]
            self.assertIsNone(re.search(pattern, first, re.I), f"{story}: {first}")

    def test_us035_gives_every_student_the_same_need(self):
        need = {experiments.instructions(BY_STORY["US035"], p)[0] for p in personas.STUDENTS}
        self.assertEqual(len(need), 1)

    def test_some_but_not_all_investors_match_the_need(self):
        matching = [p for p in personas.INVESTORS if experiments.matches_need(p)]
        self.assertTrue(0 < len(matching) < 5)


class IsolationTests(SimpleTestCase):
    """Criterion 3: isolation."""

    def test_settings_use_their_own_database_and_media(self):
        simulated = importlib.import_module("simulation.settings")
        self.assertNotEqual(simulated.DATABASES["default"]["NAME"], settings.BASE_DIR / "db.sqlite3")
        self.assertIn(".data", str(simulated.DATABASES["default"]["NAME"]))
        self.assertNotEqual(simulated.MEDIA_ROOT, settings.BASE_DIR / "media")
        self.assertEqual(simulated.ALLOWED_HOSTS, ["127.0.0.1"])

    def test_server_is_local_and_stops_after_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                with running_app(Path(folder) / "app") as base_url:
                    self.assertTrue(base_url.startswith("http://127.0.0.1:"))
                    with urlopen(base_url + "/accounts/login/") as response:
                        self.assertEqual(response.status, 200)
                    self.assertTrue((Path(folder) / "app" / "db.sqlite3").exists())
                    raise ValueError
            with self.assertRaises(OSError):
                urlopen(base_url, timeout=2)

    def test_credentials_are_not_passed_to_the_server(self):
        from simulation.server import _environment
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "x"}):
            self.assertNotIn("ANTHROPIC_API_KEY", _environment("/tmp/x"))

    def test_remote_servers_are_refused(self):
        with self.assertRaises(Refused):
            BrowserSession("https://example.com")


class PageParserTests(SimpleTestCase):
    def test_textarea_errors_and_named_buttons(self):
        page = PageParser()
        page.feed('<form method="post"><label for="t">Text</label><textarea id="t" name="text">\nHi</textarea>'
                  '<div class="invalid-feedback">Enter text.</div>'
                  '<button name="action" value="accept">Accept</button></form>')
        self.assertEqual(page.forms[0]["fields"][0]["value"], "Hi")
        self.assertEqual(page.label_for(page.forms[0]["fields"][0]), "Text")
        self.assertEqual(page.errors, ["Enter text."])
        self.assertEqual(page.forms[0]["buttons"], [("action", "accept", "Accept")])


class FormToolTests(SimpleTestCase):
    """Needs requirements-simulation.txt; skipped in CI."""

    def test_form_fields_are_explicit_in_the_tool_schema(self):
        try:
            from simulation.crew import _FormInput, field_values
        except ImportError:
            self.skipTest("CrewAI is not installed")
        self.assertIn("FieldValue", json.dumps(_FormInput.model_json_schema()["properties"]["values"]))
        self.assertEqual(
            field_values([{"name": "title", "value": "A"}, {"name": "s", "value": "x"}, {"name": "s", "value": "y"}]),
            {"title": "A", "s": ["x", "y"]})


class LiveCase(StaticLiveServerTestCase):
    def setUp(self):
        for name in personas.SKILLS:
            Skill.objects.get_or_create(name=name)
        # Live server tests flush the categories that migrations create.
        for name in ("Technology", "Health", "Education", "Sustainability", "Finance", "Social impact", "Other"):
            Category.objects.get_or_create(name=name)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def logged(self, session):
        session.log_path = self.folder / "log.jsonl"
        session.context = {"story": "X", "persona": "x", "step": 1}
        return session

    def entries(self):
        return [json.loads(line) for line in (self.folder / "log.jsonl").read_text().splitlines()]


class RealApplicationTests(LiveCase):
    """Criterion 2: real application."""

    def test_both_roles_act_through_pages_and_forms(self):
        student = self.logged(BrowserSession(self.live_server_url, password=personas.PASSWORD))
        student.open("/accounts/signup/")
        number = next(i for i, f in enumerate(student.page.forms, 1)
                      if any(x["name"] == "password1" for x in f["fields"]))
        student.submit(number, {"name": "Test Student", "email": "t@sim.example", "role": "Student",
                                "password1": "MY_PASSWORD", "password2": "MY_PASSWORD"})
        self.assertTrue(get_user_model().objects.get(email="t@sim.example").is_student)
        self.assertNotIn(personas.PASSWORD, (self.folder / "log.jsonl").read_text())

        student.open("/ideas/new/")
        number = next(i for i, f in enumerate(student.page.forms, 1)
                      if any(x["name"] == "title" for x in f["fields"]))
        self.assertIn("Sustainability", student.render(200))
        student.submit(number, {"title": "", "description": "d", "category": "Sustainability"})
        self.assertFalse(Idea.objects.exists())
        self.assertTrue(self.entries()[-1]["errors"])
        student.submit(number, {"title": "Wind", "description": "d", "category": "Sustainability"})
        idea = Idea.objects.get()
        self.assertEqual(idea.category.name, "Sustainability")
        self.assertEqual(outcome("US016", self.entries()),
                         {"success": True, "published": 1, "rejected_submissions": 1})

        investor = experiments.sign_up(self.live_server_url, personas.INVESTORS[0])
        investor.open(f"/ideas/{idea.pk}/")
        number = next(i for i, f in enumerate(investor.page.forms, 1)
                      if any(x["name"] == "is_private" for x in f["fields"]))
        investor.submit(number, {"text": "Hello", "is_private": True})
        self.assertTrue(Feedback.objects.get().is_private)

    def test_outside_addresses_and_admin_are_refused_and_requests_are_limited(self):
        session = BrowserSession(self.live_server_url, max_requests=1)
        for target in ("https://example.com/", "//example.com/", "/admin/"):
            with self.assertRaises(Refused):
                session.open(target)
        session.open("/")
        self.assertIn("end of the session", session.open("/"))


class PreparationTests(LiveCase):
    def test_us022_every_student_has_the_same_two_comments(self):
        experiments.prepare_us022(self.live_server_url)
        self.assertEqual(Idea.objects.count(), 5)
        for idea in Idea.objects.all():
            comments = Feedback.objects.filter(idea=idea)
            self.assertEqual(sorted(comments.values_list("text", "is_private")), sorted(
                [(experiments.PUBLIC_COMMENT, False), (experiments.PRIVATE_COMMENT, True)]))

    def test_us023_students_have_a_complete_profile_and_an_idea(self):
        experiments.prepare_us023(self.live_server_url)
        self.assertEqual(StudentProfile.objects.count(), 5)
        for profile in StudentProfile.objects.all():
            self.assertTrue(profile.bio and profile.skills.exists())
            self.assertTrue(profile.portfolio_projects and profile.experience)
            self.assertTrue(profile.user.ideas.exists() if hasattr(profile.user, "ideas")
                            else Idea.objects.filter(owner=profile.user).exists())

    def test_us035_investors_have_profiles(self):
        experiments.prepare_us035(self.live_server_url)
        self.assertEqual(InvestorProfile.objects.count(), 5)
        for profile in InvestorProfile.objects.all():
            self.assertTrue(profile.interests.exists() and profile.support_offers)


class MetricsTests(SimpleTestCase):
    def test_failed_posts_and_sign_in_redirects_do_not_count(self):
        self.assertFalse(outcome("US016", [entry("POST", "/ideas/new/")])["success"])
        self.assertFalse(outcome("US016", [entry("POST", "/ideas/new/", 302, "/accounts/login/")])["success"])

    def test_no_actions(self):
        for story in BY_STORY:
            self.assertFalse(outcome(story, [])["success"])

    def test_us017_needs_an_idea_opened_after_filtering(self):
        opened = entry("GET", "/ideas/3/")
        chosen = entry("GET", "/", query={"category": "2"})
        self.assertFalse(outcome("US017", [opened, chosen])["success"])
        self.assertTrue(outcome("US017", [chosen, opened])["success"])

    def test_us021_needs_public_and_private(self):
        public = entry("POST", "/ideas/1/feedback/", 302, "/ideas/1/", values={"text": "a"})
        private = entry("POST", "/ideas/1/feedback/", 302, "/ideas/1/", values={"is_private": ["on"]})
        self.assertFalse(outcome("US021", [private, private])["success"])
        self.assertTrue(outcome("US021", [public, private])["success"])

    def test_us022_reply_or_edit(self):
        self.assertTrue(outcome("US022", [entry("POST", "/feedback/1/reply/", 302, "/ideas/1/")])["success"])
        self.assertTrue(outcome("US022", [entry("POST", "/ideas/1/edit/", 302, "/ideas/1/")])["success"])
        self.assertFalse(outcome("US022", [entry("GET", "/ideas/1/")])["success"])

    def test_us023_counts_profiles_only_before_the_prompted_step(self):
        self.assertFalse(outcome("US023", [entry("GET", "/accounts/students/1/profile/", step=2)])["success"])
        self.assertTrue(outcome("US023", [entry("GET", "/accounts/students/1/profile/")])["success"])

    def _contact(self, name, message_status=302):
        return [entry("POST", "/chat/start/", 302, "/chat/7/", values={"recipient": [name]}),
                entry("POST", "/chat/7/", message_status, "/chat/7/" if message_status == 302 else None)]

    def test_us035_needs_a_message_to_a_matching_investor(self):
        self.assertTrue(outcome("US035", self._contact("Beatriz Olmedo"))["success"])
        other = outcome("US035", self._contact("Helena Duarte"))
        self.assertFalse(other["success"])
        self.assertEqual(other["investors_contacted"], ["Helena Duarte"])
        self.assertFalse(outcome("US035", self._contact("Beatriz Olmedo", 200))["success"])
        self.assertFalse(outcome("US035", self._contact("Beatriz Olmedo")[:1])["success"])


class FakeRunner:
    def __init__(self, act):
        self.act, self.answered = act, []

    def answer(self, persona, accounts, questions):
        self.answered.append((persona.slug, len(accounts)))
        return {"completed": True, "ease": 4, "difficulties": ["A | pipe"], "answers": ["a", "b"],
                "reasons": "r"}, {}


class QuestionOrderTests(SimpleTestCase):
    """Needs requirements-simulation.txt; skipped in CI."""

    def test_the_acting_task_never_contains_the_questions(self):
        try:
            from simulation.crew import CrewRunner
        except ImportError:
            self.skipTest("CrewAI is not installed")
        tasks = []

        def kickoff(runner, agent, task):
            tasks.append((agent, task))
            return mock.Mock(raw="account", pydantic=None), {}

        session = mock.Mock(page=None)
        session.open.return_value = "home page"
        with mock.patch.object(CrewRunner, "_kickoff", kickoff), \
                mock.patch.dict(os.environ, {"OPENAI_API_KEY": "placeholder"}):
            runner = CrewRunner("openai/gpt-4o-mini")
            for experiment in experiments.EXPERIMENTS:
                persona = experiment.participants[0]
                for instruction in experiments.instructions(experiment, persona):
                    runner.act(persona, session, instruction)
                    agent, task = tasks[-1]
                    seen = task.description + task.expected_output + agent.backstory + agent.goal
                    for question in experiment.questions:
                        self.assertNotIn(question, seen)
                runner.answer(persona, ["account"], experiment.questions)
                agent, task = tasks[-1]
                self.assertEqual(agent.tools, [])
                for question in experiment.questions:
                    self.assertIn(question, task.description)


class RunTests(LiveCase):
    """Criteria 4 to 7: reports, synthetic label and partial failure."""

    def _run(self, stories, act, run_id="test"):
        @contextmanager
        def app(data_dir, seed_ideas, skills):
            # The real app starts empty for every participant.
            Idea.objects.all().delete()
            get_user_model().objects.all().delete()
            self.starts.append(data_dir)
            yield self.live_server_url

        self.starts = []
        get_user_model().objects.all().delete()
        with redirect_stdout(io.StringIO()):
            return run([BY_STORY[s] for s in stories], FakeRunner(act), "fake/model", run_id=run_id,
                       output=self.folder / "out", data=self.folder / "data", app=app)

    @staticmethod
    def publish(persona, session, instruction):
        if persona.slug == "iker-zabala":
            raise RuntimeError("model unavailable")
        if persona.slug != "noa-fuentes":
            session.open("/ideas/new/")
            number = next(i for i, f in enumerate(session.page.forms, 1)
                          if any(x["name"] == "title" for x in f["fields"]))
            session.submit(number, {"title": "Refill", "description": "d", "category": "Sustainability"})
        return "done", {}

    def test_reports_counts_labels_and_partial_failure(self):
        directory, sessions = self._run(["US016"], self.publish)
        files = sorted(p.stem for p in (directory / "students").glob("*.md"))
        self.assertEqual(files, sorted(p.slug for p in personas.STUDENTS))
        for path in directory.rglob("*.md"):
            self.assertIn("SYNTHETIC RESULTS", path.read_text(encoding="utf-8"))
            self.assertIn("does not replace", path.read_text(encoding="utf-8"))
        summary = (directory / "students-summary.md").read_text(encoding="utf-8")
        self.assertIn("| US016 | H1 | 5 | 1 | 3 of 5 |", summary)
        failed = (directory / "students" / "iker-zabala.md").read_text(encoding="utf-8")
        self.assertIn("incomplete (RuntimeError: model unavailable)", failed)
        self.assertIn("**Disagreement:**", (directory / "students" / "noa-fuentes.md").read_text(encoding="utf-8"))
        for section in ("Background", "Instruction", "Recorded facts", "Actions", "Problems seen",
                        "Simulated opinion"):
            self.assertIn(section, (directory / "students" / "marina-escudero.md").read_text(encoding="utf-8"))
        self.assertEqual(len(set(self.starts)), 5)

    def test_investor_report_has_a_section_per_investor_and_runs_are_not_overwritten(self):
        directory, _ = self._run([], self.publish)
        text = (directory / "investors-summary.md").read_text(encoding="utf-8")
        for persona in personas.INVESTORS:
            self.assertIn(f"## {persona.name}", text)
        with self.assertRaises(FileExistsError):
            self._run([], self.publish)

    def test_deciding_not_to_act_is_not_a_disagreement(self):
        def leave(persona, session, instruction):
            session.open("/")
            return "left", {}

        directory, _ = self._run(["US035"], leave)
        text = (directory / "students" / "marina-escudero.md").read_text(encoding="utf-8")
        self.assertIn("Counted behaviour observed:** no", text)
        self.assertNotIn("**Disagreement:**", text)

    def test_reports_never_declare_a_hypothesis_validated(self):
        source = Path(reports.__file__).read_text(encoding="utf-8")
        self.assertNotIn("criterion met", source.lower())


class CommandTests(SimpleTestCase):
    def test_a_missing_model_stops_before_any_server_starts(self):
        error = io.StringIO()
        with mock.patch.dict(os.environ, {"SIMULATION_LLM": ""}), redirect_stderr(error), \
                mock.patch("simulation.server.running_app") as app:
            self.assertEqual(main([]), 2)
        self.assertIn("SIMULATION_LLM", error.getvalue())
        app.assert_not_called()

    def test_the_package_does_not_need_crewai(self):
        code = ("import sys; sys.modules['crewai'] = None\n"
                "import simulation.runner, simulation.__main__, simulation.reports")
        subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)
