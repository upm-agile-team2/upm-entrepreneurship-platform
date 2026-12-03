from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q, Prefetch
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST

from accounts.profile_display import collaborator_profile_context

from .forms import CollaboratorRequestForm, FeedbackForm, IdeaForm, ReplyForm
from .models import (
    Category, Collaborator, CollaboratorRequest, Feedback, Idea, Notification, Reply,
)

User = get_user_model()


def home(request):
    ideas = Idea.objects.select_related("category", "owner")
    category_id = request.GET.get("category")
    selected_category = None
    if category_id:
        selected_category = (
            Category.objects.filter(pk=category_id).first()
            if category_id.isdigit()
            else None
        )
        ideas = ideas.filter(category=selected_category) if selected_category else ideas.none()

    return render(
        request,
        "ideas/home.html",
        {
            "ideas": ideas,
            "categories": Category.objects.all(),
            "selected_category": selected_category,
        },
    )


def idea_detail(request, idea_id):
    idea = get_object_or_404(
        Idea.objects.select_related("category", "owner").prefetch_related(
            Prefetch("collaborators", queryset=User.objects.order_by("name", "pk"))
        ),
        pk=idea_id,
    )
    can_edit = (
        request.user.is_authenticated
        and request.user.is_student
        and idea.owner_id == request.user.pk
    )
    can_submit_feedback = (
        request.user.is_authenticated and request.user.is_investor
    )
    return render(
        request,
        "ideas/idea_detail.html",
        {
            "idea": idea,
            "can_edit": can_edit,
            "can_submit_feedback": can_submit_feedback,
            "feedback_items": _visible_feedback(idea, request.user),
            "feedback_form": FeedbackForm(),
            "reply_form": None,
        },
    )


@login_required(login_url=reverse_lazy("accounts:login"))
@require_POST
def send_collaborator_request(request, student_id):
    if not request.user.is_student:
        raise PermissionDenied

    receiver = get_object_or_404(
        User, pk=student_id, role=User.Role.STUDENT, is_active=True
    )
    if receiver.pk == request.user.pk:
        raise PermissionDenied

    form = CollaboratorRequestForm(request.POST, owner=request.user)
    if form.is_valid():
        idea = form.cleaned_data["idea"]
        invitation = CollaboratorRequest(
            idea=idea,
            sender=request.user,
            receiver=receiver,
            status=CollaboratorRequest.Status.PENDING,
        )
        duplicate_message = _(
            "You have already sent a collaborator request to this student for this project."
        )
        try:
            invitation.full_clean()
        except ValidationError as error:
            if CollaboratorRequest.objects.filter(idea=idea, receiver=receiver).exists():
                form.add_error(None, duplicate_message)
            else:
                form.add_error(None, error.messages)
        else:
            invitation, created = CollaboratorRequest.objects.get_or_create(
                idea=idea,
                receiver=receiver,
                defaults={
                    "sender": request.user,
                    "status": CollaboratorRequest.Status.PENDING,
                },
            )
            if created:
                messages.success(request, _("Your collaborator request has been sent."))
                return redirect("accounts:collaborator_profile", student_id=receiver.pk)
            form.add_error(None, duplicate_message)

    return render(
        request,
        "accounts/student_profile_detail.html",
        collaborator_profile_context(request.user, receiver, form=form),
    )


@login_required(login_url=reverse_lazy("accounts:login"))
@require_GET
def collaborator_requests(request):
    if not request.user.is_student:
        raise PermissionDenied

    tab = request.GET.get("tab", "received")
    if tab not in ("received", "history", "sent"):
        tab = "received"
    invitations = CollaboratorRequest.objects.select_related(
        "idea", "sender", "receiver"
    ).order_by("-timestamp", "-pk")
    if tab == "sent":
        invitations = invitations.filter(sender=request.user)
    elif tab == "history":
        invitations = invitations.filter(
            receiver=request.user,
            status__in=[
                CollaboratorRequest.Status.ACCEPTED,
                CollaboratorRequest.Status.REJECTED,
            ],
        )
    else:
        invitations = invitations.filter(
            receiver=request.user, status=CollaboratorRequest.Status.PENDING
        )
    return render(
        request,
        "ideas/collaborator_requests.html",
        {"invitations": invitations, "request_tab": tab},
    )


@login_required(login_url=reverse_lazy("accounts:login"))
@require_POST
def respond_collaborator_request(request, request_id):
    if not request.user.is_student:
        raise PermissionDenied

    invitation = get_object_or_404(
        CollaboratorRequest.objects.select_related("idea", "sender", "receiver"),
        pk=request_id,
        receiver=request.user,
    )
    action = request.POST.get("action")
    statuses = {
        "accept": CollaboratorRequest.Status.ACCEPTED,
        "decline": CollaboratorRequest.Status.REJECTED,
    }
    if action not in statuses:
        return HttpResponseBadRequest(_("Choose Accept or Decline."))

    already_handled = _("This collaborator request has already been handled.")
    if invitation.status != CollaboratorRequest.Status.PENDING:
        messages.info(request, already_handled)
        return redirect("ideas:collaborator_requests")

    try:
        invitation.full_clean()
    except ValidationError:
        messages.error(
            request,
            _("This collaborator request is no longer valid and cannot be processed."),
        )
        return redirect("ideas:collaborator_requests")

    # The conditional write chooses a single outcome even if another response
    # handled the invitation after we read it. Membership must commit with it.
    with transaction.atomic():
        changed = CollaboratorRequest.objects.filter(
            pk=invitation.pk,
            receiver=request.user,
            status=CollaboratorRequest.Status.PENDING,
        ).update(status=statuses[action])
        if changed and action == "accept":
            Collaborator.objects.get_or_create(
                idea=invitation.idea, collaborator=request.user
            )

    if not changed:
        messages.info(request, already_handled)
    elif action == "accept":
        messages.success(
            request,
            _("You are now a collaborator on \"%(title)s\".")
            % {"title": invitation.idea.title},
        )
    else:
        messages.success(request, _("The collaborator request has been declined."))
    return redirect("ideas:collaborator_requests")


@login_required(login_url=reverse_lazy("accounts:login"))
def submit_feedback(request, idea_id):
    if not request.user.is_investor:
        raise PermissionDenied
    idea = get_object_or_404(Idea, pk=idea_id)
    form = FeedbackForm(request.POST)
    if form.is_valid():
        feedback = form.save(commit=False)
        feedback.idea = idea
        feedback.author = request.user
        feedback.save()
        if idea.owner_id != request.user.pk:
            Notification.objects.create(
                recipient=idea.owner,
                feedback=feedback,
            )
        messages.success(request, _("Your feedback has been submitted."))
        return redirect("ideas:detail", idea_id=idea.pk)
    return _render_idea_detail_with_feedback_form(request, idea, form)


@login_required(login_url=reverse_lazy("accounts:login"))
def submit_reply(request, feedback_id):
    feedback = get_object_or_404(
        Feedback.objects.select_related("idea"),
        pk=feedback_id,
    )
    if not request.user.is_student or feedback.idea.owner_id != request.user.pk:
        raise PermissionDenied
    form = ReplyForm(request.POST)
    if form.is_valid():
        reply = form.save(commit=False)
        reply.feedback = feedback
        reply.author = request.user
        reply.save()
        Notification.objects.filter(
            feedback=feedback,
            type=Notification.Type.FEEDBACK_RECEIVED,
        ).delete()
        if (
            feedback.author_id
            and feedback.author.is_investor
        ):
            Notification.objects.create(
                recipient=feedback.author,
                reply=reply,
                type=Notification.Type.FEEDBACK_REPLY,
            )
        messages.success(request, _("Your reply has been submitted."))
        return redirect("ideas:detail", idea_id=feedback.idea_id)
    return _render_idea_detail_with_reply_form(request, feedback.idea, feedback, form)


@login_required(login_url=reverse_lazy("accounts:login"))
def toggle_feedback_status(request, feedback_id):
    if request.method != "POST":
        raise PermissionDenied
    feedback = get_object_or_404(
        Feedback.objects.select_related("idea"),
        pk=feedback_id,
    )
    if not request.user.is_student or feedback.idea.owner_id != request.user.pk:
        raise PermissionDenied
    was_resolved = feedback.status == Feedback.Status.RESOLVED
    feedback.status = (
        Feedback.Status.NORMAL
        if was_resolved
        else Feedback.Status.RESOLVED
    )
    feedback.save(update_fields=["status"])
    if not was_resolved:
        Notification.objects.filter(feedback=feedback).delete()
    return redirect("ideas:detail", idea_id=feedback.idea_id)


def _visible_feedback(idea, user):
    feedback = Feedback.objects.select_related("author__investor_profile").prefetch_related(
        Prefetch("replies", queryset=Reply.objects.select_related("author"))
    ).filter(idea=idea)
    if not user.is_authenticated:
        return feedback.filter(is_private=False)
    if idea.owner_id == user.pk:
        return feedback
    return feedback.filter(Q(is_private=False) | Q(is_private=True, author=user))


def _render_idea_detail_with_feedback_form(request, idea, form):
    return render(
        request,
        "ideas/idea_detail.html",
        {
            "idea": idea,
            "can_edit": request.user.is_student and idea.owner_id == request.user.pk,
            "can_submit_feedback": request.user.is_investor,
            "feedback_items": _visible_feedback(idea, request.user),
            "feedback_form": form,
            "reply_form": None,
        },
    )


def _render_idea_detail_with_reply_form(request, idea, feedback, form):
    return render(
        request,
        "ideas/idea_detail.html",
        {
            "idea": idea,
            "can_edit": request.user.is_student and idea.owner_id == request.user.pk,
            "can_submit_feedback": request.user.is_investor,
            "feedback_items": _visible_feedback(idea, request.user),
            "feedback_form": FeedbackForm(),
            "reply_form": form,
            "reply_feedback_id": feedback.pk,
        },
    )


@login_required(login_url=reverse_lazy("accounts:login"))
def publish_idea(request):
    if not request.user.is_student:
        raise PermissionDenied
    form = IdeaForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            idea = form.save(commit=False)
            idea.owner = request.user
            idea.save()
            followers = request.user.investor_followers.filter(
                investor__role="investor"
            ).exclude(investor_id=idea.owner_id).select_related("investor")
            Notification.objects.bulk_create(
                [
                    Notification(
                        recipient=follow.investor,
                        idea=idea,
                        type=Notification.Type.IDEA_PUBLISHED,
                    )
                    for follow in followers
                ]
            )
        messages.success(request, _("Your idea has been published."))
        return redirect("ideas:home")
    return render(
        request,
        "ideas/idea_form.html",
        {
            "form": form,
            "idea_fields": [form[name] for name in ("title", "description", "category", "development_stage")],
            "heading": _("Publish an idea"),
            "submit_label": _("Publish"),
        },
    )


@login_required(login_url=reverse_lazy("accounts:login"))
def edit_idea(request, idea_id):
    if not request.user.is_student:
        raise PermissionDenied

    idea = get_object_or_404(Idea, pk=idea_id)
    if idea.owner_id != request.user.pk:
        raise PermissionDenied

    form = IdeaForm(
        request.POST if request.method == "POST" else None,
        instance=idea,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Your idea has been updated."))
        return redirect("ideas:home")
    return render(
        request,
        "ideas/idea_form.html",
        {
            "form": form,
            "idea_fields": [form[name] for name in ("title", "description", "category", "development_stage")],
            "heading": _("Edit idea"),
            "submit_label": _("Save changes"),
        },
    )


@login_required(login_url=reverse_lazy("accounts:login"))
def notifications(request):
    notification_items = Notification.objects.filter(
        recipient=request.user
    ).select_related(
        "feedback__idea", "feedback__author", "idea", "reply__feedback__idea"
    )
    notification_filter = request.GET.get("filter")
    if notification_filter == "unanswered":
        notification_items = notification_items.filter(
            type=Notification.Type.FEEDBACK_RECEIVED,
            feedback__status=Feedback.Status.NORMAL,
            feedback__replies__isnull=True,
        )
    return render(
        request,
        "ideas/notifications.html",
        {
            "notification_items": notification_items.distinct(),
            "notification_filter": notification_filter,
        },
    )


@login_required(login_url=reverse_lazy("accounts:login"))
def dismiss_notification(request, notification_id):
    if request.method != "POST":
        raise PermissionDenied
    notification = get_object_or_404(
        Notification,
        pk=notification_id,
        recipient=request.user,
    )
    notification.delete()
    return redirect("ideas:notifications")


@login_required(login_url=reverse_lazy("accounts:login"))
def mark_notifications_read(request):
    if request.method != "POST":
        raise PermissionDenied
    Notification.objects.filter(
        recipient=request.user,
        is_read=False,
    ).update(is_read=True)
    return redirect("ideas:notifications")


@login_required(login_url=reverse_lazy("accounts:login"))
def open_notification(request, notification_id):
    notification = get_object_or_404(
        Notification.objects.select_related(
            "feedback__idea", "idea", "reply__feedback__idea"
        ),
        pk=notification_id,
        recipient=request.user,
    )
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])
    if notification.type == Notification.Type.IDEA_PUBLISHED:
        return redirect("ideas:detail", idea_id=notification.idea_id)
    if notification.type == Notification.Type.FEEDBACK_REPLY:
        return redirect(
            f"{reverse('ideas:detail', args=[notification.reply.feedback.idea_id])}"
            f"#reply-{notification.reply_id}"
        )
    else:
        feedback = notification.feedback
    return redirect(f"{reverse('ideas:detail', args=[feedback.idea_id])}#feedback-{feedback.pk}")
