"""Run experiments and write reports."""
import json
import subprocess
from datetime import datetime
from pathlib import Path

from .browser import BrowserSession
from .experiments import instructions
from .personas import PASSWORD, SKILLS
from .reports import write_reports
from .server import ROOT, running_app

OUTPUT = ROOT / "docs" / "simulations"
DATA = Path(__file__).parent / ".data"


def sign_in(base_url, persona, log_path, context):
    session = BrowserSession(base_url, password=PASSWORD)
    session.post_raw("/accounts/login/", [("username", persona.email), ("password", PASSWORD)])
    if session.url.endswith("/login/"):
        raise RuntimeError("Sign-in failed during preparation.")
    # Only what the participant does is logged and counted against the limit.
    session.requests, session.log_path, session.context = 0, log_path, context
    return session


def run_session(base_url, experiment, persona, log_path, runner):
    record = {"story": experiment.story, "slug": persona.slug, "name": persona.name, "status": "complete",
              "instructions": instructions(experiment, persona), "accounts": [], "opinions": [], "usage": [], "entries": []}
    context = {"story": experiment.story, "persona": persona.slug}
    try:
        session = sign_in(base_url, persona, log_path, context)
        for number, instruction in enumerate(record["instructions"], 1):
            session.context["step"] = number
            account, usage = runner.act(persona, session, instruction)
            record["accounts"].append(account)
            record["usage"].append(usage)
        opinion, usage = runner.answer(persona, record["accounts"], experiment.questions)
        record["opinions"].append(opinion)
        record["usage"].append(usage)
        if session.requests >= session.max_requests:
            record.update(status="incomplete", error="page request limit reached")
    except Exception as error:  # one participant must not end the run
        record.update(status="incomplete", error=f"{type(error).__name__}: {str(error)[:200]}")
    if log_path.exists():
        entries = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
        record["entries"] = [e for e in entries
                             if e["story"] == experiment.story and e["persona"] == persona.slug]
    return record


def run(experiments, runner, model, only_slug=None, run_id=None, output=OUTPUT, data=DATA, app=running_app):
    run_id = run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
    directory = Path(output) / run_id
    directory.mkdir(parents=True, exist_ok=False)
    log_path = directory / "actions.jsonl"
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip() or "unknown"
    info = {"id": run_id, "date": datetime.now().strftime("%Y-%m-%d %H:%M"), "model": model, "commit": commit}
    sessions = []
    try:
        for experiment in experiments:
            people = [p for p in experiment.participants if only_slug in (None, p.slug)]
            for persona in people:
                # A new application each time: nobody sees what earlier participants did.
                folder = Path(data) / run_id / experiment.story / persona.slug
                with app(folder, experiment.seed_ideas, SKILLS) as base_url:
                    experiment.prepare(base_url)
                    print(f"{experiment.story}: {persona.name}", flush=True)
                    sessions.append(run_session(base_url, experiment, persona, log_path, runner))
                    print(f"  {sessions[-1]['status']} {sessions[-1].get('error', '')}", flush=True)
    finally:
        # A failure part-way still leaves reports for the sessions that ran.
        write_reports(directory, sessions, info)
        (directory / "run.json").write_text(json.dumps(
            {**info, "sessions": [{k: v for k, v in s.items() if k != "entries"} for s in sessions]},
            indent=2, ensure_ascii=False), encoding="utf-8")
    return directory, sessions
