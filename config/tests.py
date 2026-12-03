"""Tests for deployment configuration (T81, #134)."""
import importlib
import os
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from django.db import connection
from django.db.utils import OperationalError
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import clear_url_caches, reverse

from accounts.test_profile_pictures import image_upload
from accounts.models import User

SETTINGS_PATH = Path(__file__).resolve().parent / "settings.py"
DEPLOYMENT_VARIABLES = (
    "DATABASE_URL",
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    "DJANGO_SECURE_COOKIES",
    "DJANGO_SERVE_MEDIA",
)


def load_settings(**environment):
    """Evaluate config/settings.py with a controlled environment."""
    clean = {k: v for k, v in os.environ.items() if k not in DEPLOYMENT_VARIABLES}
    clean.update(environment)
    with mock.patch.dict(os.environ, clean, clear=True):
        return runpy.run_path(str(SETTINGS_PATH))


class SettingsFromEnvironmentTests(SimpleTestCase):
    def test_sqlite_is_the_default_database(self):
        settings = load_settings()

        database = settings["DATABASES"]["default"]
        self.assertEqual(database["ENGINE"], "django.db.backends.sqlite3")
        self.assertEqual(Path(database["NAME"]).name, "db.sqlite3")

    def test_database_url_selects_postgresql(self):
        settings = load_settings(DATABASE_URL="postgres://upm:secret@db:5432/upm")

        database = settings["DATABASES"]["default"]
        self.assertEqual(database["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(database["HOST"], "db")
        self.assertEqual(database["NAME"], "upm")

    def test_development_defaults_are_unchanged(self):
        settings = load_settings()

        self.assertEqual(settings["CSRF_TRUSTED_ORIGINS"], [])
        self.assertFalse(settings["SERVE_MEDIA"])
        self.assertNotIn("SESSION_COOKIE_SECURE", settings)
        self.assertNotIn("SECURE_PROXY_SSL_HEADER", settings)

    def test_csrf_trusted_origins_are_read_from_the_environment(self):
        settings = load_settings(
            DJANGO_CSRF_TRUSTED_ORIGINS="https://upm.example.org, http://localhost:8000"
        )

        self.assertEqual(
            settings["CSRF_TRUSTED_ORIGINS"],
            ["https://upm.example.org", "http://localhost:8000"],
        )

    def test_secure_cookies_flag_enables_https_settings(self):
        settings = load_settings(DJANGO_SECURE_COOKIES="True")

        self.assertTrue(settings["SESSION_COOKIE_SECURE"])
        self.assertTrue(settings["CSRF_COOKIE_SECURE"])
        self.assertEqual(
            settings["SECURE_PROXY_SSL_HEADER"], ("HTTP_X_FORWARDED_PROTO", "https")
        )


class CsrfTrustedOriginTests(TestCase):
    """A form posted from the configured public origin passes CSRF validation."""

    def post_login_from(self, origin):
        client = Client(enforce_csrf_checks=True)
        client.get(reverse("accounts:login"))
        token = client.cookies["csrftoken"].value
        return client.post(
            reverse("accounts:login"),
            {"username": "nobody@example.com", "password": "x", "csrfmiddlewaretoken": token},
            HTTP_ORIGIN=origin,
        )

    @override_settings(CSRF_TRUSTED_ORIGINS=["http://upm.example.org"])
    def test_post_from_trusted_origin_is_accepted(self):
        response = self.post_login_from("http://upm.example.org")

        self.assertNotEqual(response.status_code, 403)

    def test_post_from_untrusted_origin_is_rejected(self):
        response = self.post_login_from("http://upm.example.org")

        self.assertEqual(response.status_code, 403)


class ProductionErrorPageTests(TestCase):
    @override_settings(DEBUG=False)
    def test_unknown_url_returns_404_without_debug_information(self):
        response = self.client.get("/this-page-does-not-exist/")

        self.assertEqual(response.status_code, 404)
        content = response.content.decode()
        self.assertNotIn("URLconf", content)
        self.assertNotIn("Traceback", content)
        self.assertNotIn("DEBUG = True", content)


class MediaServingTests(TestCase):
    """Uploaded profile pictures are served with DEBUG off when SERVE_MEDIA is on."""

    def setUp(self):
        self.media_directory = TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)
        self.addCleanup(self.reload_urls)

    def reload_urls(self):
        import config.urls

        importlib.reload(config.urls)
        clear_url_caches()

    def test_uploaded_avatar_is_served_with_debug_off(self):
        with override_settings(
            DEBUG=False, SERVE_MEDIA=True, MEDIA_ROOT=self.media_directory.name
        ):
            self.reload_urls()
            student = User.objects.create_user(
                email="media-student@example.com",
                password="A-valid-password-123!",
                name="Media Student",
                role=User.Role.STUDENT,
            )
            student.avatar = image_upload()
            student.save()

            response = self.client.get(student.avatar.url)

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "image/png")

    def test_media_is_not_served_with_debug_off_by_default(self):
        with override_settings(
            DEBUG=False, SERVE_MEDIA=False, MEDIA_ROOT=self.media_directory.name
        ):
            self.reload_urls()
            Path(self.media_directory.name, "avatars").mkdir()
            Path(self.media_directory.name, "avatars", "file.png").write_bytes(b"x")

            response = self.client.get("/media/avatars/file.png")

            self.assertEqual(response.status_code, 404)


class HealthCheckTests(TestCase):
    @override_settings(ALLOW_ANONYMOUS_ACCESS=False)
    def test_health_check_is_public_when_anonymous_access_is_disabled(self):
        response = self.client.get(reverse("healthz"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")

    @override_settings(ALLOW_ANONYMOUS_ACCESS=False)
    def test_other_pages_still_require_sign_in(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 302)

    def test_readiness_check_succeeds_with_database(self):
        response = self.client.get(reverse("healthz"), {"ready": "1"})

        self.assertEqual(response.status_code, 200)

    def test_readiness_check_fails_without_database(self):
        with mock.patch.object(
            connection, "ensure_connection", side_effect=OperationalError("down")
        ):
            response = self.client.get(reverse("healthz"), {"ready": "1"})

        self.assertEqual(response.status_code, 503)
