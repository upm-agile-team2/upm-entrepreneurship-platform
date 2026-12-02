"""Application settings with a separate database and media folder per simulation run."""
import os
from pathlib import Path

from config.settings import *  # noqa: F403

DATA_DIR = Path(
    os.environ.get("SIMULATION_DATA_DIR", Path(__file__).parent / ".data" / "default")
)
DATABASES = {
    "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": DATA_DIR / "db.sqlite3"}
}
MEDIA_ROOT = DATA_DIR / "media"
ALLOWED_HOSTS = ["127.0.0.1"]
DEBUG = False
