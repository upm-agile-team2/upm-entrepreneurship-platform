from urllib.parse import urlencode

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import URLValidator
from django.db.models.functions import Lower
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_http_methods

from ideas.models import Feedback

from .forms import BootstrapFormMixin, InvestorProfileForm
from .models import InvestorInterest, InvestorProfile, User


class InvestorInterestFilterForm(BootstrapFormMixin, forms.Form):
    interest = forms.ModelChoiceField(
        queryset=InvestorInterest.objects.all(),
        required=False,
        empty_label=_("All interests"),
        label=_("Interest or area of expertise"),
        error_messages={"invalid_choice": _("Choose an interest from the list.")},
    )


def valid_investor_interest(value):
    """Return a selected interest only when it is still in the catalogue."""
    form = InvestorInterestFilterForm({"interest": value})
    return form.cleaned_data["interest"] if form.is_valid() else None


def investor_profile_url(investor_id, interest=None):
    """Build a profile URL with an optional, already validated discovery filter."""
    url = reverse("accounts:investor_profile_detail", args=[investor_id])
    if interest is not None:
        return f"{url}?{urlencode({'interest': interest.pk})}"
    return url


def investor_discovery_url(interest=None):
    """Build the discovery return URL without accepting a user-supplied URL."""
    url = reverse("accounts:investor_discovery")
    if interest is not None:
        return f"{url}?{urlencode({'interest': interest.pk})}"
    return url


def _active_investor_profiles():
    return InvestorProfile.objects.filter(
        user__is_active=True, user__role=User.Role.INVESTOR
    ).select_related("user").prefetch_related("interests")


def _safe_linkedin_url(profile):
    if not profile or not profile.linkedin_url:
        return ""
    try:
        URLValidator(schemes=["http", "https"])(profile.linkedin_url)
    except ValidationError:
        return ""
    return profile.linkedin_url


def find_investor_profiles(interest=None):
    profiles = _active_investor_profiles()
    if interest is not None:
        profiles = profiles.filter(interests=interest)
    return profiles.order_by(Lower("user__name"), "user_id")


@require_GET
@login_required(login_url=reverse_lazy("accounts:login"))
def investor_discovery(request):
    if not request.user.is_student:
        raise PermissionDenied

    form = InvestorInterestFilterForm(request.GET)
    selected_interest = None
    profiles = []
    if form.is_valid():
        selected_interest = form.cleaned_data["interest"]
        profiles = list(find_investor_profiles(selected_interest))
    else:
        # A stale or malformed query value must not strand the student on an
        # invalid filter state. Keep the discovery link safe and show all profiles.
        form = InvestorInterestFilterForm()
        profiles = list(find_investor_profiles())

    return render(
        request,
        "accounts/investor_discovery.html",
        {
            "filter_form": form,
            "profiles": profiles,
            "profile_count": len(profiles),
            "selected_interest": selected_interest,
            "has_filter": bool(request.GET.get("interest")),
        },
    )


@require_GET
@login_required(login_url=reverse_lazy("accounts:login"))
def investor_profile_detail(request, investor_id):
    if not request.user.is_student:
        raise PermissionDenied

    profile = get_object_or_404(_active_investor_profiles(), user_id=investor_id)
    selected_interest = valid_investor_interest(request.GET.get("interest", ""))
    public_feedback = (
        Feedback.objects.filter(author_id=investor_id, is_private=False)
        .select_related("idea")
        .order_by("-timestamp", "-pk")
    )
    return render(
        request,
        "accounts/investor_profile_detail.html",
        {
            "investor": profile.user,
            "profile": profile,
            "public_feedback": public_feedback,
            "selected_interest": selected_interest,
            "discovery_return_url": investor_discovery_url(selected_interest),
            "linkedin_url": _safe_linkedin_url(profile),
        },
    )


@require_GET
@login_required(login_url=reverse_lazy("accounts:login"))
def my_investor_profile(request):
    if not request.user.is_investor:
        raise PermissionDenied

    profile = InvestorProfile.objects.filter(user=request.user).prefetch_related("interests").first()
    return render(
        request,
        "accounts/investor_profile_detail.html",
        {
            "investor": request.user,
            "profile": profile,
            "is_own_profile": True,
            "linkedin_url": _safe_linkedin_url(profile),
        },
    )


@require_http_methods(["GET", "POST"])
@login_required(login_url=reverse_lazy("accounts:login"))
def edit_investor_profile(request):
    if not request.user.is_investor:
        raise PermissionDenied

    profile = InvestorProfile.objects.filter(user=request.user).first()
    form = InvestorProfileForm(
        request.POST if request.method == "POST" else None, instance=profile
    )
    if request.method == "POST" and form.is_valid():
        form.save_for(request.user)
        messages.success(request, _("Your profile has been saved."))
        return redirect("accounts:my_investor_profile")

    return render(
        request, "accounts/investor_profile_form.html", {"form": form, "profile": profile}
    )
