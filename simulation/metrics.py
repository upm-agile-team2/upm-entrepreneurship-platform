"""Outcomes computed only from recorded requests."""
import re

from .experiments import matches_need
from .personas import BY_NAME


def succeeded(entry):
    return (entry.get("method") == "POST" and entry["status"] in {301, 302, 303}
            and not (entry["redirect"] or "").startswith("/accounts/login"))


def _posts(entries, pattern):
    return [e for e in entries if e.get("event") == "request" and succeeded(e) and re.fullmatch(pattern, e["path"])]


def _views(entries, pattern):
    return [e for e in entries if e.get("event") == "request" and e["final_status"] == 200
            and re.fullmatch(pattern, e["final_path"])]


def outcome(story, entries):
    """Observed facts of one participant's session; 'success' is the behaviour the criterion counts."""
    requests = [e for e in entries if e.get("event") == "request"]
    if story == "US016":
        posts = _posts(entries, r"/ideas/new/")
        failed = [e for e in requests if e["method"] == "POST" and e["path"] == "/ideas/new/" and not succeeded(e)]
        return {"success": bool(posts), "published": len(posts), "rejected_submissions": len(failed)}
    if story == "US017":
        filters = [e["query"].get("category") for e in requests
                   if e["path"] == "/" and e["final_status"] == 200 and e["query"].get("category")]
        first = next((i for i, e in enumerate(requests) if e["path"] == "/" and e["query"].get("category")), None)
        opened = first is not None and bool(_views(requests[first:], r"/ideas/\d+/"))
        return {"success": opened, "categories_filtered": len(set(filters)), "opened_after_filter": opened}
    if story == "US021":
        posts = _posts(entries, r"/ideas/\d+/feedback/")
        private = [e for e in posts if e["values"].get("is_private")]
        public = len(posts) - len(private)
        return {"success": bool(private) and public > 0, "public": public, "private": len(private)}
    if story in {"US022", "US022-guided"}:
        replies, edits = _posts(entries, r"/feedback/\d+/reply/"), _posts(entries, r"/ideas/\d+/edit/")
        return {"success": bool(edits) if story == "US022-guided" else bool(replies or edits), "replies": len(replies), "edits": len(edits),
                "resolved": len(_posts(entries, r"/feedback/\d+/status/")),
                "opened_idea": bool(_views(entries, r"/ideas/\d+/")),
                "opened_notifications": bool(_views(entries, r"/notifications/"))}
    if story == "US023":
        profile = r"/accounts/students/\d+/profile/"
        first = [e for e in entries if e.get("step") == 1]
        return {"success": bool(_views(first, profile)), "unprompted_profiles": len(_views(first, profile)),
                "skill_filter_used": any(e["path"] == "/accounts/students/" and e["query"].get("skill")
                                         for e in requests),
                "followed": len(_posts(entries, r"/accounts/students/\d+/follow/"))}
    if story == "US035":
        recipients, contacted = {}, []
        for e in requests:
            if not succeeded(e):
                continue
            if e["path"] == "/chat/start/":
                recipients[e["redirect"]] = (e["values"].get("recipient") or [""])[0]
            elif re.fullmatch(r"/chat/\d+/", e["path"]):
                name = recipients.get(e["path"], "")
                if name and name not in contacted:
                    contacted.append(name)
        investors = [n for n in contacted if n in BY_NAME and BY_NAME[n].role == "investor"]
        return {"success": any(matches_need(BY_NAME[n]) for n in investors), "investors_contacted": investors,
                "profiles_opened": len({e["final_path"] for e in _views(
                    entries, r"/accounts/investors/\d+/profile/")}),
                "interest_filter_used": any(e["path"] == "/accounts/investors/" and e["query"].get("interest")
                                            for e in requests)}
    raise ValueError(story)


def problems(entries):
    """Form errors and error pages seen during the session."""
    found = []
    for e in entries:
        if e.get("event") != "request":
            continue
        found += [f"{e['path']}: {message}" for message in e["errors"]]
        if e["final_status"] >= 400:
            found.append(f"{e['final_path']}: HTTP {e['final_status']}")
    return list(dict.fromkeys(found))
