#!/usr/bin/env python3
"""Validate problems/*.md against SCHEMA.md and print a summary.

Usage: python3 site_src/validate.py [problems_dir]
Exit code 1 if any problem file is invalid. Uses PyYAML if installed, else a small
built-in parser that handles the subset of YAML used in SCHEMA.md.
"""
import json, re, sys, datetime, collections
from pathlib import Path

FIELDS = {"quantum-information","many-body","qft-math-phys","stat-mech","gravity-cosmology","condensed-matter","optics","foundations","other"}
TIERS = {"lean","certified","reproducible","reviewed"}
STATUSES = {"open","improved","claimed_resolved","resolved","disproved","disputed"}
NEEDS_NOTE = {"improved","claimed_resolved","disproved","disputed"}
VERIFIED_BY = {"none","platform","literature"}
SUB_STATUSES = {"received","under_review","check_passed","check_failed","rejected","withdrawn"}
SUB_KEYS = ["id","date","who","agent","model","method","status","record_url"]
EVENTS = {"took","handed_back","note","claimed","verified"}
REQUIRED = ["id","title","field","tags","source","verification_required","contract","problem_status","status_note","difficulty","points","prize","references","activity","credit","added","verified_by","checker_ready","submissions","protocol_version","statement_frozen"]
KINDS = {"open","warmup"}
SECTIONS = ["Statement","Background","What is known","What would count","References"]
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
URL_RE = re.compile(r"^https?://[^\s]+$")

# ---------- minimal YAML subset parser (fallback) ----------
def _scalar(s):
    s = s.strip()
    if s == "" : return ""
    if s in ("null","~"): return None
    if s in ("true","false"): return s == "true"
    if s[0] == '"':
        return json.loads(s)
    if s[0] == "'" and s[-1] == "'": return s[1:-1].replace("''","'")
    if s[0] == "[" : return _flow_list(s)
    if s[0] == "{" : return _flow_map(s)
    if re.fullmatch(r"-?\d+", s): return int(s)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s): return datetime.date.fromisoformat(s)
    s = re.sub(r"\s+#.*$", "", s)
    return s
def _split_top(s):
    parts, depth, cur, inq, esc = [], 0, "", False, False
    for ch in s:
        if inq:
            cur += ch
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': inq = False
            continue
        if ch == '"': inq = True; cur += ch
        elif ch in "[{": depth += 1; cur += ch
        elif ch in "]}": depth -= 1; cur += ch
        elif ch == "," and depth == 0: parts.append(cur); cur = ""
        else: cur += ch
    if cur.strip(): parts.append(cur)
    return parts
def _flow_list(s):
    return [_scalar(p) for p in _split_top(s.strip()[1:-1])]
def _flow_map(s):
    out = {}
    for p in _split_top(s.strip()[1:-1]):
        k, v = p.split(":", 1)
        out[k.strip()] = _scalar(v)
    return out
def mini_yaml(text):
    lines = [l.rstrip("\n") for l in text.split("\n")]
    def indent(l): return len(l) - len(l.lstrip(" "))
    def parse_block(i, ind):
        # returns (value, next_i)
        while i < len(lines) and (not lines[i].strip() or lines[i].lstrip().startswith("#")): i += 1
        if i >= len(lines): return None, i
        if lines[i].lstrip().startswith("- "):
            out = []
            while i < len(lines):
                if not lines[i].strip(): i += 1; continue
                if indent(lines[i]) != ind or not lines[i].lstrip().startswith("- "): break
                out.append(_scalar(lines[i].lstrip()[2:])); i += 1
            return out, i
        out = {}
        while i < len(lines):
            l = lines[i]
            if not l.strip() or l.lstrip().startswith("#"): i += 1; continue
            if indent(l) < ind: break
            m = re.match(r"^(\s*)([A-Za-z_][\w-]*):(?:\s+(.*))?$", l)
            if not m: raise ValueError(f"cannot parse line: {l!r}")
            key, rest = m.group(2), (m.group(3) or "")
            i += 1
            if rest.strip() in (">", "|", ">-", "|-"):
                buf = []
                while i < len(lines) and (not lines[i].strip() or indent(lines[i]) > ind):
                    buf.append(lines[i].strip()); i += 1
                out[key] = " ".join(b for b in buf if b)
            elif rest.strip() == "" or rest.strip().startswith("#"):
                j = i
                while j < len(lines) and not lines[j].strip(): j += 1
                if j < len(lines) and indent(lines[j]) > ind or (j < len(lines) and indent(lines[j]) == ind and lines[j].lstrip().startswith("- ")):
                    out[key], i = parse_block(j, indent(lines[j]))
                else:
                    out[key] = None
            else:
                out[key] = _scalar(rest)
        return out, i
    v, _ = parse_block(0, 0)
    return v

def load_yaml(text):
    try:
        import yaml
        return yaml.safe_load(text)
    except ImportError:
        return mini_yaml(text)

def split_front(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m: raise ValueError("missing YAML front matter (--- ... ---)")
    return m.group(1), m.group(2)

def camel(pid):
    return "".join(w[:1].upper() + w[1:] for w in pid.split("-"))

def checker_files(root, pid, tier):
    """Files that must exist for checker_ready to be true (root = repository root)."""
    if tier == "lean":
        d = root / "verify" / "lean" / "Statements"
        return [d / f"{camel(pid)}.lean", d / f"{camel(pid)}.sha256"]
    if tier == "certified":
        d = root / "verify" / "certified" / "checkers" / pid
        return [d / "check.py", d / "FORMAT.md"]
    return None

def validate(path):
    errs = []
    try:
        fm_text, body = split_front(path.read_text(encoding="utf-8"))
        fm = load_yaml(fm_text)
    except Exception as e:
        return None, [f"parse error: {e}"]
    if not isinstance(fm, dict): return None, ["front matter is not a mapping"]
    for k in REQUIRED:
        if k not in fm: errs.append(f"missing field: {k}")
    if errs: return fm, errs
    if fm["id"] != path.stem: errs.append(f"id {fm['id']!r} != filename {path.stem!r}")
    if not isinstance(fm["id"], str) or not ID_RE.match(fm["id"]): errs.append("id must be lowercase kebab-case")
    if not isinstance(fm["title"], str) or not fm["title"].strip(): errs.append("title empty")
    if fm["field"] not in FIELDS: errs.append(f"field {fm['field']!r} not allowed")
    if not isinstance(fm["tags"], list) or not all(isinstance(t, str) for t in fm["tags"]): errs.append("tags must be a list of strings")
    s = fm["source"]
    if not isinstance(s, dict): errs.append("source must be a mapping")
    else:
        for k in ("name","url","license","original_ref"):
            if k not in s: errs.append(f"source.{k} missing")
        if not (isinstance(s.get("url"), str) and URL_RE.match(s["url"])): errs.append("source.url must be an http(s) URL")
        if not (isinstance(s.get("name"), str) and s["name"].strip()): errs.append("source.name empty")
        if not (isinstance(s.get("license"), str) and s["license"].strip()): errs.append("source.license empty")
    if fm["verification_required"] not in TIERS: errs.append(f"verification_required {fm['verification_required']!r} not allowed")
    if not (isinstance(fm["contract"], str) and len(fm["contract"].strip()) >= 20): errs.append("contract missing or too short")
    elif len(re.findall(r"[.!?](?:\s|$)", fm["contract"].strip())) > 2: errs.append("contract longer than two sentences")
    ps = fm["problem_status"]
    if ps not in STATUSES: errs.append(f"problem_status {ps!r} not allowed")
    if ps in NEEDS_NOTE and not (fm.get("status_note") or "").strip():
        errs.append(f"problem_status {ps} needs a status_note naming the source/claim")
    if fm.get("kind", "open") not in KINDS: errs.append(f"kind {fm.get('kind')!r} not allowed (open|warmup)")
    if not isinstance(fm["checker_ready"], bool): errs.append("checker_ready must be true or false")
    else:
        need = checker_files(path.resolve().parent.parent, fm["id"], fm["verification_required"])
        if fm["checker_ready"] and need is None: errs.append("checker_ready is true but tier " + str(fm["verification_required"]) + " has no automatic check")
        elif fm["checker_ready"] and not all(x.is_file() for x in need): errs.append("checker_ready is true but missing: " + ", ".join(str(x.name) for x in need if not x.is_file()))
        elif not fm["checker_ready"] and need and all(x.is_file() for x in need): errs.append("checker files exist: set checker_ready: true")
    if fm.get("kind") == "warmup" and not fm["checker_ready"]: errs.append("a warm-up problem must have checker_ready: true")
    if fm["verified_by"] not in VERIFIED_BY: errs.append(f"verified_by {fm['verified_by']!r} not allowed")
    if ps in ("resolved","disproved"):
        if fm["verified_by"] == "none": errs.append(f"{ps} requires verified_by platform or literature")
        if not fm.get("credit"): errs.append(f"{ps} requires credit")
        elif fm.get("kind", "open") == "open" and not (isinstance(fm["credit"], dict) and fm["credit"].get("person") and fm["credit"].get("submission")):
            errs.append(f"{ps} requires credit.person and credit.submission (the SUB id the points are bound to)")
        if fm["verification_required"] == "reviewed" and fm["verified_by"] != "literature":
            errs.append(f"tier reviewed can be {ps} only when literature-confirmed")
    if not isinstance(fm["submissions"], list): errs.append("submissions must be a list")
    else:
        for x in fm["submissions"]:
            if not isinstance(x, dict) or any(k not in x for k in SUB_KEYS): errs.append("submission needs " + ", ".join(SUB_KEYS))
            elif x["status"] not in SUB_STATUSES: errs.append(f"submission status {x['status']!r} not allowed")
        if fm["verified_by"] == "platform" and not any(isinstance(x, dict) and x.get("status") == "check_passed" for x in fm["submissions"]):
            errs.append("verified_by platform needs a submission with status check_passed")
    pv = fm["protocol_version"]
    if not (isinstance(pv, int) and not isinstance(pv, bool) and pv >= 1): errs.append("protocol_version must be an integer >= 1")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(fm["statement_frozen"])): errs.append("statement_frozen must be YYYY-MM-DD")
    for k in ("difficulty","points"):
        if not (isinstance(fm[k], int) and not isinstance(fm[k], bool) and 1 <= fm[k] <= 100): errs.append(f"{k} must be an integer 1-100")
    p = fm["prize"]
    if p is not None:
        if not isinstance(p, dict) or not all(k in p for k in ("amount","offered_by","url","rules")): errs.append("prize needs amount, offered_by, url, rules")
        elif not URL_RE.match(str(p["url"])): errs.append("prize.url must be a URL")
    refs = fm["references"]
    if not isinstance(refs, list) or not refs or not all(isinstance(r, str) and r.strip() for r in refs): errs.append("references must be a non-empty list of strings")
    if not isinstance(fm["activity"], list): errs.append("activity must be a list")
    else:
        for a in fm["activity"]:
            if not isinstance(a, dict) or a.get("event") not in EVENTS: errs.append("activity entry needs event in " + "|".join(sorted(EVENTS)))
    if fm["credit"] is not None and not isinstance(fm["credit"], dict): errs.append("credit must be null or a mapping")
    if not isinstance(fm["added"], (datetime.date, str)) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(fm["added"])): errs.append("added must be YYYY-MM-DD")
    heads = re.findall(r"^## (.+?)\s*$", body, re.M)
    if heads != SECTIONS: errs.append(f"body sections {heads} != {SECTIONS}")
    else:
        sec = re.split(r"^## .+$", body, flags=re.M)[1:]
        for h, t in zip(heads, sec):
            if len(t.strip()) < 20: errs.append(f"section '{h}' is empty")
        if not re.search(r"https?://", sec[-1]): errs.append("References section has no URL")
    return fm, errs

def check_data(root):
    """Structural check of the bot-maintained data/*.json (the build skips bad entries; this reports them)."""
    errs = []
    ids = {f.stem for f in (root.parent / "problems").glob("*.md")} if root.name == "problems" else None
    for name, key, req, sts in (("claims", "claims", ("id", "issue", "problem", "claimant", "since", "expires", "status"), {"active", "expired", "released", "rejected"}),
                                ("submissions", "submissions", ("id", "issue", "problem", "status", "date"), SUB_STATUSES)):
        f = root.parent / "data" / f"{name}.json"
        if not f.exists():
            continue
        try:
            rows = json.loads(f.read_text(encoding="utf-8"))[key]
        except Exception as e:
            errs.append(f"data/{name}.json: {e}"); continue
        seen = set()
        for r in rows:
            miss = [k for k in req if k not in r]
            if miss: errs.append(f"data/{name}.json {r.get('id', '?')}: missing {miss}"); continue
            if r["status"] not in sts: errs.append(f"data/{name}.json {r['id']}: bad status {r['status']!r}")
            if ids is not None and r["problem"] not in ids: errs.append(f"data/{name}.json {r['id']}: unknown problem {r['problem']!r}")
            if r["id"] in seen: errs.append(f"data/{name}.json: duplicate id {r['id']}")
            seen.add(r["id"])
    return errs

def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "problems"
    files = sorted(f for f in root.glob("*.md") if not f.name.startswith("_"))
    ok, bad, seen = [], 0, collections.Counter()
    for f in files:
        fm, errs = validate(f)
        if errs:
            bad += 1
            print(f"INVALID {f.name}")
            for e in errs: print("   -", e)
        else:
            ok.append(fm)
            seen[fm["id"]] += 1
    for i, c in seen.items():
        if c > 1: print(f"DUPLICATE id {i}"); bad += 1
    for e in check_data(root):
        print("INVALID", e); bad += 1
    print(f"\n{len(files)} files, {len(ok)} valid, {bad} invalid\n")
    def table(title, key):
        c = collections.Counter(fm[key] for fm in ok)
        print(f"{title:<14}" + "  ".join(f"{k}={v}" for k, v in sorted(c.items())))
    table("by field", "field"); table("by tier", "verification_required"); table("by status", "problem_status")
    print()
    fields = sorted({fm["field"] for fm in ok}); tiers = sorted(TIERS); sts = sorted({fm["problem_status"] for fm in ok})
    print(f"{'field':<22}" + "".join(f"{t:>14}" for t in tiers) + "   | " + " ".join(f"{s:>8}" for s in sts) + "   | total")
    for fd in fields:
        row = [fm for fm in ok if fm["field"] == fd]
        print(f"{fd:<22}" + "".join(f"{sum(1 for r in row if r['verification_required']==t):>14}" for t in tiers) + "   | " + " ".join(f"{sum(1 for r in row if r['problem_status']==s):>8}" for s in sts) + f"   | {len(row)}")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
