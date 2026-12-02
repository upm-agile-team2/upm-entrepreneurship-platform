"""Start and stop an isolated copy of the application on a loopback port."""
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parent.parent


def _environment(data_dir):
    # The application needs no provider credentials, so they are not passed on.
    env = {k: v for k, v in os.environ.items() if not k.upper().endswith(("_KEY", "_TOKEN", "_SECRET"))}
    env.update(DJANGO_SETTINGS_MODULE="simulation.settings", SIMULATION_DATA_DIR=str(data_dir),
               DJANGO_ALLOW_ANONYMOUS_ACCESS="True")
    return env


def manage(data_dir, *args):
    return subprocess.run([sys.executable, "manage.py", *args], cwd=ROOT, env=_environment(data_dir),
                          check=True, capture_output=True, text=True).stdout


@contextmanager
def running_app(data_dir, seed_ideas=False, skills=()):
    data_dir = Path(data_dir).resolve()
    data_dir.mkdir(parents=True, exist_ok=False)
    where = manage(data_dir, "shell", "--no-imports", "-c",
                   "from django.conf import settings; print(settings.DATABASES['default']['NAME'])")
    if str(data_dir) not in where:
        raise RuntimeError(f"Refusing to run: unexpected database {where.strip()}")
    manage(data_dir, "migrate", "--verbosity", "0")
    if seed_ideas:
        manage(data_dir, "seed_demo_ideas")
    if skills:
        manage(data_dir, "shell", "--no-imports", "-c",
               "from accounts.models import Skill\n"
               f"for n in {list(skills)!r}: Skill.objects.get_or_create(name=n)")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    with open(data_dir / "server.log", "w") as log:
        process = subprocess.Popen(
            [sys.executable, "manage.py", "runserver", "--noreload", f"127.0.0.1:{port}"],
            cwd=ROOT, env=_environment(data_dir), stdout=log, stderr=log)
        try:
            base_url = f"http://127.0.0.1:{port}"
            opener = build_opener(ProxyHandler({}))
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError(f"The server stopped; see {data_dir / 'server.log'}")
                try:
                    opener.open(base_url + "/accounts/login/", timeout=2).close()
                    break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("The server did not start.")
            yield base_url
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
