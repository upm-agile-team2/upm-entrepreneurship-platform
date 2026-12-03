from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from chat.models import Conversation, Message

from .management.commands.seed_demo_investors import DEMO_EMAIL_DOMAIN, DEMO_INVESTORS, demo_email
from .models import InvestorInterest, InvestorProfile, User


def run(*args):
    out = StringIO()
    call_command("seed_demo_investors", *args, stdout=out)
    return out.getvalue()


class SeedDemoInvestorsTests(TestCase):
    """T79 (#132): sample investor profiles for the H4 experiment (US035)."""

    def test_creates_investors_with_profiles_and_interests(self):
        run()

        investors = User.objects.filter(email__endswith=DEMO_EMAIL_DOMAIN, role=User.Role.INVESTOR)
        self.assertEqual(investors.count(), len(DEMO_INVESTORS))
        for investor in investors:
            self.assertFalse(investor.has_usable_password())
            profile = InvestorProfile.objects.get(user=investor)
            self.assertTrue(profile.bio and profile.support_offers)
            self.assertTrue(profile.interests.exists())

    def test_running_twice_creates_nothing_new(self):
        run()
        output = run()

        self.assertIn("Created 0 sample investors", output)
        self.assertEqual(InvestorProfile.objects.count(), len(DEMO_INVESTORS))

    def test_reuses_existing_interests_ignoring_case(self):
        existing = InvestorInterest.objects.create(name="sustainability", normalized_name="sustainability")

        run()

        self.assertEqual(InvestorInterest.objects.filter(normalized_name="sustainability").count(), 1)
        self.assertEqual(existing.investor_profiles.count(), 2)

    def test_students_find_the_matching_investors_with_the_interest_filter(self):
        run()
        student = User.objects.create_user(email="s@example.com", name="Student", role=User.Role.STUDENT)
        self.client.force_login(student)
        sustainability = InvestorInterest.objects.get(normalized_name="sustainability")

        response = self.client.get(reverse("accounts:investor_discovery"), {"interest": sustainability.pk})

        self.assertEqual(
            sorted(profile.user.name for profile in response.context["profiles"]),
            ["Elena Vidal", "Pablo Navarro"],
        )

    def test_remove_deletes_only_the_sample_investors(self):
        real = User.objects.create_user(email="real@example.com", name="Real Investor", role=User.Role.INVESTOR)
        InvestorProfile.objects.create(user=real, bio="Real profile")
        run()

        run("--remove")

        self.assertFalse(User.objects.filter(email__endswith=DEMO_EMAIL_DOMAIN).exists())
        self.assertEqual(list(InvestorProfile.objects.values_list("user__email", flat=True)), ["real@example.com"])

    def test_report_counts_students_who_messaged_matching_investors(self):
        run()
        student = User.objects.create_user(email="p1@example.com", name="Participant", role=User.Role.STUDENT)
        matching = User.objects.get(email=demo_email("elena.vidal"))
        other = User.objects.get(email=demo_email("irene.costa"))
        for investor in (matching, other):
            conversation = Conversation.objects.create()
            conversation.participants.add(student, investor)
            Message.objects.create(conversation=conversation, sender=student, text="Hello")
        empty = Conversation.objects.create()
        empty.participants.add(student, User.objects.get(email=demo_email("pablo.navarro")))

        output = run("--report")

        self.assertIn("Elena Vidal (matches the sample need): 1 student(s) sent a message", output)
        self.assertIn("Pablo Navarro (matches the sample need): 0 student(s) sent a message", output)
        self.assertIn("Irene Costa (does not match): 1 student(s) sent a message", output)
        self.assertIn("Students who contacted a matching investor: 1; students who contacted any sample investor: 1.", output)

    def test_report_without_sample_investors_explains_what_to_do(self):
        self.assertIn("No sample investors found", run("--report"))


class MessageInvestorFromProfileTests(TestCase):
    """The H4 contact action chosen in the Sprint 3 Design Studio: "Message" on the investor profile."""

    def setUp(self):
        self.student = User.objects.create_user(email="student@example.com", name="Student", role=User.Role.STUDENT)
        self.investor = User.objects.create_user(email="investor@example.com", name="Investor", role=User.Role.INVESTOR)
        InvestorProfile.objects.create(user=self.investor, bio="Bio")
        self.profile_url = reverse("accounts:investor_profile_detail", args=[self.investor.pk])

    def test_student_sees_a_message_button_on_the_investor_profile(self):
        self.client.force_login(self.student)

        response = self.client.get(self.profile_url)

        self.assertContains(response, f'action="{reverse("chat:start")}"')
        self.assertContains(response, f'name="recipient" value="{self.investor.pk}"')

    def test_message_button_opens_the_conversation_with_the_investor(self):
        self.client.force_login(self.student)

        response = self.client.post(reverse("chat:start"), {"recipient": self.investor.pk})

        conversation = Conversation.objects.get()
        self.assertRedirects(response, reverse("chat:detail", args=[conversation.pk]))
        self.assertEqual(set(conversation.participants.all()), {self.student, self.investor})

    def test_investor_does_not_see_the_button_on_their_own_profile(self):
        self.client.force_login(self.investor)

        response = self.client.get(reverse("accounts:my_investor_profile"))

        self.assertNotContains(response, 'name="recipient"')
