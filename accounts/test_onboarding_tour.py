from django.test import TestCase
from django.urls import reverse

from .models import User


class OnboardingTourMarkupTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            email="tour-student@example.com",
            name="Tour Student",
            role=User.Role.STUDENT,
        )
        cls.investor = User.objects.create_user(
            email="tour-investor@example.com",
            name="Tour Investor",
            role=User.Role.INVESTOR,
        )

    def test_anonymous_page_does_not_render_tour_or_load_its_script(self):
        response = self.client.get(reverse("ideas:home"))

        self.assertNotContains(response, 'id="onboarding-tour"')
        self.assertNotContains(response, "onboarding-tour.js")

    def test_student_tour_uses_student_navigation_destinations(self):
        self.client.force_login(self.student)

        response = self.client.get(reverse("ideas:home"))

        self.assertContains(response, f'data-user-id="{self.student.pk}"')
        self.assertContains(response, 'data-user-role="student"')
        self.assertContains(
            response,
            'data-progress-format="Step __CURRENT_STEP__ of __TOTAL_STEPS__"',
        )
        self.assertContains(response, 'id="main-content" class="container app-main" tabindex="-1"')
        self.assertContains(
            response,
            f'data-tour-targets="{reverse("accounts:investor_discovery")}"',
        )
        self.assertContains(response, f'data-tour-targets="{reverse("chat:list")}"')
        self.assertContains(response, "Investors")
        self.assertContains(response, '<h3 class="h4" tabindex="-1">Investors</h3>')
        self.assertNotContains(response, "Students and Following")

    def test_investor_tour_uses_student_discovery_following_and_chat_destinations(self):
        self.client.force_login(self.investor)

        response = self.client.get(reverse("ideas:home"))

        self.assertContains(response, f'data-user-id="{self.investor.pk}"')
        self.assertContains(response, 'data-user-role="investor"')
        self.assertContains(
            response,
            f'data-tour-targets="{reverse("accounts:student_discovery")} {reverse("accounts:following")}"',
        )
        self.assertContains(response, f'data-tour-targets="{reverse("chat:list")}"')
        self.assertContains(response, "Students and Following")
        self.assertNotContains(response, "Investors")
