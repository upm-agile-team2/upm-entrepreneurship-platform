"""Markdown reports. The structure never depends on the language model."""
from .experiments import EXPERIMENTS
from .metrics import outcome, problems
from .personas import INVESTORS, STUDENTS

NOTICE = ("> **SYNTHETIC RESULTS.** The participants are invented and played by a language model. Their opinions and "
          "ratings are simulated. This does not replace the experiments with real users and does not validate any "
          "hypothesis.\n")


def _clean(value):
    return " ".join(str(value).split()).replace("|", "\\|").replace("<", "&lt;")


def _show(value):
    if isinstance(value, bool):
        return "yes" if value else "no"
    return _clean(", ".join(value) or "none") if isinstance(value, list) else _clean(value)


def _facts(data):
    return "; ".join(f"{key.replace('_', ' ')}: {_show(value)}" for key, value in data.items() if key != "success")


def _header(title, run):
    return (f"# {title}\n\n{NOTICE}\n- Run: `{run['id']}`\n- Date: {run['date']}\n"
            f"- Model: `{run['model']}`\n- Application commit: `{run['commit']}`\n\n")


def _session(session, level="##"):
    experiment = next(e for e in EXPERIMENTS if e.story == session["story"])
    entries = session["entries"]
    result = outcome(session["story"], entries)
    out = [f"{level} {session['story']} ({experiment.hypothesis}): {experiment.title}\n"]
    out.append("Instruction: " + _clean(" / ".join(session["instructions"])) + "\n")
    out.append(f"**Session:** {session['status']}" + (f" ({_clean(session['error'])})" if session.get("error") else "")
               + "\n")
    out.append(f"**Counted behaviour observed:** {_show(result['success'])}\n\n**Recorded facts:** {_facts(result)}\n")
    out.append("**Actions (from the request log)**\n")
    actions = [e for e in entries if e.get("event") == "request"]
    out += [f"{i}. {e['method']} `{e['path']}`" + (f" ({_clean(', '.join(e['query']))})" if e["query"] else "")
            + f" -> {e['final_status']} `{e['final_path']}`" for i, e in enumerate(actions, 1)] or ["No actions."]
    found = problems(entries)
    out.append("\n**Problems seen**\n")
    out += [f"- {_clean(p)}" for p in found] or ["- None recorded."]
    out.append("\n**Simulated opinion**\n")
    for opinion in session["opinions"] or [{}]:
        if "raw" in opinion:
            out.append(f"- {_clean(opinion['raw'])}")
        elif opinion:
            out.append(f"- Ease (simulated, 1-5): {opinion['ease']}")
            out += [f"- {_clean(q)} {_clean(a)}" for q, a in zip(experiment.questions, opinion["answers"])]
            out += [f"- Difficulty: {_clean(d)}" for d in opinion["difficulties"]]
            out.append(f"- Reasons: {_clean(opinion['reasons'])}")
        else:
            out.append("- No answers were given.")
    # Elsewhere, deciding not to act is a valid way of completing the session.
    if session["story"] in {"US016", "US021"} and session["opinions"] and session["opinions"][0].get("completed") and not result["success"]:
        out.append("\n**Disagreement:** the participant reported completing the task, but the recorded actions "
                   "do not show the counted behaviour.")
    return "\n".join(out) + "\n\n"


def _person(persona):
    return f"- Background (invented): {persona.background}\n- Temperament (invented): {persona.temperament}\n\n"


def _summary(title, people, sessions, run, detail):
    slugs = {p.slug for p in people}
    mine = [s for s in sessions if s["slug"] in slugs]
    out = [_header(title, run), "## Recorded results\n\n",
           "Percentages from so few simulated participants are not evidence. Incomplete sessions are kept in the "
           "denominator. The time part of US016 and the questionnaire parts of US021 and US023 are not evaluated.\n\n",
           "| Story | Hypothesis | Sessions | Incomplete | Behaviour observed | Real-user criterion (for reference) |\n"
           "|---|---|---:|---:|---:|---|\n"]
    for e in EXPERIMENTS:
        group = [s for s in mine if s["story"] == e.story]
        if group:
            good = sum(outcome(e.story, s["entries"])["success"] for s in group)
            bad = sum(s["status"] != "complete" for s in group)
            out.append(f"| {e.story} | {e.hypothesis} | {len(group)} | {bad} | {good} of {len(group)} | {e.criterion} |\n")
    out.append("\n## Results per participant\n\n| Participant | Story | Session | Observed | Recorded facts |\n"
               "|---|---|---|---|---|\n")
    for s in mine:
        result = outcome(s["story"], s["entries"])
        out.append(f"| {s['name']} | {s['story']} | {s['status']} | {_show(result['success'])} | {_facts(result)} |\n")
    out.append("\n## Problems seen (from the request log)\n\n")
    counts = {}
    for s in mine:
        for p in problems(s["entries"]):
            counts.setdefault(p, set()).add(s["name"])
    out += [f"- {_clean(p)} ({len(names)} participant(s))\n" for p, names in
            sorted(counts.items(), key=lambda item: -len(item[1]))] or ["- None recorded.\n"]
    out.append("\n## Simulated difficulties\n\n")
    remarks = [f"- {s['name']} ({s['story']}): {_clean(d)}\n" for s in mine for o in s["opinions"]
               for d in o.get("difficulties", [])]
    out += remarks or ["- None reported.\n"]
    if detail:
        for persona in people:
            out.append(f"\n## {persona.name}\n\n{_person(persona)}")
            out += [_session(s, "###") for s in mine if s["slug"] == persona.slug] or ["Did not take part.\n"]
    return "".join(out)


def write_reports(directory, sessions, run):
    (directory / "students").mkdir()
    for persona in STUDENTS:
        own = [s for s in sessions if s["slug"] == persona.slug]
        text = _header(f"{persona.name} (simulated student)", run) + _person(persona)
        text += "".join(_session(s) for s in own) or "Did not take part in this run.\n"
        (directory / "students" / f"{persona.slug}.md").write_text(text, encoding="utf-8")
    (directory / "students-summary.md").write_text(
        _summary("General results: students", STUDENTS, sessions, run, False), encoding="utf-8")
    (directory / "investors-summary.md").write_text(
        _summary("General results: investors", INVESTORS, sessions, run, True), encoding="utf-8")
