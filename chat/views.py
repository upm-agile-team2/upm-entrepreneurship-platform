from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, OuterRef, Prefetch, Q, Subquery
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from accounts.investor_profiles import (
    investor_profile_url,
    valid_investor_interest,
)
from accounts.models import InvestorProfile

from .forms import MessageForm, StartConversationForm
from .models import Conversation, Message
from .services import InvalidConversationParticipants, get_or_create_conversation

User = get_user_model()


def _profile_return_context(request, conversation):
    """Validate the student/investor context and build safe, named-route URLs."""
    if not request.user.is_student:
        return {}
    try:
        investor_id = int(request.GET.get("return_investor", ""))
    except (TypeError, ValueError):
        return {}

    participant_ids = set(conversation.participants.values_list("pk", flat=True))
    if investor_id not in participant_ids:
        return {}

    investor_profile = InvestorProfile.objects.filter(
        user_id=investor_id,
        user__is_active=True,
        user__role=User.Role.INVESTOR,
    ).first()
    if investor_profile is None:
        return {}

    interest = valid_investor_interest(request.GET.get("interest", ""))
    params = {"return_investor": investor_id}
    if interest is not None:
        params["interest"] = interest.pk
    return {
        "investor_profile_return_url": investor_profile_url(investor_id, interest),
        "chat_return_query": urlencode(params),
    }


def _start_profile_return_params(request, recipient):
    """Accept profile-origin metadata only for the actual investor recipient."""
    if (
        not request.user.is_student
        or not recipient.is_investor
        or request.POST.get("return_investor") != str(recipient.pk)
    ):
        return {}
    if not InvestorProfile.objects.filter(
        user=recipient, user__is_active=True, user__role=User.Role.INVESTOR
    ).exists():
        return {}

    params = {"return_investor": recipient.pk}
    interest = valid_investor_interest(request.POST.get("interest", ""))
    if interest is not None:
        params["interest"] = interest.pk
    return params


def _conversation_list(user):
    latest_message_at = (
        Message.objects.filter(conversation_id=OuterRef("pk"))
        .order_by("-timestamp", "-pk")
        .values("timestamp")[:1]
    )
    unread_messages = Q(messages__is_read=False) & (
        Q(messages__sender__isnull=True) | ~Q(messages__sender=user)
    )
    return (
        Conversation.objects.filter(participants=user)
        .distinct()
        .annotate(
            last_activity=Coalesce(Subquery(latest_message_at), "created_at"),
            unread_count=Count("messages", filter=unread_messages, distinct=True),
        )
        .prefetch_related(
            Prefetch("participants", queryset=User.objects.order_by("name", "pk")),
            Prefetch(
                "messages",
                queryset=Message.objects.select_related("sender").order_by(
                    "-timestamp", "-pk"
                )[:1],
                to_attr="latest_messages",
            ),
        )
        .order_by("-last_activity", "-pk")
    )


@login_required(login_url=reverse_lazy("accounts:login"))
@require_GET
def conversation_list(request):
    return render(
        request,
        "chat/conversation_list.html",
        {
            "conversations": _conversation_list(request.user),
            "start_form": StartConversationForm(user=request.user),
            "selected_conversation": None,
        },
    )


@login_required(login_url=reverse_lazy("accounts:login"))
@require_POST
def start_conversation(request):
    form = StartConversationForm(request.POST, user=request.user)
    if form.is_valid():
        try:
            conversation, _created = get_or_create_conversation(
                request.user, form.cleaned_data["recipient"]
            )
        except InvalidConversationParticipants:
            form.add_error("recipient", _("Choose another active account."))
        else:
            return_params = _start_profile_return_params(
                request, form.cleaned_data["recipient"]
            )
            url = reverse("chat:detail", args=[conversation.pk])
            if return_params:
                url = f"{url}?{urlencode(return_params)}"
            return redirect(url)

    return render(
        request,
        "chat/conversation_list.html",
        {
            "conversations": _conversation_list(request.user),
            "start_form": form,
            "selected_conversation": None,
        },
    )


@login_required(login_url=reverse_lazy("accounts:login"))
@require_http_methods(["GET", "POST"])
def conversation_detail(request, conversation_id):
    conversation = get_object_or_404(
        Conversation.objects.filter(participants=request.user)
        .distinct()
        .prefetch_related(
            Prefetch("participants", queryset=User.objects.order_by("name", "pk")),
            Prefetch(
                "messages",
                queryset=Message.objects.select_related("sender").order_by(
                    "timestamp", "pk"
                ),
            ),
        ),
        pk=conversation_id,
    )
    conversation.messages.filter(is_read=False).filter(
        Q(sender__isnull=True) | ~Q(sender=request.user)
    ).update(is_read=True)
    profile_return_context = _profile_return_context(request, conversation)
    form = MessageForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            message = form.save(commit=False)
            message.conversation = conversation
            message.sender = request.user
            message.save()
            url = reverse("chat:detail", args=[conversation.pk])
            if profile_return_context:
                url = f"{url}?{profile_return_context['chat_return_query']}"
            return redirect(url)
        form.fields["text"].widget.attrs.update(
            {"aria-invalid": "true", "aria-describedby": "id_text_error"}
        )

    other_participants = [
        participant
        for participant in conversation.participants.all()
        if participant.pk != request.user.pk
    ]
    return render(
        request,
        "chat/conversation_detail.html",
        {
            "conversation": conversation,
            "selected_conversation": conversation,
            "conversations": _conversation_list(request.user),
            "start_form": StartConversationForm(user=request.user),
            "other_participants": other_participants,
            "chat_messages": conversation.messages.all(),
            "form": form,
            **profile_return_context,
        },
    )
