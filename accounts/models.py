from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower
from django.templatetags.static import static
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    """Create users using email instead of a username."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError(_("The email address is required."))
        user = self.model(email=email.strip().casefold(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser must have is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser must have is_superuser=True."))
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", _("Student")
        INVESTOR = "investor", _("Investor/Expert")

    username = None
    name = models.CharField(_("name"), max_length=150)
    email = models.EmailField(_("email address"), unique=True)
    role = models.CharField(_("role"), max_length=20, choices=Role.choices)
    avatar = models.ImageField(_("avatar"), upload_to="avatars/", blank=True)
    demo_key = models.CharField(
        _("demo key"), max_length=100, unique=True, null=True, blank=True, editable=False
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "role"]

    objects = UserManager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_ci_unique",
            ),
            models.CheckConstraint(
                condition=Q(role__in=["student", "investor"]),
                name="accounts_user_valid_role",
            ),
        ]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().casefold()
        super().save(*args, **kwargs)

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_investor(self):
        return self.role == self.Role.INVESTOR

    @property
    def avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return static("accounts/default-avatar.svg")


class Skill(models.Model):
    name = models.CharField(_("name"), max_length=100)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="accounts_skill_name_ci_unique",
            ),
        ]

    def __str__(self):
        return self.name


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    bio = models.TextField(_("bio"), blank=True)
    skills = models.ManyToManyField(
        Skill,
        verbose_name=_("skills"),
        related_name="profiles",
    )
    portfolio_projects = models.JSONField(
        _("portfolio projects"), blank=True, default=list
    )
    experience = models.JSONField(_("experience"), blank=True, default=list)
    instagram_url = models.URLField(
        _("Instagram URL"),
        max_length=500,
        blank=True,
        default="",
        validators=[URLValidator(schemes=["http", "https"])],
    )
    twitter_url = models.URLField(
        _("Twitter URL"),
        max_length=500,
        blank=True,
        default="",
        validators=[URLValidator(schemes=["http", "https"])],
    )
    youtube_url = models.URLField(
        _("YouTube URL"),
        max_length=500,
        blank=True,
        default="",
        validators=[URLValidator(schemes=["http", "https"])],
    )
    github_url = models.URLField(
        _("GitHub URL"),
        max_length=500,
        blank=True,
        default="",
        validators=[URLValidator(schemes=["http", "https"])],
    )

    def clean(self):
        super().clean()
        if self.user_id and not self.user.is_student:
            raise ValidationError(
                {"user": _("Only student accounts can have a student profile.")}
            )

    def __str__(self):
        return f"{self.user} profile"


class InvestorInterest(models.Model):
    name = models.CharField(_("name"), max_length=80)
    normalized_name = models.CharField(max_length=240, unique=True, editable=False)

    class Meta:
        ordering = ["normalized_name"]

    def __str__(self):
        return self.name


class InvestorProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        on_delete=models.CASCADE,
        related_name="investor_profile",
    )
    bio = models.TextField(_("bio"), max_length=1500, blank=True)
    experience = models.TextField(_("experience"), max_length=3000, blank=True)
    past_projects = models.TextField(_("past projects"), max_length=3000, blank=True)
    interests = models.ManyToManyField(
        InvestorInterest,
        verbose_name=_("areas of interest"),
        related_name="investor_profiles",
        blank=True,
    )
    support_offers = models.TextField(_("support offered"), max_length=1500, blank=True)
    linkedin_url = models.URLField(
        _("LinkedIn profile URL"),
        max_length=500,
        blank=True,
        default="",
        validators=[URLValidator(schemes=["http", "https"])],
    )

    def clean(self):
        super().clean()
        if self.user_id and not self.user.is_investor:
            raise ValidationError({"user": _("Only investor accounts can have an investor profile.")})

    def __str__(self):
        return f"{self.user.name} (investor profile)"


class Follow(models.Model):
    investor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="followed_students",
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="investor_followers",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["investor", "student"],
                name="accounts_follow_unique_pair",
            ),
            models.CheckConstraint(
                condition=~Q(investor=F("student")),
                name="accounts_follow_not_self",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.investor_id and not self.investor.is_investor:
            errors["investor"] = _("Only investors can follow students.")
        if self.student_id and not self.student.is_student:
            errors["student"] = _("Only student accounts can be followed.")
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.investor} follows {self.student}"


class ProfileVisit(models.Model):
    """One investor visit to a student's profile (US019, H3)."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("student"),
        on_delete=models.CASCADE,
        related_name="profile_visits",
    )
    visitor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("visitor"),
        on_delete=models.SET_NULL,
        null=True,
        related_name="+",
    )
    visited_at = models.DateTimeField(_("visited at"), auto_now_add=True)

    class Meta:
        ordering = ["-visited_at"]

    def __str__(self):
        return f"{self.visitor} visited {self.student}"
