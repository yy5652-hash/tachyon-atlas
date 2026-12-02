"""Shared helpers for the Tachyon Atlas bots (stdlib only).

The bots run in GitHub Actions with the GITHUB_TOKEN. Everything they read from an issue is untrusted text:
it is parsed, validated, and never executed or interpolated into a shell. IDs and statuses live in labels:
  id:SUB-0001   status:received|under_review|check_passed|check_failed|rejected|withdrawn
  problem:<id>  needs:fields  duplicate  lease:active|expired|released|rejected
Only maintainers can set labels, so labels are the trusted channel; issue bodies are not.
"""
import datetime as dt
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEASE_DAYS = 7
SITE = "https://tachyonatlas.com/"
REPO = os.environ.get("GITHUB_REPOSITORY", "yy5652-hash/tachyon-atlas")
MAX_ACTIVE_CLAIMS = 10   # per GitHub account at any one time; a claim over the limit gets no lease
STATUSES = ("received", "under_review", "check_passed", "check_failed", "rejected", "withdrawn")
KINDS = {  # kind label -> (ID prefix, title prefix)
    "submission": ("SUB", "[submission]"),
    "claim": ("CLM", "[claim]"),
    "release": ("REL", "[release]"),
    "dispute": ("DSP", "[dispute]"),
    "new-problem": ("NEW", "[new-problem]"),
}
MAINTAINER_ASSOC = {"OWNER", "MEMBER", "COLLABORATOR"}
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LABEL_COLORS = {"status": "0e8a16", "id": "ededed", "problem": "1d76db", "needs": "d93f0b", "lease": "fbca04",
                "duplicate": "cfd3d7", "kind": "5319e7"}


def now_utc():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def parse_ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(dt.timezone.utc)


def iso(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def labels_of(issue):
    return {(l["name"] if isinstance(l, dict) else l) for l in issue.get("labels", [])}


def is_maintainer(assoc):
    return assoc in MAINTAINER_ASSOC


def issue_kind(issue):
    """Kind from labels (set by the form template); falls back to the title prefix."""
    ls = labels_of(issue)
    for k in KINDS:
        if k in ls:
            return k
    title = (issue.get("title") or "").lower()
    for k, (_, pref) in KINDS.items():
        if title.startswith(pref):
            return k
    return None


def issue_id(issue):
    for l in labels_of(issue):
        if l.startswith("id:"):
            return l[3:]
    return None


def status_of(issue):
    """The submission status from labels. More than one status label is ambiguous: report under_review
    and a conflict flag, so a stray label can never produce check_passed."""
    st = [l[7:] for l in labels_of(issue) if l.startswith("status:") and l[7:] in STATUSES]
    if len(st) == 1:
        return st[0], False
    if not st:
        return "received", False
    return "under_review", True


def known_problems(root=ROOT):
    """Problem ids and their protocol_version from the trusted checkout of problems/."""
    out = {}
    for f in sorted((root / "problems").glob("*.md")):
        text = f.read_text(encoding="utf-8")
        m = re.search(r"^protocol_version:\s*(\d+)", text, re.M)
        out[f.stem] = int(m.group(1)) if m else 1
    return out


# ---------------------------------------------------------------- issue-form parsing
def parse_form(body, labels):
    """Split an issue-form body into {label: value}. Only headings in `labels` split sections, so a line
    '### x' inside a textarea stays part of that textarea. '_No response_' becomes ''."""
    fields, cur, buf = {}, None, []
    labels = set(labels)

    def flush():
        if cur is not None and cur not in fields:
            v = "\n".join(buf).strip()
            fields[cur] = "" if v == "_No response_" else v

    for line in (body or "").replace("\r\n", "\n").split("\n"):
        m = re.match(r"^###\s+(.+?)\s*$", line)
        if m and m.group(1) in labels:
            flush()
            cur, buf = m.group(1), []
        elif cur is not None:
            buf.append(line)
    flush()
    return fields


def checkboxes(value):
    return [(m.group(1).lower() == "x", m.group(2).strip()) for m in re.finditer(r"^\s*-\s*\[([ xX])\]\s*(.+)$", value or "", re.M)]


# ---------------------------------------------------------------- GitHub REST client
def _event_issue_number():
    """Issue number of the GitHub Actions event that started this run, if any."""
    p = os.environ.get("GITHUB_EVENT_PATH")
    try:
        return int(json.loads(open(p, encoding="utf-8").read())["issue"]["number"]) if p else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


class GH:
    def __init__(self, repo, token, api="https://api.github.com"):
        self.repo, self.token, self.api = repo, token, api

    def _req(self, method, path, data=None, ok=(200, 201, 204)):
        url = path if path.startswith("http") else f"{self.api}/repos/{self.repo}{path}"
        req = urllib.request.Request(url, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "tachyon-atlas-bot"})
        if data is not None:
            req.data = json.dumps(data).encode()
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return (json.loads(raw) if raw else None), r.headers.get("Link", "")
        except urllib.error.HTTPError as e:
            if e.code in ok:
                return None, ""
            raise RuntimeError(f"{method} {path}: HTTP {e.code} {e.read()[:300]!r}")

    def _pages(self, path):
        out, url = [], path + ("&" if "?" in path else "?") + "per_page=100"
        while url:
            data, link = self._req("GET", url)
            out += data
            m = re.search(r'<([^>]+)>;\s*rel="next"', link)
            url = m.group(1) if m else None
        return out

    def list_issues(self, label=None, state="all"):
        q = f"/issues?state={state}" + (f"&labels={urllib.parse.quote(label)}" if label else "")
        out = [i for i in self._pages(q) if "pull_request" not in i]
        # The label-filtered list lags a few seconds behind label changes, so the issue that triggered this run
        # (whose labels the bot may have just set) is fetched directly and merged in.
        n = _event_issue_number()
        if n:
            try:
                cur = self.get_issue(n)
            except RuntimeError:
                cur = None
            out = [i for i in out if i["number"] != n]
            if cur and "pull_request" not in cur and (label is None or label in labels_of(cur)) and (state == "all" or cur["state"] == state):
                out.append(cur)
        return out

    def get_issue(self, n):
        return self._req("GET", f"/issues/{n}")[0]

    def list_comments(self, n):
        return self._pages(f"/issues/{n}/comments")

    def api_get(self, path):
        """GET a repository REST path (JSON). Raises RuntimeError on HTTP errors, including 404."""
        return self._req("GET", path)[0]

    def raw_file(self, path, ref):
        """Bytes of a file at a commit (contents API, raw media type)."""
        url = f"{self.api}/repos/{self.repo}/contents/{urllib.parse.quote(path)}?ref={ref}"
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github.raw+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "tachyon-atlas-bot"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"GET {path}@{ref}: HTTP {e.code}")

    def ensure_label(self, name):
        color = LABEL_COLORS.get(name.split(":")[0], "ededed")
        try:
            self._req("POST", "/labels", {"name": name, "color": color})
        except RuntimeError as e:
            if "422" not in str(e):  # 422 = already exists
                raise

    def add_labels(self, n, names):
        for x in names:
            self.ensure_label(x)
        self._req("POST", f"/issues/{n}/labels", {"labels": list(names)})

    def remove_label(self, n, name):
        self._req("DELETE", f"/issues/{n}/labels/{urllib.parse.quote(name)}", ok=(200, 404))

    def comment(self, n, body):
        self._req("POST", f"/issues/{n}/comments", {"body": body})

    def upsert_comment(self, n, marker, body):
        """Post or update the single bot comment that carries `marker` (idempotent on re-runs and edits)."""
        body = f"{marker}\n{body}"
        for c in self.list_comments(n):
            if c["body"].startswith(marker) and c["user"]["type"] == "Bot":
                if c["body"] != body:
                    self._req("PATCH", c["url"], {"body": body})
                return
        self.comment(n, body)

    def close(self, n, reason="completed"):
        self._req("PATCH", f"/issues/{n}", {"state": "closed", "state_reason": reason})

    def create_issue(self, title, body, labels):
        return self._req("POST", "/issues", {"title": title, "body": body, "labels": labels})[0]

    def update_issue(self, n, **kw):
        self._req("PATCH", f"/issues/{n}", kw)

    def pin(self, node_id):
        """Best effort: pinning needs GraphQL and repository write access."""
        data = {"query": "mutation($id:ID!){pinIssue(input:{issueId:$id}){issue{number}}}", "variables": {"id": node_id}}
        try:
            self._req("POST", "https://api.github.com/graphql", data)
        except RuntimeError as e:
            print("pin failed (non-fatal):", e)


class FakeGH:
    """In-memory stand-in used by the unit tests and --dry-run. `issues` are REST-shaped dicts, each with an
    optional "comments" list of {user:{login,type}, body, created_at}."""

    def __init__(self, issues=None, quiet=False, data=None, files=None):
        self.data = dict(data or {})      # REST path -> JSON, for api_get
        self.files = dict(files or {})    # (path, ref) -> bytes, for raw_file
        self.issues = {i["number"]: i for i in (issues or [])}
        for i in self.issues.values():
            i.setdefault("labels", [])
            i.setdefault("comments", [])
            i.setdefault("state", "open")
        self.log = []
        self.quiet = quiet

    def _rec(self, *a):
        self.log.append(a)
        if not self.quiet:
            print("DRY-RUN:", *a)

    def list_issues(self, label=None, state="all"):
        out = [i for i in self.issues.values() if state == "all" or i["state"] == state]
        return [i for i in out if label is None or label in labels_of(i)]

    def get_issue(self, n):
        return self.issues[n]

    def list_comments(self, n):
        return self.issues[n]["comments"]

    def api_get(self, path):
        if path not in self.data:
            raise RuntimeError(f"GET {path}: HTTP 404")
        return self.data[path]

    def raw_file(self, path, ref):
        if (path, ref) not in self.files:
            raise RuntimeError(f"GET {path}@{ref}: HTTP 404")
        return self.files[(path, ref)]

    def add_labels(self, n, names):
        cur = self.issues[n]["labels"]
        for x in names:
            if x not in labels_of(self.issues[n]):
                cur.append({"name": x})
        self._rec("add_labels", n, sorted(names))

    def remove_label(self, n, name):
        self.issues[n]["labels"] = [l for l in self.issues[n]["labels"] if l["name"] != name]
        self._rec("remove_label", n, name)

    def comment(self, n, body):
        self.issues[n]["comments"].append({"user": {"login": "atlas-bot", "type": "Bot"}, "body": body,
                                           "created_at": iso(now_utc())})
        self._rec("comment", n, body)

    def upsert_comment(self, n, marker, body):
        body = f"{marker}\n{body}"
        for c in self.issues[n]["comments"]:
            if c["body"].startswith(marker) and c["user"]["type"] == "Bot":
                c["body"] = body
                self._rec("update_comment", n, body)
                return
        self.comment(n, body)

    def close(self, n, reason="completed"):
        self.issues[n]["state"] = "closed"
        self.issues[n]["closed_at"] = iso(now_utc())
        self._rec("close", n, reason)

    def create_issue(self, title, body, labels):
        n = max(self.issues, default=0) + 1
        self.issues[n] = {"number": n, "title": title, "body": body, "labels": [{"name": x} for x in labels],
                          "state": "open", "comments": [], "html_url": f"https://example.invalid/issues/{n}",
                          "node_id": f"N{n}", "user": {"login": "atlas-bot", "type": "Bot"}}
        self._rec("create_issue", title)
        return self.issues[n]

    def update_issue(self, n, **kw):
        self.issues[n].update(kw)
        self._rec("update_issue", n, sorted(kw))

    def pin(self, node_id):
        self._rec("pin", node_id)


def next_id(gh, kind):
    """Next sequential ID for the kind, derived from id:<PFX>-NNNN labels on all existing issues."""
    prefix = KINDS[kind][0]
    top = 0
    for i in gh.list_issues(label=kind):
        m = re.fullmatch(rf"{prefix}-(\d+)", issue_id(i) or "")
        if m:
            top = max(top, int(m.group(1)))
    return f"{prefix}-{top + 1:04d}"


def ensure_id(gh, issue, kind):
    """Idempotent: keep the issue's id label if it has one, else assign the next one. Callers run inside the
    shared concurrency group, so two runs never assign the same number."""
    cur = issue_id(issue)
    if cur:
        return cur
    new = next_id(gh, kind)
    gh.add_labels(issue["number"], [kind, f"id:{new}"])
    issue.setdefault("labels", []).append({"name": f"id:{new}"})
    return new


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=False) + "\n", encoding="utf-8")


def make_gh(dry_run, fixture=None):
    if dry_run:
        issues = load_json(fixture, []) if fixture else []
        return FakeGH(issues)
    return GH(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"])
