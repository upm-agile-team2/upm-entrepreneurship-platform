# Sprint 3 acceptance test coverage

Refs #133 (T80, US036). OpenSpec change: `test-sprint3-stories`.

## Scope

This matrix covers the 30 acceptance criteria of the eleven Sprint 3 development stories (US024–US034). Each criterion points to Django tests that exist on `main` and pass. The table gives the full test path (`app.module.Class.test`), so any row can be run on its own, for example:

```bash
python manage.py test ideas.test_sprint3_journeys
```

Most criteria were already tested by the task that built the story. T80 adds [ideas/test_sprint3_journeys.py](../ideas/test_sprint3_journeys.py): three end-to-end journeys that go through several apps with the test client, real URLs and the test database. They check that the stories work together in the integrated MVP and not just on their own:

| Journey | Stories |
|---|---|
| `InvestorDiscoveryToContactJourneyTests`: an investor creates a profile; a student filters by interest, opens it and sends a first message; the investor reads it | US024, US026, US025, US029 (the H4 path) |
| `FollowAndFeedbackNotificationJourneyTests`: an investor follows a student; the student publishes an idea with stage and support; the investor opens the notification, leaves feedback, and is notified when the student replies | US031, US030, US032 |
| `CollaborationJourneyTests`: an owner invites a student, a second request is not duplicated, the student accepts and is shown on the idea | US027, US028 |

These are request and session tests. They do not cover browser rendering, the wireframes, the user experiments or Product Owner acceptance, which need their own evidence (the Sprint Review and the experiment guides in [docs/experiments](experiments/README.md)).

## US024: Create an investor profile

Source: [US024 (#95)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/95).

| Acceptance criterion | Test evidence |
|---|---|
| Create profile | `accounts.test_investor_profiles.InvestorProfileEditorTests.test_get_does_not_create_profile_and_post_creates_for_session_user`; `accounts.test_investor_profiles.InvestorProfileEditorTests.test_navigate_to_profile_create_and_preview_saved_changes`; `ideas.test_sprint3_journeys.InvestorDiscoveryToContactJourneyTests.test_investor_profile_is_found_by_interest_and_contacted_by_a_student` |
| Show skills and projects | `accounts.test_investor_profiles.InvestorProfileEditorTests.test_navigate_to_profile_create_and_preview_saved_changes`; `accounts.test_investor_discovery.InvestorProfileDetailTests.test_student_can_open_a_profile_from_feedback_and_read_available_details` |
| Edit own profile | `accounts.test_investor_profiles.InvestorProfileEditorTests.test_update_replaces_interests_and_preserves_a_single_profile`; `accounts.test_investor_profiles.InvestorProfileEditorTests.test_invalid_interests_leave_profile_and_tags_unchanged` |

## US025: View an investor's profile

Source: [US025 (#96)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/96).

| Acceptance criterion | Test evidence |
|---|---|
| Open profile | `accounts.test_investor_discovery.InvestorDiscoveryTests.test_student_filters_opens_a_result_and_clears_the_filter`; `accounts.test_investor_discovery.InvestorProfileDetailTests.test_student_can_open_a_profile_from_feedback_and_read_available_details` |
| Display profile information | `accounts.test_investor_discovery.InvestorProfileDetailTests.test_student_can_open_a_profile_from_feedback_and_read_available_details`; `accounts.test_investor_discovery.InvestorProfileDetailTests.test_profile_loads_only_its_public_feedback_even_for_an_idea_owner` |
| Handle incomplete profiles | `accounts.test_investor_discovery.InvestorProfileDetailTests.test_incomplete_profile_shows_its_available_information` |

## US026: Filter investor profiles

Source: [US026 (#97)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/97).

| Acceptance criterion | Test evidence |
|---|---|
| Filter by skill | `accounts.test_investor_discovery.InvestorDiscoveryTests.test_filter_selects_only_matching_active_profiles_and_fetches_related_data_in_bulk`; `ideas.test_sprint3_journeys.InvestorDiscoveryToContactJourneyTests.test_investor_profile_is_found_by_interest_and_contacted_by_a_student` |
| Clear profile filters | `accounts.test_investor_discovery.InvestorDiscoveryTests.test_student_filters_opens_a_result_and_clears_the_filter` |
| No matching profiles | `accounts.test_investor_discovery.InvestorDiscoveryTests.test_no_matches_invalid_selection_and_empty_directory_have_distinct_states` |

## US027: Send collaborator request

Source: [US027 (#98)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/98).

| Acceptance criterion | Test evidence |
|---|---|
| Select collaborator | `accounts.tests.CollaboratorProfilePresentationTests.test_form_has_own_project_choices_label_help_csrf_and_post_action`; `ideas.tests.CollaboratorRequestFormTests.test_selector_contains_only_owners_projects_in_stable_order` |
| Send request | `ideas.tests.CollaboratorRequestWorkflowTests.test_owner_submits_the_rendered_form_and_receiver_has_the_pending_request`; `ideas.tests.SendCollaboratorRequestTests.test_valid_request_is_saved_for_receiver_and_confirms_success`; `ideas.test_sprint3_journeys.CollaborationJourneyTests.test_owner_invites_a_student_who_accepts_and_is_listed_as_collaborator` |
| Prevent duplicate requests | `ideas.tests.SendCollaboratorRequestTests.test_duplicate_requests_preserve_original_status_and_timestamp`; `ideas.tests.CollaboratorRequestWorkflowTests.test_repeated_form_submission_shows_error_and_preserves_original_request`; `ideas.test_sprint3_journeys.CollaborationJourneyTests.test_owner_invites_a_student_who_accepts_and_is_listed_as_collaborator` |

## US028: Manage a collaborator request

Source: [US028 (#99)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/99).

| Acceptance criterion | Test evidence |
|---|---|
| View pending requests | `ideas.test_collaborator_requests.CollaboratorRequestListTests.test_received_lists_all_own_pending_requests_with_idea_and_creator` |
| Accept request | `ideas.test_collaborator_requests.CollaboratorRequestDecisionTests.test_accept_adds_receiver_to_correct_idea_and_removes_pending_invitation`; `ideas.test_collaborator_requests.CollaboratorRequestRenderedWorkflowTests.test_sender_sends_receiver_accepts_and_both_can_see_the_result`; `ideas.test_sprint3_journeys.CollaborationJourneyTests.test_owner_invites_a_student_who_accepts_and_is_listed_as_collaborator` |
| Decline request | `ideas.test_collaborator_requests.CollaboratorRequestDecisionTests.test_decline_rejects_invitation_without_adding_membership`; `ideas.test_collaborator_requests.CollaboratorRequestRenderedWorkflowTests.test_sender_sends_receiver_declines_and_sender_sees_rejected` |

## US029: Chat

Source: [US029 (#100)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/100).

| Acceptance criterion | Test evidence |
|---|---|
| Send message | `chat.tests.ChatViewTests.test_participant_can_send_message_and_empty_or_whitespace_text_is_rejected`; `ideas.test_sprint3_journeys.InvestorDiscoveryToContactJourneyTests.test_investor_profile_is_found_by_interest_and_contacted_by_a_student` |
| Display messages | `chat.tests.ChatViewTests.test_thread_displays_messages_in_order_and_keeps_invalid_form_context`; `chat.tests.MessageModelTests.test_conversation_messages_are_returned_in_chronological_order` |
| Validate message | `chat.tests.ChatViewTests.test_participant_can_send_message_and_empty_or_whitespace_text_is_rejected`; `chat.tests.MessageModelTests.test_empty_message_text_fails_validation` |

## US030: Add current stage to a project

Source: [US030 (#101)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/101).

| Acceptance criterion | Test evidence |
|---|---|
| Select development stage | `ideas.tests.ProjectStageSupportWorkflowTests.test_create_update_clear_and_reopen_project_needs`; `ideas.tests.IdeaFormTests.test_form_saves_updates_and_reloads_stage_and_support_selections` |
| Add required support | `ideas.tests.ProjectStageSupportWorkflowTests.test_create_update_clear_and_reopen_project_needs`; `ideas.tests.IdeaModelTests.test_required_support_selections_can_be_saved_and_cleared` |
| Display project needs | `ideas.tests.IdeaDetailPageTests.test_other_users_see_stage_and_support_badges`; `ideas.test_sprint3_journeys.FollowAndFeedbackNotificationJourneyTests.test_followed_student_publishes_and_reply_to_feedback_notifies_the_investor` |

## US031: Notify investors (followed students)

Source: [US031 (#102)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/102).

| Acceptance criterion | Test evidence |
|---|---|
| Notify followers | `ideas.tests.SubmitIdeaTests.test_publication_notifies_following_investors_only`; `ideas.test_sprint3_journeys.FollowAndFeedbackNotificationJourneyTests.test_followed_student_publishes_and_reply_to_feedback_notifies_the_investor` |
| Open notification | `ideas.tests.FeedbackFeatureTests.test_investor_can_open_publication_notification_to_idea`; `ideas.test_sprint3_journeys.FollowAndFeedbackNotificationJourneyTests.test_followed_student_publishes_and_reply_to_feedback_notifies_the_investor` |

## US032: Notify investors (answer to feedback)

Source: [US032 (#103)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/103).

| Acceptance criterion | Test evidence |
|---|---|
| Notify feedback author | `ideas.tests.FeedbackFeatureTests.test_each_reply_creates_a_distinct_notification_and_cleanup_preserves_them`; `ideas.tests.FeedbackFeatureTests.test_reply_does_not_notify_null_or_non_investor_feedback_author`; `ideas.test_sprint3_journeys.FollowAndFeedbackNotificationJourneyTests.test_followed_student_publishes_and_reply_to_feedback_notifies_the_investor` |
| Open notification | `ideas.tests.FeedbackFeatureTests.test_reply_notification_opens_feedback_discussion`; `ideas.test_sprint3_journeys.FollowAndFeedbackNotificationJourneyTests.test_followed_student_publishes_and_reply_to_feedback_notifies_the_investor` |

## US033: Add profile picture

Source: [US033 (#104)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/104).

| Acceptance criterion | Test evidence |
|---|---|
| Upload profile picture | `accounts.test_profile_pictures.AvatarUploadTests.test_student_and_investor_can_upload_valid_images`; `accounts.test_profile_pictures.AvatarUploadTests.test_invalid_image_does_not_replace_existing_avatar` |
| Display profile picture | `accounts.test_profile_pictures.AvatarDisplayTests.test_saved_avatar_is_displayed_on_student_profile_and_cards`; `accounts.test_profile_pictures.AvatarDisplayTests.test_uploaded_investor_avatar_is_displayed_on_investor_profile_detail` |
| Default profile picture | `accounts.test_profile_pictures.AvatarDisplayTests.test_default_avatar_is_returned_and_displayed_on_student_views` |

## US034: Add social media links

Source: [US034 (#105)](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/issues/105).

| Acceptance criterion | Test evidence |
|---|---|
| Add social media links | `accounts.tests.StudentProfileWorkflowTests.test_editor_post_creates_updates_and_clears_social_media_urls`; `accounts.tests.StudentProfileFormTests.test_form_reports_invalid_social_media_urls_on_each_field` |
| Display social media links | `accounts.tests.StudentProfilePresentationTests.test_owner_and_investor_see_clickable_social_icons`; `accounts.tests.StudentProfilePresentationTests.test_profile_only_displays_filled_social_icons_and_hides_empty_section` |
| Open social media links | `accounts.tests.StudentProfilePresentationTests.test_owner_and_investor_see_clickable_social_icons`; `ideas.test_collaborator_main_integration.CollaborationMainIntegrationTests.test_collaboration_profile_filters_unsafe_stored_social_urls` |

The story says "a user", but social links were built for **student** profiles only; investor profiles have no social fields. The tests cover what was built. If the Product Owner wants them on investor profiles too, it is a new backlog item.

## Results

Run on 2 Dec 2026 on branch `T80-sprint3-tests` (from `main` at `3776d7c`):

| Check | Result |
|---|---|
| `python manage.py test` | 446 tests, all pass (3 new journey tests) |
| `python manage.py check` | No issues |
| `python manage.py makemigrations --check --dry-run` | No changes detected |

Every one of the 30 acceptance criteria has at least one passing test, so no criterion is blocked by a failing or missing test. The "Message" button on the investor profile, which the H4 experiment uses, comes with T79 ([#148](https://github.com/upm-agile-team2/upm-entrepreneurship-platform/pull/148)) and its own tests (`accounts.test_seed_demo_investors.MessageInvestorFromProfileTests`). This journey starts the chat through `chat:start` directly, so it does not depend on that pull request.
