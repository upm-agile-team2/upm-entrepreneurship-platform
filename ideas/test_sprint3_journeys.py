"""US036 (T80, #133): integration journeys across the Sprint 3 features.

Each test drives several apps through their HTTP views, the way a user would,
to check that the Sprint 3 stories work together in the integrated MVP.
"""
from django.test import TestCase
from django.urls import reverse

from accounts.models import InvestorProfile, User
from chat.models import Conversation, Message

from .models import Category, Collaborator, CollaboratorRequest, Feedback, Idea, Notification

PASSWORD = "Journey-password-123!"


def make_user(email, name, role):
    return User.objects.create_user(email=email, password=PASSWORD, name=name, role=role)


class InvestorDiscoveryToContactJourneyTests(TestCase):
    """US024 → US026 → US025 → US029: the H4 path from an investor profile to a first message."""

    def setUp(self):
        self.investor = make_user("investor@example.com", "Elena Investor", User.Role.INVESTOR)
        self.other_investor = make_user("other@example.com", "Omar Investor", User.Role.INVESTOR)
        self.student = make_user("student@example.com", "Sam Student", User.Role.STUDENT)

    def test_investor_profile_is_found_by_interest_and_contacted_by_a_student(self):
        # US024: the investor creates a profile with interests.
        self.client.force_login(self.investor)
        response = self.client.post(reverse("accounts:edit_investor_profile"), {
            "bio": "Seed investor in clean energy.",
            "interest_names": "Sustainability, Clean energy",
            "experience": "Ten years in renewables.",
            "past_projects": "Solar micro-grid start-up.",
            "support_offers": "Funding and mentoring.",
        })
        self.assertRedirects(response, reverse("accounts:my_investor_profile"))
        InvestorProfile.objects.create(user=self.other_investor, bio="Fintech angel.")

        # US026: a student filters the directory by that interest and only the matching investor is listed.
        self.client.force_login(self.student)
        interest = self.investor.investor_profile.interests.get(normalized_name="sustainability")
        response = self.client.get(reverse("accounts:investor_discovery"), {"interest": interest.pk})
        self.assertEqual([p.user for p in response.context["profiles"]], [self.investor])

        # US025: the student opens the profile and sees the investor's information.
        profile_url = reverse("accounts:investor_profile_detail", args=[self.investor.pk])
        response = self.client.get(profile_url)
        self.assertContains(response, "Seed investor in clean energy.")
        self.assertContains(response, "Funding and mentoring.")

        # US029: the student starts a conversation with the investor and sends a first message.
        response = self.client.post(reverse("chat:start"), {"recipient": self.investor.pk})
        conversation = Conversation.objects.get()
        self.assertRedirects(response, reverse("chat:detail", args=[conversation.pk]))
        self.client.post(reverse("chat:detail", args=[conversation.pk]), {"text": "Hello, can we talk about funding?"})

        # The investor sees the message in the same conversation.
        self.client.force_login(self.investor)
        response = self.client.get(reverse("chat:detail", args=[conversation.pk]))
        self.assertContains(response, "Hello, can we talk about funding?")
        self.assertEqual(Message.objects.get().sender, self.student)


class FollowAndFeedbackNotificationJourneyTests(TestCase):
    """US031 and US032: investors are notified about followed students and replies to their feedback."""

    def setUp(self):
        self.investor = make_user("investor@example.com", "Ines Investor", User.Role.INVESTOR)
        self.student = make_user("student@example.com", "Ana Student", User.Role.STUDENT)
        self.category = Category.objects.get(name="Sustainability")

    def test_followed_student_publishes_and_reply_to_feedback_notifies_the_investor(self):
        # The investor follows the student.
        self.client.force_login(self.investor)
        self.client.post(reverse("accounts:follow_student", args=[self.student.pk]))

        # US031: the student publishes an idea with stage and support (US030); the follower is notified.
        self.client.force_login(self.student)
        self.client.post(reverse("ideas:publish"), {
            "title": "Solar kit",
            "description": "Plug-in solar kit for student flats.",
            "category": self.category.pk,
            "development_stage": Idea.DevelopmentStage.PROTOTYPE,
            "required_support": [Idea.SupportType.FUNDING, Idea.SupportType.MENTORING],
        })
        idea = Idea.objects.get(title="Solar kit")
        self.assertEqual(idea.development_stage, Idea.DevelopmentStage.PROTOTYPE)
        published = Notification.objects.get(recipient=self.investor, type=Notification.Type.IDEA_PUBLISHED)
        self.assertEqual(published.idea, idea)

        # The investor opens the notification and lands on the idea, which shows its needs.
        self.client.force_login(self.investor)
        response = self.client.post(reverse("ideas:open-notification", args=[published.pk]), follow=True)
        self.assertContains(response, "Solar kit")
        self.assertContains(response, "Prototype")
        self.assertContains(response, "Mentoring")

        # The investor leaves feedback; the student replies.
        self.client.post(reverse("ideas:feedback", args=[idea.pk]), {"text": "How much does one kit cost?"})
        feedback = Feedback.objects.get(idea=idea)
        self.client.force_login(self.student)
        self.client.post(reverse("ideas:reply", args=[feedback.pk]), {"text": "About 90 EUR."})

        # US032: the investor is notified about the reply, and only the investor is.
        reply_notifications = Notification.objects.filter(type=Notification.Type.FEEDBACK_REPLY)
        self.assertEqual([n.recipient for n in reply_notifications], [self.investor])
        self.client.force_login(self.investor)
        response = self.client.post(
            reverse("ideas:open-notification", args=[reply_notifications.get().pk]), follow=True
        )
        self.assertContains(response, "About 90 EUR.")


class CollaborationJourneyTests(TestCase):
    """US027 and US028: a project owner invites another student, who accepts and appears on the idea."""

    def setUp(self):
        self.owner = make_user("owner@example.com", "Olga Owner", User.Role.STUDENT)
        self.helper = make_user("helper@example.com", "Hugo Helper", User.Role.STUDENT)
        self.idea = Idea.objects.create(title="Campus map", description="Accessible routes.", owner=self.owner)

    def test_owner_invites_a_student_who_accepts_and_is_listed_as_collaborator(self):
        # US027: the owner sends a request for the idea from the student's collaboration profile.
        self.client.force_login(self.owner)
        self.client.post(reverse("ideas:send_collaborator_request", args=[self.helper.pk]), {"idea": self.idea.pk})
        request = CollaboratorRequest.objects.get()
        self.assertEqual(request.status, CollaboratorRequest.Status.PENDING)

        # A second request for the same idea and student is not duplicated.
        self.client.post(reverse("ideas:send_collaborator_request", args=[self.helper.pk]), {"idea": self.idea.pk})
        self.assertEqual(CollaboratorRequest.objects.count(), 1)

        # US028: the receiver sees the pending request with the idea, and accepts it.
        self.client.force_login(self.helper)
        response = self.client.get(reverse("ideas:collaborator_requests"))
        self.assertContains(response, "Campus map")
        self.client.post(reverse("ideas:respond_collaborator_request", args=[request.pk]), {"action": "accept"})
        request.refresh_from_db()
        self.assertEqual(request.status, CollaboratorRequest.Status.ACCEPTED)
        self.assertTrue(Collaborator.objects.filter(idea=self.idea, collaborator=self.helper).exists())

        # The collaborator appears on the idea for everyone.
        self.client.logout()
        response = self.client.get(reverse("ideas:detail", args=[self.idea.pk]))
        self.assertContains(response, "Hugo Helper")
