"""A small text browser: one cookie session, limited to the simulated application."""
import json
import re
import time
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, ProxyHandler, Request, build_opener

MAX_TEXT = 6000
PASSWORD_PLACEHOLDER = "MY_PASSWORD"
SKIP_TAGS = {"script", "style", "template", "head", "svg"}
VOID_TAGS = {"input", "br", "img", "meta", "link", "hr"}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class PageParser(HTMLParser):
    """Collect readable text, links and forms."""

    def __init__(self):
        super().__init__()
        self.text, self.links, self.forms, self.errors = [], [], [], []
        self._skip = 0
        self._link = self._form = self._select = self._option = self._area = None
        self._button = self._label = self._error = None
        self._labels = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in SKIP_TAGS:
            self._skip += 1
        elif tag == "a" and a.get("href") and not a["href"].startswith("#"):
            self._link = {"href": a["href"], "text": a.get("aria-label") or ""}
        elif tag == "form":
            self._form = {
                "method": (a.get("method") or "get").lower(),
                "action": a.get("action") or "", "fields": [], "buttons": [],
            }
            self.forms.append(self._form)
            self.text.append(f"\n[form {len(self.forms)}] ")
        elif tag == "label":
            self._label = [a.get("for"), ""]
        elif tag == "input" and self._form is not None:
            kind = a.get("type", "text")
            if kind == "submit":
                self._form["buttons"].append((a.get("name"), a.get("value", ""), a.get("value", "")))
            elif a.get("name"):
                self._form["fields"].append({
                    "name": a["name"], "type": kind, "value": a.get("value", "on" if kind == "checkbox" else ""),
                    "checked": "checked" in a, "id": a.get("id")})
        elif tag == "textarea" and self._form is not None:
            self._area = {"name": a.get("name"), "type": "textarea", "value": "", "id": a.get("id")}
            self._form["fields"].append(self._area)
        elif tag == "select" and self._form is not None:
            self._select = {"name": a.get("name"), "type": "select", "multiple": "multiple" in a,
                            "options": [], "id": a.get("id")}
            self._form["fields"].append(self._select)
        elif tag == "option" and self._select is not None:
            self._option = {"value": a.get("value"), "label": "", "selected": "selected" in a}
            self._select["options"].append(self._option)
        elif tag == "button" and self._form is not None and a.get("type", "submit") == "submit":
            self._button = [a.get("name"), a.get("value", ""), ""]
        if tag not in VOID_TAGS and self._error is None and (
            "invalid-feedback" in (a.get("class") or "") or "errorlist" in (a.get("class") or "")
            or "alert-danger" in (a.get("class") or "")
        ):
            self._error = [tag, ""]
        if tag in {"p", "li", "h1", "h2", "h3", "div", "section", "br", "dt", "dd"}:
            self.text.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS:
            self._skip = max(0, self._skip - 1)
        elif tag == "a" and self._link:
            self._link["text"] = " ".join(self._link["text"].split())
            self.links.append(self._link)
            self.text.append(f" [link {len(self.links)}] ")
            self._link = None
        elif tag == "form":
            self._form = None
        elif tag == "label" and self._label:
            self._labels[self._label[0]] = " ".join(self._label[1].split())
            self._label = None
        elif tag == "textarea":
            if self._area:
                # HTML drops one leading newline in a textarea.
                self._area["value"] = re.sub(r"^\r?\n", "", self._area["value"])
            self._area = None
        elif tag == "option":
            self._option = None
        elif tag == "select":
            self._select = None
        elif tag == "button" and self._button:
            name, value, text = self._button
            if self._form is not None:
                self._form["buttons"].append((name, value, " ".join(text.split())))
            self._button = None
        if self._error and tag == self._error[0]:
            message = " ".join(self._error[1].split())
            if message:
                self.errors.append(message)
            self._error = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._error:
            self._error[1] += data
        if self._area is not None:
            self._area["value"] += data
            return
        if self._option is not None:
            self._option["label"] += data.strip()
            return
        if self._label:
            self._label[1] += data
        if self._button:
            self._button[2] += data
        if self._link:
            self._link["text"] += data
        self.text.append(data)

    def label_for(self, field):
        return self._labels.get(field.get("id")) or field["name"]


class Refused(Exception):
    """The requested navigation is outside the simulated application."""


class BrowserSession:
    def __init__(self, base_url, log_path=None, context=None, max_requests=40, password=""):
        parts = urlsplit(base_url)
        if parts.hostname not in {"127.0.0.1", "localhost"}:
            raise Refused("The simulation only uses a local server.")
        self.base_url, self.origin = base_url.rstrip("/"), (parts.scheme, parts.netloc)
        self.log_path, self.context = log_path, dict(context or {})
        self.max_requests, self.requests, self.password = max_requests, 0, password
        self.url, self.page = self.base_url + "/", None
        self._opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()), _NoRedirect())

    # --- navigation -----------------------------------------------------
    def open(self, path):
        return self._request("GET", self._resolve(path))

    def follow(self, number):
        if not self.page or not 1 <= number <= len(self.page.links):
            return "There is no such link on this page."
        return self._request("GET", self._resolve(self.page.links[number - 1]["href"]))

    def submit(self, number, values, button=""):
        if not self.page or not 1 <= number <= len(self.page.forms):
            return "There is no such form on this page."
        form = self.page.forms[number - 1]
        try:
            data, shown = self._form_data(form, dict(values), button)
        except ValueError as error:
            return str(error)
        # An empty action submits to the page itself.
        target = self._resolve(form["action"] or self.url)
        if form["method"] == "get":
            return self._request("GET", target.split("?")[0] + "?" + urlencode(data), shown=shown)
        return self._request("POST", target, data, shown)

    def post_raw(self, path, values):
        """Preparation only: send a POST with the CSRF token of the page at `path`."""
        self.open(path)
        token = next(f["value"] for form in self.page.forms for f in form["fields"]
                     if f["name"] == "csrfmiddlewaretoken")
        return self._request("POST", self._resolve(path), [("csrfmiddlewaretoken", token), *values], {})

    # --- internals ------------------------------------------------------
    def _resolve(self, target):
        url = urljoin(self.url, target)
        parts = urlsplit(url)
        if (parts.scheme, parts.netloc) != self.origin:
            raise Refused("That address is outside the application.")
        if parts.path.startswith("/admin"):
            raise Refused("That address is not available.")
        return url.split("#")[0]

    def _form_data(self, form, values, button):
        known = {f["name"] for f in form["fields"] if f["type"] != "hidden"}
        by_label = {self.page.label_for(f).casefold(): f["name"] for f in form["fields"] if f["type"] != "hidden"}
        values = {(k if k in known else by_label.get(k.casefold(), k)): v for k, v in values.items()}
        unknown = set(values) - known
        if unknown:
            raise ValueError(f"Unknown field(s): {', '.join(sorted(unknown))}. Available: {', '.join(sorted(known))}.")
        data, shown = [], {}
        for field in form["fields"]:
            name, kind = field["name"], field["type"]
            given = values.get(name)
            if kind == "hidden":
                data.append((name, field["value"]))
            elif kind in {"checkbox", "radio"}:
                if given is None:
                    active = field["checked"]
                elif isinstance(given, bool) or str(given).lower() in {"true", "on", "yes", "false", "off", "no", ""}:
                    wanted = given if isinstance(given, bool) else str(given).lower() in {"true", "on", "yes"}
                    active = wanted
                else:
                    given = given if isinstance(given, list) else [given]
                    given = [part.strip() for g in given for part in str(g).split(";")]
                    active = any(
                        str(g).casefold() in {field["value"].casefold(), self.page.label_for(field).casefold()}
                        for g in given)
                if active:
                    data.append((name, field["value"]))
                    shown.setdefault(name, []).append(field["value"])
            elif kind == "select":
                wanted = given if isinstance(given, list) else ([] if given is None else [given])
                if field["multiple"]:
                    wanted = [part.strip() for w in wanted for part in str(w).split(";") if part.strip()]
                if given is None:
                    chosen = [o for o in field["options"] if o["selected"]] or (
                        [] if field["multiple"] else field["options"][:1])
                else:
                    chosen = [o for o in field["options"]
                              if str(o["value"]) in map(str, wanted)
                              or o["label"].casefold() in [str(w).casefold() for w in wanted]]
                    if len(chosen) < len(wanted):
                        labels = ", ".join(o["label"] for o in field["options"])
                        raise ValueError(f"'{name}' does not offer that choice. Options: {labels}.")
                for option in chosen:
                    data.append((name, option["value"] if option["value"] is not None else option["label"]))
                    shown.setdefault(name, []).append(option["label"])
            elif kind != "file":
                value = field["value"] if given is None else str(given)
                if value == PASSWORD_PLACEHOLDER:
                    value = self.password
                data.append((name, value))
                shown[name] = "***" if kind == "password" else value[:300]
        named = [b for b in form["buttons"] if b[0]]
        if named:
            match = [b for b in named if button.casefold() in {b[1].casefold(), b[2].casefold()}]
            if not match:
                raise ValueError(f"Choose a button: {', '.join(b[2] for b in named)}.")
            data.append((match[0][0], match[0][1]))
            shown[match[0][0]] = match[0][1]
        return data, shown

    def _request(self, method, url, data=None, shown=None):
        if self.requests >= self.max_requests:
            self._log({"event": "limit"})
            return "You have reached the end of the session. Answer the questions now."
        self.requests += 1
        first_status = first_location = None
        for _ in range(6):
            body = urlencode(data).encode() if method == "POST" else None
            request = Request(url, data=body, method=method, headers={"Referer": self.url})
            try:
                response = self._opener.open(request, timeout=30)
            except HTTPError as error:
                response = error
            with response:
                status, html = response.status, response.read().decode("utf-8", "replace")
                location = response.headers.get("Location")
            if first_status is None:
                first_status, first_url, first_method = status, url, method
                first_location = location
            if status in {301, 302, 303} and location:
                self.url = url
                url, method, data = self._resolve(location), "GET", None
                continue
            break
        self.url, self.page = url, PageParser()
        self.page.feed(html)
        target = urlsplit(first_url)
        self._log({
            "event": "request", "method": first_method, "path": target.path,
            "query": dict(parse_qsl(target.query)), "values": shown or {}, "status": first_status,
            "redirect": urlsplit(first_location).path if first_location else None,
            "final_path": urlsplit(url).path, "final_status": status, "errors": self.page.errors})
        return self.render(status)

    def _log(self, entry):
        if self.log_path:
            with open(self.log_path, "a", encoding="utf-8") as stream:
                stream.write(json.dumps(
                    {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), **self.context, **entry}, ensure_ascii=False) + "\n")

    def render(self, status):
        text = re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", "".join(self.page.text))).strip()
        if len(text) > MAX_TEXT:
            text = text[:MAX_TEXT] + "\n[page shortened]"
        lines = [f"Page: {urlsplit(self.url).path} (status {status})", text, "", "Links:"]
        lines += [f"  {i}. {link['text'] or link['href']}" for i, link in enumerate(self.page.links, 1)]
        for i, form in enumerate(self.page.forms, 1):
            lines.append(f"Form {i}:")
            for field in form["fields"]:
                if field["type"] in {"hidden", "file"}:
                    continue
                detail = f"  {field['name']} ({field['type']}; {self.page.label_for(field)})"
                if field["type"] == "select":
                    detail += " options: " + ", ".join(o["label"] for o in field["options"])
                elif field["type"] in {"checkbox", "radio"}:
                    detail += f" value: {field['value']}" + (" [checked]" if field["checked"] else "")
                elif field["value"] and field["type"] != "password":
                    detail += f" current: {field['value'][:200]}"
                lines.append(detail)
            lines.append("  buttons: " + ", ".join(b[2] or b[1] for b in form["buttons"]))
        return "\n".join(lines)
