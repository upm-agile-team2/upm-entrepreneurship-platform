from django.test import TestCase
from django.urls import reverse

from chat.models import Conversation
from ideas.models import Feedback, Idea

from .investor_profiles import InvestorInterestFilterForm, find_investor_profiles
from .models import InvestorInterest, InvestorProfile, User


class InvestorProfileDetailTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            email="student@example.com", name="Blair Student", role=User.Role.STUDENT
        )
        cls.investor = User.objects.create_user(
            email="investor@example.com", name="Avery Investor", role=User.Role.INVESTOR
        )
        cls.other_investor = User.objects.create_user(
            email="other@example.com", name="Casey Investor", role=User.Role.INVESTOR
        )
        cls.profile = InvestorProfile.objects.create(
            user=cls.investor,
            experience="Experience with energy startups",
            past_projects="Campus microgrid",
        )
        cls.clean_energy = InvestorInterest.objects.create(
            name="Clean energy", normalized_name="clean energy"
        )
        cls.profile.interests.add(cls.clean_energy)
        cls.url = reverse("accounts:investor_profile_detail", args=[cls.investor.pk])
        cls.idea = Idea.objects.create(
            owner=cls.student, title="Solar dashboard", description="Energy data for the campus."
        )
        cls.old_feedback = Feedback.objects.create(
            author=cls.investor, idea=cls.idea, text="Public feedback on the first design."
        )
        cls.new_feedback = Feedback.objects.create(
            author=cls.investor, idea=cls.idea, text="Public feedback on the second design."
        )
        cls.private = Feedback.objects.create(
            author=cls.investor, idea=cls.idea, text="Private details for the owner.", is_private=True
        )
        cls.other_feedback = Feedback.objects.create(
            author=cls.other_investor, idea=cls.idea, text="Another investor's public feedback."
        )

    def test_profile_requires_a_signed_in_student(self):
        self.assertRedirects(
            self.client.get(self.url),
            f"{reverse('accounts:login')}?next={self.url}",
        )
        self.client.force_login(self.other_investor)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_detail_loads_only_active_investors_with_a_saved_profile(self):
        self.client.force_login(self.student)
        for user_id in (self.student.pk, self.other_investor.pk):
            with self.subTest(user_id=user_id):
                url = reverse("accounts:investor_profile_detail", args=[user_id])
                self.assertEqual(self.client.get(url).status_code, 404)
        User.objects.filter(pk=self.investor.pk).update(is_active=False)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_profile_loads_only_its_public_feedback_even_for_an_idea_owner(self):
        self.client.force_login(self.student)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["profile"], self.profile)
        self.assertEqual(
            list(response.context["public_feedback"]),
            [self.new_feedback, self.old_feedback],
        )

    def test_student_can_open_a_profile_from_feedback_and_read_available_details(self):
        self.client.force_login(self.student)
        idea_url = reverse("ideas:detail", args=[self.idea.pk])
        idea_response = self.client.get(idea_url)
        self.assertContains(idea_response, f'href="{self.url}">{self.investor.name}</a>')
        no_profile_url = reverse("accounts:investor_profile_detail", args=[self.other_investor.pk])
        self.assertNotContains(idea_response, f'href="{no_profile_url}"')

        response = self.client.get(self.url)
        for value in (
            "Experience with energy startups",
            "Campus microgrid",
            "Clean energy",
            self.old_feedback.text,
            self.new_feedback.text,
        ):
            self.assertContains(response, value)
        self.assertContains(response, f'href="{idea_url}#feedback-{self.new_feedback.pk}"')
        self.assertNotContains(response, self.private.text)
        self.assertNotContains(response, self.other_feedback.text)
        self.assertNotContains(response, self.investor.email)
        self.assertNotContains(response, reverse("accounts:edit_investor_profile"))

    def test_linkedin_is_rendered_as_a_safe_external_link_only_when_present(self):
        self.client.force_login(self.student)
        self.profile.linkedin_url = "https://www.linkedin.com/in/avery-investor"
        self.profile.save(update_fields=["linkedin_url"])

        response = self.client.get(self.url)
        self.assertContains(
            response,
            '<a href="https://www.linkedin.com/in/avery-investor" target="_blank" rel="noopener noreferrer">View LinkedIn profile</a>',
        )

        self.profile.linkedin_url = ""
        self.profile.save(update_fields=["linkedin_url"])
        self.assertNotContains(self.client.get(self.url), "View LinkedIn profile")

    def test_invalid_stored_linkedin_scheme_is_not_rendered(self):
        self.client.force_login(self.student)
        self.profile.linkedin_url = "javascript:alert(1)"
        self.profile.save(update_fields=["linkedin_url"])

        response = self.client.get(self.url)
        self.assertNotContains(response, "javascript:")
        self.assertNotContains(response, "View LinkedIn profile")

    def test_incomplete_profile_shows_its_available_information(self):
        InvestorProfile.objects.create(user=self.other_investor, bio="Ready to mentor.")
        self.other_feedback.delete()
        self.client.force_login(self.student)
        response = self.client.get(
            reverse("accounts:investor_profile_detail", args=[self.other_investor.pk])
        )
        self.assertContains(response, "Ready to mentor.")
        self.assertContains(response, "No experience added yet.")
        self.assertContains(response, "No public feedback yet.")


class InvestorDiscoveryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            email="student@example.com", name="Blair Student", role=User.Role.STUDENT
        )
        cls.avery = User.objects.create_user(
            email="avery@example.com", name="Avery Investor", role=User.Role.INVESTOR
        )
        cls.casey = User.objects.create_user(
            email="casey@example.com", name="Casey Investor", role=User.Role.INVESTOR
        )
        cls.inactive = User.objects.create_user(
            email="inactive@example.com", name="Hidden Investor", role=User.Role.INVESTOR,
            is_active=False,
        )
        cls.clean_energy = InvestorInterest.objects.create(
            name="Clean energy", normalized_name="clean energy"
        )
        cls.robotics = InvestorInterest.objects.create(name="Robotics", normalized_name="robotics")
        cls.biotech = InvestorInterest.objects.create(name="Biotech", normalized_name="biotech")
        cls.avery_profile = InvestorProfile.objects.create(
            user=cls.avery, bio="I advise early ventures.", support_offers="Product mentoring"
        )
        cls.avery_profile.interests.add(cls.clean_energy, cls.robotics)
        cls.casey_profile = InvestorProfile.objects.create(user=cls.casey)
        cls.casey_profile.interests.add(cls.robotics)
        InvestorProfile.objects.create(user=cls.inactive).interests.add(cls.clean_energy)

    def test_filter_selects_only_matching_active_profiles_and_fetches_related_data_in_bulk(self):
        with self.assertNumQueries(2):
            profiles = [
                (profile.user.name, [interest.name for interest in profile.interests.all()])
                for profile in find_investor_profiles(self.clean_energy)
            ]
        self.assertEqual(profiles, [("Avery Investor", ["Clean energy", "Robotics"])])
        self.assertEqual(
            list(find_investor_profiles()), [self.avery_profile, self.casey_profile]
        )
        self.assertFalse(find_investor_profiles(self.biotech).exists())

    def test_filter_form_accepts_empty_or_current_interest_and_rejects_bad_ids(self):
        for value, expected in (("", None), (str(self.robotics.pk), self.robotics)):
            with self.subTest(value=value):
                form = InvestorInterestFilterForm({"interest": value})
                self.assertTrue(form.is_valid())
                self.assertEqual(form.cleaned_data["interest"], expected)
        for value in ("not-an-id", "999999", "9" * 100):
            with self.subTest(value=value):
                form = InvestorInterestFilterForm({"interest": value})
                self.assertFalse(form.is_valid())
                self.assertIn("interest", form.errors)

    def test_only_students_can_browse_investors_and_see_the_navigation_link(self):
        url = reverse("accounts:investor_discovery")
        self.assertRedirects(self.client.get(url), f"{reverse('accounts:login')}?next={url}")
        self.client.force_login(self.avery)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertNotContains(self.client.get(reverse("ideas:home")), f'href="{url}"')
        self.client.force_login(self.student)
        response = self.client.get(url)
        self.assertContains(response, f'href="{url}" aria-current="page">Investors</a>')
        self.assertNotContains(response, self.avery.email)
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_student_filters_opens_a_result_and_clears_the_filter(self):
        self.client.force_login(self.student)
        url = reverse("accounts:investor_discovery")
        response = self.client.get(url, {"interest": self.clean_energy.pk})
        profile_url = reverse("accounts:investor_profile_detail", args=[self.avery.pk])
        filtered_profile_url = f"{profile_url}?interest={self.clean_energy.pk}"
        self.assertContains(response, f'href="{filtered_profile_url}">{self.avery.name}</a>')
        self.assertNotContains(response, self.casey.name)
        self.assertNotContains(response, self.inactive.name)
        self.assertContains(response, f'value="{self.clean_energy.pk}" selected')
        profile = self.client.get(filtered_profile_url)
        self.assertContains(profile, "Product mentoring")
        self.assertContains(
            profile,
            f'href="{url}?interest={self.clean_energy.pk}">Back to investors</a>',
        )
        self.assertContains(profile, f'name="return_investor" value="{self.avery.pk}"')
        self.assertContains(profile, f'name="interest" value="{self.clean_energy.pk}"')

        unfiltered_profile = self.client.get(profile_url)
        self.assertContains(unfiltered_profile, f'href="{url}">Back to investors</a>')

        self.assertContains(response, f'href="{url}">Clear filter</a>')
        unfiltered = self.client.get(url)
        self.assertContains(unfiltered, self.avery.name)
        self.assertContains(unfiltered, self.casey.name)
        self.assertNotContains(unfiltered, "Clear filter")

    def test_filter_survives_profile_message_and_return_journey(self):
        self.client.force_login(self.student)
        discovery_url = reverse("accounts:investor_discovery")
        filtered_discovery_url = f"{discovery_url}?interest={self.clean_energy.pk}"

        discovery = self.client.get(filtered_discovery_url)
        self.assertEqual(discovery.context["profile_count"], 1)
        self.assertEqual(discovery.context["selected_interest"], self.clean_energy)
        self.assertContains(discovery, self.avery.name)
        self.assertNotContains(discovery, self.casey.name)

        profile_path = reverse("accounts:investor_profile_detail", args=[self.avery.pk])
        profile_url = f"{profile_path}?interest={self.clean_energy.pk}"
        profile = self.client.get(profile_url)
        self.assertContains(profile, f'href="{filtered_discovery_url}">Back to investors</a>')

        start = self.client.post(
            reverse("chat:start"),
            {
                "recipient": self.avery.pk,
                "return_investor": self.avery.pk,
                "interest": self.clean_energy.pk,
            },
        )
        conversation = Conversation.objects.get(participants=self.student)
        chat_url = (
            f"{reverse('chat:detail', args=[conversation.pk])}?return_investor={self.avery.pk}"
            f"&interest={self.clean_energy.pk}"
        )
        self.assertRedirects(start, chat_url, fetch_redirect_response=False)

        chat = self.client.get(chat_url)
        self.assertContains(chat, f'href="{profile_url}">Back to investor profile</a>')
        self.assertContains(chat, f'action="{chat_url.replace("&", "&amp;")}"')

        sent = self.client.post(chat_url, {"text": "I would like to learn more."})
        self.assertRedirects(sent, chat_url, fetch_redirect_response=False)
        after_message = self.client.get(chat_url)
        self.assertContains(
            after_message, f'href="{profile_url}">Back to investor profile</a>'
        )

        returned_profile = self.client.get(profile_url)
        self.assertContains(
            returned_profile,
            f'href="{filtered_discovery_url}">Back to investors</a>',
        )
        restored = self.client.get(filtered_discovery_url)
        self.assertEqual(restored.context["profile_count"], 1)
        self.assertEqual(restored.context["selected_interest"], self.clean_energy)
        self.assertContains(restored, "1 profile")
        self.assertContains(restored, self.avery.name)
        self.assertNotContains(restored, self.casey.name)

    def test_invalid_or_deleted_interest_on_profile_return_falls_back_unfiltered(self):
        self.client.force_login(self.student)
        profile_url = reverse("accounts:investor_profile_detail", args=[self.avery.pk])
        discovery_url = reverse("accounts:investor_discovery")

        invalid = self.client.get(
            profile_url,
            {"interest": "not-an-id", "return_url": "https://example.com/"},
        )
        self.assertEqual(invalid.status_code, 200)
        self.assertContains(invalid, f'href="{discovery_url}">Back to investors</a>')
        self.assertNotContains(invalid, "https://example.com/")

        deleted_interest = InvestorInterest.objects.create(
            name="Temporary", normalized_name="temporary"
        )
        deleted_id = deleted_interest.pk
        deleted_interest.delete()
        deleted = self.client.get(profile_url, {"interest": str(deleted_id)})
        self.assertEqual(deleted.status_code, 200)
        self.assertContains(deleted, f'href="{discovery_url}">Back to investors</a>')

    def test_invalid_chat_interest_falls_back_and_external_return_url_is_ignored(self):
        self.client.force_login(self.student)
        start = self.client.post(
            reverse("chat:start"),
            {
                "recipient": self.avery.pk,
                "return_investor": self.avery.pk,
                "interest": "deleted-or-invalid",
                "return_url": "https://example.com/",
            },
        )
        self.assertEqual(start.status_code, 302)
        chat_url = start["Location"]
        self.assertIn(f"return_investor={self.avery.pk}", chat_url)
        self.assertNotIn("interest=", chat_url)
        self.assertNotIn("example.com", chat_url)

        chat = self.client.get(chat_url)
        profile_url = reverse("accounts:investor_profile_detail", args=[self.avery.pk])
        self.assertContains(chat, f'href="{profile_url}">Back to investor profile</a>')

    def test_no_matches_invalid_selection_falls_back_and_empty_directory_has_state(self):
        self.client.force_login(self.student)
        url = reverse("accounts:investor_discovery")
        no_matches = self.client.get(url, {"interest": self.biotech.pk})
        self.assertContains(no_matches, "No matching investor profiles")
        self.assertNotContains(no_matches, self.avery.name)
        invalid = self.client.get(url, {"interest": "bad-input"})
        self.assertEqual(invalid.context["selected_interest"], None)
        self.assertEqual(invalid.context["profile_count"], 2)
        self.assertContains(invalid, self.avery.name)
        deleted_interest = InvestorInterest.objects.create(
            name="Removed interest", normalized_name="removed interest"
        )
        deleted_interest_pk = deleted_interest.pk
        deleted_interest.delete()
        stale = self.client.get(url, {"interest": deleted_interest_pk})
        self.assertEqual(stale.context["profile_count"], 2)
        self.assertContains(stale, self.avery.name)
        self.assertContains(stale, self.casey.name)
        InvestorProfile.objects.all().delete()
        self.assertContains(self.client.get(url), "No investor profiles yet")

    def test_saved_profile_can_be_found_from_the_student_directory(self):
        self.client.force_login(self.avery)
        self.client.post(
            reverse("accounts:edit_investor_profile"),
            {"interest_names": "Social entrepreneurship", "past_projects": "Campus food rescue"},
        )
        new_interest = InvestorInterest.objects.get(normalized_name="social entrepreneurship")
        self.client.force_login(self.student)
        response = self.client.get(
            reverse("accounts:investor_discovery"), {"interest": new_interest.pk}
        )
        profile_url = reverse("accounts:investor_profile_detail", args=[self.avery.pk])
        self.assertContains(response, f'href="{profile_url}?interest={new_interest.pk}"')
        self.assertContains(self.client.get(profile_url), "Campus food rescue")
