from io import StringIO
import re
from unittest.mock import patch

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Follow
from .forms import CollaboratorRequestForm, IdeaForm
from .management.commands.seed_demo_ideas import (
    DEMO_AUTHOR_KEY_PREFIX,
    DEMO_IDEA_KEY_PREFIX,
    DEMO_IDEAS,
    DEMO_STUDENTS,
    demo_email,
)
from .models import (
    Category,
    Collaborator,
    CollaboratorRequest,
    Feedback,
    Idea,
    Notification,
    Reply,
)

User = get_user_model()


def create_student(email="student@example.com"):
    return User.objects.create_user(
        email=email,
        password="A-valid-password-123!",
        name="Test Student",
        role=User.Role.STUDENT,
    )


class HomePageTests(TestCase):
    def test_home_page_loads(self):
        response = self.client.get(reverse("ideas:home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "base.html")

    def test_home_page_displays_published_ideas(self):
        idea = Idea.objects.create(
            title="Campus bike sharing",
            description="Share bikes between faculties.",
            owner=create_student(),
        )
        response = self.client.get(reverse("ideas:home"))
        self.assertIn(idea, response.context["ideas"])

    def test_idea_card_links_to_its_detail_page(self):
        idea = Idea.objects.create(
            title="Campus bike sharing",
            description="Share bikes between faculties.",
            owner=create_student(),
        )

        response = self.client.get(reverse("ideas:home"))

        self.assertContains(response, reverse("ideas:detail", args=[idea.pk]))

    def test_category_filter_shows_only_ideas_in_selected_category(self):
        technology = Category.objects.create(name="Technology test")
        health = Category.objects.create(name="Health test")
        owner = create_student()
        matching = Idea.objects.create(
            title="Study planner",
            description="Plan exams.",
            owner=owner,
            category=technology,
        )
        Idea.objects.create(
            title="Clinic booking",
            description="Book visits.",
            owner=owner,
            category=health,
        )

        response = self.client.get(
            reverse("ideas:home"), {"category": technology.pk}
        )

        self.assertEqual(list(response.context["ideas"]), [matching])
        self.assertEqual(response.context["selected_category"], technology)

    def test_clearing_category_filter_restores_all_ideas(self):
        technology = Category.objects.create(name="Technology clear test")
        health = Category.objects.create(name="Health clear test")
        owner = create_student()
        ideas = [
            Idea.objects.create(
                title="Study planner",
                description="Plan exams.",
                owner=owner,
                category=technology,
            ),
            Idea.objects.create(
                title="Clinic booking",
                description="Book visits.",
                owner=owner,
                category=health,
            ),
        ]

        response = self.client.get(reverse("ideas:home"))

        self.assertCountEqual(response.context["ideas"], ideas)
        self.assertIsNone(response.context["selected_category"])

    def test_empty_category_filter_shows_no_match_message(self):
        category = Category.objects.create(name="Empty test category")

        response = self.client.get(reverse("ideas:home"), {"category": category.pk})

        self.assertEqual(list(response.context["ideas"]), [])
        self.assertContains(response, "No ideas were found in this category.")

    def test_discovery_page_renders_idea_and_category_filter_controls(self):
        category = Category.objects.create(name="Design test category")
        idea = Idea.objects.create(
            title="Accessible campus map",
            description="Map accessible routes.",
            owner=create_student(),
            category=category,
        )

        response = self.client.get(
            reverse("ideas:home"), {"category": category.pk}
        )

        self.assertContains(response, idea.title)
        self.assertContains(response, category.name)
        self.assertContains(response, 'name="category"')
        self.assertContains(response, 'value=""')
        self.assertContains(response, 'href="/"')

    def test_empty_discovery_page_explains_that_no_ideas_are_published(self):
        response = self.client.get(reverse("ideas:home"))

        self.assertContains(response, "No published ideas yet.")


class IdeaDetailPageTests(TestCase):
    def setUp(self):
        self.owner = create_student()
        self.category = Category.objects.create(name="Detail test category")
        self.idea = Idea.objects.create(
            title="Campus bike sharing",
            description="Share bikes between faculties.\nInclude accessible options.",
            owner=self.owner,
            category=self.category,
        )
        self.url = reverse("ideas:detail", args=[self.idea.pk])

    def test_other_users_see_stage_and_support_badges(self):
        self.idea.development_stage = "prototype"
        self.idea.required_support = list(Idea.SupportType.values)
        self.idea.save()
        student = create_student("project-detail-viewer@example.com")
        investor = User.objects.create_user(
            email="project-needs-investor@example.com", name="Needs Investor",
            password="Project-needs-password-123!", role=User.Role.INVESTOR,
        )
        for viewer in (student, investor, None):
            with self.subTest(viewer=viewer.role if viewer else "anonymous"):
                if viewer:
                    self.client.force_login(viewer)
                else:
                    self.client.logout()
                response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'id="project-development-stage"')
                self.assertContains(response, '<span class="badge text-bg-primary">Prototype</span>', html=True)
                self.assertContains(response, 'id="project-required-support"')
                for label in Idea.SupportType.labels:
                    self.assertContains(response, f'<span class="badge text-bg-secondary">{label}</span>', html=True)
                self.assertNotContains(response, "technical_support")
                self.assertNotContains(response, "team_members")
                self.assertNotContains(response, reverse("ideas:edit", args=[self.idea.pk]))

    def test_partial_and_cleared_project_needs_hide_empty_badges(self):
        self.client.force_login(create_student("partial-needs-viewer@example.com"))
        for stage, support in (
            ("mvp", []), ("", ["team_members"]), ("", []),
        ):
            with self.subTest(stage=stage, support=support):
                self.idea.development_stage = stage
                self.idea.required_support = support
                self.idea.save()
                response = self.client.get(self.url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, self.idea.title)
                self.assertContains(response, self.category.name)
                if stage:
                    self.assertContains(response, 'id="project-development-stage"')
                    self.assertContains(response, '<span class="badge text-bg-primary">MVP</span>', html=True)
                else:
                    self.assertNotContains(response, 'id="project-development-stage"')
                if support:
                    self.assertContains(response, 'id="project-required-support"')
                    self.assertContains(response, '<span class="badge text-bg-secondary">Team members</span>', html=True)
                else:
                    self.assertNotContains(response, 'id="project-required-support"')
                if not stage and not support:
                    self.assertNotContains(response, 'id="project-needs"')

    def test_support_badges_use_known_labels_without_duplicates(self):
        # Direct saves can bypass model validation; never display raw JSON.
        self.idea.required_support = ["unknown", "funding", "funding", {"type": "funding"}]
        self.idea.save()
        response = self.client.get(self.url)
        self.assertContains(response, '<span class="badge text-bg-secondary">Funding</span>', count=1, html=True)
        self.assertNotContains(response, "unknown")

        self.idea.required_support = {"funding": "invalid list shape"}
        self.idea.save()
        response = self.client.get(self.url)
        self.assertNotContains(response, 'id="project-required-support"')
        self.assertNotContains(response, "invalid list shape")

    def test_detail_page_shows_title_full_description_and_category(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "ideas/idea_detail.html")
        self.assertContains(response, self.idea.title)
        self.assertContains(response, "Share bikes between faculties.")
        self.assertContains(response, "Include accessible options.")
        self.assertContains(response, self.category.name)

    def test_detail_page_handles_idea_without_category(self):
        idea_without_category = Idea.objects.create(
            title="Category-free idea",
            description="This idea has no category.",
            owner=self.owner,
        )

        response = self.client.get(
            reverse("ideas:detail", args=[idea_without_category.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, idea_without_category.title)
        self.assertNotContains(response, "Detail test category")

    def test_unknown_idea_returns_404(self):
        response = self.client.get(reverse("ideas:detail", args=[999999]))

        self.assertEqual(response.status_code, 404)

    def test_owner_sees_edit_link(self):
        self.client.force_login(self.owner)

        response = self.client.get(self.url)

        self.assertContains(response, reverse("ideas:edit", args=[self.idea.pk]))

    def test_unrelated_student_does_not_see_edit_link(self):
        self.client.force_login(create_student("other@example.com"))

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, reverse("ideas:edit", args=[self.idea.pk]))

    def test_investor_does_not_see_edit_link(self):
        investor = User.objects.create_user(
            email="detail-investor@example.com",
            password="A-valid-password-123!",
            name="Detail Investor",
            role=User.Role.INVESTOR,
        )
        self.client.force_login(investor)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, reverse("ideas:edit", args=[self.idea.pk]))

    def test_investor_can_follow_idea_author_to_profile(self):
        investor = User.objects.create_user(
            email="profile-link-investor@example.com",
            password="A-valid-password-123!",
            name="Profile Link Investor",
            role=User.Role.INVESTOR,
        )
        profile_url = reverse("accounts:investor_profile", args=[self.owner.pk])
        self.client.force_login(investor)

        response = self.client.get(self.url)

        self.assertContains(response, f'href="{profile_url}"')
        self.assertContains(response, self.owner.name)

    def test_student_and_anonymous_visitors_do_not_see_investor_profile_link(self):
        profile_url = reverse("accounts:investor_profile", args=[self.owner.pk])
        anonymous_response = self.client.get(self.url)
        self.assertNotContains(anonymous_response, profile_url)

        self.client.force_login(create_student("profile-link-student@example.com"))
        student_response = self.client.get(self.url)
        self.assertNotContains(student_response, profile_url)

    def test_anonymous_visitor_can_view_page_without_edit_link(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, reverse("ideas:edit", args=[self.idea.pk]))

    def test_detail_page_links_back_to_discovery(self):
        response = self.client.get(self.url)

        self.assertContains(response, reverse("ideas:home"))


class CategoryModelTests(TestCase):
    def test_initial_categories_are_loaded(self):
        self.assertTrue(Category.objects.filter(name="Technology").exists())
        self.assertGreater(Category.objects.count(), 1)

    def test_names_are_unique_ignoring_case(self):
        Category.objects.create(name="Robotics")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Category.objects.create(name="robotics")


class IdeaModelTests(TestCase):
    def setUp(self):
        self.owner = create_student()

    def test_development_stages_can_be_saved_changed_and_cleared(self):
        category = Category.objects.get(name="Technology")
        idea = Idea(
            title="Project stages",
            description="A project that progresses through its stages.",
            owner=self.owner,
            category=category,
        )
        for stage, label in Idea.DevelopmentStage.choices:
            with self.subTest(stage=stage):
                idea.development_stage = stage
                idea.full_clean()
                idea.save()
                idea.refresh_from_db()
                self.assertEqual(idea.development_stage, stage)
                self.assertEqual(idea.get_development_stage_display(), label)

        idea.development_stage = ""
        idea.full_clean()
        idea.save()
        idea.refresh_from_db()
        self.assertEqual(idea.development_stage, "")
        self.assertEqual(idea.title, "Project stages")
        self.assertEqual(idea.description, "A project that progresses through its stages.")
        self.assertEqual(idea.owner_id, self.owner.pk)
        self.assertEqual(idea.category_id, category.pk)

    def test_unknown_development_stage_is_rejected(self):
        idea = Idea(
            title="Invalid stage",
            description="A project with an unavailable stage.",
            owner=self.owner,
            development_stage="unknown",
        )
        with self.assertRaises(ValidationError) as context:
            idea.full_clean()
        self.assertIn("development_stage", context.exception.message_dict)

    def test_required_support_selections_can_be_saved_and_cleared(self):
        idea = Idea(
            title="Support needs",
            description="A project seeking several kinds of support.",
            owner=self.owner,
        )
        selections = [[value] for value in Idea.SupportType.values]
        selections.extend([
            [Idea.SupportType.FUNDING, Idea.SupportType.TECHNICAL_SUPPORT],
            list(Idea.SupportType.values),
            [],
        ])
        for values in selections:
            with self.subTest(support=values):
                idea.required_support = list(values)
                idea.full_clean()
                idea.save()
                idea.refresh_from_db()
                self.assertEqual(idea.required_support, values)

    def test_project_stage_and_support_are_optional(self):
        idea = Idea(
            title="No needs specified",
            description="An existing-style project without new metadata.",
            owner=self.owner,
        )
        idea.full_clean()
        idea.save()
        idea.refresh_from_db()
        self.assertEqual(idea.development_stage, "")
        self.assertEqual(idea.required_support, [])

    def test_required_support_defaults_are_independent(self):
        first = Idea.objects.create(
            title="First project", description="First description.", owner=self.owner,
        )
        second = Idea.objects.create(
            title="Second project", description="Second description.", owner=self.owner,
        )
        first.required_support.append(Idea.SupportType.FUNDING)
        self.assertEqual(second.required_support, [])
        first.full_clean()
        first.save()
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual(first.required_support, [Idea.SupportType.FUNDING])
        self.assertEqual(second.required_support, [])

    def test_required_support_rejects_invalid_shapes_and_values(self):
        for value in (
            None, "", "funding", 0, False, {}, {"type": "funding"},
            ["unknown"], ["funding", "funding"], [1], [True], [None],
            [["funding"]], [{"type": "funding"}],
        ):
            with self.subTest(support=value):
                idea = Idea(
                    title="Invalid support",
                    description="A project with invalid support selections.",
                    owner=self.owner,
                    required_support=value,
                )
                with self.assertRaises(ValidationError) as context:
                    idea.full_clean()
                self.assertIn("required_support", context.exception.message_dict)

    def test_idea_is_stored_with_owner_and_publication_date(self):
        before = timezone.now()
        idea = Idea.objects.create(
            title="Campus bike sharing",
            description="Share bikes between faculties.",
            owner=self.owner,
        )
        idea.refresh_from_db()
        self.assertEqual(idea.owner, self.owner)
        self.assertIsNone(idea.category)
        self.assertGreaterEqual(idea.published_at, before)
        self.assertEqual(str(idea), "Campus bike sharing")

    def test_idea_can_have_a_category(self):
        category = Category.objects.get(name="Technology")
        idea = Idea.objects.create(
            title="Study planner",
            description="An app to plan exams.",
            owner=self.owner,
            category=category,
        )
        self.assertEqual(idea.category, category)

    def test_category_in_use_cannot_be_deleted(self):
        category = Category.objects.create(name="Robotics")
        Idea.objects.create(
            title="Robot tutor",
            description="A tutoring robot.",
            owner=self.owner,
            category=category,
        )
        with self.assertRaises(ProtectedError):
            category.delete()


class CollaboratorModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = create_student("collaboration-owner@example.com")
        cls.student = create_student("collaboration-student@example.com")
        cls.idea = Idea.objects.create(
            title="Campus bike sharing",
            description="Share bikes between faculties.",
            owner=cls.owner,
        )

    def test_membership_is_stored_with_idea_student_and_timestamp(self):
        before = timezone.now()
        membership = Collaborator(idea=self.idea, collaborator=self.student)

        membership.full_clean()
        membership.save()
        membership.refresh_from_db()

        self.assertIsNotNone(membership.pk)
        self.assertEqual(membership.idea, self.idea)
        self.assertEqual(membership.collaborator, self.student)
        self.assertGreaterEqual(membership.timestamp, before)
        self.assertLessEqual(membership.timestamp, timezone.now())

    def test_membership_can_be_queried_from_project_and_student(self):
        membership = Collaborator.objects.create(
            idea=self.idea, collaborator=self.student
        )

        self.assertEqual(list(self.idea.collaborators.all()), [self.student])
        self.assertEqual(list(self.student.collaborating_ideas.all()), [self.idea])
        self.assertEqual(list(self.idea.collaborator_memberships.all()), [membership])
        self.assertEqual(list(self.student.idea_collaborations.all()), [membership])

    def test_duplicate_membership_fails_model_validation(self):
        membership = Collaborator.objects.create(
            idea=self.idea, collaborator=self.student
        )
        duplicate = Collaborator(idea=self.idea, collaborator=self.student)

        with self.assertRaises(ValidationError):
            duplicate.full_clean()

        self.assertEqual(list(Collaborator.objects.all()), [membership])

    def test_database_rejects_duplicate_membership_without_model_validation(self):
        membership = Collaborator.objects.create(
            idea=self.idea, collaborator=self.student
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            Collaborator.objects.create(idea=self.idea, collaborator=self.student)

        self.assertEqual(list(Collaborator.objects.all()), [membership])

    def test_investor_cannot_be_validated_as_a_collaborator(self):
        investor = User.objects.create_user(
            email="collaboration-investor@example.com",
            password="A-valid-password-123!",
            name="Test Investor",
            role=User.Role.INVESTOR,
        )
        membership = Collaborator(idea=self.idea, collaborator=investor)

        with self.assertRaises(ValidationError) as caught:
            membership.full_clean()

        self.assertIn("collaborator", caught.exception.message_dict)
        self.assertFalse(Collaborator.objects.exists())

    def test_project_owner_cannot_be_validated_as_a_collaborator(self):
        membership = Collaborator(idea=self.idea, collaborator=self.owner)

        with self.assertRaises(ValidationError) as caught:
            membership.full_clean()

        self.assertIn("collaborator", caught.exception.message_dict)
        self.assertFalse(Collaborator.objects.exists())

    def test_missing_foreign_keys_produce_validation_errors(self):
        with self.assertRaises(ValidationError) as caught:
            Collaborator().full_clean()

        self.assertIn("idea", caught.exception.message_dict)
        self.assertIn("collaborator", caught.exception.message_dict)

    def test_nonexistent_foreign_keys_produce_validation_errors(self):
        missing_id = max(self.idea.pk, self.owner.pk, self.student.pk) + 100
        cases = (
            (Collaborator(idea_id=missing_id, collaborator=self.student), "idea"),
            (Collaborator(idea=self.idea, collaborator_id=missing_id), "collaborator"),
        )

        for membership, field in cases:
            with self.subTest(field=field):
                with self.assertRaises(ValidationError) as caught:
                    membership.full_clean()
                self.assertIn(field, caught.exception.message_dict)

    def test_different_project_or_student_can_have_separate_memberships(self):
        other_student = create_student("another-collaborator@example.com")
        other_idea = Idea.objects.create(
            title="Study planner",
            description="Plan exams together.",
            owner=self.owner,
        )
        pairs = (
            (self.idea, self.student),
            (self.idea, other_student),
            (other_idea, self.student),
        )

        for idea, student in pairs:
            membership = Collaborator(idea=idea, collaborator=student)
            membership.full_clean()
            membership.save()

        self.assertEqual(Collaborator.objects.count(), 3)
        self.assertCountEqual(
            self.idea.collaborators.all(), [self.student, other_student]
        )
        self.assertCountEqual(
            self.student.collaborating_ideas.all(), [self.idea, other_idea]
        )


class CollaboratorRequestModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = create_student("request-owner@example.com")
        cls.receiver = create_student("request-receiver@example.com")
        cls.other_student = create_student("request-other-student@example.com")
        cls.investor = User.objects.create_user(
            email="request-investor@example.com",
            password="A-valid-password-123!",
            name="Test Investor",
            role=User.Role.INVESTOR,
        )
        cls.idea = Idea.objects.create(
            title="Campus bike sharing",
            description="Share bikes between faculties.",
            owner=cls.owner,
        )

    def make_request(self, **overrides):
        fields = {
            "idea": self.idea,
            "sender": self.owner,
            "receiver": self.receiver,
        }
        fields.update(overrides)
        return CollaboratorRequest(**fields)

    def test_request_is_stored_with_participants_timestamp_and_pending_status(self):
        before = timezone.now()
        invitation = self.make_request()

        invitation.full_clean()
        invitation.save()
        invitation.refresh_from_db()

        self.assertIsNotNone(invitation.pk)
        self.assertEqual(invitation.idea, self.idea)
        self.assertEqual(invitation.sender, self.owner)
        self.assertEqual(invitation.receiver, self.receiver)
        self.assertEqual(invitation.status, CollaboratorRequest.Status.PENDING)
        self.assertGreaterEqual(invitation.timestamp, before)
        self.assertLessEqual(invitation.timestamp, timezone.now())

    def test_request_can_be_queried_from_idea_sender_and_receiver(self):
        invitation = self.make_request()
        invitation.save()

        self.assertEqual(list(self.idea.collaborator_requests.all()), [invitation])
        self.assertEqual(list(self.owner.sent_collaborator_requests.all()), [invitation])
        self.assertEqual(
            list(self.receiver.received_collaborator_requests.all()), [invitation]
        )
        self.assertFalse(self.other_student.received_collaborator_requests.exists())
        self.assertFalse(self.other_student.sent_collaborator_requests.exists())

    def test_supported_statuses_persist_without_automatically_adding_a_member(self):
        for status in CollaboratorRequest.Status.values:
            with self.subTest(status=status):
                idea = Idea.objects.create(
                    title=f"Project with {status} request",
                    description="A project seeking collaborators.",
                    owner=self.owner,
                )
                invitation = self.make_request(idea=idea, status=status)
                invitation.full_clean()
                invitation.save()
                invitation.refresh_from_db()

                self.assertEqual(invitation.status, status)
                self.assertFalse(idea.collaborators.exists())
                self.assertFalse(Collaborator.objects.filter(idea=idea).exists())

    def test_invalid_status_fails_model_validation(self):
        invitation = self.make_request(status="unknown")

        with self.assertRaises(ValidationError) as caught:
            invitation.full_clean()

        self.assertIn("status", caught.exception.message_dict)
        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_database_rejects_invalid_status_without_model_validation(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_request(status="unknown").save()

        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_student_who_does_not_own_the_project_cannot_be_the_sender(self):
        invitation = self.make_request(sender=self.other_student)

        with self.assertRaises(ValidationError) as caught:
            invitation.full_clean()

        self.assertIn("sender", caught.exception.message_dict)

    def test_investor_cannot_be_sender_even_if_they_own_the_idea(self):
        idea = Idea.objects.create(
            title="Invalid investor-owned project",
            description="An intentionally invalid ownership fixture.",
            owner=self.investor,
        )
        invitation = self.make_request(idea=idea, sender=self.investor)

        with self.assertRaises(ValidationError) as caught:
            invitation.full_clean()

        self.assertIn("sender", caught.exception.message_dict)

    def test_investor_cannot_be_the_receiver(self):
        invitation = self.make_request(receiver=self.investor)

        with self.assertRaises(ValidationError) as caught:
            invitation.full_clean()

        self.assertIn("receiver", caught.exception.message_dict)

    def test_self_invitation_fails_model_validation(self):
        invitation = self.make_request(receiver=self.owner)

        with self.assertRaises(ValidationError) as caught:
            invitation.full_clean()

        self.assertIn("receiver", caught.exception.message_dict)

    def test_database_rejects_self_invitation_without_model_validation(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_request(receiver=self.owner).save()

        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_missing_foreign_keys_produce_validation_errors(self):
        with self.assertRaises(ValidationError) as caught:
            CollaboratorRequest().full_clean()

        for field in ("idea", "sender", "receiver"):
            self.assertIn(field, caught.exception.message_dict)

    def test_nonexistent_foreign_keys_produce_validation_errors(self):
        missing_id = max(self.idea.pk, self.investor.pk) + 100
        for field in ("idea", "sender", "receiver"):
            with self.subTest(field=field):
                invitation = self.make_request()
                setattr(invitation, f"{field}_id", missing_id)

                with self.assertRaises(ValidationError) as caught:
                    invitation.full_clean()

                self.assertIn(field, caught.exception.message_dict)

    def test_duplicate_request_is_rejected_for_every_existing_status(self):
        for status in CollaboratorRequest.Status.values:
            with self.subTest(status=status):
                idea = Idea.objects.create(
                    title=f"Project with {status} invitation",
                    description="A project seeking collaborators.",
                    owner=self.owner,
                )
                original = self.make_request(idea=idea, status=status)
                original.save()
                duplicate = self.make_request(idea=idea)

                with self.assertRaises(ValidationError):
                    duplicate.full_clean()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    duplicate.save()

                original.refresh_from_db()
                self.assertEqual(original.status, status)
                self.assertEqual(list(idea.collaborator_requests.all()), [original])

    def test_different_project_or_receiver_can_have_separate_requests(self):
        other_idea = Idea.objects.create(
            title="Study planner",
            description="Plan exams together.",
            owner=self.owner,
        )
        pairs = (
            (self.idea, self.receiver),
            (self.idea, self.other_student),
            (other_idea, self.receiver),
        )

        for idea, receiver in pairs:
            invitation = self.make_request(idea=idea, receiver=receiver)
            invitation.full_clean()
            invitation.save()

        self.assertEqual(CollaboratorRequest.objects.count(), 3)
        self.assertEqual(self.receiver.received_collaborator_requests.count(), 2)
        self.assertEqual(self.other_student.received_collaborator_requests.count(), 1)

    def test_deleting_project_removes_memberships_and_requests_but_keeps_users(self):
        membership = Collaborator.objects.create(
            idea=self.idea, collaborator=self.receiver
        )
        invitation = self.make_request()
        invitation.save()

        self.idea.delete()

        self.assertFalse(Collaborator.objects.filter(pk=membership.pk).exists())
        self.assertFalse(CollaboratorRequest.objects.filter(pk=invitation.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.receiver.pk).exists())

    def test_deleting_receiver_removes_their_membership_and_request_only(self):
        membership = Collaborator.objects.create(
            idea=self.idea, collaborator=self.receiver
        )
        invitation = self.make_request()
        invitation.save()
        other_invitation = self.make_request(receiver=self.other_student)
        other_invitation.save()

        self.receiver.delete()

        self.assertFalse(Collaborator.objects.filter(pk=membership.pk).exists())
        self.assertFalse(CollaboratorRequest.objects.filter(pk=invitation.pk).exists())
        self.assertTrue(Idea.objects.filter(pk=self.idea.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.owner.pk).exists())
        self.assertTrue(
            CollaboratorRequest.objects.filter(pk=other_invitation.pk).exists()
        )

    def test_deleting_sender_removes_owned_project_and_its_collaboration_records(self):
        membership = Collaborator.objects.create(
            idea=self.idea, collaborator=self.receiver
        )
        invitation = self.make_request()
        invitation.save()

        self.owner.delete()

        self.assertFalse(Idea.objects.filter(pk=self.idea.pk).exists())
        self.assertFalse(Collaborator.objects.filter(pk=membership.pk).exists())
        self.assertFalse(CollaboratorRequest.objects.filter(pk=invitation.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.receiver.pk).exists())


class FeedbackModelTests(TestCase):
    def setUp(self):
        self.owner = create_student("feedback-idea-owner@example.com")
        self.author = User.objects.create_user(
            email="feedback-investor@example.com",
            password="A-valid-password-123!",
            name="Feedback Investor",
            role=User.Role.INVESTOR,
        )
        self.idea = Idea.objects.create(
            title="Campus bike sharing",
            description="Share bikes between faculties.",
            owner=self.owner,
        )

    def test_feedback_is_stored_with_idea_author_text_and_timestamp(self):
        before = timezone.now()

        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.author,
            text="Consider a low-cost student subscription.",
        )
        feedback.refresh_from_db()

        self.assertEqual(feedback.idea, self.idea)
        self.assertEqual(feedback.author, self.author)
        self.assertEqual(feedback.text, "Consider a low-cost student subscription.")
        self.assertGreaterEqual(feedback.timestamp, before)
        self.assertLessEqual(feedback.timestamp, timezone.now())

    def test_empty_text_fails_model_validation(self):
        feedback = Feedback(idea=self.idea, author=self.author, text="")

        with self.assertRaisesMessage(ValidationError, "This field cannot be blank."):
            feedback.full_clean()

    def test_deleting_author_preserves_feedback_and_clears_author(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.author,
            text="Useful feedback.",
        )

        self.author.delete()
        feedback.refresh_from_db()

        self.assertIsNone(feedback.author)
        self.assertEqual(feedback.text, "Useful feedback.")

    def test_deleting_idea_cascades_to_its_feedback(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.author,
            text="Useful feedback.",
        )

        self.idea.delete()

        self.assertFalse(Feedback.objects.filter(pk=feedback.pk).exists())

class CollaboratorRequestFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = create_student("request-form-owner@example.com")
        cls.other_student = create_student("request-form-other@example.com")
        cls.no_projects_student = create_student("request-form-no-projects@example.com")
        cls.first_idea = Idea.objects.create(
            title="Zebra project",
            description="A project seeking collaborators.",
            owner=cls.owner,
        )
        cls.second_idea = Idea.objects.create(
            title="Alpha project",
            description="Another project seeking collaborators.",
            owner=cls.owner,
        )
        cls.foreign_idea = Idea.objects.create(
            title="Another student's project",
            description="A project owned by somebody else.",
            owner=cls.other_student,
        )

    def test_selector_contains_only_owners_projects_in_stable_order(self):
        form = CollaboratorRequestForm(owner=self.owner)

        self.assertEqual(
            list(form.fields["idea"].queryset), [self.second_idea, self.first_idea]
        )

    def test_valid_selection_returns_the_idea_without_creating_a_request(self):
        form = CollaboratorRequestForm(
            {"idea": str(self.first_idea.pk)}, owner=self.owner
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["idea"], self.first_idea)
        self.assertFalse(CollaboratorRequest.objects.exists())
        self.assertFalse(Collaborator.objects.exists())

    def test_missing_or_empty_project_shows_required_error(self):
        for data in ({}, {"idea": ""}, {"idea": None}):
            with self.subTest(data=data):
                form = CollaboratorRequestForm(data, owner=self.owner)

                self.assertFalse(form.is_valid())
                self.assertEqual(
                    form.errors["idea"], ["Please select one of your published projects."]
                )

    def test_malformed_or_nonexistent_project_shows_invalid_choice_error(self):
        missing_id = self.foreign_idea.pk + 100
        for value in ("not-an-id", "-1", str(missing_id), "9" * 100):
            with self.subTest(value=value):
                form = CollaboratorRequestForm({"idea": value}, owner=self.owner)

                self.assertFalse(form.is_valid())
                self.assertEqual(
                    form.errors["idea"], ["Select one of your own published projects."]
                )

    def test_posted_owner_cannot_make_another_students_project_selectable(self):
        form = CollaboratorRequestForm(
            {"idea": self.foreign_idea.pk, "owner": self.other_student.pk},
            owner=self.owner,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("idea", form.errors)
        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_student_without_projects_has_no_valid_selection(self):
        form = CollaboratorRequestForm(
            {"idea": self.first_idea.pk}, owner=self.no_projects_student
        )

        self.assertFalse(form.fields["idea"].queryset.exists())
        self.assertFalse(form.is_valid())
        self.assertIn("idea", form.errors)

    def test_investor_cannot_select_an_idea_even_with_invalid_ownership_data(self):
        investor = User.objects.create_user(
            email="request-form-investor@example.com",
            name="Test Investor",
            role=User.Role.INVESTOR,
        )
        idea = Idea.objects.create(
            title="Invalid investor-owned project",
            description="An intentionally invalid ownership fixture.",
            owner=investor,
        )
        form = CollaboratorRequestForm({"idea": idea.pk}, owner=investor)

        self.assertFalse(form.fields["idea"].queryset.exists())
        self.assertFalse(form.is_valid())
        self.assertIn("idea", form.errors)

    def test_anonymous_user_has_no_valid_selection(self):
        form = CollaboratorRequestForm(
            {"idea": self.first_idea.pk}, owner=AnonymousUser()
        )

        self.assertFalse(form.fields["idea"].queryset.exists())
        self.assertFalse(form.is_valid())
        self.assertIn("idea", form.errors)


class SendCollaboratorRequestTests(TestCase):
    duplicate_message = (
        "You have already sent a collaborator request to this student for this project."
    )

    @classmethod
    def setUpTestData(cls):
        cls.owner = create_student("send-request-owner@example.com")
        cls.receiver = create_student("send-request-receiver@example.com")
        cls.other_student = create_student("send-request-other@example.com")
        cls.investor = User.objects.create_user(
            email="send-request-investor@example.com",
            name="Test Investor",
            role=User.Role.INVESTOR,
        )
        cls.inactive = User.objects.create_user(
            email="send-request-inactive@example.com",
            name="Inactive Student",
            role=User.Role.STUDENT,
            is_active=False,
        )
        cls.idea = Idea.objects.create(
            title="Campus collaboration project",
            description="A project seeking collaborators.",
            owner=cls.owner,
        )
        cls.foreign_idea = Idea.objects.create(
            title="Another owner's project",
            description="A project owned by somebody else.",
            owner=cls.other_student,
        )

    def setUp(self):
        self.url = reverse("ideas:send_collaborator_request", args=[self.receiver.pk])
        self.profile_url = reverse(
            "accounts:collaborator_profile", args=[self.receiver.pk]
        )
        self.client.force_login(self.owner)

    def test_valid_request_is_saved_for_receiver_and_confirms_success(self):
        before = timezone.now()

        response = self.client.post(self.url, {"idea": self.idea.pk}, follow=True)

        self.assertEqual(response.redirect_chain, [(self.profile_url, 302)])
        self.assertContains(response, "Your collaborator request has been sent.")
        invitation = CollaboratorRequest.objects.get()
        self.assertEqual(invitation.idea, self.idea)
        self.assertEqual(invitation.sender, self.owner)
        self.assertEqual(invitation.receiver, self.receiver)
        self.assertEqual(invitation.status, CollaboratorRequest.Status.PENDING)
        self.assertGreaterEqual(invitation.timestamp, before)
        self.assertEqual(
            list(self.receiver.received_collaborator_requests.all()), [invitation]
        )
        self.assertFalse(Collaborator.objects.exists())
        self.assertFalse(Notification.objects.exists())

    def test_missing_project_returns_bound_form_error_without_saving(self):
        response = self.client.post(self.url, {})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["student"], self.receiver)
        form = response.context["collaborator_request_form"]
        self.assertTrue(form.is_bound)
        self.assertIn("idea", form.errors)
        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_malformed_empty_or_nonexistent_project_is_rejected(self):
        for value in ("", "not-an-id", "-1", "999999", "9" * 100):
            with self.subTest(value=value):
                response = self.client.post(self.url, {"idea": value})
                self.assertEqual(response.status_code, 200)
                self.assertIn("idea", response.context["collaborator_request_form"].errors)
                self.assertFalse(CollaboratorRequest.objects.exists())

    def test_another_owners_project_is_rejected(self):
        response = self.client.post(self.url, {"idea": self.foreign_idea.pk})

        self.assertEqual(response.status_code, 200)
        self.assertIn("idea", response.context["collaborator_request_form"].errors)
        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_anonymous_sender_is_asked_to_sign_in(self):
        self.client.logout()

        self.assertRedirects(
            self.client.post(self.url, {"idea": self.idea.pk}),
            f"{reverse('accounts:login')}?next={self.url}",
        )
        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_investor_cannot_send_a_request(self):
        self.client.force_login(self.investor)

        response = self.client.post(self.url, {"idea": self.idea.pk})

        self.assertEqual(response.status_code, 403)
        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_self_invitation_is_rejected(self):
        url = reverse("ideas:send_collaborator_request", args=[self.owner.pk])

        self.assertEqual(self.client.post(url, {"idea": self.idea.pk}).status_code, 403)
        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_nonstudent_inactive_and_missing_receivers_are_not_found(self):
        for student_id in (self.investor.pk, self.inactive.pk, self.inactive.pk + 100):
            with self.subTest(student_id=student_id):
                url = reverse("ideas:send_collaborator_request", args=[student_id])
                response = self.client.post(url, {"idea": self.idea.pk})
                self.assertEqual(response.status_code, 404)
                self.assertFalse(CollaboratorRequest.objects.exists())

    def test_student_without_projects_cannot_send_using_someone_elses_project(self):
        self.client.force_login(self.receiver)
        url = reverse("ideas:send_collaborator_request", args=[self.other_student.pk])

        response = self.client.post(url, {"idea": self.idea.pk})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["has_owned_ideas"])
        self.assertIn("idea", response.context["collaborator_request_form"].errors)
        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_non_post_methods_do_not_create_records(self):
        for method in ("GET", "PUT", "PATCH", "DELETE"):
            with self.subTest(method=method):
                self.assertEqual(self.client.generic(method, self.url).status_code, 405)

        self.assertFalse(CollaboratorRequest.objects.exists())
        self.assertFalse(Collaborator.objects.exists())

    def test_request_requires_a_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.owner)

        response = csrf_client.post(self.url, {"idea": self.idea.pk})

        self.assertEqual(response.status_code, 403)
        self.assertFalse(CollaboratorRequest.objects.exists())

    def test_request_with_a_valid_csrf_token_is_accepted(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.owner)
        csrf_client.get(self.profile_url)
        token = csrf_client.cookies["csrftoken"].value

        response = csrf_client.post(
            self.url, {"idea": self.idea.pk}, HTTP_X_CSRFTOKEN=token
        )

        self.assertRedirects(response, self.profile_url)
        self.assertEqual(CollaboratorRequest.objects.count(), 1)

    def test_extra_identity_and_status_fields_cannot_override_server_values(self):
        response = self.client.post(self.url, {
            "idea": self.idea.pk,
            "sender": self.investor.pk,
            "receiver": self.owner.pk,
            "status": CollaboratorRequest.Status.ACCEPTED,
        })

        self.assertRedirects(response, self.profile_url)
        invitation = CollaboratorRequest.objects.get()
        self.assertEqual(invitation.sender, self.owner)
        self.assertEqual(invitation.receiver, self.receiver)
        self.assertEqual(invitation.status, CollaboratorRequest.Status.PENDING)
        self.assertFalse(Collaborator.objects.exists())

    def test_duplicate_requests_preserve_original_status_and_timestamp(self):
        for status in CollaboratorRequest.Status.values:
            with self.subTest(status=status):
                idea = Idea.objects.create(
                    title=f"Project with {status} request",
                    description="A project seeking collaborators.",
                    owner=self.owner,
                )
                original = CollaboratorRequest.objects.create(
                    idea=idea, sender=self.owner, receiver=self.receiver, status=status
                )
                original_timestamp = original.timestamp

                response = self.client.post(self.url, {"idea": idea.pk})

                self.assertEqual(response.status_code, 200)
                form = response.context["collaborator_request_form"]
                self.assertIn(self.duplicate_message, form.non_field_errors())
                self.assertEqual(form["idea"].value(), str(idea.pk))
                self.assertEqual(list(idea.collaborator_requests.all()), [original])
                original.refresh_from_db()
                self.assertEqual(original.status, status)
                self.assertEqual(original.timestamp, original_timestamp)
        self.assertFalse(Collaborator.objects.exists())

    def test_same_receiver_can_be_invited_for_different_owned_projects(self):
        second_idea = Idea.objects.create(
            title="Another owned project",
            description="A different project seeking collaborators.",
            owner=self.owner,
        )

        for idea in (self.idea, second_idea):
            self.assertRedirects(
                self.client.post(self.url, {"idea": idea.pk}), self.profile_url
            )

        self.assertEqual(self.receiver.received_collaborator_requests.count(), 2)

    def test_same_project_can_have_requests_for_different_receivers(self):
        for receiver in (self.receiver, self.other_student):
            url = reverse("ideas:send_collaborator_request", args=[receiver.pk])
            response = self.client.post(url, {"idea": self.idea.pk})
            self.assertRedirects(
                response, reverse("accounts:collaborator_profile", args=[receiver.pk])
            )

        self.assertEqual(self.idea.collaborator_requests.count(), 2)

    def test_concurrent_winner_result_preserves_the_existing_request(self):
        winners = []

        def another_submission_won(*, idea, receiver, defaults):
            invitation = CollaboratorRequest.objects.create(
                idea=idea,
                receiver=receiver,
                sender=defaults["sender"],
                status=CollaboratorRequest.Status.REJECTED,
            )
            winners.append(invitation)
            return invitation, False

        with patch(
            "ideas.views.CollaboratorRequest.objects.get_or_create",
            side_effect=another_submission_won,
        ):
            response = self.client.post(self.url, {"idea": self.idea.pk})

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            self.duplicate_message,
            response.context["collaborator_request_form"].non_field_errors(),
        )
        invitation = CollaboratorRequest.objects.get()
        self.assertEqual(invitation.pk, winners[0].pk)
        self.assertEqual(invitation.status, CollaboratorRequest.Status.REJECTED)
        self.assertEqual(invitation.timestamp, winners[0].timestamp)

    def test_model_validation_errors_are_returned_without_saving(self):
        with patch(
            "ideas.views.CollaboratorRequest.full_clean",
            side_effect=ValidationError({"sender": "The sender is no longer eligible."}),
        ):
            response = self.client.post(self.url, {"idea": self.idea.pk})

        self.assertEqual(response.status_code, 200)
        form = response.context["collaborator_request_form"]
        self.assertIn("The sender is no longer eligible.", form.non_field_errors())
        self.assertEqual(form["idea"].value(), str(self.idea.pk))
        self.assertFalse(CollaboratorRequest.objects.exists())


class CollaboratorRequestWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = create_student("request-workflow-owner@example.com")
        cls.receiver = create_student("request-workflow-receiver@example.com")
        cls.idea = Idea.objects.create(
            title="Workflow campus project",
            description="A project seeking collaborators.",
            owner=cls.owner,
        )
        cls.foreign_idea = Idea.objects.create(
            title="Receiver's own project",
            description="A project the sender does not own.",
            owner=cls.receiver,
        )
        # Directory entries require a saved profile.
        from accounts.models import StudentProfile

        StudentProfile.objects.create(user=cls.receiver, bio="I build student tools.")

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.owner)
        self.profile_url = reverse(
            "accounts:collaborator_profile", args=[self.receiver.pk]
        )

    def open_request_form(self):
        directory = self.client.get(reverse("accounts:student_discovery"))
        self.assertContains(directory, f'href="{self.profile_url}"')
        response = self.client.get(self.profile_url)
        match = re.search(
            r'<form\b[^>]*id="collaborator-request-form"[^>]*>.*?</form>',
            response.content.decode(),
            re.DOTALL,
        )
        self.assertIsNotNone(match)
        html = match.group(0)
        action = re.search(r'\baction="([^"]+)"', html).group(1)
        token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html).group(1)
        return action, token

    def test_owner_submits_the_rendered_form_and_receiver_has_the_pending_request(self):
        action, token = self.open_request_form()

        response = self.client.post(action, {
            "idea": self.idea.pk, "csrfmiddlewaretoken": token,
        }, follow=True)

        self.assertEqual(response.redirect_chain, [(self.profile_url, 302)])
        self.assertContains(response, "Your collaborator request has been sent.")
        invitation = self.receiver.received_collaborator_requests.get()
        self.assertEqual(invitation.idea, self.idea)
        self.assertEqual(invitation.sender, self.owner)
        self.assertEqual(invitation.status, CollaboratorRequest.Status.PENDING)
        self.assertFalse(Collaborator.objects.exists())
        self.assertFalse(Notification.objects.exists())

    def test_missing_selection_shows_error_and_can_be_corrected(self):
        action, token = self.open_request_form()

        invalid = self.client.post(action, {"csrfmiddlewaretoken": token})

        self.assertContains(invalid, "Please select one of your published projects.")
        self.assertContains(invalid, 'id="collaborator-request-form"')
        self.assertFalse(CollaboratorRequest.objects.exists())

        corrected = self.client.post(action, {
            "idea": self.idea.pk, "csrfmiddlewaretoken": token,
        }, follow=True)

        self.assertContains(corrected, "Your collaborator request has been sent.")
        self.assertEqual(CollaboratorRequest.objects.count(), 1)

    def test_repeated_form_submission_shows_error_and_preserves_original_request(self):
        action, token = self.open_request_form()
        data = {"idea": self.idea.pk, "csrfmiddlewaretoken": token}
        self.assertRedirects(self.client.post(action, data), self.profile_url)
        original = CollaboratorRequest.objects.get()
        original_timestamp = original.timestamp

        duplicate = self.client.post(action, data)

        self.assertContains(
            duplicate,
            "You have already sent a collaborator request to this student for this project.",
        )
        self.assertContains(duplicate, f'value="{self.idea.pk}" selected')
        self.assertEqual(list(CollaboratorRequest.objects.all()), [original])
        original.refresh_from_db()
        self.assertEqual(original.status, CollaboratorRequest.Status.PENDING)
        self.assertEqual(original.timestamp, original_timestamp)

    def test_foreign_project_cannot_be_submitted_through_the_rendered_form(self):
        action, token = self.open_request_form()

        response = self.client.post(action, {
            "idea": self.foreign_idea.pk, "csrfmiddlewaretoken": token,
        })

        self.assertContains(response, "Select one of your own published projects.")
        self.assertContains(response, "I build student tools.")
        self.assertFalse(CollaboratorRequest.objects.exists())


class IdeaFormTests(TestCase):
    def test_valid_form_without_category(self):
        form = IdeaForm({"title": "My idea", "description": "Something useful."})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["development_stage"], "")
        self.assertEqual(form.cleaned_data["required_support"], [])

    def test_form_saves_updates_and_reloads_stage_and_support_selections(self):
        idea = Idea(owner=create_student("form-project-owner@example.com"))
        for stage, support in (
            ("prototype", ["funding", "technical_support"]),
            ("launched", ["mentoring", "marketing", "team_members"]),
        ):
            with self.subTest(stage=stage, support=support):
                form = IdeaForm(
                    {
                        "title": "Project needs",
                        "description": "A project seeking help.",
                        "development_stage": stage,
                        "required_support": support,
                    },
                    instance=idea,
                )
                self.assertTrue(form.is_valid(), form.errors)
                idea = form.save()
                idea.refresh_from_db()
                self.assertEqual(idea.development_stage, stage)
                self.assertEqual(idea.required_support, support)
                reopened = IdeaForm(instance=idea)
                self.assertEqual(reopened["development_stage"].value(), stage)
                self.assertEqual(reopened["required_support"].value(), support)

    def test_form_reports_invalid_stage_and_support_selections(self):
        for field, value in (
            ("development_stage", "unknown"),
            ("required_support", ["unknown"]),
            ("required_support", ["funding", "funding"]),
        ):
            with self.subTest(field=field, value=value):
                form = IdeaForm({
                    "title": "Invalid selection",
                    "description": "A project with an invalid selection.",
                    field: value,
                })
                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)

    def test_blank_stage_and_unselected_support_clear_existing_values(self):
        idea = Idea.objects.create(
            title="Original project",
            description="A project with saved needs.",
            owner=create_student("clear-project-needs@example.com"),
            development_stage="mvp",
            required_support=["funding", "technical_support"],
        )
        # Browsers omit the support key when no checkboxes are selected.
        form = IdeaForm(
            {
                "title": idea.title,
                "description": idea.description,
                "development_stage": "",
            },
            instance=idea,
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        idea.refresh_from_db()
        self.assertEqual(idea.development_stage, "")
        self.assertEqual(idea.required_support, [])

    def test_owner_and_system_fields_cannot_be_changed_through_form(self):
        owner = create_student("protected-project-owner@example.com")
        other = create_student("other-project-owner@example.com")
        idea = Idea.objects.create(
            title="Original project", description="Original description.",
            owner=owner, demo_key="protected-project",
        )
        published_at = idea.published_at
        form = IdeaForm(
            {
                "title": "Updated project",
                "description": "Updated description.",
                "owner": str(other.pk),
                "published_at": "2000-01-01T00:00:00Z",
                "demo_key": "changed-key",
            },
            instance=idea,
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        idea.refresh_from_db()
        self.assertEqual(idea.owner_id, owner.pk)
        self.assertEqual(idea.published_at, published_at)
        self.assertEqual(idea.demo_key, "protected-project")

    def test_title_is_required(self):
        form = IdeaForm({"title": "", "description": "Something useful."})
        self.assertFalse(form.is_valid())
        self.assertEqual(list(form.errors), ["title"])

    def test_description_is_required(self):
        form = IdeaForm({"title": "My idea", "description": ""})
        self.assertFalse(form.is_valid())
        self.assertEqual(list(form.errors), ["description"])

    def test_whitespace_only_values_count_as_missing(self):
        form = IdeaForm({"title": "   ", "description": "\n  "})
        self.assertFalse(form.is_valid())
        self.assertEqual(set(form.errors), {"title", "description"})

    def test_fields_follow_the_wireframe_order(self):
        self.assertEqual(list(IdeaForm().fields), [
            "title", "description", "category", "development_stage", "required_support",
        ])


class PublishIdeaAccessTests(TestCase):
    def setUp(self):
        self.url = reverse("ideas:publish")

    def test_anonymous_visitor_is_redirected_to_login(self):
        response = self.client.get(self.url)
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={self.url}"
        )

    def test_anonymous_post_does_not_create_an_idea(self):
        self.client.post(self.url, {"title": "T", "description": "D"})
        self.assertEqual(Idea.objects.count(), 0)

    def test_investor_gets_403(self):
        investor = User.objects.create_user(
            email="investor@example.com",
            password="A-valid-password-123!",
            name="Test Investor",
            role=User.Role.INVESTOR,
        )
        self.client.force_login(investor)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        response = self.client.post(self.url, {"title": "T", "description": "D"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Idea.objects.count(), 0)

    def test_student_sees_the_form(self):
        self.client.force_login(create_student())
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "ideas/idea_form.html")


class SubmitIdeaTests(TestCase):
    """Criterion: Submit an idea (US001, #4)."""

    def setUp(self):
        self.student = create_student()
        self.client.force_login(self.student)
        self.url = reverse("ideas:publish")

    def test_valid_idea_is_published_and_visible_to_other_users(self):
        response = self.client.post(
            self.url, {"title": "Campus bikes", "description": "Share bikes."}
        )
        self.assertRedirects(response, reverse("ideas:home"))
        idea = Idea.objects.get()
        self.assertEqual(idea.owner, self.student)
        self.assertEqual(idea.title, "Campus bikes")
        # Available to other users: another account can read it.
        other = create_student("other@example.com")
        self.assertIn(idea, Idea.objects.exclude(owner=other))

    def test_idea_is_published_with_the_selected_category(self):
        category = Category.objects.get(name="Health")
        self.client.post(
            self.url,
            {"title": "Clinic app", "description": "Book visits.", "category": category.pk},
        )
        self.assertEqual(Idea.objects.get().category, category)

    def test_success_message_is_shown_after_publishing(self):
        response = self.client.post(
            self.url,
            {"title": "Campus bikes", "description": "Share bikes."},
            follow=True,
        )
        self.assertContains(response, "Your idea has been published.")

    def test_owner_cannot_be_set_from_the_form(self):
        other = create_student("other@example.com")
        self.client.post(
            self.url,
            {"title": "Mine", "description": "Mine.", "owner": other.pk},
        )
        self.assertEqual(Idea.objects.get().owner, self.student)

    def test_publication_notifies_following_investors_only(self):
        follower = User.objects.create_user(
            email="follower@example.com",
            password="A-valid-password-123!",
            name="Following Investor",
            role=User.Role.INVESTOR,
        )
        non_follower = User.objects.create_user(
            email="non-follower@example.com",
            password="A-valid-password-123!",
            name="Other Investor",
            role=User.Role.INVESTOR,
        )
        Follow.objects.create(investor=follower, student=self.student)

        self.client.post(
            self.url, {"title": "Campus bikes", "description": "Share bikes."}
        )

        notification = Notification.objects.get()
        idea = Idea.objects.get()
        self.assertEqual(notification.type, Notification.Type.IDEA_PUBLISHED)
        self.assertEqual(notification.idea, idea)
        self.assertEqual(notification.recipient, follower)
        self.assertFalse(Notification.objects.filter(recipient=self.student).exists())
        self.assertFalse(Notification.objects.filter(recipient=non_follower).exists())

    def test_invalid_publication_does_not_notify_followers(self):
        follower = User.objects.create_user(
            email="invalid-follower@example.com",
            password="A-valid-password-123!",
            name="Following Investor",
            role=User.Role.INVESTOR,
        )
        Follow.objects.create(investor=follower, student=self.student)

        response = self.client.post(self.url, {"title": "", "description": ""})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Idea.objects.exists())
        self.assertFalse(Notification.objects.exists())

    def test_editing_an_idea_does_not_create_publication_notifications(self):
        follower = User.objects.create_user(
            email="edit-follower@example.com",
            password="A-valid-password-123!",
            name="Following Investor",
            role=User.Role.INVESTOR,
        )
        Follow.objects.create(investor=follower, student=self.student)
        idea = Idea.objects.create(
            title="Original", description="Original description", owner=self.student
        )

        response = self.client.post(
            reverse("ideas:edit", args=[idea.pk]),
            {"title": "Updated", "description": "Updated description"},
        )

        self.assertRedirects(response, reverse("ideas:home"))
        self.assertFalse(Notification.objects.exists())


class EditIdeaTests(TestCase):
    def setUp(self):
        self.owner = create_student()
        self.category = Category.objects.get(name="Technology")
        self.idea = Idea.objects.create(
            title="Original title",
            description="Original description",
            owner=self.owner,
        )
        self.url = reverse("ideas:edit", args=[self.idea.pk])
        self.client.force_login(self.owner)

    def test_owner_can_update_title_description_and_category(self):
        response = self.client.post(
            self.url,
            {
                "title": "Updated title",
                "description": "Updated description",
                "category": self.category.pk,
            },
        )
        self.assertRedirects(response, reverse("ideas:home"))
        self.idea.refresh_from_db()
        self.assertEqual(self.idea.title, "Updated title")
        self.assertEqual(self.idea.description, "Updated description")
        self.assertEqual(self.idea.category, self.category)

    def test_owner_sees_edit_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Edit idea")
        self.assertContains(response, "Save changes")

    def test_another_student_gets_403_for_direct_edit_url_request(self):
        other = create_student("other@example.com")
        self.client.force_login(other)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_another_student_gets_403_for_post_to_owner_edit_url(self):
        other = create_student("other@example.com")
        self.client.force_login(other)
        response = self.client.post(
            self.url, {"title": "Hijacked", "description": "Changed"}
        )
        self.assertEqual(response.status_code, 403)
        self.idea.refresh_from_db()
        self.assertEqual(self.idea.title, "Original title")

    def test_investor_gets_403(self):
        investor = User.objects.create_user(
            email="investor@example.com",
            password="A-valid-password-123!",
            name="Test Investor",
            role=User.Role.INVESTOR,
        )
        self.client.force_login(investor)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(
            self.client.post(
                self.url, {"title": "Changed", "description": "Changed"}
            ).status_code,
            403,
        )

    def test_missing_or_whitespace_required_fields_are_not_saved(self):
        invalid_payloads = [
            ({}, ("title", "description")),
            ({"title": "", "description": "New description"}, ("title",)),
            ({"title": "New title", "description": ""}, ("description",)),
            ({"title": "   ", "description": "New description"}, ("title",)),
            ({"title": "New title", "description": " \n "}, ("description",)),
        ]
        for payload, missing_fields in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.post(self.url, payload)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(set(response.context["form"].errors), set(missing_fields))
                for field in missing_fields:
                    self.assertContains(response, f"Please enter a {field} for your idea.")
                self.idea.refresh_from_db()
                self.assertEqual(self.idea.title, "Original title")
                self.assertEqual(self.idea.description, "Original description")


class ProjectStageSupportWorkflowTests(TestCase):
    def setUp(self):
        self.owner = create_student("project-needs-owner@example.com")
        self.category = Category.objects.get(name="Technology")
        self.publish_url = reverse("ideas:publish")
        self.client.force_login(self.owner)

    def payload(self, **overrides):
        data = {
            "title": "Project seeking support",
            "description": "A project with stage and support needs.",
            "category": str(self.category.pk),
            "development_stage": "prototype",
            "required_support": ["funding", "technical_support"],
        }
        data.update(overrides)
        return data

    def existing_project(self):
        return Idea.objects.create(
            title="Original project", description="Original description.",
            owner=self.owner, category=self.category,
            development_stage="mvp", required_support=["mentoring"],
        )

    def test_create_update_clear_and_reopen_project_needs(self):
        response = self.client.post(self.publish_url, self.payload())
        self.assertRedirects(response, reverse("ideas:home"))
        idea = Idea.objects.get(owner=self.owner)
        self.assertEqual(idea.development_stage, "prototype")
        self.assertEqual(idea.required_support, ["funding", "technical_support"])
        edit_url = reverse("ideas:edit", args=[idea.pk])
        response = self.client.get(edit_url)
        self.assertEqual(response.context["form"]["development_stage"].value(), "prototype")
        self.assertEqual(response.context["form"]["required_support"].value(), ["funding", "technical_support"])

        response = self.client.post(edit_url, self.payload(
            development_stage="growth", required_support=["marketing", "team_members"],
        ))
        self.assertRedirects(response, reverse("ideas:home"))
        idea.refresh_from_db()
        self.assertEqual(idea.development_stage, "growth")
        self.assertEqual(idea.required_support, ["marketing", "team_members"])
        response = self.client.get(edit_url)
        self.assertEqual(response.context["form"]["development_stage"].value(), "growth")
        self.assertEqual(response.context["form"]["required_support"].value(), ["marketing", "team_members"])

        cleared = self.payload(development_stage="")
        # An unchecked checkbox group is absent from the browser submission.
        cleared.pop("required_support")
        response = self.client.post(edit_url, cleared)
        self.assertRedirects(response, reverse("ideas:home"))
        idea.refresh_from_db()
        self.assertEqual(idea.development_stage, "")
        self.assertEqual(idea.required_support, [])
        response = self.client.get(edit_url)
        self.assertEqual(response.context["form"]["development_stage"].value(), "")
        self.assertEqual(response.context["form"]["required_support"].value(), [])
        self.assertEqual(idea.owner_id, self.owner.pk)
        self.assertEqual(Idea.objects.count(), 1)

    def test_invalid_metadata_does_not_publish_a_project(self):
        for field, value in (
            ("development_stage", "unknown"),
            ("required_support", ["unknown"]),
            ("required_support", ["funding", "funding"]),
        ):
            with self.subTest(field=field, value=value):
                response = self.client.post(self.publish_url, self.payload(**{field: value}))
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.assertFalse(Idea.objects.exists())

    def test_invalid_metadata_does_not_change_an_existing_project(self):
        idea = self.existing_project()
        edit_url = reverse("ideas:edit", args=[idea.pk])
        for field, value in (
            ("development_stage", "unknown"),
            ("required_support", ["unknown"]),
            ("required_support", ["funding", "funding"]),
        ):
            with self.subTest(field=field, value=value):
                response = self.client.post(edit_url, self.payload(**{field: value}))
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                idea.refresh_from_db()
                self.assertEqual(idea.title, "Original project")
                self.assertEqual(idea.description, "Original description.")
                self.assertEqual(idea.development_stage, "mvp")
                self.assertEqual(idea.required_support, ["mentoring"])
                self.assertEqual(idea.category_id, self.category.pk)
                self.assertEqual(idea.owner_id, self.owner.pk)

    def test_other_students_and_investors_cannot_change_project_needs(self):
        idea = self.existing_project()
        other = create_student("project-needs-other@example.com")
        investor = User.objects.create_user(
            email="project-needs-no-edit@example.com", name="Investor",
            password="Project-needs-password-123!", role=User.Role.INVESTOR,
        )
        for viewer in (other, investor):
            with self.subTest(role=viewer.role):
                self.client.force_login(viewer)
                response = self.client.post(
                    reverse("ideas:edit", args=[idea.pk]), self.payload(),
                )
                self.assertEqual(response.status_code, 403)
                idea.refresh_from_db()
                self.assertEqual(idea.title, "Original project")
                self.assertEqual(idea.development_stage, "mvp")
                self.assertEqual(idea.required_support, ["mentoring"])
                self.assertEqual(idea.owner_id, self.owner.pk)

    def test_anonymous_and_investor_submissions_cannot_create_projects(self):
        idea = self.existing_project()
        self.client.logout()
        for url in (self.publish_url, reverse("ideas:edit", args=[idea.pk])):
            with self.subTest(url=url):
                response = self.client.post(url, self.payload())
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(reverse("accounts:login")))

        investor = User.objects.create_user(
            email="project-needs-no-publish@example.com", name="Investor",
            password="Project-needs-password-123!", role=User.Role.INVESTOR,
        )
        self.client.force_login(investor)
        self.assertEqual(self.client.post(self.publish_url, self.payload()).status_code, 403)
        self.assertEqual(Idea.objects.count(), 1)
        idea.refresh_from_db()
        self.assertEqual(idea.development_stage, "mvp")
        self.assertEqual(idea.required_support, ["mentoring"])


class RequireEssentialInformationTests(TestCase):
    """Criterion: Require essential information (US001, #4)."""

    def setUp(self):
        self.client.force_login(create_student())
        self.url = reverse("ideas:publish")

    def assertNotPublished(self, response, *messages):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Idea.objects.count(), 0)
        for message in messages:
            self.assertContains(response, message)

    def test_missing_title_asks_for_the_title(self):
        response = self.client.post(self.url, {"title": "", "description": "Text."})
        self.assertNotPublished(response, "Please enter a title for your idea.")
        self.assertNotContains(response, "Please enter a description for your idea.")

    def test_missing_description_asks_for_the_description(self):
        response = self.client.post(self.url, {"title": "Title", "description": ""})
        self.assertNotPublished(response, "Please enter a description for your idea.")
        self.assertNotContains(response, "Please enter a title for your idea.")

    def test_missing_both_asks_for_both(self):
        response = self.client.post(self.url, {"title": "", "description": ""})
        self.assertNotPublished(
            response,
            "Please enter a title for your idea.",
            "Please enter a description for your idea.",
        )

    def test_entered_values_are_kept_when_validation_fails(self):
        response = self.client.post(self.url, {"title": "Keep me", "description": ""})
        self.assertContains(response, "Keep me")


class IdeaFormPageTests(TestCase):
    def assertSupportChecked(self, response, expected):
        controls = re.findall(
            r'<input\b[^>]*\bname="required_support"[^>]*>', response.content.decode()
        )
        checked = {
            re.search(r'\bvalue="([^"]+)"', control).group(1)
            for control in controls if re.search(r'\bchecked(?:\s|=|>)', control)
        }
        self.assertEqual(checked, set(expected))

    def test_form_follows_the_wireframe(self):
        self.client.force_login(create_student())
        html = self.client.get(reverse("ideas:publish")).content.decode()
        # Check the page's form content independently of document metadata.
        html = html.split("<main", 1)[1].split("</main>", 1)[0]
        positions = [
            html.index('name="title"'),
            html.index('name="description"'),
            html.index('name="category"'),
            html.index('name="development_stage"'),
            html.index('name="required_support"'),
            html.index(">Publish</button>"),
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("Technology", html)

    def test_create_and_edit_pages_offer_stage_and_support_options(self):
        owner = create_student()
        self.client.force_login(owner)
        idea = Idea.objects.create(
            title="Project options", description="An existing project.", owner=owner,
        )
        for url in (reverse("ideas:publish"), reverse("ideas:edit", args=[idea.pk])):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'name="development_stage"')
                self.assertContains(response, 'name="required_support"', count=5)
                self.assertContains(response, 'type="checkbox"', count=5)
                self.assertContains(response, '<legend class="form-label">')
                self.assertContains(response, 'id="id_required_support_helptext"')
                for stage, label in Idea.DevelopmentStage.choices:
                    self.assertContains(response, f'<option value="{stage}">{label}</option>', html=True)
                for label in Idea.SupportType.labels:
                    self.assertContains(response, label)

    def test_edit_page_preselects_saved_stage_and_support(self):
        owner = create_student()
        idea = Idea.objects.create(
            title="Saved needs", description="A project seeking help.", owner=owner,
            development_stage="mvp", required_support=["funding", "technical_support"],
        )
        self.client.force_login(owner)

        response = self.client.get(reverse("ideas:edit", args=[idea.pk]))

        self.assertContains(response, '<option value="mvp" selected>MVP</option>', html=True)
        self.assertSupportChecked(response, {"funding", "technical_support"})

    def test_invalid_create_and_edit_pages_show_errors_and_keep_valid_selections(self):
        owner = create_student()
        idea = Idea.objects.create(
            title="Original needs", description="Original description.", owner=owner,
            development_stage="growth", required_support=["mentoring"],
        )
        self.client.force_login(owner)
        for url in (reverse("ideas:publish"), reverse("ideas:edit", args=[idea.pk])):
            for overrides, error_field, checked in (
                ({"description": ""}, "description", {"funding", "technical_support"}),
                ({"development_stage": "unknown"}, "development_stage", {"funding", "technical_support"}),
                ({"required_support": ["funding", "unknown"]}, "required_support", {"funding"}),
            ):
                with self.subTest(url=url, error=error_field):
                    data = {
                        "title": "Keep entered title",
                        "description": "Keep entered description.",
                        "development_stage": "prototype",
                        "required_support": ["funding", "technical_support"],
                    }
                    data.update(overrides)
                    response = self.client.post(url, data)
                    self.assertEqual(response.status_code, 200)
                    self.assertContains(response, f'id="id_{error_field}_error"')
                    self.assertContains(response, 'value="Keep entered title"')
                    self.assertSupportChecked(response, checked)
                    if error_field != "development_stage":
                        self.assertContains(response, '<option value="prototype" selected>Prototype</option>', html=True)
                    idea.refresh_from_db()
                    self.assertEqual(idea.title, "Original needs")
                    self.assertEqual(idea.description, "Original description.")
                    self.assertEqual(idea.development_stage, "growth")
                    self.assertEqual(idea.required_support, ["mentoring"])
                    self.assertEqual(Idea.objects.count(), 1)

    def test_students_see_the_publish_link(self):
        self.client.force_login(create_student())
        response = self.client.get(reverse("ideas:home"))
        self.assertContains(response, reverse("ideas:publish"))

    def test_anonymous_visitors_do_not_see_the_publish_link(self):
        response = self.client.get(reverse("ideas:home"))
        self.assertNotContains(response, reverse("ideas:publish"))

    def test_investors_do_not_see_the_publish_link(self):
        investor = User.objects.create_user(
            email="investor@example.com",
            password="A-valid-password-123!",
            name="Test Investor",
            role=User.Role.INVESTOR,
        )
        self.client.force_login(investor)
        response = self.client.get(reverse("ideas:home"))
        self.assertNotContains(response, reverse("ideas:publish"))


class DiscoveryPageTemplateTests(TestCase):
    def test_discovery_controls_and_empty_state_render(self):
        response = self.client.get(reverse("ideas:home"))

        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, 'method="get"')
        self.assertContains(response, 'name="category"')
        self.assertContains(response, 'role="status"')
        self.assertContains(response, "No published ideas yet.")
        self.assertNotContains(response, "Clear filter")

    def test_invalid_category_shows_no_match_message(self):
        response = self.client.get(reverse("ideas:home"), {"category": "climate"})

        self.assertContains(response, "No ideas were found in this category.")

    def test_unknown_category_id_shows_no_match_message(self):
        response = self.client.get(reverse("ideas:home"), {"category": "999999"})

        self.assertEqual(list(response.context["ideas"]), [])
        self.assertContains(response, "No ideas were found in this category.")
        self.assertContains(
            response,
            '<a href="/" class="btn btn-outline-secondary">Clear filter</a>',
            html=True,
        )

    def test_every_category_is_offered_as_a_filter_option(self):
        category = Category.objects.create(name="Climate test")

        response = self.client.get(reverse("ideas:home"))

        self.assertContains(
            response,
            f'<option value="{category.pk}">{category.name}</option>',
            html=True,
        )

    def test_selected_category_is_marked_in_the_filter(self):
        climate = Category.objects.create(name="Climate test")
        health = Category.objects.create(name="Health test")

        response = self.client.get(reverse("ideas:home"), {"category": climate.pk})

        self.assertContains(
            response,
            f'<option value="{climate.pk}" selected>{climate.name}</option>',
            html=True,
        )
        self.assertContains(
            response,
            f'<option value="{health.pk}">{health.name}</option>',
            html=True,
        )

    def test_card_shows_category_badge(self):
        category = Category.objects.create(name="Climate test")
        Idea.objects.create(
            title="Solar co-op",
            description="Share solar panels.",
            owner=create_student(),
            category=category,
        )

        response = self.client.get(reverse("ideas:home"))

        self.assertContains(
            response,
            '<span class="badge text-bg-secondary">Climate test</span>',
            html=True,
        )

    def test_cards_render_project_metadata_only_when_provided(self):
        student = create_student()
        Idea.objects.create(
            title="Campus trials",
            description="A project ready for campus trials.",
            owner=student,
            development_stage=Idea.DevelopmentStage.PROTOTYPE,
            required_support=[Idea.SupportType.FUNDING, Idea.SupportType.MENTORING],
        )
        Idea.objects.create(
            title="Older project",
            description="A project published without stage or support details.",
            owner=student,
        )

        response = self.client.get(reverse("ideas:home"))

        self.assertContains(response, "Older project")
        self.assertContains(response, 'data-stage="prototype"', count=1)
        self.assertContains(response, "Prototype")
        self.assertContains(response, "Looking for", count=1)
        self.assertContains(response, "<strong>funding, mentoring</strong>", html=True)

    def test_card_truncates_long_descriptions(self):
        description = " ".join(f"word{i}" for i in range(40))
        Idea.objects.create(
            title="Long idea",
            description=description,
            owner=create_student(),
        )

        response = self.client.get(reverse("ideas:home"))

        self.assertContains(response, "word29 …")
        self.assertNotContains(response, "word30")


class SeedDemoIdeasCommandTests(TestCase):
    def run_command(self, *args):
        out = StringIO()
        call_command("seed_demo_ideas", *args, stdout=out)
        return out.getvalue()

    def test_creates_the_sample_ideas_in_every_category(self):
        self.run_command()

        self.assertEqual(Idea.objects.count(), len(DEMO_IDEAS))
        used = set(Idea.objects.values_list("category__name", flat=True))
        self.assertTrue(
            {
                "Technology",
                "Health",
                "Education",
                "Sustainability",
                "Finance",
                "Social impact",
                "Other",
            }
            <= used
        )

    def test_demo_authors_are_students_who_cannot_sign_in(self):
        self.run_command()

        authors = User.objects.filter(demo_key__startswith=DEMO_AUTHOR_KEY_PREFIX)
        self.assertEqual(authors.count(), 4)
        for author in authors:
            self.assertTrue(author.is_student)
            self.assertFalse(author.has_usable_password())
            self.assertIsNone(authenticate(email=author.email, password="any-password"))

    def test_rerun_restores_unusable_password_for_an_existing_demo_author(self):
        self.run_command()
        author = User.objects.get(demo_key=f"{DEMO_AUTHOR_KEY_PREFIX}lucia.moreno")
        author.set_password("Temporary-password-123!")
        author.save(update_fields=["password"])

        self.run_command()

        author.refresh_from_db()
        self.assertFalse(author.has_usable_password())
        self.assertIsNone(authenticate(email=author.email, password="Temporary-password-123!"))

    def test_running_twice_does_not_duplicate_ideas(self):
        self.run_command()
        output = self.run_command()

        self.assertEqual(
            Idea.objects.filter(demo_key__startswith=DEMO_IDEA_KEY_PREFIX).count(),
            len(DEMO_IDEAS),
        )
        self.assertEqual(
            User.objects.filter(demo_key__startswith=DEMO_AUTHOR_KEY_PREFIX).count(), 4
        )
        self.assertIn("Created 0 sample ideas", output)

    def test_rerun_after_idea_is_renamed_preserves_it_without_a_duplicate(self):
        self.run_command()
        idea = Idea.objects.get(demo_key=f"{DEMO_IDEA_KEY_PREFIX}campus-lost-found-app")
        idea.title = "Community lost property board"
        idea.description = "A revised description that a rerun should preserve."
        idea.save(update_fields=["title", "description"])

        self.run_command()

        self.assertEqual(
            Idea.objects.filter(demo_key=f"{DEMO_IDEA_KEY_PREFIX}campus-lost-found-app").count(),
            1,
        )
        idea.refresh_from_db()
        self.assertEqual(idea.title, "Community lost property board")
        self.assertEqual(idea.description, "A revised description that a rerun should preserve.")
        self.assertFalse(Idea.objects.filter(title="Campus lost & found app").exists())

    def test_sample_ideas_appear_on_the_discovery_page(self):
        self.run_command()

        response = self.client.get(reverse("ideas:home"))

        self.assertContains(response, "Campus lost &amp; found app")

    def test_remove_deletes_marked_demo_ideas_and_unreferenced_demo_authors(self):
        real_idea = Idea.objects.create(
            title="Real idea",
            description="Published by a real student.",
            owner=create_student(),
        )
        self.run_command()
        self.assertEqual(
            Idea.objects.filter(demo_key__startswith=DEMO_IDEA_KEY_PREFIX).count(),
            len(DEMO_IDEAS),
        )
        renamed_idea = Idea.objects.get(demo_key=f"{DEMO_IDEA_KEY_PREFIX}campus-lost-found-app")
        renamed_idea.title = "Community lost property board"
        renamed_idea.save(update_fields=["title"])

        output = self.run_command("--remove")

        self.assertEqual(list(Idea.objects.all()), [real_idea])
        self.assertFalse(User.objects.filter(demo_key__startswith=DEMO_AUTHOR_KEY_PREFIX).exists())
        self.assertIn("Removed 20 sample ideas and 4 demo authors", output)

    def test_reserved_email_collision_aborts_without_creating_demo_records(self):
        collision = User.objects.create_user(
            email=demo_email(DEMO_STUDENTS[0][0]),
            password="Real-account-password-123!",
            name="Real Account",
            role=User.Role.INVESTOR,
        )

        with self.assertRaisesMessage(CommandError, "identity mismatch"):
            self.run_command()

        collision.refresh_from_db()
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(Idea.objects.count(), 0)
        self.assertFalse(User.objects.filter(demo_key__startswith=DEMO_AUTHOR_KEY_PREFIX).exists())

    def test_reserved_email_collision_preserves_account_password_role_and_name(self):
        collision = User.objects.create_user(
            email=demo_email(DEMO_STUDENTS[0][0]),
            password="Real-account-password-123!",
            name="Real Account",
            role=User.Role.INVESTOR,
        )
        real_idea = Idea.objects.create(
            title="Account owner's existing idea",
            description="This must survive a failed seed attempt.",
            owner=collision,
        )
        original = (collision.password, collision.name, collision.role, collision.email)

        with self.assertRaises(CommandError):
            self.run_command()

        collision.refresh_from_db()
        self.assertEqual(
            (collision.password, collision.name, collision.role, collision.email), original
        )
        self.assertTrue(collision.check_password("Real-account-password-123!"))
        self.assertTrue(Idea.objects.filter(pk=real_idea.pk, owner=collision).exists())

    def test_collision_late_in_author_list_does_not_partially_seed_earlier_authors(self):
        User.objects.create_user(
            email=demo_email(DEMO_STUDENTS[-1][0]),
            password="Real-account-password-123!",
            name="Existing Account",
            role=User.Role.STUDENT,
        )

        with self.assertRaises(CommandError):
            self.run_command()

        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(Idea.objects.count(), 0)

    def test_reserved_email_with_another_demo_key_is_rejected_without_changes(self):
        account = User.objects.create_user(
            email=demo_email(DEMO_STUDENTS[0][0]),
            password="Existing-password-123!",
            name="Mismatched Account",
            role=User.Role.STUDENT,
            demo_key=f"{DEMO_AUTHOR_KEY_PREFIX}not-lucia",
        )
        original = (account.email, account.name, account.password, account.demo_key)

        with self.assertRaisesMessage(CommandError, "identity mismatch"):
            self.run_command()

        account.refresh_from_db()
        self.assertEqual(
            (account.email, account.name, account.password, account.demo_key), original
        )
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(Idea.objects.count(), 0)

    def test_demo_author_key_with_another_email_is_rejected_without_changes(self):
        account = User.objects.create_user(
            email="someone-else@example.com",
            password="Existing-password-123!",
            name="Mismatched Account",
            role=User.Role.STUDENT,
            demo_key=f"{DEMO_AUTHOR_KEY_PREFIX}{DEMO_STUDENTS[0][0]}",
        )
        original = (account.email, account.name, account.password, account.demo_key)

        with self.assertRaisesMessage(CommandError, "identity mismatch"):
            self.run_command()

        account.refresh_from_db()
        self.assertEqual(
            (account.email, account.name, account.password, account.demo_key), original
        )
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(Idea.objects.count(), 0)

    def test_existing_demo_idea_key_with_unexpected_owner_is_rejected(self):
        self.run_command()
        idea = Idea.objects.get(demo_key=f"{DEMO_IDEA_KEY_PREFIX}campus-lost-found-app")
        wrong_owner = User.objects.get(demo_key=f"{DEMO_AUTHOR_KEY_PREFIX}daniel.ruiz")
        idea.owner = wrong_owner
        idea.save(update_fields=["owner"])
        original_idea_count = Idea.objects.count()
        original_user_count = User.objects.count()

        with self.assertRaisesMessage(CommandError, "ownership mismatch"):
            self.run_command()

        idea.refresh_from_db()
        self.assertEqual(idea.owner, wrong_owner)
        self.assertEqual(Idea.objects.count(), original_idea_count)
        self.assertEqual(User.objects.count(), original_user_count)

    def test_remove_ignores_an_unmarked_account_with_reserved_demo_email(self):
        real_author = User.objects.create_user(
            email=demo_email(DEMO_STUDENTS[0][0]),
            password="Real-account-password-123!",
            name="Real Account",
            role=User.Role.STUDENT,
        )
        real_idea = Idea.objects.create(
            title="Existing real idea",
            description="This record predates the demo command.",
            owner=real_author,
        )

        self.run_command("--remove")

        self.assertTrue(User.objects.filter(pk=real_author.pk).exists())
        self.assertTrue(Idea.objects.filter(pk=real_idea.pk).exists())

    def test_remove_preserves_unrelated_ideas_owned_by_demo_authors(self):
        self.run_command()
        demo_author = User.objects.get(demo_key=f"{DEMO_AUTHOR_KEY_PREFIX}lucia.moreno")
        unrelated_idea = Idea.objects.create(
            title="Admin-created follow-up",
            description="This is not a seeded sample idea.",
            owner=demo_author,
        )

        self.run_command("--remove")

        self.assertTrue(Idea.objects.filter(pk=unrelated_idea.pk).exists())
        self.assertTrue(User.objects.filter(pk=demo_author.pk).exists())
        self.assertFalse(
            Idea.objects.filter(demo_key__startswith=DEMO_IDEA_KEY_PREFIX).exists()
        )
        self.assertEqual(
            User.objects.filter(demo_key__startswith=DEMO_AUTHOR_KEY_PREFIX).count(), 1
        )

    def test_remove_preserves_unlisted_records_sharing_demo_key_prefixes(self):
        self.run_command()
        extra_author_key = f"{DEMO_AUTHOR_KEY_PREFIX}archived-contributor"
        extra_idea_key = f"{DEMO_IDEA_KEY_PREFIX}archived-proposal"
        extra_author = User.objects.create_user(
            email="archived-contributor@example.com",
            password=None,
            name="Archived Contributor",
            role=User.Role.STUDENT,
            demo_key=extra_author_key,
        )
        extra_idea = Idea.objects.create(
            title="Archived proposal",
            description="Not part of this command's current fixture.",
            owner=extra_author,
            demo_key=extra_idea_key,
        )
        expected_author_keys = [
            f"{DEMO_AUTHOR_KEY_PREFIX}{username}" for username, _ in DEMO_STUDENTS
        ]
        expected_idea_keys = [
            f"{DEMO_IDEA_KEY_PREFIX}{idea_key}" for idea_key, *_ in DEMO_IDEAS
        ]

        self.run_command("--remove")

        self.assertFalse(User.objects.filter(demo_key__in=expected_author_keys).exists())
        self.assertFalse(Idea.objects.filter(demo_key__in=expected_idea_keys).exists())
        self.assertTrue(User.objects.filter(pk=extra_author.pk, demo_key=extra_author_key).exists())
        self.assertTrue(Idea.objects.filter(pk=extra_idea.pk, demo_key=extra_idea_key).exists())

    def test_missing_categories_stop_the_command(self):
        Category.objects.filter(name="Finance").delete()

        with self.assertRaisesMessage(CommandError, "Missing categories: Finance"):
            self.run_command()
        self.assertEqual(Idea.objects.count(), 0)


@override_settings(ALLOW_ANONYMOUS_ACCESS=True)
class IdeaAcceptanceJourneyTests(TestCase):
    """US001-US004: stored publications and edits are visible to another account."""

    password = "Idea-acceptance-123!"

    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            email="idea-owner@example.com",
            password=cls.password,
            name="Idea Owner",
            role=User.Role.STUDENT,
        )
        cls.investor = User.objects.create_user(
            email="idea-reader@example.com",
            password=cls.password,
            name="Idea Reader",
            role=User.Role.INVESTOR,
        )
        cls.technology = Category.objects.create(name="Acceptance technology")
        cls.health = Category.objects.create(name="Acceptance health")
        cls.empty_category = Category.objects.create(name="Acceptance empty")

    def setUp(self):
        self.home_url = reverse("ideas:home")
        self.investor_client = Client()
        for client, user in ((self.client, self.student), (self.investor_client, self.investor)):
            response = client.post(
                reverse("accounts:login"),
                {"username": user.email, "password": self.password},
            )
            self.assertRedirects(response, self.home_url)
            self.assertEqual(response.wsgi_request.user.pk, user.pk)

    def publish_idea(self, title, description, category):
        response = self.client.post(
            reverse("ideas:publish"),
            {"title": title, "description": description, "category": category.pk},
        )
        self.assertRedirects(response, self.home_url)
        idea = Idea.objects.get(title=title)
        self.assertEqual(idea.owner, self.student)
        return idea

    def test_investor_can_discover_filter_and_open_published_ideas(self):
        description = (
            "Students share solar panels and exchange practical advice about clean energy. "
            "Each faculty can contribute spare equipment and organise activities with local partners. "
            "The detail page explains the full proposal, including maintenance and fair access."
        )
        idea = self.publish_idea("Campus energy network", description, self.technology)
        other = self.publish_idea("Shared clinic booking", "Book student health visits.", self.health)

        discovery = self.investor_client.get(self.home_url)
        self.assertContains(discovery, idea.title)
        self.assertContains(discovery, other.title)

        filtered = self.investor_client.get(self.home_url, {"category": self.technology.pk})
        self.assertContains(filtered, idea.title)
        self.assertNotContains(filtered, other.title)

        empty = self.investor_client.get(self.home_url, {"category": self.empty_category.pk})
        self.assertContains(empty, "No ideas were found in this category.")
        self.assertNotContains(empty, idea.title)
        self.assertNotContains(empty, other.title)
        self.assertRegex(
            empty.content.decode(),
            rf'<a\b[^>]*href="{re.escape(self.home_url)}"[^>]*>\s*Clear filter\s*</a>',
        )

        cleared = self.investor_client.get(self.home_url)
        self.assertContains(cleared, idea.title)
        self.assertContains(cleared, other.title)
        detail_url = reverse("ideas:detail", args=[idea.pk])
        self.assertContains(cleared, f'href="{detail_url}"')

        detail = self.investor_client.get(detail_url)
        self.assertContains(detail, idea.title)
        self.assertContains(detail, description)
        self.assertContains(detail, self.technology.name)
        self.assertRegex(
            detail.content.decode(),
            rf'<a\b[^>]*href="{re.escape(self.home_url)}"[^>]*>\s*Back to ideas\s*</a>',
        )
        returned = self.investor_client.get(self.home_url)
        self.assertContains(returned, idea.title)
        self.assertContains(returned, other.title)

    def test_owner_edits_are_visible_to_another_user(self):
        idea = self.publish_idea(
            "Solar sharing club", "Students share solar panels.", self.technology
        )
        detail_url = reverse("ideas:detail", args=[idea.pk])
        edit_url = reverse("ideas:edit", args=[idea.pk])
        owner_detail = self.client.get(detail_url)
        self.assertContains(owner_detail, f'href="{edit_url}"')
        self.assertContains(owner_detail, "Edit idea")

        edit_form = self.client.get(edit_url)
        self.assertTemplateUsed(edit_form, "ideas/idea_form.html")
        self.assertContains(edit_form, idea.title)
        self.assertContains(edit_form, idea.description)

        edited_data = {
            "title": "Shared campus energy",
            "description": "Organise shared batteries between faculties.",
            "category": self.health.pk,
        }
        response = self.client.post(edit_url, edited_data)
        self.assertRedirects(response, self.home_url)
        idea.refresh_from_db()
        self.assertEqual(idea.title, edited_data["title"])
        self.assertEqual(idea.description, edited_data["description"])
        self.assertEqual(idea.category, self.health)
        self.assertEqual(idea.owner, self.student)

        discovery = self.investor_client.get(self.home_url)
        self.assertContains(discovery, edited_data["title"])
        self.assertContains(discovery, edited_data["description"])
        self.assertNotContains(discovery, "Solar sharing club")
        detail = self.investor_client.get(detail_url)
        self.assertContains(detail, edited_data["title"])
        self.assertContains(detail, edited_data["description"])
        self.assertContains(detail, self.health.name)
        self.assertNotContains(detail, self.technology.name)


class FeedbackFeatureTests(TestCase):
    def setUp(self):
        self.owner = create_student("feedback-owner@example.com")
        self.investor = User.objects.create_user(
            email="feedback-investor@example.com",
            password="Feedback-123!",
            name="Feedback Investor",
            role=User.Role.INVESTOR,
        )
        self.other_investor = User.objects.create_user(
            email="feedback-other@example.com",
            password="Feedback-123!",
            name="Other Investor",
            role=User.Role.INVESTOR,
        )
        self.idea = Idea.objects.create(
            title="Feedback idea",
            description="An idea that needs feedback.",
            owner=self.owner,
        )
        self.detail_url = reverse("ideas:detail", args=[self.idea.pk])

    def test_unanswered_feedback_filter_is_shown_only_to_students(self):
        url = reverse("ideas:notifications")

        self.client.force_login(self.owner)
        student_response = self.client.get(url)
        self.assertContains(student_response, "No answered feedback")

        self.client.force_login(self.investor)
        investor_response = self.client.get(url)
        self.assertNotContains(investor_response, "No answered feedback")

    def test_investor_can_submit_feedback_and_author_is_displayed(self):
        self.client.force_login(self.investor)
        response = self.client.post(
            reverse("ideas:feedback", args=[self.idea.pk]),
            {"text": "Consider validating the target audience."},
        )

        self.assertRedirects(response, self.detail_url)
        feedback = Feedback.objects.get()
        self.assertEqual(feedback.author, self.investor)
        detail_response = self.client.get(self.detail_url)
        self.assertContains(detail_response, "Feedback Investor")
        self.assertContains(detail_response, "Consider validating the target audience.")
        self.assertContains(detail_response, 'href="#feedback-composer"')
        self.assertContains(detail_response, 'id="feedback-composer"', count=1)
        notification = Notification.objects.get()
        self.assertEqual(notification.recipient, self.owner)
        self.assertEqual(notification.feedback, feedback)
        self.assertFalse(notification.is_read)

    def test_idea_owner_can_view_feedback_and_empty_state(self):
        self.client.force_login(self.owner)

        empty_response = self.client.get(self.detail_url)
        self.assertContains(empty_response, "No feedback yet")
        self.assertNotContains(empty_response, 'href="#feedback-composer"')

        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="Try testing this with first-year students.",
        )
        response = self.client.get(self.detail_url)

        self.assertContains(response, feedback.text)
        self.assertContains(response, self.investor.name)

    def test_invalid_feedback_does_not_create_notification(self):
        self.client.force_login(self.investor)
        self.client.post(
            reverse("ideas:feedback", args=[self.idea.pk]),
            {"text": "   "},
        )

        self.assertFalse(Notification.objects.exists())

    def test_notifications_are_only_created_for_the_idea_owner(self):
        other_owner = create_student("other-feedback-owner@example.com")
        other_idea = Idea.objects.create(
            title="Other feedback idea",
            description="Another idea.",
            owner=other_owner,
        )
        self.client.force_login(self.investor)
        self.client.post(
            reverse("ideas:feedback", args=[other_idea.pk]),
            {"text": "A suggestion for this idea."},
        )

        self.assertFalse(Notification.objects.filter(recipient=self.owner).exists())
        notification = Notification.objects.get()
        self.assertEqual(notification.recipient, other_owner)
        self.assertFalse(Notification.objects.filter(recipient=self.investor).exists())

    def test_owner_can_open_notification_and_mark_it_read(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="A useful suggestion.",
        )
        notification = Notification.objects.create(
            recipient=self.owner,
            feedback=feedback,
        )
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("ideas:open-notification", args=[notification.pk])
        )

        self.assertRedirects(
            response,
            f"{self.detail_url}#feedback-{feedback.pk}",
        )
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)

    def test_investor_can_open_publication_notification_to_idea(self):
        notification = Notification.objects.create(
            recipient=self.investor,
            idea=self.idea,
            type=Notification.Type.IDEA_PUBLISHED,
        )
        self.client.force_login(self.investor)

        response = self.client.get(
            reverse("ideas:open-notification", args=[notification.pk])
        )

        self.assertRedirects(response, self.detail_url)
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)

        self.client.force_login(self.other_investor)
        forbidden_response = self.client.get(
            reverse("ideas:open-notification", args=[notification.pk])
        )
        self.assertEqual(forbidden_response.status_code, 404)

    def test_notification_center_displays_all_notification_types(self):
        feedback = Feedback.objects.create(
            idea=self.idea, author=self.investor, text="A suggestion."
        )
        reply = Reply.objects.create(
            feedback=feedback, author=self.owner, text="We will consider it."
        )
        Notification.objects.create(
            recipient=self.investor,
            type=Notification.Type.FEEDBACK_REPLY,
            reply=reply,
        )
        Notification.objects.create(
            recipient=self.investor,
            idea=self.idea,
            type=Notification.Type.IDEA_PUBLISHED,
        )
        Notification.objects.create(recipient=self.investor, feedback=feedback)
        self.client.force_login(self.investor)

        response = self.client.get(reverse("ideas:notifications"))

        self.assertContains(response, 'New idea published: "Feedback idea"')
        self.assertContains(response, 'A student replied to your feedback on "Feedback idea"')
        self.assertContains(response, 'New feedback on "Feedback idea"')

    def test_unanswered_filter_excludes_non_feedback_notifications(self):
        feedback = Feedback.objects.create(
            idea=self.idea, author=self.investor, text="A suggestion."
        )
        publication = Notification.objects.create(
            recipient=self.owner,
            idea=self.idea,
            type=Notification.Type.IDEA_PUBLISHED,
        )
        Notification.objects.create(recipient=self.owner, feedback=feedback)
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("ideas:notifications"), {"filter": "unanswered"}
        )

        self.assertEqual(
            list(response.context["notification_items"]),
            [Notification.objects.get(feedback=feedback)],
        )
        self.assertNotIn(publication, response.context["notification_items"])

    def test_owner_can_remove_notification_without_opening_feedback(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="A useful suggestion.",
        )
        notification = Notification.objects.create(
            recipient=self.owner,
            feedback=feedback,
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("ideas:dismiss-notification", args=[notification.pk])
        )

        self.assertRedirects(response, reverse("ideas:notifications"))
        self.assertFalse(Notification.objects.filter(pk=notification.pk).exists())

    def test_user_cannot_dismiss_another_users_notification(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="A useful suggestion.",
        )
        notification = Notification.objects.create(
            recipient=self.owner,
            feedback=feedback,
        )
        self.client.force_login(self.other_investor)

        response = self.client.post(
            reverse("ideas:dismiss-notification", args=[notification.pk])
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(Notification.objects.filter(pk=notification.pk).exists())

    def test_owner_can_mark_all_notifications_as_read(self):
        feedbacks = [
            Feedback.objects.create(
                idea=self.idea,
                author=self.investor,
                text=f"Suggestion {index}.",
            )
            for index in range(2)
        ]
        other_owner = create_student("other-notification-owner@example.com")
        other_idea = Idea.objects.create(
            title="Other notification idea",
            description="An idea owned by someone else.",
            owner=other_owner,
        )
        other_feedback = Feedback.objects.create(
            idea=other_idea,
            author=self.investor,
            text="A suggestion for another student.",
        )
        Notification.objects.bulk_create(
            [
                Notification(recipient=self.owner, feedback=feedback)
                for feedback in feedbacks
            ]
            + [
                Notification(
                    recipient=self.owner,
                    feedback=Feedback.objects.create(
                        idea=self.idea,
                        author=self.investor,
                        text="An already read suggestion.",
                    ),
                    is_read=True,
                ),
                Notification(recipient=other_owner, feedback=other_feedback),
            ]
        )
        reply = Reply.objects.create(
            feedback=feedbacks[0], author=self.owner, text="A student reply."
        )
        Notification.objects.create(
            recipient=self.owner,
            idea=self.idea,
            type=Notification.Type.IDEA_PUBLISHED,
        )
        Notification.objects.create(
            recipient=self.owner,
            reply=reply,
            type=Notification.Type.FEEDBACK_REPLY,
        )
        self.client.force_login(self.owner)

        center_response = self.client.get(reverse("ideas:notifications"))
        self.assertEqual(center_response.context["unread_notification_count"], 4)
        self.assertContains(center_response, 'aria-label="4 unread notifications"')
        self.assertContains(center_response, "Unread activity")

        response = self.client.post(reverse("ideas:mark-notifications-read"))

        self.assertRedirects(response, reverse("ideas:notifications"))
        self.assertFalse(
            Notification.objects.filter(
                recipient=self.owner,
                is_read=False,
            ).exists()
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=other_owner,
                feedback=other_feedback,
                is_read=False,
            ).exists()
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.owner,
                is_read=True,
            ).exists()
        )

    def test_notification_state_changes_reject_get_requests(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="A useful suggestion.",
        )
        notification = Notification.objects.create(
            recipient=self.owner,
            feedback=feedback,
        )
        self.client.force_login(self.owner)

        dismiss_response = self.client.get(
            reverse("ideas:dismiss-notification", args=[notification.pk])
        )
        mark_all_response = self.client.get(reverse("ideas:mark-notifications-read"))

        self.assertEqual(dismiss_response.status_code, 403)
        self.assertEqual(mark_all_response.status_code, 403)
        notification.refresh_from_db()
        self.assertFalse(notification.is_read)
        self.assertTrue(Notification.objects.filter(pk=notification.pk).exists())

    def test_notification_state_changes_require_csrf_tokens(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="A useful suggestion.",
        )
        notification = Notification.objects.create(
            recipient=self.owner,
            feedback=feedback,
        )
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.owner)

        dismiss_response = csrf_client.post(
            reverse("ideas:dismiss-notification", args=[notification.pk])
        )
        mark_all_response = csrf_client.post(reverse("ideas:mark-notifications-read"))

        self.assertEqual(dismiss_response.status_code, 403)
        self.assertEqual(mark_all_response.status_code, 403)
        notification.refresh_from_db()
        self.assertFalse(notification.is_read)
        self.assertTrue(Notification.objects.filter(pk=notification.pk).exists())

    def test_unanswered_feedback_filter_excludes_replied_and_resolved_feedback(self):
        unanswered = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="Still needs an answer.",
        )
        replied = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="Already answered.",
        )
        Reply.objects.create(
            feedback=replied,
            author=self.owner,
            text="Thanks for the suggestion.",
        )
        resolved = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="Already resolved.",
            status=Feedback.Status.RESOLVED,
        )
        Notification.objects.bulk_create(
            [
                Notification(recipient=self.owner, feedback=feedback)
                for feedback in (unanswered, replied, resolved)
            ]
        )
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("ideas:notifications"),
            {"filter": "unanswered"},
        )

        self.assertEqual(
            list(response.context["notification_items"]),
            [Notification.objects.get(feedback=unanswered)],
        )

    def test_user_cannot_open_another_users_notification(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="A useful suggestion.",
        )
        notification = Notification.objects.create(
            recipient=self.owner,
            feedback=feedback,
        )
        self.client.force_login(self.other_investor)

        response = self.client.get(
            reverse("ideas:open-notification", args=[notification.pk])
        )

        self.assertEqual(response.status_code, 404)
        notification.refresh_from_db()
        self.assertFalse(notification.is_read)

    def test_notifications_page_requires_authentication(self):
        response = self.client.get(reverse("ideas:notifications"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('ideas:notifications')}",
        )

    def test_empty_feedback_is_rejected(self):
        self.client.force_login(self.investor)
        for data in ({"text": "   "}, {"text": "   ", "is_private": "on"}):
            with self.subTest(data=data):
                response = self.client.post(
                    reverse("ideas:feedback", args=[self.idea.pk]), data
                )

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Please enter feedback.")
        self.assertFalse(Feedback.objects.exists())

    def test_private_feedback_is_visible_only_to_owner_and_author(self):
        self.client.force_login(self.investor)
        response = self.client.post(
            reverse("ideas:feedback", args=[self.idea.pk]),
            {
                "text": "This contains a sensitive question.",
                "is_private": "on",
            },
        )
        self.assertRedirects(response, self.detail_url)
        feedback = Feedback.objects.get()
        self.assertTrue(feedback.is_private)

        self.client.logout()
        self.assertNotContains(self.client.get(self.detail_url), feedback.text)

        self.client.force_login(self.other_investor)
        self.assertNotContains(self.client.get(self.detail_url), feedback.text)

        self.client.force_login(self.investor)
        self.assertContains(self.client.get(self.detail_url), feedback.text)

        self.client.force_login(self.owner)
        owner_response = self.client.get(self.detail_url)
        self.assertContains(owner_response, feedback.text)
        self.assertContains(owner_response, "Private")

    def test_owner_can_reply_to_feedback_and_toggle_status(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="The pricing needs more detail.",
        )
        notification = Notification.objects.create(
            recipient=self.owner,
            feedback=feedback,
        )
        self.client.force_login(self.owner)

        reply_response = self.client.post(
            reverse("ideas:reply", args=[feedback.pk]),
            {"text": "We will add a pricing estimate."},
        )
        self.assertRedirects(reply_response, self.detail_url)
        reply = Reply.objects.get()
        self.assertEqual(reply.feedback, feedback)
        self.assertEqual(reply.author, self.owner)
        self.assertContains(self.client.get(self.detail_url), reply.text)
        self.assertFalse(Notification.objects.filter(pk=notification.pk).exists())
        reply_notification = Notification.objects.get(
            type=Notification.Type.FEEDBACK_REPLY
        )
        self.assertEqual(reply_notification.recipient, self.investor)
        self.assertEqual(reply_notification.reply, reply)

        notification = Notification.objects.create(
            recipient=self.owner,
            feedback=feedback,
        )
        status_response = self.client.post(
            reverse("ideas:feedback-status", args=[feedback.pk])
        )
        self.assertRedirects(status_response, self.detail_url)
        feedback.refresh_from_db()
        self.assertEqual(feedback.status, Feedback.Status.RESOLVED)
        self.assertContains(self.client.get(self.detail_url), "Resolved")
        self.assertFalse(Notification.objects.filter(pk=notification.pk).exists())

        self.client.force_login(self.other_investor)
        self.assertContains(self.client.get(self.detail_url), "Resolved")

        self.client.force_login(self.owner)
        self.client.post(reverse("ideas:feedback-status", args=[feedback.pk]))
        feedback.refresh_from_db()
        self.assertEqual(feedback.status, Feedback.Status.NORMAL)

    def test_empty_reply_is_rejected(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="Please test this with students.",
        )
        Feedback.objects.create(
            idea=self.idea,
            author=self.other_investor,
            text="A separate suggestion.",
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("ideas:reply", args=[feedback.pk]),
            {"text": "  "},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please enter a reply.", count=1)
        self.assertContains(response, 'class="reply-composer" open', count=1)
        self.assertContains(response, f'aria-describedby="reply-error-{feedback.pk}"')
        self.assertFalse(Reply.objects.exists())
        self.assertFalse(Notification.objects.exists())

    def test_each_reply_creates_a_distinct_notification_and_cleanup_preserves_them(self):
        feedback = Feedback.objects.create(
            idea=self.idea, author=self.investor, text="Please consider this."
        )
        old_notification = Notification.objects.create(
            recipient=self.owner, feedback=feedback
        )
        self.client.force_login(self.owner)

        for reply_text in ("First reply.", "Second reply."):
            response = self.client.post(
                reverse("ideas:reply", args=[feedback.pk]), {"text": reply_text}
            )
            self.assertRedirects(response, self.detail_url)

        reply_notifications = Notification.objects.filter(
            recipient=self.investor, type=Notification.Type.FEEDBACK_REPLY
        )
        self.assertEqual(reply_notifications.count(), 2)
        self.assertEqual(
            set(reply_notifications.values_list("reply__text", flat=True)),
            {"First reply.", "Second reply."},
        )
        self.assertFalse(Notification.objects.filter(pk=old_notification.pk).exists())

    def test_reply_does_not_notify_null_or_non_investor_feedback_author(self):
        non_investor_author = create_student("student-feedback-author@example.com")
        feedback = Feedback.objects.create(
            idea=self.idea, author=non_investor_author, text="Student-authored feedback."
        )
        feedback_with_deleted_author = Feedback.objects.create(
            idea=self.idea, author=self.other_investor, text="Former investor feedback."
        )
        self.other_investor.delete()
        feedback_with_deleted_author.refresh_from_db()
        self.assertIsNone(feedback_with_deleted_author.author)
        self.client.force_login(self.owner)

        for item in (feedback, feedback_with_deleted_author):
            self.client.post(
                reverse("ideas:reply", args=[item.pk]), {"text": "A reply."}
            )

        self.assertFalse(Notification.objects.filter(type=Notification.Type.FEEDBACK_REPLY).exists())

    def test_reply_notification_opens_feedback_discussion(self):
        feedback = Feedback.objects.create(
            idea=self.idea, author=self.investor, text="A suggestion."
        )
        reply = Reply.objects.create(
            pk=feedback.pk, feedback=feedback, author=self.owner, text="A reply."
        )
        notification = Notification.objects.create(
            recipient=self.investor,
            reply=reply,
            type=Notification.Type.FEEDBACK_REPLY,
        )
        self.client.force_login(self.investor)

        response = self.client.get(
            reverse("ideas:open-notification", args=[notification.pk])
        )

        self.assertRedirects(response, f"{self.detail_url}#reply-{reply.pk}")

        self.client.force_login(self.owner)
        owner_detail = self.client.get(self.detail_url)
        self.assertContains(owner_detail, f'id="reply-{reply.pk}"', count=1)
        self.assertContains(owner_detail, f'for="reply-text-{feedback.pk}"')

    def test_non_owner_cannot_reply_or_change_status(self):
        feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="A suggestion.",
        )
        self.client.force_login(self.other_investor)

        reply_response = self.client.post(
            reverse("ideas:reply", args=[feedback.pk]),
            {"text": "Not allowed."},
        )
        self.assertEqual(reply_response.status_code, 403)
        status_response = self.client.post(
            reverse("ideas:feedback-status", args=[feedback.pk])
        )
        self.assertEqual(status_response.status_code, 403)


class NotificationTargetConstraintTests(TestCase):
    def setUp(self):
        self.owner = create_student("notification-constraint-owner@example.com")
        self.investor = User.objects.create_user(
            email="notification-constraint-investor@example.com",
            password="A-valid-password-123!",
            name="Constraint Investor",
            role=User.Role.INVESTOR,
        )
        self.idea = Idea.objects.create(
            title="Constraint idea",
            description="An idea for notification constraint tests.",
            owner=self.owner,
        )
        self.feedback = Feedback.objects.create(
            idea=self.idea,
            author=self.investor,
            text="A feedback item.",
        )
        self.reply = Reply.objects.create(
            feedback=self.feedback,
            author=self.owner,
            text="A reply.",
        )

    def test_each_notification_type_accepts_its_matching_target(self):
        notifications = [
            Notification.objects.create(
                recipient=self.owner,
                type=Notification.Type.FEEDBACK_RECEIVED,
                feedback=self.feedback,
            ),
            Notification.objects.create(
                recipient=self.investor,
                type=Notification.Type.IDEA_PUBLISHED,
                idea=self.idea,
            ),
            Notification.objects.create(
                recipient=self.investor,
                type=Notification.Type.FEEDBACK_REPLY,
                reply=self.reply,
            ),
        ]

        self.assertEqual(Notification.objects.count(), 3)
        self.assertEqual(
            [notification.type for notification in notifications],
            [
                Notification.Type.FEEDBACK_RECEIVED,
                Notification.Type.IDEA_PUBLISHED,
                Notification.Type.FEEDBACK_REPLY,
            ],
        )

    def test_database_rejects_missing_or_mismatched_targets(self):
        invalid_notifications = [
            Notification(recipient=self.owner, type=Notification.Type.FEEDBACK_RECEIVED),
            Notification(
                recipient=self.owner,
                type=Notification.Type.FEEDBACK_RECEIVED,
                feedback=self.feedback,
                idea=self.idea,
            ),
            Notification(recipient=self.investor, type=Notification.Type.IDEA_PUBLISHED),
            Notification(
                recipient=self.investor,
                type=Notification.Type.IDEA_PUBLISHED,
                idea=self.idea,
                feedback=self.feedback,
            ),
            Notification(recipient=self.investor, type=Notification.Type.FEEDBACK_REPLY),
            Notification(
                recipient=self.investor,
                type=Notification.Type.FEEDBACK_REPLY,
                reply=self.reply,
                feedback=self.feedback,
            ),
            Notification(
                recipient=self.investor,
                type=Notification.Type.FEEDBACK_REPLY,
                reply=self.reply,
                idea=self.idea,
            ),
        ]

        for notification in invalid_notifications:
            with self.subTest(type=notification.type):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        notification.save()

    def test_existing_feedback_notification_shape_remains_valid(self):
        notification = Notification.objects.create(
            recipient=self.owner,
            feedback=self.feedback,
        )

        self.assertEqual(notification.type, Notification.Type.FEEDBACK_RECEIVED)
        self.assertEqual(notification.feedback, self.feedback)
        self.assertIsNone(notification.idea)
        self.assertIsNone(notification.reply)
